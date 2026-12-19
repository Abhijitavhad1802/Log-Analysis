"""Format-level tests for the SIEM normalizers (Wazuh, QRadar, ELK, Sentinel).

The payloads below are *test fixtures* that mirror each platform's documented
export schema.  They are never loaded by the application at runtime.
Run:  python -m unittest discover -s tests -v
"""
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core import siem, mitre  # noqa: E402


WAZUH = {
    "id": "1700000000.12345",
    "timestamp": "2025-10-10T10:00:00.000+0000",
    "rule": {"id": "100002", "level": 12, "description": "Multiple authentication failures",
             "mitre": {"id": ["T1110"], "tactic": ["Credential Access"], "technique": ["Brute Force"]}},
    "agent": {"id": "001", "name": "web-01", "ip": "10.0.0.10"},
    "data": {"srcip": "203.0.113.50", "srcuser": "root", "dstport": "22"},
    "full_log": "Oct 10 10:00:00 web-01 sshd[1]: Failed password for root from 203.0.113.50 port 5555 ssh2",
}

QRADAR_EVENT = {
    "qid": 28250001, "starttime": 1760090400000, "magnitude": 8, "severity": 7,
    "sourceip": "203.0.113.9", "destinationip": "10.0.0.5", "username": "svc_db",
    "logsourcename": "Windows Security @ dc01", "eventname": "Logon Failure",
    "payload": "EventID:4625 TargetUserName:svc_db IpAddress:203.0.113.9",
    "eventid": "qr-evt-1",
}

QRADAR_LEEF = ("<13>Oct 10 10:00:00 qradar LEEF:2.0|IBM|QRadar|7.5|BruteForce|^|devTime=2025-10-10T10:00:00Z"
               "^src=203.0.113.9^dst=10.0.0.5^usrName=bob^sev=8")

CEF = "CEF:0|Vendor|Product|1.0|100|Port scan detected|7|src=203.0.113.9 dst=10.0.0.5 dpt=445 suser=alice"

ELK = {
    "_id": "elk-1",
    "_source": {
        "@timestamp": "2025-10-10T10:00:00.000Z",
        "event": {"category": ["authentication"], "outcome": "failure", "severity": 3, "id": "e-77"},
        "host": {"name": "dc01"}, "source": {"ip": "203.0.113.20"}, "user": {"name": "admin"},
        "message": "An account failed to log on",
        "threat": {"framework": "MITRE ATT&CK",
                   "tactic": {"id": ["TA0006"], "name": ["Credential Access"]},
                   "technique": {"id": ["T1110"], "name": ["Brute Force"]}},
    },
}

KIBANA_ALERT = {
    "@timestamp": "2025-10-10T11:00:00Z",
    "kibana.alert.rule.name": "Suspicious PowerShell",
    "kibana.alert.severity": "high",
    "kibana.alert.uuid": "alert-9",
    "kibana.alert.reason": "process powershell.exe -enc ...",
    "host": {"name": "ws-12"},
}

SENTINEL_ALERT = {
    "TimeGenerated": "2025-10-10T10:00:00Z", "Type": "SecurityAlert",
    "AlertName": "Suspicious PowerShell command line", "AlertSeverity": "High",
    "Tactics": "Execution, DefenseEvasion", "Techniques": "[\"T1059.001\"]",
    "SystemAlertId": "sa-1", "CompromisedEntity": "ws-12",
    "Entities": json.dumps([{"Type": "ip", "Address": "203.0.113.7"}, {"Type": "account", "Name": "bob"}]),
    "Description": "Encoded PowerShell executed",
}

SENTINEL_EVENT = {
    "TimeGenerated": "2025-10-10T10:00:00Z", "Type": "SecurityEvent", "EventID": 4625,
    "Computer": "dc01", "TargetUserName": "svc_x", "IpAddress": "203.0.113.4", "LogonType": 3,
    "Activity": "4625 - An account failed to log on",
}


class WazuhTests(unittest.TestCase):
    def test_fields_and_severity(self):
        e = siem.normalize_record(WAZUH)
        self.assertEqual(e.siem_source, 'wazuh')
        self.assertEqual(e.severity, 'HIGH')
        self.assertEqual(e.source_ip, '203.0.113.50')
        self.assertEqual(e.host, 'web-01')
        self.assertEqual(e.external_id, '1700000000.12345')
        self.assertIn('T1110', e.technique_ids)

    def test_mitre_resolution(self):
        e = siem.normalize_record(WAZUH)
        mitre.annotate(e)
        self.assertIn('Credential Access', e.tactic)
        self.assertIn('Actions on Objectives', e.kill_chain)


