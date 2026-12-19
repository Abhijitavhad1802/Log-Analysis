"""Correlation engine: turn individual log events into multi-stage incidents (Track D).

A single TTP detection is a dot; an *incident* is the line through several dots.
The CorrelationEngine reads normalized log events (as dicts, typically straight
from the log_entries table), groups them by entity (source IP / user), maps each
event to a MITRE ATT&CK tactic / kill-chain stage, and applies a set of built-in
correlation rules to surface attack chains (e.g. brute force then a successful
login, or recon -> exploit -> C2 from one source).

Pure logic, no Flask and no DB writes: it takes events in and returns Incident
objects, which the manager/database layer persists. That keeps it unit-testable.
"""
import re
from datetime import datetime, timedelta
from collections import defaultdict
from typing import Dict, List, Optional, Tuple, Any, Iterable

from core.models import Incident
from core.database import ThreatDatabase
from core.config import settings
from core import mitre

# --- Kill-chain ordering of MITRE tactics -----------------------------------
# Lower number = earlier in the attack lifecycle. Used to decide whether a set
# of events from one entity "progresses" through the chain.
TACTIC_STAGE: Dict[str, int] = {
    'Reconnaissance': 1,
    'Resource Development': 2,
    'Discovery': 3,
    'Initial Access': 4,
    'Execution': 5,
    'Persistence': 6,
    'Privilege Escalation': 6,
    'Defense Evasion': 7,
    'Credential Access': 8,
    'Lateral Movement': 9,
    'Collection': 10,
    'Command and Control': 11,
    'Exfiltration': 12,
    'Impact': 13,
}

# Signals that an authentication / access attempt SUCCEEDED (not a TTP, but the
# pivot that turns a brute-force burst into a confirmed compromise).
_SUCCESS_RE = re.compile(
    r'(accepted password|authentication succeeded|login success(ful)?|'
    r'logon success|session opened|access granted|auth(entication)? ok|'
    r'4624|sshd.*accepted)', re.IGNORECASE)

# Signals of a failed authentication attempt.
_FAILURE_RE = re.compile(
    r'(failed password|authentication fail(ure|ed)|invalid (user|password)|'
    r'login fail(ed|ure)|access denied|4625|incorrect password|'
    r'pam_authenticate|too many authentication)', re.IGNORECASE)


def _parse_ts(value: Any) -> Optional[datetime]:
    """Best-effort parse of a stored timestamp into a datetime."""
    if value is None:
        return None
    if isinstance(value, datetime):
        return value
    s = str(value).strip()
    if not s:
        return None
    # Normalize a trailing 'Z' and a space separator
    s = s.replace('T', ' ').replace('Z', '').strip()
    for fmt in ('%Y-%m-%d %H:%M:%S.%f', '%Y-%m-%d %H:%M:%S', '%Y-%m-%d %H:%M',
                '%Y-%m-%d', '%Y/%m/%d %H:%M:%S', '%d/%b/%Y:%H:%M:%S'):
        try:
            return datetime.strptime(s, fmt)
        except ValueError:
            continue
    # Last resort: fromisoformat on the original
    try:
        return datetime.fromisoformat(str(value))
    except Exception:
        return None


