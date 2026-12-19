"""SIEM / log-platform normalization: Wazuh, IBM QRadar, ELK (Elastic), Microsoft Sentinel.

Every supported source is mapped onto the single `LogEntry` schema used by the
rest of the platform:

    timestamp (naive UTC)  source  severity  event_type  message  raw_log
    source_ip  dest_ip  user  host  port  protocol  tags
    external_id (idempotency key)  siem_source
    technique_ids / tactic_hints  (the SIEM's own ATT&CK labels, preserved)

The SIEM's own MITRE labels are preserved and then enriched by `core.mitre`;
our detection engine still runs on top, so a SIEM alert can gain extra tags.

Input shapes handled
    Wazuh     alerts.json / archives.json records (`rule`, `agent`, `data`, `full_log`)
    QRadar    Ariel/REST event JSON, offense JSON, LEEF 1.0/2.0 and CEF lines
    ELK       ECS documents (Beats / Elastic Agent / Logstash), Elastic Security
              alerts (`kibana.alert.*`), Elasticsearch hits (`_id`, `_source`)
    Sentinel  SecurityAlert, SecurityIncident, SecurityEvent, Syslog,
              CommonSecurityLog rows (Log Analytics export / Logic App / Event Hub)

Nothing is dropped silently: unparseable records become `generic` entries and are
reported in the ingestion errors.
"""
import json
import re
from datetime import datetime, timezone
from typing import Any, Dict, Iterable, Iterator, List, Optional, Tuple

from core import mitre
from core.models import LogEntry

SUPPORTED = ('wazuh', 'qradar', 'elk', 'sentinel')