class QRadarTests(unittest.TestCase):
    def test_event_json(self):
        e = siem.normalize_record(QRADAR_EVENT)
        self.assertEqual(e.siem_source, 'qradar')
        self.assertEqual(e.source_ip, '203.0.113.9')
        self.assertEqual(e.dest_ip, '10.0.0.5')
        self.assertEqual(e.severity, 'HIGH')

    def test_leef(self):
        e = siem.normalize_line(QRADAR_LEEF)
        self.assertIsNotNone(e)
        self.assertEqual(e.source_ip, '203.0.113.9')
        self.assertEqual(e.user, 'bob')

    def test_cef(self):
        e = siem.normalize_line(CEF)
        self.assertIsNotNone(e)
        self.assertEqual(e.port, 445)
        self.assertEqual(e.source_ip, '203.0.113.9')


class ElkTests(unittest.TestCase):
    def test_ecs_document(self):
        e = siem.normalize_record(ELK)
        self.assertEqual(e.siem_source, 'elk')
        self.assertEqual(e.source_ip, '203.0.113.20')
        self.assertEqual(e.host, 'dc01')
        self.assertIn('T1110', e.technique_ids)

    def test_kibana_alert(self):
        e = siem.normalize_record(KIBANA_ALERT)
        self.assertEqual(e.siem_source, 'elk')
        self.assertEqual(e.severity, 'HIGH')


class SentinelTests(unittest.TestCase):
    def test_security_alert(self):
        e = siem.normalize_record(SENTINEL_ALERT)
        self.assertEqual(e.siem_source, 'sentinel')
        self.assertEqual(e.severity, 'HIGH')
        self.assertEqual(e.source_ip, '203.0.113.7')
        mitre.annotate(e)
        self.assertIn('Execution', e.tactic)
        self.assertIn('Defense Evasion', e.tactic)

    def test_security_event_windows_flat_text(self):
        e = siem.normalize_record(SENTINEL_EVENT)
        self.assertEqual(e.siem_source, 'sentinel')
        self.assertIn('4625', e.raw_log)


class PayloadTests(unittest.TestCase):
    def test_array_ndjson_and_wrapped(self):
        arr = json.dumps([WAZUH, ELK])
        entries, errors = siem.normalize_payload(arr)
        self.assertEqual(len(entries), 2)
        nd = "\n".join(json.dumps(x) for x in (WAZUH, SENTINEL_ALERT, QRADAR_EVENT))
        entries, errors = siem.normalize_payload(nd)
        self.assertEqual(len(entries), 3)
        wrapped = json.dumps({"hits": {"hits": [ELK, ELK]}})
        entries, errors = siem.normalize_payload(wrapped)
        self.assertEqual(len(entries), 2)

    def test_never_drops_unrecognized(self):
        entries, errors = siem.normalize_payload(json.dumps([{"foo": "bar"}, WAZUH]))
        self.assertEqual(len(entries), 2)

    def test_time_normalized_to_naive_utc(self):
        e = siem.normalize_record(WAZUH)
        self.assertIsNone(e.timestamp.tzinfo)
        self.assertEqual((e.timestamp.hour, e.timestamp.minute), (10, 0))
        self.assertEqual(siem.parse_time(1760090400).year, 2025)
        self.assertEqual(siem.parse_time(1760090400000).year, 2025)


class MitreTests(unittest.TestCase):
    def test_all_tactics_in_catalog(self):
        cov = mitre.catalog_tactic_coverage()
        for t in mitre.TACTIC_ORDER:
            self.assertGreater(cov.get(t, 0), 0, t)
        self.assertEqual(len(mitre.TACTIC_ORDER), 14)

    def test_kill_chain_has_seven_phases(self):
        self.assertEqual(len(mitre.KILL_CHAIN_PHASES), 7)

    def test_unknown_gives_none_source(self):
        r = mitre.resolve([], [])
        self.assertEqual(r['source'], 'none')


if __name__ == '__main__':
    unittest.main()
