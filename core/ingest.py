"""Alert-safe ingestion pipeline.

Single path for every source (file upload, directory watcher, SIEM push API):

    parse -> detect (+ATT&CK/kill-chain) -> rate heuristic -> store -> alert

Guarantees
    * No silent drops. Every non-blank input record is accounted for:
          received == stored + duplicates + failed
      and the counters are exposed via `/api/ingest/stats`.
    * One bad record never aborts a file/batch: parse, detect and insert are
      isolated per record; failures are counted and sampled, not swallowed.
    * Every stored HIGH/CRITICAL event is linked to an alert (`alert_entries`),
      written in the SAME transaction as the event itself, so a crash cannot leave
      a high-severity event without its alert.
    * Idempotent SIEM ingestion: `(siem_source, external_id)` is unique, so a
      re-delivered Wazuh/QRadar/ELK/Sentinel record is counted as a duplicate,
      never stored twice.
"""
import json
import threading
from collections import defaultdict
from datetime import datetime, timezone
from typing import Any, Dict, Iterable, List, Optional, Tuple

from core import mitre, siem
from core.config import settings
from core.models import LogEntry
from core.parsers import LogParser

_SEVERITIES = ('INFO', 'LOW', 'MEDIUM', 'HIGH', 'CRITICAL')
_SEV_RANK = {s: i for i, s in enumerate(_SEVERITIES)}
_ALERTABLE = ('HIGH', 'CRITICAL')
_MAX_ERROR_SAMPLES = 20
_MAX_IDS_IN_ALERT = 200          # `alerts.log_entry_ids` is a convenience copy; the link table is authoritative
_MAX_IPS_IN_ALERT = 50

_HEADER_WORDS = {
    'timestamp', 'time', 'date', 'datetime', 'severity', 'level', 'message', 'msg', 'source',
    'src', 'ip', 'src_ip', 'source_ip', 'dst_ip', 'dest_ip', 'destination', 'user', 'host',
    'event', 'event_type', 'action', 'protocol', 'port', 'status', 'type', 'description',
}


def looks_like_csv_header(line: str) -> bool:
    """True for a CSV header row (all-alphabetic column names, at least one well-known one)."""
    parts = [p.strip().strip('"').strip("'").lower() for p in line.split(',')]
    if len(parts) < 3:
        return False
    if not all(p and all(c.isalpha() or c in '_ -.' for c in p) for p in parts):
        return False
    return any(p.replace(' ', '_') in _HEADER_WORDS for p in parts)


def _naive_utc(ts: Any) -> datetime:
    if not isinstance(ts, datetime):
        return datetime.now(timezone.utc).replace(tzinfo=None)
    if ts.tzinfo is not None:
        return ts.astimezone(timezone.utc).replace(tzinfo=None)
    return ts


def _norm_sev(value: Any) -> str:
    s = str(value or '').strip().upper()
    return s if s in _SEV_RANK else 'INFO'


class IngestStats:
    """Thread-safe running totals since process start (per source and overall)."""

    def __init__(self):
        self._lock = threading.Lock()
        self.started_at = datetime.now(timezone.utc).replace(tzinfo=None).isoformat(timespec='seconds')
        self.totals = defaultdict(int)
        self.by_source: Dict[str, Dict[str, int]] = defaultdict(lambda: defaultdict(int))
        self.recent_errors: List[str] = []
        self.last_ingest_at: Optional[str] = None

    def add(self, source: str, **counts: int) -> None:
        with self._lock:
            for k, v in counts.items():
                self.totals[k] += v
                self.by_source[source][k] += v
            self.last_ingest_at = datetime.now(timezone.utc).replace(tzinfo=None).isoformat(timespec='seconds')

    def error(self, msg: str) -> None:
        with self._lock:
            self.recent_errors.append(msg)
            del self.recent_errors[:-_MAX_ERROR_SAMPLES]

    def snapshot(self) -> Dict[str, Any]:
        with self._lock:
            t = dict(self.totals)
            return {
                'started_at': self.started_at,
                'last_ingest_at': self.last_ingest_at,
                'totals': t,
                'balanced': t.get('received', 0) == t.get('stored', 0) + t.get('duplicates', 0) + t.get('failed', 0),
                'by_source': {k: dict(v) for k, v in self.by_source.items()},
                'recent_errors': list(self.recent_errors),
            }


