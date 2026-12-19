"""Alert-integrity and watcher tests (temporary database, synthetic *test* inputs only)."""
import json
import os
import sys
import tempfile
import time
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('ADMIN_PASSWORD', 'test-only-password')

from core.database import Database          # noqa: E402
from core.manager import LogManager         # noqa: E402
from core.ingest import integrity_report    # noqa: E402
from core.watcher import TailWatcher        # noqa: E402


def _manager(tmp):
    return LogManager(Database(os.path.join(tmp, 'test.db')), playbook_rules=[])


def _count(manager, sql='SELECT COUNT(*) FROM log_entries', args=()):
    with manager.db.get_connection() as conn:
        return conn.execute(sql, args).fetchone()[0]


SYSLOG_BAD = 'Oct 10 10:00:{s:02d} web01 app: CRITICAL failure code={n} from 203.0.113.{o}'
SYSLOG_OK = 'Oct 10 10:00:{s:02d} web01 app: user logged in n={n}'


class PipelineTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.m = _manager(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_every_record_accounted_and_alerted(self):
        lines = []
        for n in range(6000):
            tpl = SYSLOG_BAD if n % 7 == 0 else SYSLOG_OK
            lines.append(tpl.format(s=n % 60, n=n, o=n % 250))
        lines[10:10] = ['', '   ']                                  # blank lines are counted, not lost
        path = os.path.join(self.tmp.name, 'big.log')
        with open(path, 'w') as f:
            f.write('\n'.join(lines))
        r = self.m.process_log_file(path, 'big.log')
        self.assertTrue(r['success'])
        self.assertEqual(r['received'], 6000)
        self.assertEqual(r['blank'], 2)
        self.assertEqual(r['received'], r['stored'] + r['duplicates'] + r['failed'])
        self.assertEqual(_count(self.m), r['stored'])
        rep = integrity_report(self.m.db)
        self.assertGreater(rep['high_critical_entries'], 0)
        self.assertTrue(rep['alert_integrity_ok'], rep)

    def test_one_malformed_record_does_not_abort_file(self):
        path = os.path.join(self.tmp.name, 'mixed.log')
        with open(path, 'w', encoding='utf-8', errors='replace') as f:
            f.write(SYSLOG_OK.format(s=1, n=1) + '\n{"broken json": \n\x00\x01garbage\n' + SYSLOG_OK.format(s=2, n=2) + '\n')
        r = self.m.process_log_file(path, 'mixed.log')
        self.assertEqual(r['received'], 4)
        self.assertEqual(r['stored'], 4)

    def test_csv_header_not_ingested(self):
        path = os.path.join(self.tmp.name, 'ev.csv')
        with open(path, 'w') as f:
            f.write('timestamp,severity,message,source_ip\n2025-10-10 10:00:00,HIGH,bad thing,203.0.113.9\n')
        r = self.m.process_log_file(path, 'ev.csv')
        self.assertEqual(r['headers_skipped'], 1)
        self.assertEqual(r['stored'], 1)

    def test_siem_redelivery_is_idempotent(self):
        payload = json.dumps([
            {"id": "w-1", "timestamp": "2025-10-10T10:00:00.000+0000",
             "rule": {"id": "5710", "level": 12, "description": "sshd brute force",
                      "mitre": {"id": ["T1110"], "tactic": ["Credential Access"]}},
             "agent": {"name": "web-01"}, "data": {"srcip": "203.0.113.5"}, "full_log": "Failed password"},
        ])
        first = self.m.ingest_siem(payload, 'wazuh', 'wazuh-push')
        again = self.m.ingest_siem(payload, 'wazuh', 'wazuh-push')
        self.assertEqual((first['stored'], first['duplicates']), (1, 0))
        self.assertEqual((again['stored'], again['duplicates']), (0, 1))
        self.assertEqual(_count(self.m), 1)
        with self.m.db.get_connection() as conn:
            row = conn.execute('SELECT tactic, technique_id, kill_chain, severity FROM log_entries').fetchone()
        self.assertIn('Credential Access', row['tactic'])
        self.assertIn('T1110', row['technique_id'])
        self.assertTrue(row['kill_chain'])
        self.assertEqual(row['severity'], 'HIGH')
        self.assertTrue(integrity_report(self.m.db)['alert_integrity_ok'])

    def test_settings_survive_restart(self):
        with self.m.db.get_connection() as conn:
            conn.execute("UPDATE settings SET value='777' WHERE key='ddos_threshold_per_min'")
        db2 = Database(self.m.db.db_path)
        with db2.get_connection() as conn:
            v = conn.execute("SELECT value FROM settings WHERE key='ddos_threshold_per_min'").fetchone()[0]
        self.assertEqual(v, '777')


class WatcherTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.m = _manager(self.tmp.name)
        self.dir = os.path.join(self.tmp.name, 'watch')
        os.makedirs(self.dir)
        self.w = TailWatcher(self.m, [self.dir], poll_seconds=0.2, partial_flush_seconds=0.4)
        self.w._load_offsets()

    def tearDown(self):
        self.tmp.cleanup()

    def _append(self, name, text):
        with open(os.path.join(self.dir, name), 'a', newline='') as f:
            f.write(text)
        return os.path.abspath(os.path.join(self.dir, name))

    def test_append_is_ingested_once(self):
        p = self._append('a.log', SYSLOG_OK.format(s=1, n=1) + '\n')
        self.w.process_path(p)
        self.w.process_path(p)                                        # no change -> no duplicate
        self.assertEqual(_count(self.m), 1)
        self._append('a.log', SYSLOG_OK.format(s=2, n=2) + '\n' + SYSLOG_BAD.format(s=3, n=3, o=1) + '\n')
        self.w.process_path(p)
        self.assertEqual(_count(self.m), 3)
        self.assertTrue(integrity_report(self.m.db)['alert_integrity_ok'])

    def test_partial_line_waits_for_newline(self):
        p = self._append('b.log', SYSLOG_OK.format(s=1, n=1) + '\n' + 'Oct 10 10:00:09 web01 app: half a li')
        self.w.process_path(p)
        self.assertEqual(_count(self.m), 1)
        self._append('b.log', 'ne finished\n')
        self.w.process_path(p)
        self.assertEqual(_count(self.m), 2)
        with self.m.db.get_connection() as conn:
            msgs = [r[0] for r in conn.execute('SELECT message FROM log_entries').fetchall()]
        self.assertTrue(any('half a line finished' in x for x in msgs))

    def test_partial_line_flushes_after_timeout(self):
        p = self._append('c.log', 'Oct 10 10:00:09 web01 app: never terminated')
        self.w.process_path(p)
        self.assertEqual(_count(self.m), 0)
        time.sleep(0.6)
        self.w.process_path(p)
        self.assertEqual(_count(self.m), 1)

    def test_truncation_restarts_file(self):
        p = self._append('d.log', ''.join(SYSLOG_OK.format(s=i % 60, n=i) + '\n' for i in range(5)))
        self.w.process_path(p)
        self.assertEqual(_count(self.m), 5)
        with open(p, 'w') as f:                                       # rotation: file replaced by a shorter one
            f.write(SYSLOG_BAD.format(s=1, n=99, o=2) + '\n')
        self.w.process_path(p)
        self.assertEqual(_count(self.m), 6)

    def test_offsets_survive_restart(self):
        p = self._append('e.log', ''.join(SYSLOG_OK.format(s=i % 60, n=i) + '\n' for i in range(3)))
        self.w.process_path(p)
        w2 = TailWatcher(self.m, [self.dir], poll_seconds=0.2)
        w2._load_offsets()
        w2.process_path(p)
        self.assertEqual(_count(self.m), 3)
        self._append('e.log', SYSLOG_OK.format(s=9, n=9) + '\n')
        w2.process_path(p)
        self.assertEqual(_count(self.m), 4)

    def test_background_threads_pick_up_files_and_catch_up(self):
        self._append('f.log', SYSLOG_OK.format(s=1, n=1) + '\n')     # exists before start -> catch-up
        self.w.start()
        try:
            deadline = time.time() + 15
            while time.time() < deadline and _count(self.m) < 1:
                time.sleep(0.2)
            self.assertEqual(_count(self.m), 1)
            self._append('f.log', SYSLOG_OK.format(s=2, n=2) + '\n')
            deadline = time.time() + 15
            while time.time() < deadline and _count(self.m) < 2:
                time.sleep(0.2)
            self.assertEqual(_count(self.m), 2)
        finally:
            self.w.stop()


if __name__ == '__main__':
    unittest.main()