class CorrelationEngine:
    """Stateless correlator: feed it events, get Incidents back."""

    def __init__(self, windows: Optional[Dict[str, int]] = None,
                 ddos_threshold: Optional[int] = None):
        # per-rule time windows in minutes (CORR_WINDOW_* environment variables)
        w = {
            'account_compromise': settings.corr_window_account_compromise,
            'kill_chain': settings.corr_window_kill_chain,
            'lateral': settings.corr_window_lateral,
            'exfiltration': settings.corr_window_exfiltration,
            'persistence': settings.corr_window_persistence,
            'ddos': settings.corr_window_ddos,
        }
        if windows:
            w.update(windows)
        self.windows = w
        self.ddos_threshold = max(2, int(ddos_threshold if ddos_threshold is not None
                                         else settings.corr_ddos_events))
        self.bruteforce_failures = max(1, settings.corr_bruteforce_failures)
        # technique id -> tactic, built from the shipped signature set so the
        # mapping stays in sync with the detector.
        self.technique_tactic: Dict[str, str] = {}
        for sig in ThreatDatabase.SIGNATURES:
            if sig.tactic:
                self.technique_tactic[sig.id.split(':')[0].strip()] = sig.tactic

    # -- normalization --------------------------------------------------------
    def _event_tactics(self, ev: Dict[str, Any]) -> List[str]:
        """Return the MITRE tactic(s) this event maps to (may be empty)."""
        tactics: List[str] = []
        tags = ev.get('tags') or []
        if isinstance(tags, str):
            tags = [t.strip() for t in tags.split(',') if t.strip()]
        # 0) tactics already resolved at ingestion (stored `tactic` column: ATT&CK
        #    technique catalog + SIEM-supplied labels) are authoritative.
        stored = ev.get('tactic')
        if stored:
            for t in str(stored).split(','):
                t = mitre.normalize_tactic(t.strip()) or t.strip()
                if t in TACTIC_STAGE and t not in tactics:
                    tactics.append(t)
            if tactics:
                return tactics
        # 1) a tactic name tagged directly by the detector
        for t in tags:
            if t in TACTIC_STAGE and t not in tactics:
                tactics.append(t)
        # 2) technique id from ttp_match or TTP: tag -> tactic
        tids = set()
        ttp = ev.get('ttp_match') or ''
        m = re.match(r'\s*([A-Z0-9][A-Z0-9.\-]*)', str(ttp))
        if m:
            tids.add(m.group(1))
        for t in tags:
            if t.startswith('TTP:'):
                tids.add(t[4:])
        for tid in tids:
            tac = self.technique_tactic.get(tid) or self.technique_tactic.get(tid.split('.')[0])
            if tac and tac not in tactics:
                tactics.append(tac)
        return tactics

    def _normalize(self, events: Iterable[Dict[str, Any]]) -> List[Dict[str, Any]]:
        norm = []
        for ev in events:
            ts = _parse_ts(ev.get('timestamp'))
            if ts is None:
                continue
            tags = ev.get('tags') or []
            if isinstance(tags, str):
                tags = [t.strip() for t in tags.split(',') if t.strip()]
            text = f"{ev.get('message') or ''} {ev.get('raw_log') or ''} {ev.get('event_type') or ''}"
            tactics = self._event_tactics(ev)
            ttp = str(ev.get('ttp_match') or '')
            tid = ''
            stored_tid = str(ev.get('technique_id') or '').split(',')[0].strip()
            m = re.match(r'\s*([A-Z0-9][A-Z0-9.\-]*)', ttp)
            if stored_tid:
                tid = stored_tid
            elif m:
                tid = m.group(1)
            norm.append({
                'id': ev.get('id'),
                'ts': ts,
                'source_ip': (ev.get('source_ip') or '').strip() or None,
                'user': (ev.get('user') or '').strip() or None,
                'severity': (ev.get('severity') or 'INFO').upper(),
                'tactics': tactics,
                'technique': tid,
                'is_success': bool(_SUCCESS_RE.search(text)),
                'is_failure': bool(_FAILURE_RE.search(text)) or 'HEURISTIC:FAILED_LOGIN' in tags,
                'text': text,
            })
        norm.sort(key=lambda e: e['ts'])
        return norm

    # -- grouping -------------------------------------------------------------
    @staticmethod
    def _group(events: List[Dict[str, Any]], key: str) -> Dict[str, List[Dict[str, Any]]]:
        g: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
        for ev in events:
            v = ev.get(key)
            if v:
                g[v].append(ev)
        return g

    @staticmethod
    def _mk_incident(rule_id, name, severity, entity, description, members) -> Incident:
        members = sorted(members, key=lambda e: e['ts'])
        tactics, techniques = [], []
        for e in members:
            for t in e['tactics']:
                if t not in tactics:
                    tactics.append(t)
            if e['technique'] and e['technique'] not in techniques:
                techniques.append(e['technique'])
        return Incident(
            rule_id=rule_id, name=name, severity=severity, entity=entity,
            description=description, tactics=tactics, techniques=techniques,
            log_entry_ids=[e['id'] for e in members if e['id'] is not None],
            event_count=len(members),
            first_seen=members[0]['ts'], last_seen=members[-1]['ts'],
        )

    # -- rules ----------------------------------------------------------------
    def _rule_account_compromise(self, events) -> List[Incident]:
        out = []
        win = timedelta(minutes=self.windows['account_compromise'])
        for key, field in (('source_ip', 'ip'), ('user', 'user')):
            for entity, evs in self._group(events, key).items():
                failures = [e for e in evs if e['is_failure']]
                successes = [e for e in evs if e['is_success']]
                if len(failures) < self.bruteforce_failures or not successes:
                    continue
                for s in successes:
                    recent_fails = [f for f in failures if 0 <= (s['ts'] - f['ts']).total_seconds() <= win.total_seconds()]
                    if len(recent_fails) >= self.bruteforce_failures:
                        members = recent_fails + [s]
                        out.append(self._mk_incident(
                            'CR-ACCOUNT-COMPROMISE',
                            'Likely account compromise (brute force then success)',
                            'CRITICAL', f'{field}:{entity}',
                            f'{len(recent_fails)} failed authentications followed by a success '
                            f'from {field} {entity} within {self.windows["account_compromise"]} min.',
                            members))
                        break
        return out

    def _rule_kill_chain(self, events) -> List[Incident]:
        out = []
        win = self.windows['kill_chain'] * 60
        for entity, evs in self._group(events, 'source_ip').items():
            staged = [e for e in evs if e['tactics']]
            if len(staged) < 3:
                continue
            # sliding: look for >=3 distinct stages spanning early->late in-window
            for i, anchor in enumerate(staged):
                bucket = [e for e in staged if 0 <= (e['ts'] - anchor['ts']).total_seconds() <= win]
                stages = set()
                for e in bucket:
                    for t in e['tactics']:
                        if t in TACTIC_STAGE:
                            stages.add(TACTIC_STAGE[t])
                if len(stages) >= 3 and (min(stages) <= 5) and (max(stages) >= 9):
                    out.append(self._mk_incident(
                        'CR-KILL-CHAIN',
                        'Multi-stage intrusion (kill chain progression)',
                        'CRITICAL', f'ip:{entity}',
                        f'{len(stages)} distinct ATT&CK tactics observed from {entity} '
                        f'progressing from early access to late-stage activity within '
                        f'{self.windows["kill_chain"]} min.',
                        bucket))
                    break
        return out

    def _rule_lateral(self, events) -> List[Incident]:
        out = []
        win = self.windows['lateral'] * 60
        for entity, evs in self._group(events, 'source_ip').items():
            lat = [e for e in evs if 'Lateral Movement' in e['tactics']]
            if len(lat) < 2:
                continue
            lat.sort(key=lambda e: e['ts'])
            if (lat[-1]['ts'] - lat[0]['ts']).total_seconds() <= win:
                out.append(self._mk_incident(
                    'CR-LATERAL-MOVEMENT',
                    'Lateral movement campaign',
                    'HIGH', f'ip:{entity}',
                    f'{len(lat)} lateral-movement events from {entity} within '
                    f'{self.windows["lateral"]} min.',
                    lat))
        return out

    def _rule_exfiltration(self, events) -> List[Incident]:
        out = []
        win = self.windows['exfiltration'] * 60
        pre = {'Credential Access', 'Collection', 'Discovery'}
        for key, field in (('source_ip', 'ip'), ('user', 'user')):
            for entity, evs in self._group(events, key).items():
                exfil = [e for e in evs if 'Exfiltration' in e['tactics']]
                prior = [e for e in evs if pre & set(e['tactics'])]
                if not exfil or not prior:
                    continue
                for x in exfil:
                    lead = [p for p in prior if 0 <= (x['ts'] - p['ts']).total_seconds() <= win]
                    if lead:
                        out.append(self._mk_incident(
                            'CR-EXFILTRATION',
                            'Data exfiltration following access/collection',
                            'CRITICAL', f'{field}:{entity}',
                            f'Exfiltration from {field} {entity} preceded by '
                            f'{len(lead)} access/collection event(s) within '
                            f'{self.windows["exfiltration"]} min.',
                            lead + [x]))
                        break
        return out

    def _rule_persistence(self, events) -> List[Incident]:
        out = []
        win = self.windows['persistence'] * 60
        for entity, evs in self._group(events, 'source_ip').items():
            execs = [e for e in evs if 'Execution' in e['tactics']]
            pers = [e for e in evs if ('Persistence' in e['tactics'] or 'Privilege Escalation' in e['tactics'])]
            if not execs or not pers:
                continue
            for p in pers:
                lead = [x for x in execs if 0 <= (p['ts'] - x['ts']).total_seconds() <= win]
                if lead:
                    out.append(self._mk_incident(
                        'CR-PERSISTENCE',
                        'Persistence established after execution',
                        'HIGH', f'ip:{entity}',
                        f'Persistence/priv-esc activity from {entity} following '
                        f'execution within {self.windows["persistence"]} min.',
                        lead + [p]))
                    break
        return out

    def _rule_ddos(self, events) -> List[Incident]:
        out = []
        win = self.windows['ddos'] * 60
        impact = [e for e in events if 'Impact' in e['tactics']]
        if len(impact) < self.ddos_threshold:
            return out
        impact.sort(key=lambda e: e['ts'])
        # sliding window of `win` seconds containing >= threshold impact events
        i = 0
        for j in range(len(impact)):
            while (impact[j]['ts'] - impact[i]['ts']).total_seconds() > win:
                i += 1
            if j - i + 1 >= self.ddos_threshold:
                bucket = impact[i:j + 1]
                srcs = {e['source_ip'] for e in bucket if e['source_ip']}
                out.append(self._mk_incident(
                    'CR-DDOS',
                    'Denial-of-service surge',
                    'CRITICAL', f'targets:{len(srcs) or 1}',
                    f'{len(bucket)} impact/DoS events within {self.windows["ddos"]} min '
                    f'from {len(srcs)} source(s).',
                    bucket))
                break
        return out

    # -- entry point ----------------------------------------------------------
    def correlate(self, events: Iterable[Dict[str, Any]]) -> List[Incident]:
        """Correlate raw events into a de-duplicated list of Incidents."""
        norm = self._normalize(events)
        incidents: List[Incident] = []
        for rule in (self._rule_account_compromise, self._rule_kill_chain,
                     self._rule_lateral, self._rule_exfiltration,
                     self._rule_persistence, self._rule_ddos):
            try:
                incidents.extend(rule(norm))
            except Exception as e:  # a bad rule must never break the whole run
                print(f"[Correlation] rule {getattr(rule, '__name__', '?')} failed: {e}")
        # de-duplicate on (rule, entity, member set)
        seen = set()
        unique = []
        for inc in incidents:
            key = (inc.rule_id, inc.entity, frozenset(inc.log_entry_ids))
            if key in seen:
                continue
            seen.add(key)
            unique.append(inc)
        # most severe / most recent first
        sev_rank = {'INFO': 0, 'LOW': 1, 'MEDIUM': 2, 'HIGH': 3, 'CRITICAL': 4}
        unique.sort(key=lambda i: (sev_rank.get(i.severity, 0),
                                   i.last_seen or datetime.min), reverse=True)
        return unique