class Ingestor:
    """Runs the pipeline against a LogManager (its detector, DB and settings)."""

    def __init__(self, manager, stats: Optional[IngestStats] = None):
        self.manager = manager
        self.stats = stats or IngestStats()

    # ------------------------------------------------------------------ public
    def ingest_lines(self, lines: Iterable[str], source_name: str, log_format: str = 'auto',
                     skip_csv_header: bool = False) -> Dict[str, Any]:
        """Parse + ingest text lines. Streams in `ingest_batch_size` chunks."""
        total = self._new_result(source_name)
        chunk: List[LogEntry] = []
        first = True
        for raw in lines:
            line = raw.strip() if isinstance(raw, str) else str(raw).strip()
            if first:
                first = False
                if skip_csv_header and line and looks_like_csv_header(line):
                    total['headers_skipped'] += 1
                    continue
            if not line:
                total['blank'] += 1
                continue
            try:
                entry = LogParser.parse_line(line, log_format, source_name)
            except Exception as exc:                      # parser must never kill the batch
                entry = None
                self._record_failure(total, f'parse: {type(exc).__name__}: {exc}')
                total['received'] += 1
                continue
            total['received'] += 1
            if entry is None:                              # defensive: counted, not lost
                self._record_failure(total, 'parser returned no entry')
                continue
            chunk.append(entry)
            if len(chunk) >= settings.ingest_batch_size:
                self._flush(chunk, source_name, total, count_received=False)
                chunk = []
        if chunk:
            self._flush(chunk, source_name, total, count_received=False)
        return self._finish(total, source_name)

    def ingest_entries(self, entries: List[LogEntry], source_name: str,
                       extra_errors: Optional[List[str]] = None) -> Dict[str, Any]:
        """Ingest already-normalized entries (SIEM push API)."""
        total = self._new_result(source_name)
        for msg in extra_errors or []:
            total['errors'].append(msg)
        total['received'] += len(entries)
        for i in range(0, len(entries), settings.ingest_batch_size):
            self._flush(entries[i:i + settings.ingest_batch_size], source_name, total, count_received=False)
        return self._finish(total, source_name)

    def ingest_siem_payload(self, text: str, fmt: Optional[str], source_name: str) -> Dict[str, Any]:
        entries, errors = siem.normalize_payload(text, fmt, fallback_source=source_name)
        return self.ingest_entries(entries, source_name, extra_errors=errors)

    # --------------------------------------------------------------- internals
    @staticmethod
    def _new_result(source_name: str) -> Dict[str, Any]:
        return {'source': source_name, 'received': 0, 'stored': 0, 'duplicates': 0, 'failed': 0,
                'blank': 0, 'headers_skipped': 0, 'alerts': 0, 'critical_count': 0, 'high_count': 0,
                'ttp_matches': 0, 'errors': []}

    def _record_failure(self, total: Dict[str, Any], msg: str) -> None:
        total['failed'] += 1
        if len(total['errors']) < _MAX_ERROR_SAMPLES:
            total['errors'].append(msg)
        self.stats.error(msg)

    def _finish(self, total: Dict[str, Any], source_name: str) -> Dict[str, Any]:
        self.stats.add(source_name if source_name else 'unknown',
                       received=total['received'], stored=total['stored'],
                       duplicates=total['duplicates'], failed=total['failed'],
                       alerts=total['alerts'], blank=total['blank'],
                       headers_skipped=total['headers_skipped'])
        total['success'] = True
        total['count'] = total['stored']
        total['balanced'] = total['received'] == total['stored'] + total['duplicates'] + total['failed']
        return total

    def _rate_threshold(self) -> int:
        try:
            return max(1, int(str(self.manager.get_setting('ddos_threshold_per_min',
                                                           str(settings.ddos_threshold_per_min))).strip()))
        except Exception:
            return max(1, settings.ddos_threshold_per_min)

    def _apply_rate_heuristic(self, entries: List[LogEntry]) -> None:
        """Flag sources exceeding the per-minute request threshold within this batch."""
        threshold = self._rate_threshold()
        counts: Dict[Tuple[str, str], int] = defaultdict(int)
        for e in entries:
            if e.source_ip:
                counts[(e.source_ip, e.timestamp.strftime('%Y-%m-%d %H:%M'))] += 1
        flagged = {k: c for k, c in counts.items() if c >= threshold}
        if not flagged:
            return
        for e in entries:
            if not e.source_ip:
                continue
            key = (e.source_ip, e.timestamp.strftime('%Y-%m-%d %H:%M'))
            if key not in flagged:
                continue
            e.tags.extend(['HEURISTIC:HIGH_REQ_RATE', 'DOS/DDOS_SUSPECTED'])
            if not e.ttp_match:
                e.ttp_match = 'T1498: Network Denial of Service (rate-based)'
            if 'T1498' not in e.technique_ids:
                e.technique_ids.append('T1498')
            if _SEV_RANK[e.severity] < _SEV_RANK['HIGH']:
                e.severity = 'HIGH'
            if flagged[key] >= threshold * max(2, settings.ddos_critical_multiplier):
                e.severity = 'CRITICAL'
            mitre.annotate(e)

    def _prepare(self, entry: LogEntry, total: Dict[str, Any]) -> Optional[LogEntry]:
        """Normalize + analyse one entry; never raises."""
        try:
            entry.timestamp = _naive_utc(entry.timestamp)
            entry.severity = _norm_sev(entry.severity)
            if not isinstance(entry.tags, list):
                entry.tags = list(entry.tags or [])
            entry = self.manager.detector.analyze(entry)
            entry.severity = _norm_sev(entry.severity)
            return entry
        except Exception as exc:
            # Fail open: keep the event (tagged) rather than lose it.
            self.stats.error(f'detect: {type(exc).__name__}: {exc}')
            try:
                entry.tags.append('INGEST:DETECT_ERROR')
                return entry
            except Exception:
                self._record_failure(total, f'detect: {type(exc).__name__}: {exc}')
                return None

    def _flush(self, entries: List[LogEntry], source_name: str, total: Dict[str, Any],
               count_received: bool = True) -> None:
        if count_received:
            total['received'] += len(entries)
        prepared: List[LogEntry] = []
        for e in entries:
            p = self._prepare(e, total)
            if p is not None:
                prepared.append(p)
        try:
            self._apply_rate_heuristic(prepared)
        except Exception as exc:                           # heuristic is best-effort
            self.stats.error(f'rate-heuristic: {type(exc).__name__}: {exc}')
        self._store_with_alerts(prepared, source_name, total)

    def _store_with_alerts(self, entries: List[LogEntry], source_name: str, total: Dict[str, Any]) -> None:
        if not entries:
            return
        stored: List[Tuple[int, LogEntry]] = []
        with self.manager.db.get_connection() as conn:
            cur = conn.cursor()
            for e in entries:
                try:
                    cur.execute('''
                        INSERT OR IGNORE INTO log_entries
                        (timestamp, source_name, severity, event_type, message, raw_log,
                         source_ip, dest_ip, user, port, protocol, tags, ttp_match, anomaly_score,
                         host, external_id, siem_source, technique_id, tactic, kill_chain)
                        VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                    ''', (
                        e.timestamp.isoformat(' '), e.source, e.severity, e.event_type, e.message, e.raw_log,
                        e.source_ip, e.dest_ip, e.user, e.port, e.protocol, ','.join(e.tags), e.ttp_match,
                        e.anomaly_score, e.host, e.external_id, e.siem_source,
                        e.technique_id or None, e.tactic or None, e.kill_chain or None,
                    ))
                except Exception as exc:
                    self._record_failure(total, f'store: {type(exc).__name__}: {exc}')
                    continue
                if cur.rowcount == 0:
                    total['duplicates'] += 1
                    continue
                total['stored'] += 1
                stored.append((cur.lastrowid, e))
                if e.severity == 'CRITICAL':
                    total['critical_count'] += 1
                elif e.severity == 'HIGH':
                    total['high_count'] += 1
                if e.ttp_match or e.technique_id:
                    total['ttp_matches'] += 1
            total['alerts'] += self._create_alerts(cur, stored, source_name)

    @staticmethod
    def _group_label(e: LogEntry) -> str:
        if e.ttp_match:
            return e.ttp_match
        if e.technique_id:
            return e.technique_id.split(',')[0]
        return e.event_type or 'event'

    def _create_alerts(self, cur, stored: List[Tuple[int, LogEntry]], source_name: str) -> int:
        """One alert per (detection, severity) group, each linked to ALL of its events."""
        groups: Dict[Tuple[str, str], List[Tuple[int, LogEntry]]] = defaultdict(list)
        for rid, e in stored:
            if e.severity in _ALERTABLE:
                groups[(self._group_label(e), e.severity)].append((rid, e))
        created = 0
        for (label, severity), items in groups.items():
            ids = [rid for rid, _ in items]
            ents = [e for _, e in items]
            ips = sorted({e.source_ip for e in ents if e.source_ip})[:_MAX_IPS_IN_ALERT]
            hosts = sorted({e.host for e in ents if e.host})[:_MAX_IPS_IN_ALERT]
            techniques = sorted({t for e in ents for t in (e.technique_id.split(',') if e.technique_id else [])})
            tactics: List[str] = []
            for e in ents:
                for t in (e.tactic.split(',') if e.tactic else []):
                    if t and t not in tactics:
                        tactics.append(t)
            kill = []
            for e in ents:
                for k in (e.kill_chain.split(',') if e.kill_chain else []):
                    if k and k not in kill:
                        kill.append(k)
            cur.execute('''
                INSERT INTO alerts (title, description, severity, log_entry_ids, source_ips,
                                    affected_hosts, threat_type, ttp_match,
                                    technique_id, tactic, kill_chain, event_count, source_name)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)
            ''', (
                f'{label} ({len(ids)} event{"s" if len(ids) != 1 else ""}) in {source_name}',
                f'{len(ids)} {severity} event(s) matched "{label}" in {source_name}',
                severity,
                ','.join(str(i) for i in ids[:_MAX_IDS_IN_ALERT]),
                ','.join(ips), ','.join(hosts),
                'AUTOMATED_DETECTION',
                label if (ents[0].ttp_match) else '',
                ','.join(techniques), ','.join(tactics), ','.join(kill), len(ids), source_name,
            ))
            alert_id = cur.lastrowid
            cur.executemany('INSERT OR IGNORE INTO alert_entries (alert_id, log_entry_id) VALUES (?,?)',
                            [(alert_id, i) for i in ids])
            created += 1
        return created


def integrity_report(db) -> Dict[str, Any]:
    """Database-side proof of alert integrity (used by /api/ingest/stats and tests)."""
    with db.get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM log_entries")
        total = cur.fetchone()[0]
        cur.execute("SELECT COUNT(*) FROM log_entries WHERE severity IN ('HIGH','CRITICAL')")
        alertable = cur.fetchone()[0]
        cur.execute('''
            SELECT COUNT(*) FROM log_entries l
            WHERE l.severity IN ('HIGH','CRITICAL')
              AND NOT EXISTS (SELECT 1 FROM alert_entries a WHERE a.log_entry_id = l.id)
        ''')
        unlinked = cur.fetchone()[0]
        cur.execute("SELECT COUNT(*) FROM alerts")
        alerts = cur.fetchone()[0]
        return {'log_entries': total, 'high_critical_entries': alertable,
                'high_critical_without_alert': unlinked, 'alerts': alerts,
                'alert_integrity_ok': unlinked == 0}
