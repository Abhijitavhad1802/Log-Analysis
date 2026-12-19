"""Aggregations behind the Reports dashboard (`GET /api/reports/summary`).

Everything is computed from the database for one reporting window. The window
ends at the newest stored event, not at the wall clock, so a report over
imported historical logs is never empty. All numbers are plain SQL aggregates
and the risk score is a documented formula (see `RISK_FORMULA`).
"""
from collections import Counter
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple

from core import mitre
from core.ingest import integrity_report

RANGES: Dict[str, Optional[int]] = {'24h': 1, '7d': 7, '30d': 30, '90d': 90, 'all': None}
SEV_ORDER = ['CRITICAL', 'HIGH', 'MEDIUM', 'LOW', 'INFO']
_SEV_RANK = {s: i for i, s in enumerate(SEV_ORDER)}

RISK_FORMULA = [
    {'label': 'Open critical alert', 'points': 10},
    {'label': 'Open high alert', 'points': 5},
    {'label': 'Open critical incident', 'points': 15},
    {'label': 'Open high incident', 'points': 8},
    {'label': 'Other open incident', 'points': 3},
    {'label': 'ATT&CK tactic observed', 'points': 2},
]
RISK_BANDS = [(75, 'Severe'), (50, 'Elevated'), (25, 'Guarded'), (0, 'Low')]

_DETECTED = "((technique_id IS NOT NULL AND technique_id <> '') OR (ttp_match IS NOT NULL AND ttp_match <> ''))"


def _fmt(dt: Optional[datetime]) -> Optional[str]:
    return dt.strftime('%Y-%m-%d %H:%M:%S') if dt else None


def _parse(value: Any) -> Optional[datetime]:
    if not value:
        return None
    text = str(value).replace('T', ' ')[:19]
    try:
        return datetime.strptime(text, '%Y-%m-%d %H:%M:%S')
    except ValueError:
        return None


def _split(value: Optional[str]) -> List[str]:
    return [p.strip() for p in str(value or '').split(',') if p.strip()]


def _band(score: int) -> str:
    for floor, name in RISK_BANDS:
        if score >= floor:
            return name
    return 'Low'


def _delta(cur: int, prev: Optional[int]) -> Optional[float]:
    if prev is None:
        return None
    if prev == 0:
        return None if cur == 0 else 100.0
    return round((cur - prev) * 100.0 / prev, 1)


def _count(cur, sql: str, params: Tuple = ()) -> int:
    cur.execute(sql, params)
    row = cur.fetchone()
    return int(row[0] or 0) if row else 0


