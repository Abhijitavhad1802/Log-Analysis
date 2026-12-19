"""Reports dashboard aggregation tests (temporary database, synthetic test events only)."""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('ADMIN_PASSWORD', 'test-only-password')

from core.database import Database      # noqa: E402
from core.manager import LogManager     # noqa: E402
from core import reporting              # noqa: E402

BAD = 'Oct 10 10:00:{s:02d} web01 app: CRITICAL failure code={n} from 203.0.113.{o}'
OK = 'Oct 10 10:00:{s:02d} web01 app: user logged in n={n}'


class ReportingTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Database(os.path.join(self.tmp.name, 't.db'))
        self.m = LogManager(self.db, playbook_rules=[])

    def tearDown(self):
        self.tmp.cleanup()

    def _load(self, bad=20, good=80):
        lines = [(BAD if n < bad else OK).format(s=n % 60, n=n, o=n % 250) for n in range(bad + good)]
        path = os.path.join(self.tmp.name, 'x.log')
        with open(path, 'w') as f:
            f.write('\n'.join(lines))
        self.assertTrue(self.m.process_log_file(path, 'x.log')['success'])

    def test_empty_database_is_reported_as_empty(self):
        out = reporting.build_summary(self.db, '7d')
        self.assertTrue(out['empty'])

    def test_counts_match_database(self):
        self._load()
        out = reporting.build_summary(self.db, 'all')
        with self.db.get_connection() as conn:
            total = conn.execute('SELECT COUNT(*) FROM log_entries').fetchone()[0]
            hc = conn.execute("SELECT COUNT(*) FROM log_entries WHERE severity IN ('HIGH','CRITICAL')").fetchone()[0]
        self.assertEqual(out['kpis']['events'], total)
        self.assertEqual(out['kpis']['high_critical'], hc)
        self.assertEqual(sum(out['severity'].values()), total)
        self.assertTrue(out['integrity']['alert_integrity_ok'])

    def test_risk_score_is_bounded_and_banded(self):
        self._load()
        risk = reporting.build_summary(self.db, 'all')['risk']
        self.assertTrue(0 <= risk['score'] <= 100)
        self.assertIn(risk['band'], ('Low', 'Guarded', 'Elevated', 'Severe'))

    def test_unknown_range_falls_back_and_window_is_valid(self):
        self._load()
        out = reporting.build_summary(self.db, 'nonsense')
        self.assertEqual(out['range'], '7d')
        self.assertLessEqual(out['window']['start'], out['window']['end'])

    def test_resolved_alerts_drive_mttr(self):
        self._load()
        with self.db.get_connection() as conn:
            conn.execute("UPDATE alerts SET status='resolved', created_at='2026-01-01 00:00:00', "
                         "resolved_at='2026-01-01 04:00:00' WHERE id=(SELECT MIN(id) FROM alerts)")
            conn.commit()
        out = reporting.build_summary(self.db, 'all')
        self.assertEqual(out['kpis']['alerts_resolved'], 1)


if __name__ == '__main__':
    unittest.main()