def _utcnow() -> datetime:
    """Naive UTC 'now' (timezone-aware call, tz stripped to match DB convention)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)
_IP_RE = re.compile(r'^(?:\d{1,3}\.){3}\d{1,3}$|^[0-9a-fA-F:]{2,39}$')


# ------------------------------------------------------------------ utilities
def _sev_from_text(value: Any) -> str:
    s = str(value or '').strip().lower()
    if s in ('critical', 'crit', 'emergency', 'emerg', 'fatal', 'very-high', 'very high'):
        return 'CRITICAL'
    if s in ('high', 'error', 'err', 'alert', 'severe'):
        return 'HIGH'
    if s in ('medium', 'warning', 'warn', 'moderate'):
        return 'MEDIUM'
    if s in ('low', 'notice'):
        return 'LOW'
    return 'INFO'


def _sev_from_scale10(n: Any) -> str:
    """0-10 scale (QRadar magnitude/severity, CEF severity)."""
    try:
        v = float(n)
    except (TypeError, ValueError):
        return _sev_from_text(n)
    if v >= 9:
        return 'CRITICAL'
    if v >= 7:
        return 'HIGH'
    if v >= 4:
        return 'MEDIUM'
    if v >= 2:
        return 'LOW'
    return 'INFO'


def _sev_from_wazuh_level(level: Any) -> str:
    try:
        v = int(level)
    except (TypeError, ValueError):
        return 'INFO'
    if v >= 13:
        return 'CRITICAL'
    if v >= 10:
        return 'HIGH'
    if v >= 7:
        return 'MEDIUM'
    if v >= 4:
        return 'LOW'
    return 'INFO'


def _naive_utc(dt: datetime) -> datetime:
    if dt.tzinfo is not None:
        dt = dt.astimezone(timezone.utc).replace(tzinfo=None)
    return dt


def parse_time(value: Any) -> Optional[datetime]:
    """ISO-8601 (any offset form), epoch seconds/millis, or common SIEM formats -> naive UTC."""
    if value is None or value == '':
        return None
    if isinstance(value, datetime):
        return _naive_utc(value)
    if isinstance(value, (int, float)) or (isinstance(value, str) and re.fullmatch(r'\d{9,13}(\.\d+)?', value.strip())):
        n = float(value)
        if n > 1e11:          # milliseconds
            n /= 1000.0
        try:
            return datetime.fromtimestamp(n, timezone.utc).replace(tzinfo=None)
        except (OverflowError, OSError, ValueError):
            return None
    s = str(value).strip()
    s2 = re.sub(r'([+-]\d{2})(\d{2})$', r'\1:\2', s)           # +0000 -> +00:00
    s2 = re.sub(r'(\.\d{6})\d+', r'\1', s2)                    # trim >6 fractional digits
    for cand in (s2, s2.replace(' ', 'T', 1)):
        try:
            return _naive_utc(datetime.fromisoformat(cand.replace('Z', '+00:00')))
        except ValueError:
            continue
    for fmt in ('%Y-%m-%d %H:%M:%S', '%Y/%m/%d %H:%M:%S', '%b %d %Y %H:%M:%S',
                '%d/%b/%Y:%H:%M:%S %z', '%m/%d/%Y %H:%M:%S', '%m/%d/%Y %I:%M:%S %p'):
        try:
            return _naive_utc(datetime.strptime(s, fmt))
        except ValueError:
            continue
    return None


def _lower_keys(d: Dict[str, Any]) -> Dict[str, Any]:
    return {str(k).lower(): v for k, v in d.items()}


def _g(d: Any, path: str, default=None):
    """Get `a.b.c` from nested dicts OR from a flat dict keyed with dots (ECS flat docs)."""
    if not isinstance(d, dict):
        return default
    if path in d:
        return d[path]
    cur: Any = d
    for part in path.split('.'):
        if isinstance(cur, dict) and part in cur:
            cur = cur[part]
        else:
            return default
    return cur


def _first(*vals):
    for v in vals:
        if v not in (None, '', [], {}):
            return v
    return None


def _as_list(v: Any) -> List[Any]:
    if v is None or v == '':
        return []
    if isinstance(v, (list, tuple, set)):
        return list(v)
    if isinstance(v, str) and v.strip().startswith('['):
        try:
            parsed = json.loads(v)
            if isinstance(parsed, list):
                return parsed
        except ValueError:
            pass
    if isinstance(v, str) and ',' in v:
        return [p.strip() for p in v.split(',') if p.strip()]
    return [v]


def _ip(v: Any) -> Optional[str]:
    v = _first(*(_as_list(v) or [None]))
    s = str(v).strip() if v is not None else ''
    return s if s and s not in ('-', '::', '0.0.0.0') and _IP_RE.match(s) else None


def _int(v: Any) -> Optional[int]:
    try:
        n = int(v)
        return n if 0 <= n <= 65535 else None
    except (TypeError, ValueError):
        return None


def _dumps(d: Any, n: int = 1000) -> str:
    try:
        return json.dumps(d, default=str, separators=(',', ':'))[:n]
    except (TypeError, ValueError):
        return str(d)[:n]


def _win_flat(event_id: Any, data: Dict[str, Any]) -> str:
    """Canonical flattened Windows event text (`EventID:4625 LogonType:10 ...`).

    The shipped Windows playbook rules match this exact shape, so SIEM-delivered
    Windows events are detected by the same rules as native ones.
    """
    parts = [f"EventID:{event_id}"] if event_id not in (None, '') else []
    for k in ('LogonType', 'TargetUserName', 'SubjectUserName', 'IpAddress', 'WorkstationName',
              'ProcessName', 'NewProcessName', 'CommandLine', 'ParentProcessName', 'ServiceName',
              'TargetDomainName', 'Status', 'SubStatus', 'ObjectName', 'PrivilegeList'):
        v = data.get(k) if k in data else data.get(k[0].lower() + k[1:])
        if v not in (None, '', '-'):
            parts.append(f"{k}:{v}")
    return ' '.join(parts)


def _mk(source_kind: str, **kw) -> LogEntry:
    e = LogEntry(
        timestamp=kw.pop('timestamp', None) or _utcnow(),
        source=kw.pop('source'),
        severity=kw.pop('severity', 'INFO'),
        event_type=kw.pop('event_type', f'{source_kind}_event'),
        message=(kw.pop('message', '') or '')[:500],
        raw_log=(kw.pop('raw_log', '') or '')[:1000],
        source_ip=kw.pop('source_ip', None),
        dest_ip=kw.pop('dest_ip', None),
        user=kw.pop('user', None),
        port=kw.pop('port', None),
        protocol=kw.pop('protocol', None),
        tags=kw.pop('tags', []),
        host=kw.pop('host', None),
        external_id=kw.pop('external_id', None),
        siem_source=source_kind,
        technique_ids=kw.pop('technique_ids', []),
        tactic_hints=kw.pop('tactic_hints', []),
    )
    for t in [source_kind.upper()]:
        if t not in e.tags:
            e.tags.insert(0, t)
    return e


# --------------------------------------------------------------------- Wazuh
def normalize_wazuh(d: Dict[str, Any], source: str = 'wazuh') -> LogEntry:
    rule = d.get('rule') if isinstance(d.get('rule'), dict) else {}
    agent = d.get('agent') if isinstance(d.get('agent'), dict) else {}
    data = d.get('data') if isinstance(d.get('data'), dict) else {}
    win = data.get('win') if isinstance(data.get('win'), dict) else {}
    win_sys = win.get('system') if isinstance(win.get('system'), dict) else {}
    win_ev = win.get('eventdata') if isinstance(win.get('eventdata'), dict) else {}

    level = rule.get('level', 0)
    sev = _sev_from_wazuh_level(level)
    desc = rule.get('description') or d.get('full_log') or 'Wazuh event'
    full_log = d.get('full_log') or ''
    event_id = win_sys.get('eventID')
    raw = full_log
    if win_ev:
        raw = (_win_flat(event_id, win_ev) + ' ' + (win_sys.get('message') or '')).strip() or full_log
    if not raw:
        raw = _dumps(d)

    mitre_block = rule.get('mitre') if isinstance(rule.get('mitre'), dict) else {}
    tids = [str(t) for t in _as_list(mitre_block.get('id'))]
    tacs = [str(t) for t in _as_list(mitre_block.get('tactic'))]
    groups = [str(g) for g in _as_list(rule.get('groups'))]
    tags = [f"WAZUH:RULE:{rule['id']}"] if rule.get('id') else []
    tags += [f"WAZUH:GROUP:{g}" for g in groups[:6]]

    host = _first(agent.get('name'), _g(d, 'manager.name'), win_sys.get('computer'))
    src_ip = _ip(_first(data.get('srcip'), data.get('src_ip'), win_ev.get('ipAddress'),
                        win_ev.get('sourceIp'), data.get('source_ip')))
    dst_ip = _ip(_first(data.get('dstip'), data.get('dst_ip'), win_ev.get('destinationIp'),
                        data.get('destination_ip')))
    user = _first(data.get('srcuser'), data.get('dstuser'), win_ev.get('targetUserName'),
                  win_ev.get('subjectUserName'), data.get('user'), data.get('uid'))
    return _mk('wazuh',
               timestamp=parse_time(d.get('timestamp') or d.get('@timestamp')),
               source=f"{source}:{host}" if host else source,
               severity=sev,
               event_type=f"wazuh_{_first((d.get('decoder') or {}).get('name'), groups[0] if groups else None, 'event')}",
               message=desc, raw_log=raw, source_ip=src_ip, dest_ip=dst_ip,
               user=str(user) if user else None, host=host,
               port=_int(_first(data.get('srcport'), data.get('dstport'), win_ev.get('ipPort'))),
               protocol=data.get('protocol'),
               tags=tags, external_id=str(d['id']) if d.get('id') else None,
               technique_ids=tids, tactic_hints=tacs)


# -------------------------------------------------------------------- QRadar
_LEEF_RE = re.compile(r'LEEF:(?P<ver>[\d.]+)\|(?P<vendor>[^|]*)\|(?P<product>[^|]*)\|(?P<pver>[^|]*)\|(?P<eid>[^|]*)\|(?P<rest>.*)$', re.S)
_CEF_RE = re.compile(r'CEF:(?P<ver>\d+)\|(?P<vendor>[^|]*)\|(?P<product>[^|]*)\|(?P<pver>[^|]*)\|(?P<sig>[^|]*)\|(?P<name>[^|]*)\|(?P<sev>[^|]*)\|(?P<ext>.*)$', re.S)
_CEF_KV = re.compile(r'(\w+)=(.*?)(?=\s\w+=|$)', re.S)


def parse_leef(line: str) -> Optional[Dict[str, Any]]:
    m = _LEEF_RE.search(line)
    if not m:
        return None
    rest = m.group('rest')
    delim = '\t'
    if m.group('ver').startswith('2'):
        # LEEF 2.0: optional delimiter field before attributes (e.g. "^|" or "x09")
        dm = re.match(r'^(?P<d>[^|]{1,4})\|(?P<r>.*)$', rest, re.S)
        if dm and '=' not in dm.group('d'):
            token = dm.group('d')
            delim = '\t' if token.lower() in ('x09', 'xe9') else token
            rest = dm.group('r')
    attrs: Dict[str, str] = {}
    for part in rest.split(delim):
        k, sep, v = part.partition('=')
        if sep:
            attrs[k.strip()] = v.strip()
    return {'vendor': m.group('vendor'), 'product': m.group('product'), 'event_id': m.group('eid'),
            'attrs': attrs, 'prefix': line[:m.start()].strip()}


def parse_cef(line: str) -> Optional[Dict[str, Any]]:
    m = _CEF_RE.search(line)
    if not m:
        return None
    ext = {k: v.strip() for k, v in _CEF_KV.findall(m.group('ext'))}
    return {'vendor': m.group('vendor'), 'product': m.group('product'), 'sig': m.group('sig'),
            'name': m.group('name'), 'sev': m.group('sev'), 'ext': ext, 'prefix': line[:m.start()].strip()}


def _syslog_prefix(prefix: str) -> Tuple[Optional[datetime], Optional[str]]:
    m = re.search(r'(\w{3}\s+\d{1,2}\s+\d{2}:\d{2}:\d{2})\s+(\S+)\s*$', prefix)
    if not m:
        return None, None
    try:
        dt = datetime.strptime(m.group(1), '%b %d %H:%M:%S').replace(year=_utcnow().year)
    except ValueError:
        dt = None
    return dt, m.group(2)


def normalize_leef(line: str, source: str = 'qradar') -> Optional[LogEntry]:
    p = parse_leef(line)
    if not p:
        return None
    a = p['attrs']
    ts, host = _syslog_prefix(p['prefix'])
    ts = parse_time(a.get('devTime')) or ts
    msg = a.get('msg') or a.get('cat') or p['event_id']
    return _mk('qradar', timestamp=ts, source=f"{source}:{p['vendor']}:{p['product']}".strip(':'),
               severity=_sev_from_scale10(a.get('sev')) if 'sev' in a else 'INFO',
               event_type=f"qradar_leef_{p['event_id']}"[:60],
               message=f"{p['event_id']}: {msg}", raw_log=line,
               source_ip=_ip(a.get('src')), dest_ip=_ip(a.get('dst')),
               user=a.get('usrName') or a.get('identSrc'), host=host,
               port=_int(a.get('srcPort')) or _int(a.get('dstPort')), protocol=a.get('proto'),
               tags=['QRADAR:LEEF'] + ([f"QRADAR:CAT:{a['cat']}"] if a.get('cat') else []))


def normalize_cef(line: str, source: str = 'cef', kind: str = 'qradar') -> Optional[LogEntry]:
    p = parse_cef(line)
    if not p:
        return None
    e = p['ext']
    ts, host = _syslog_prefix(p['prefix'])
    ts = parse_time(e.get('rt') or e.get('start') or e.get('end')) or ts
    return _mk(kind, timestamp=ts, source=f"{source}:{p['vendor']}:{p['product']}".strip(':'),
               severity=_sev_from_scale10(p['sev']), event_type=f"{kind}_cef_{p['sig']}"[:60],
               message=f"{p['name']}" + (f": {e['msg']}" if e.get('msg') else ''), raw_log=line,
               source_ip=_ip(e.get('src')), dest_ip=_ip(e.get('dst')),
               user=_first(e.get('suser'), e.get('duser')), host=_first(e.get('dvchost'), e.get('shost'), host),
               port=_int(e.get('spt')) or _int(e.get('dpt')), protocol=e.get('proto'),
               tags=[f"{kind.upper()}:CEF"] + ([f"CEF:ACT:{e['act']}"] if e.get('act') else []))


def normalize_qradar(d: Dict[str, Any], source: str = 'qradar') -> LogEntry:
    k = _lower_keys(d)
    is_offense = ('offense_source' in k) or ('categories' in k and 'start_time' in k)
    if is_offense:
        off_src = k.get('offense_source')
        src_ip = _ip(off_src)
        user = None if src_ip else (str(off_src) if off_src else None)
        desc = re.sub(r'\s+', ' ', str(k.get('description') or 'QRadar offense')).strip()
        cats = [str(c) for c in _as_list(k.get('categories'))]
        tids = mitre.extract_technique_ids(desc)
        return _mk('qradar', timestamp=parse_time(_first(k.get('last_updated_time'), k.get('start_time'))),
                   source=f"{source}:offense", severity=_sev_from_scale10(_first(k.get('magnitude'), k.get('severity'))),
                   event_type='qradar_offense', message=f"Offense {k.get('id')}: {desc}",
                   raw_log=_dumps(d), source_ip=src_ip, user=user,
                   tags=['QRADAR:OFFENSE'] + [f"QRADAR:CAT:{c}" for c in cats[:6]],
                   external_id=f"offense-{k.get('id')}-{k.get('last_updated_time')}" if k.get('id') is not None else None,
                   technique_ids=tids)
    name = _first(k.get('event name'), k.get('eventname'), k.get('qidname'), k.get('category'), f"QID {k.get('qid')}")
    payload = k.get('payload') or k.get('utf8_payload') or ''
    msg = f"{name}" + (f": {str(payload)[:300]}" if payload else '')
    ev_id = _first(k.get('eventid'), k.get('event_id'))
    return _mk('qradar', timestamp=parse_time(_first(k.get('starttime'), k.get('devicetime'), k.get('storagetime'))),
               source=f"{source}:{_first(k.get('logsourcename'), k.get('logsourceid'), 'event')}",
               severity=_sev_from_scale10(k.get('magnitude')) if 'magnitude' in k else _sev_from_text(k.get('severity')),
               event_type=f"qradar_qid_{k.get('qid')}" if k.get('qid') is not None else 'qradar_event',
               message=msg, raw_log=str(payload) or _dumps(d),
               source_ip=_ip(_first(k.get('sourceip'), k.get('src'))), dest_ip=_ip(_first(k.get('destinationip'), k.get('dst'))),
               user=_first(k.get('username'), k.get('usrname')), host=_first(k.get('logsourcename'), k.get('hostname')),
               port=_int(_first(k.get('sourceport'), k.get('destinationport'))), protocol=_first(k.get('protocol'), k.get('protocolid')),
               tags=[f"QRADAR:QID:{k.get('qid')}"] if k.get('qid') is not None else [],
               external_id=str(ev_id) if ev_id else None,
               technique_ids=mitre.extract_technique_ids(str(name)))


# ----------------------------------------------------------------------- ELK
def _elk_threat(doc: Dict[str, Any]) -> Tuple[List[str], List[str]]:
    tids: List[str] = []
    tacs: List[str] = []
    for key in ('kibana.alert.rule.threat', 'signal.rule.threat', 'threat'):
        block = _g(doc, key)
        for item in _as_list(block) if isinstance(block, (list, str)) else ([block] if isinstance(block, dict) else []):
            if not isinstance(item, dict):
                continue
            tactic = item.get('tactic') or {}
            for tn in _as_list(tactic.get('name') if isinstance(tactic, dict) else tactic):
                tacs.append(str(tn))
            tech = item.get('technique') or []
            for t in (tech if isinstance(tech, list) else [tech]):
                if isinstance(t, dict):
                    # Kibana alerts: scalar id; ECS `threat.technique`: list of ids
                    tids.extend(str(x) for x in _as_list(t.get('id')))
                    subs = t.get('subtechnique') or []
                    for st in (subs if isinstance(subs, list) else [subs]):
                        if isinstance(st, dict):
                            tids.extend(str(x) for x in _as_list(st.get('id')))
    for flat in ('threat.technique.id', 'threat.technique.subtechnique.id'):
        tids.extend(str(x) for x in _as_list(doc.get(flat)))
    for flat in ('threat.tactic.name',):
        tacs.extend(str(x) for x in _as_list(doc.get(flat)))
    return tids, tacs


def normalize_elk(doc: Dict[str, Any], source: str = 'elk') -> LogEntry:
    ext_id = doc.get('_id')
    if isinstance(doc.get('_source'), dict):
        src = dict(doc['_source'])
        if doc.get('_index') and '_index' not in src:
            src['_index'] = doc['_index']
        doc = src
    alert_name = _g(doc, 'kibana.alert.rule.name')
    reason = _g(doc, 'kibana.alert.reason')
    message = _first(reason, alert_name, doc.get('message'), _g(doc, 'event.original'),
                     _g(doc, 'event.action'), 'Elastic event')
    if alert_name and reason and alert_name not in str(reason):
        message = f"{alert_name}: {reason}"
    sev_txt = _first(_g(doc, 'kibana.alert.severity'), _g(doc, 'signal.rule.severity'))
    if sev_txt:
        sev = _sev_from_text(sev_txt)
    else:
        lvl = _first(_g(doc, 'log.level'), doc.get('level'), doc.get('severity'))
        if lvl is not None:
            sev = _sev_from_text(lvl)
        else:
            raw_sev = _g(doc, 'event.severity')
            try:
                n = float(raw_sev)
                sev = _sev_from_scale10(n / 10.0) if n > 7 else \
                    ('CRITICAL' if n <= 2 else 'HIGH' if n == 3 else 'MEDIUM' if n == 4 else 'LOW' if n == 5 else 'INFO')
            except (TypeError, ValueError):
                sev = 'INFO'
    host_v = doc.get('host')
    host = _first(_g(doc, 'host.name'), _g(doc, 'host.hostname'), _g(doc, 'agent.hostname'),
                  host_v if isinstance(host_v, str) else None, _g(doc, 'winlog.computer_name'))
    win_data = _g(doc, 'winlog.event_data') or {}
    event_code = _first(_g(doc, 'event.code'), _g(doc, 'winlog.event_id'))
    raw = _g(doc, 'event.original')
    if not raw and isinstance(win_data, dict) and win_data:
        raw = (_win_flat(event_code, win_data) + ' ' + str(doc.get('message') or '')).strip()
    if not raw:
        raw = str(doc.get('message') or '') or _dumps(doc)
    category = _first(*_as_list(_g(doc, 'event.category')), _g(doc, 'event.dataset'), _g(doc, 'event.module'), 'event')
    tids, tacs = _elk_threat(doc)
    tags = []
    if alert_name:
        tags.append(f"ELK:RULE:{alert_name}"[:80])
    if _g(doc, 'event.dataset'):
        tags.append(f"ELK:DATASET:{_g(doc, 'event.dataset')}")
    user = _first(_g(doc, 'user.name'), _g(doc, 'user.target.name'),
                  win_data.get('TargetUserName') if isinstance(win_data, dict) else None)
    return _mk('elk', timestamp=parse_time(_first(doc.get('@timestamp'), _g(doc, 'kibana.alert.original_time'),
                                                   _g(doc, 'event.created'), doc.get('timestamp'))),
               source=f"{source}:{host}" if host else source, severity=sev,
               event_type=f"elk_{category}"[:60], message=str(message), raw_log=str(raw),
               source_ip=_ip(_first(_g(doc, 'source.ip'), _g(doc, 'client.ip'), _g(doc, 'source.address'))),
               dest_ip=_ip(_first(_g(doc, 'destination.ip'), _g(doc, 'server.ip'))),
               user=str(user) if user else None, host=host,
               port=_int(_first(_g(doc, 'source.port'), _g(doc, 'destination.port'))),
               protocol=_first(_g(doc, 'network.transport'), _g(doc, 'network.protocol')),
               tags=tags, external_id=str(_first(ext_id, _g(doc, 'kibana.alert.uuid'))) if _first(ext_id, _g(doc, 'kibana.alert.uuid')) else None,
               technique_ids=tids, tactic_hints=tacs)


# ------------------------------------------------------------------ Sentinel
_SENTINEL_SEV = {'informational': 'INFO', 'low': 'LOW', 'medium': 'MEDIUM', 'high': 'HIGH', 'critical': 'CRITICAL'}


def _split_tactics(v: Any) -> List[str]:
    out: List[str] = []
    for item in _as_list(v):
        if isinstance(item, str):
            out.extend(p.strip() for p in re.split(r'[,;]', item) if p.strip())
    return out


def _sentinel_entities(raw: Any) -> Dict[str, Optional[str]]:
    ents = _as_list(raw)
    out: Dict[str, Optional[str]] = {'ip': None, 'user': None, 'host': None}
    for e in ents:
        if not isinstance(e, dict):
            continue
        typ = str(e.get('Type') or e.get('type') or '').lower()
        if typ == 'ip' and not out['ip']:
            out['ip'] = _ip(e.get('Address') or e.get('address'))
        elif typ == 'account' and not out['user']:
            name = e.get('Name') or e.get('name')
            suffix = e.get('UPNSuffix') or e.get('upnsuffix')
            out['user'] = f"{name}@{suffix}" if name and suffix else name
        elif typ == 'host' and not out['host']:
            out['host'] = e.get('HostName') or e.get('hostName') or e.get('DnsDomain')
    return out


def _unwrap_json_str(v: Any) -> Any:
    if isinstance(v, str) and v.strip()[:1] in '[{':
        try:
            return json.loads(v)
        except ValueError:
            return v
    return v


def normalize_sentinel(d: Dict[str, Any], source: str = 'sentinel') -> LogEntry:
    k = _lower_keys(d)
    ts = parse_time(_first(k.get('timegenerated'), k.get('createdtime'), k.get('starttime'), k.get('timestamp')))
    # --- SecurityAlert ---
    if 'alertname' in k:
        ents = _sentinel_entities(_unwrap_json_str(k.get('entities')))
        techs = [str(t) for t in _as_list(_unwrap_json_str(k.get('techniques')))]
        tacs = _split_tactics(_unwrap_json_str(k.get('tactics')))
        desc = k.get('description') or ''
        return _mk('sentinel', timestamp=ts, source=f"{source}:{k.get('providername') or k.get('productname') or 'alert'}",
                   severity=_SENTINEL_SEV.get(str(k.get('alertseverity') or '').lower(), 'INFO'),
                   event_type='sentinel_alert', message=f"{k['alertname']}: {desc}" if desc else str(k['alertname']),
                   raw_log=_dumps(d), source_ip=ents['ip'], user=ents['user'],
                   host=_first(ents['host'], k.get('compromisedentity')),
                   tags=['SENTINEL:ALERT'] + ([f"SENTINEL:PROVIDER:{k['providername']}"] if k.get('providername') else []),
                   external_id=str(k['systemalertid']) if k.get('systemalertid') else None,
                   technique_ids=techs, tactic_hints=tacs)
    # --- SecurityIncident ---
    if 'incidentnumber' in k or 'incidentname' in k:
        add = _unwrap_json_str(k.get('additionaldata')) or {}
        add = add if isinstance(add, dict) else {}
        tacs = _split_tactics(add.get('tactics') or k.get('tactics'))
        techs = [str(t) for t in _as_list(add.get('techniques') or k.get('techniques'))]
        ident = _first(k.get('incidentnumber'), k.get('incidentname'))
        return _mk('sentinel', timestamp=ts or parse_time(k.get('firstactivitytime')),
                   source=f"{source}:incident", severity=_SENTINEL_SEV.get(str(k.get('severity') or '').lower(), 'INFO'),
                   event_type='sentinel_incident', message=f"Incident {ident}: {k.get('title') or ''}".strip(),
                   raw_log=_dumps(d), tags=['SENTINEL:INCIDENT'] + ([f"SENTINEL:STATUS:{k['status']}"] if k.get('status') else []),
                   external_id=f"incident-{ident}-{k.get('lastmodifiedtime') or k.get('status')}",
                   technique_ids=techs, tactic_hints=tacs)
    # --- SecurityEvent (Windows) ---
    if 'eventid' in k and ('computer' in k or 'activity' in k):
        flat_src = {str(kk): vv for kk, vv in d.items()}
        raw = (_win_flat(k.get('eventid'), flat_src) + ' ' + str(k.get('activity') or '')).strip()
        lvl = k.get('eventlevelname')
        sev = _sev_from_text(lvl) if lvl else 'INFO'
        acct = _first(k.get('targetusername'), k.get('account'), k.get('subjectusername'))
        return _mk('sentinel', timestamp=ts, source=f"{source}:SecurityEvent", severity=sev,
                   event_type=f"windows_event_{k.get('eventid')}", message=str(k.get('activity') or f"Windows event {k.get('eventid')}"),
                   raw_log=raw, source_ip=_ip(k.get('ipaddress')), user=str(acct) if acct else None,
                   host=k.get('computer'), tags=['SENTINEL:SECURITYEVENT'],
                   external_id=str(k['_itemid']) if k.get('_itemid') else None)
    # --- Syslog table ---
    if 'syslogmessage' in k:
        return _mk('sentinel', timestamp=ts, source=f"{source}:Syslog:{k.get('processname') or ''}".rstrip(':'),
                   severity=_sev_from_text(k.get('severitylevel')), event_type='syslog',
                   message=str(k['syslogmessage']), raw_log=str(k['syslogmessage']),
                   source_ip=_ip(k.get('hostip')), host=k.get('computer'), tags=['SENTINEL:SYSLOG'],
                   external_id=str(k['_itemid']) if k.get('_itemid') else None)
    # --- CommonSecurityLog (CEF) ---
    if 'devicevendor' in k:
        return _mk('sentinel', timestamp=ts, source=f"{source}:{k.get('devicevendor')}:{k.get('deviceproduct') or ''}".rstrip(':'),
                   severity=_sev_from_scale10(k.get('logseverity')), event_type=f"cef_{k.get('deviceeventclassid') or 'event'}",
                   message=f"{k.get('activity') or ''} {k.get('message') or ''}".strip(), raw_log=_dumps(d),
                   source_ip=_ip(k.get('sourceip')), dest_ip=_ip(k.get('destinationip')),
                   user=_first(k.get('sourceusername'), k.get('destinationusername')),
                   host=_first(k.get('computer'), k.get('devicename')),
                   port=_int(_first(k.get('sourceport'), k.get('destinationport'))), protocol=k.get('protocol'),
                   tags=['SENTINEL:CEF'], external_id=str(k['_itemid']) if k.get('_itemid') else None)
    # --- generic Log Analytics row ---
    msg = _first(k.get('message'), k.get('renderedDescription'.lower()), k.get('description'), _dumps(d))
    return _mk('sentinel', timestamp=ts, source=f"{source}:{k.get('type') or k.get('tablename') or 'row'}",
               severity='INFO', event_type='sentinel_event', message=str(msg), raw_log=_dumps(d),
               host=k.get('computer'), tags=['SENTINEL:ROW'],
               external_id=str(k['_itemid']) if k.get('_itemid') else None)


# ------------------------------------------------------------------ detection
def detect(record: Dict[str, Any]) -> Optional[str]:
    """Which platform produced this JSON record? None if it is not a known SIEM shape."""
    if not isinstance(record, dict):
        return None
    k = {str(x).lower() for x in record.keys()}
    if isinstance(record.get('_source'), dict) and record['_source']:
        return 'elk'
    if k & {'timegenerated', 'tenantid', 'alertname', 'incidentnumber', 'incidentname', 'sourcesystem',
            'syslogmessage', 'devicevendor'} or ('eventid' in k and 'computer' in k):
        return 'sentinel'
    if isinstance(record.get('rule'), dict) and (
            'agent' in record or 'manager' in record or 'decoder' in record or 'level' in record['rule']):
        return 'wazuh'
    if 'agent' in record and 'full_log' in record:
        return 'wazuh'
    if k & {'qid', 'logsourceid', 'logsourcename', 'offense_source', 'magnitude', 'starttime'} and \
            not any(x in k for x in ('@timestamp', 'kibana.alert.rule.name')):
        return 'qradar'
    # ELK/ECS: require a genuine Elastic marker so ordinary JSON logs that merely
    # contain an "event" string are not misclassified.
    if '@timestamp' in record or any(x.startswith('kibana.') for x in k) or 'ecs' in k \
            or isinstance(record.get('event'), dict) or isinstance(record.get('winlog'), dict):
        return 'elk'
    return None


_NORMALIZERS = {'wazuh': normalize_wazuh, 'qradar': normalize_qradar, 'elk': normalize_elk,
                'sentinel': normalize_sentinel}


def normalize_record(record: Dict[str, Any], fmt: Optional[str] = None) -> Optional[LogEntry]:
    """Normalize one JSON record. `fmt` forces a platform; otherwise it is auto-detected."""
    kind = (fmt or '').lower() or detect(record)
    if kind in ('', 'auto'):
        kind = detect(record)
    if kind not in _NORMALIZERS:
        return None
    return _NORMALIZERS[kind](record)


def normalize_line(line: str, fmt: Optional[str] = None) -> Optional[LogEntry]:
    """Normalize one text line: JSON object, LEEF or CEF. None if it is not a SIEM shape."""
    s = line.strip()
    if not s:
        return None
    if s.startswith('{'):
        try:
            rec = json.loads(s)
        except ValueError:
            return None
        return normalize_record(rec, fmt) if isinstance(rec, dict) else None
    if 'LEEF:' in s:
        return normalize_leef(s)
    if 'CEF:' in s:
        kind = (fmt or 'qradar').lower()
        return normalize_cef(s, kind=kind if kind in SUPPORTED else 'qradar')
    return None


# ------------------------------------------------------------------- payloads
_WRAPPER_KEYS = ('value', 'records', 'events', 'offenses', 'alerts', 'results', 'items', 'data')


def split_payload(text: str) -> List[Any]:
    """Split an API/file payload into records: JSON array, wrapped list, ES hits, NDJSON, or lines."""
    s = text.strip()
    if not s:
        return []
    if s[0] in '[{':
        try:
            obj = json.loads(s)
        except ValueError:
            obj = None
        if isinstance(obj, list):
            return obj
        if isinstance(obj, dict):
            hits = _g(obj, 'hits.hits')
            if isinstance(hits, list):
                return hits
            for key in _WRAPPER_KEYS:
                if isinstance(obj.get(key), list) and obj[key] and isinstance(obj[key][0], dict):
                    return obj[key]
            return [obj]
    return [ln for ln in text.splitlines() if ln.strip()]


def normalize_payload(text: str, fmt: Optional[str] = None, fallback_source: str = 'ingest'
                      ) -> Tuple[List[LogEntry], List[str]]:
    """Turn a whole payload into entries. Returns (entries, error messages).

    Every input record yields exactly one entry: a record that cannot be matched to
    a SIEM shape is kept as a `generic` entry (and noted in the errors), never dropped.
    """
    entries: List[LogEntry] = []
    errors: List[str] = []
    from core.parsers import LogParser   # local import: parsers imports siem
    for idx, rec in enumerate(split_payload(text), 1):
        try:
            entry = None
            if isinstance(rec, dict):
                entry = normalize_record(rec, fmt)
                if entry is None:
                    errors.append(f"record {idx}: not a recognised {fmt or 'SIEM'} shape; stored as generic JSON")
                    entry = LogParser.parse_line(_dumps(rec, 4000), 'json', fallback_source)
            else:
                entry = normalize_line(str(rec), fmt)
                if entry is None:
                    entry = LogParser.parse_line(str(rec), 'auto', fallback_source)
            if entry is not None:
                entries.append(entry)
        except Exception as e:     # never lose a record to a parser bug
            errors.append(f"record {idx}: {type(e).__name__}: {e}; stored as raw")
            raw = _dumps(rec, 4000) if isinstance(rec, dict) else str(rec)
            entries.append(LogEntry(timestamp=_utcnow(), source=fallback_source, severity='INFO',
                                    event_type='generic', message=raw[:500], raw_log=raw[:1000],
                                    tags=['INGEST:PARSE_ERROR']))
    return entries, errors