def build_summary(db, range_key: str = '7d') -> Dict[str, Any]:
    if range_key not in RANGES:
        range_key = '7d'
    days = RANGES[range_key]
    out: Dict[str, Any] = {
        'range': range_key, 'generated_at': _fmt(datetime.now()),
        'risk_formula': RISK_FORMULA, 'ranges': list(RANGES.keys()),
    }

    with db.get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT MAX(datetime(timestamp)), MIN(datetime(timestamp)) FROM log_entries")
        row = cur.fetchone()
        newest, oldest = _parse(row[0]), _parse(row[1])
        out['data_first'], out['data_last'] = _fmt(oldest), _fmt(newest)
        if not newest:
            out['empty'] = True
            return out

        end = newest
        start = end - timedelta(days=days) if days else None
        out['window'] = {'start': _fmt(start or oldest), 'end': _fmt(end), 'days': days}
        w = "datetime(timestamp) <= datetime(?)" + (" AND datetime(timestamp) > datetime(?)" if start else "")
        wp: Tuple = (_fmt(end),) + ((_fmt(start),) if start else ())

        # ---------- events ----------
        total = _count(cur, f"SELECT COUNT(*) FROM log_entries WHERE {w}", wp)
        cur.execute(f"SELECT UPPER(severity), COUNT(*) FROM log_entries WHERE {w} GROUP BY 1", wp)
        sev = {s: 0 for s in SEV_ORDER}
        for s, n in cur.fetchall():
            sev[s if s in sev else 'INFO'] += n
        detections = _count(cur, f"SELECT COUNT(*) FROM log_entries WHERE {w} AND {_DETECTED}", wp)
        unique_ips = _count(cur, f"SELECT COUNT(DISTINCT source_ip) FROM log_entries WHERE {w} AND source_ip IS NOT NULL AND source_ip <> ''", wp)
        sources = _count(cur, f"SELECT COUNT(DISTINCT source_name) FROM log_entries WHERE {w}", wp)

        prev_total = prev_hc = prev_det = None
        if start:
            pstart = start - timedelta(days=days)
            pw = "datetime(timestamp) <= datetime(?) AND datetime(timestamp) > datetime(?)"
            pp = (_fmt(start), _fmt(pstart))
            prev_total = _count(cur, f"SELECT COUNT(*) FROM log_entries WHERE {pw}", pp)
            prev_hc = _count(cur, f"SELECT COUNT(*) FROM log_entries WHERE {pw} AND UPPER(severity) IN ('CRITICAL','HIGH')", pp)
            prev_det = _count(cur, f"SELECT COUNT(*) FROM log_entries WHERE {pw} AND {_DETECTED}", pp)

        # ---------- trend ----------
        span_days = max(1, (end - (start or oldest)).days)
        if days == 1:
            fmt, unit = '%Y-%m-%d %H:00', 'hour'
        elif span_days > 120:
            fmt, unit = '%Y-%m', 'month'
        else:
            fmt, unit = '%Y-%m-%d', 'day'
        cur.execute(f"""SELECT strftime('{fmt}', timestamp) b, UPPER(severity), COUNT(*)
                        FROM log_entries WHERE {w} GROUP BY 1, 2 ORDER BY 1""", wp)
        buckets: Dict[str, Dict[str, int]] = {}
        for b, s, n in cur.fetchall():
            d = buckets.setdefault(b, {'critical': 0, 'high': 0, 'other': 0})
            d['critical' if s == 'CRITICAL' else 'high' if s == 'HIGH' else 'other'] += n
        trend = [{'t': k, **v} for k, v in sorted(buckets.items())]

        # ---------- ATT&CK ----------
        cur.execute(f"SELECT tactic, COUNT(*) FROM log_entries WHERE {w} AND tactic IS NOT NULL AND tactic <> '' GROUP BY 1", wp)
        tac = Counter()
        for t, n in cur.fetchall():
            for name in _split(t):
                tac[name] += n
        tactics = [{'id': t['id'], 'name': t['name'], 'count': tac.get(t['name'], 0)} for t in mitre.TACTICS]
        cur.execute(f"SELECT kill_chain, COUNT(*) FROM log_entries WHERE {w} AND kill_chain IS NOT NULL AND kill_chain <> '' GROUP BY 1", wp)
        kc = Counter()
        for t, n in cur.fetchall():
            for name in _split(t):
                kc[name] += n
        kill_chain = [{'name': p, 'count': kc.get(p, 0)} for p in mitre.KILL_CHAIN_PHASES]

        cur.execute(f"""SELECT technique_id, tactic, severity FROM log_entries
                        WHERE {w} AND technique_id IS NOT NULL AND technique_id <> ''""", wp)
        tech: Dict[str, Dict[str, Any]] = {}
        for tid_list, tactic, s in cur.fetchall():
            s = (s or 'INFO').upper()
            # Report at technique level: sub-techniques roll up, counted once per event.
            for tid in sorted({t.split('.')[0] for t in _split(tid_list)}):
                d = tech.setdefault(tid, {'id': tid, 'count': 0, 'sev': 'INFO', 'tactics': set()})
                d['count'] += 1
                if _SEV_RANK.get(s, 9) < _SEV_RANK.get(d['sev'], 9):
                    d['sev'] = s
                d['tactics'].update(_split(tactic))
        top_tech = sorted(tech.values(), key=lambda d: (-d['count'], d['id']))[:10]
        for d in top_tech:
            d['name'] = mitre.technique_name(d['id'])
            d['tactics'] = sorted(d['tactics'])[:2]

        # ---------- entities ----------
        cur.execute(f"""SELECT source_ip, COUNT(*) n,
                               SUM(CASE WHEN UPPER(severity) IN ('CRITICAL','HIGH') THEN 1 ELSE 0 END) hc,
                               MAX(datetime(timestamp))
                        FROM log_entries WHERE {w} AND source_ip IS NOT NULL AND source_ip <> ''
                        GROUP BY 1 ORDER BY hc DESC, n DESC LIMIT 10""", wp)
        top_ips = [{'ip': r[0], 'events': r[1], 'high_critical': r[2] or 0, 'last_seen': r[3]} for r in cur.fetchall()]
        cur.execute(f"""SELECT COALESCE(NULLIF(host,''), NULLIF(dest_ip,'')), COUNT(*),
                               SUM(CASE WHEN UPPER(severity) IN ('CRITICAL','HIGH') THEN 1 ELSE 0 END)
                        FROM log_entries WHERE {w} AND COALESCE(NULLIF(host,''), NULLIF(dest_ip,'')) IS NOT NULL
                        GROUP BY 1 ORDER BY 3 DESC, 2 DESC LIMIT 8""", wp)
        top_hosts = [{'host': r[0], 'events': r[1], 'high_critical': r[2] or 0} for r in cur.fetchall()]
        cur.execute(f"""SELECT source_name, COUNT(*),
                               SUM(CASE WHEN UPPER(severity) IN ('CRITICAL','HIGH') THEN 1 ELSE 0 END)
                        FROM log_entries WHERE {w} GROUP BY 1 ORDER BY 2 DESC LIMIT 8""", wp)
        top_sources = [{'source': r[0], 'events': r[1], 'high_critical': r[2] or 0} for r in cur.fetchall()]

        # ---------- alerts ----------
        aw = "datetime(created_at) <= datetime(?)" + (" AND datetime(created_at) > datetime(?)" if start else "")
        cur.execute(f"SELECT UPPER(severity), LOWER(COALESCE(status,'new')), COUNT(*) FROM alerts WHERE {aw} GROUP BY 1, 2", wp)
        a_sev = {s: {'open': 0, 'resolved': 0} for s in SEV_ORDER}
        for s, st, n in cur.fetchall():
            a_sev[s if s in a_sev else 'INFO']['resolved' if st == 'resolved' else 'open'] += n
        a_total = sum(v['open'] + v['resolved'] for v in a_sev.values())
        a_open = sum(v['open'] for v in a_sev.values())
        a_resolved = a_total - a_open
        cur.execute(f"""SELECT AVG((julianday(resolved_at) - julianday(created_at)) * 24.0)
                        FROM alerts WHERE {aw} AND resolved_at IS NOT NULL""", wp)
        mttr = cur.fetchone()[0]
        cur.execute(f"""SELECT id, title, severity, status, tactic, technique_id, event_count, created_at FROM alerts
                        WHERE {aw} AND LOWER(COALESCE(status,'new')) <> 'resolved'
                        ORDER BY CASE UPPER(severity) WHEN 'CRITICAL' THEN 0 WHEN 'HIGH' THEN 1 WHEN 'MEDIUM' THEN 2 ELSE 3 END,
                                 created_at ASC LIMIT 8""", wp)
        open_alerts = [{'id': r[0], 'title': r[1], 'severity': (r[2] or '').upper(), 'status': r[3] or 'new',
                        'tactic': r[4] or '', 'technique': (r[5] or '').split(',')[0],
                        'events': r[6] or 0, 'created_at': r[7]} for r in cur.fetchall()]
        oldest_open = None
        cur.execute(f"""SELECT MIN(created_at) FROM alerts WHERE {aw} AND LOWER(COALESCE(status,'new')) <> 'resolved'
                        AND UPPER(severity) IN ('CRITICAL','HIGH')""", wp)
        oldest_open = _parse(cur.fetchone()[0])

        # ---------- incidents ----------
        iw = "datetime(COALESCE(last_seen, created_at)) <= datetime(?)" + (" AND datetime(COALESCE(last_seen, created_at)) > datetime(?)" if start else "")
        cur.execute(f"SELECT UPPER(severity), LOWER(COALESCE(status,'open')), COUNT(*) FROM incidents WHERE {iw} GROUP BY 1, 2", wp)
        i_open = {s: 0 for s in SEV_ORDER}
        i_total = 0
        for s, st, n in cur.fetchall():
            i_total += n
            if st in ('open', 'investigating'):
                i_open[s if s in i_open else 'INFO'] += n
        cur.execute(f"""SELECT id, name, severity, entity, event_count, tactics, status, first_seen, last_seen FROM incidents
                        WHERE {iw} AND LOWER(COALESCE(status,'open')) IN ('open','investigating')
                        ORDER BY CASE UPPER(severity) WHEN 'CRITICAL' THEN 0 WHEN 'HIGH' THEN 1 WHEN 'MEDIUM' THEN 2 ELSE 3 END,
                                 last_seen DESC LIMIT 8""", wp)
        open_incidents = [{'id': r[0], 'name': r[1], 'severity': (r[2] or '').upper(), 'entity': r[3] or '',
                           'events': r[4] or 0, 'tactics': _split(r[5]), 'status': r[6],
                           'first_seen': r[7], 'last_seen': r[8]} for r in cur.fetchall()]

    # ---------- risk score ----------
    inc_open_total = sum(i_open.values())
    observed = sum(1 for t in tactics if t['count'] > 0)
    points = (10 * a_sev['CRITICAL']['open'] + 5 * a_sev['HIGH']['open']
              + 15 * i_open['CRITICAL'] + 8 * i_open['HIGH']
              + 3 * (inc_open_total - i_open['CRITICAL'] - i_open['HIGH'])
              + 2 * observed)
    score = min(100, points)

    # ---------- recommendations ----------
    recs: List[Dict[str, str]] = []
    if a_sev['CRITICAL']['open']:
        age = ''
        if oldest_open:
            hrs = max(0, int((end - oldest_open).total_seconds() // 3600))
            age = f" The oldest high-severity alert has been open {hrs}h." if hrs else ''
        recs.append({'p': 'P1', 'text': f"Triage {a_sev['CRITICAL']['open']} open critical alert(s).{age}", 'href': '/alerts'})
    if i_open['CRITICAL'] or i_open['HIGH']:
        recs.append({'p': 'P1', 'text': f"Investigate {i_open['CRITICAL'] + i_open['HIGH']} open high/critical incident(s) and assign an owner.", 'href': '/incidents'})
    if top_ips and top_ips[0]['high_critical'] and sev['CRITICAL'] + sev['HIGH']:
        share = top_ips[0]['high_critical'] * 100 // (sev['CRITICAL'] + sev['HIGH'])
        if share >= 20:
            recs.append({'p': 'P2', 'text': f"{top_ips[0]['ip']} produced {share}% of high/critical events. Verify the host and consider blocking it.", 'href': '/ioc_detection'})
    if a_sev['HIGH']['open']:
        recs.append({'p': 'P2', 'text': f"Review {a_sev['HIGH']['open']} open high-severity alert(s).", 'href': '/alerts'})
    if observed >= 4:
        recs.append({'p': 'P2', 'text': f"Activity spans {observed} of 14 ATT&CK tactics. Check whether the events belong to one intrusion path.", 'href': '/ttp_detection'})
    if a_total and a_resolved * 100 // a_total < 50:
        recs.append({'p': 'P3', 'text': f"Only {a_resolved * 100 // a_total}% of alerts in this window are resolved. Close or suppress reviewed alerts to keep the queue honest.", 'href': '/alerts'})
    if not recs:
        recs.append({'p': 'P3', 'text': 'No open high-severity work in this window. Keep sources and rule packs current.', 'href': '/view_rules'})

    # ---------- headline ----------
    hc = sev['CRITICAL'] + sev['HIGH']
    headline = [
        f"{total:,} events from {sources} source(s) were analysed; {detections:,} map to MITRE ATT&CK.",
        f"{hc:,} events are high or critical ({(hc * 100.0 / total):.1f}% of volume)." if total else "No events in this window.",
        f"{a_open} of {a_total} alerts are still open; {inc_open_total} correlated incident(s) need attention.",
    ]
    if observed:
        furthest = max((p for p in kill_chain if p['count']), key=lambda p: mitre.KILL_CHAIN_PHASES.index(p['name']), default=None)
        if furthest:
            headline.append(f"Furthest kill-chain stage observed: {furthest['name']}.")

    out.update({
        'empty': False,
        'kpis': {
            'events': total, 'events_delta': _delta(total, prev_total),
            'detections': detections, 'detections_delta': _delta(detections, prev_det),
            'high_critical': hc, 'high_critical_delta': _delta(hc, prev_hc),
            'critical': sev['CRITICAL'], 'high': sev['HIGH'],
            'alerts_total': a_total, 'alerts_open': a_open, 'alerts_resolved': a_resolved,
            'resolution_rate': round(a_resolved * 100.0 / a_total, 1) if a_total else None,
            'mttr_hours': round(mttr, 1) if mttr is not None else None,
            'incidents_total': i_total, 'incidents_open': inc_open_total,
            'unique_ips': unique_ips, 'sources': sources,
            'tactics_observed': observed, 'tactics_total': len(tactics),
        },
        'risk': {'score': score, 'band': _band(score), 'points': points},
        'severity': sev, 'alert_severity': a_sev, 'incident_open': i_open,
        'trend': {'unit': unit, 'points': trend},
        'tactics': tactics, 'kill_chain': kill_chain, 'top_techniques': top_tech,
        'top_ips': top_ips, 'top_hosts': top_hosts, 'top_sources': top_sources,
        'open_alerts': open_alerts, 'open_incidents': open_incidents,
        'recommendations': recs[:6], 'headline': headline,
        'integrity': integrity_report(db),
    })
    return out
