"""MITRE ATT&CK + Lockheed Martin Cyber Kill Chain tagging.

One place resolves any detection or SIEM-supplied signal to:

    technique id(s)  ->  ATT&CK tactic(s)  ->  Cyber Kill Chain phase(s)

Data comes from `data/mitre/` (technique catalog and the curated legacy-rule
map), so coverage grows by editing data, not code. Nothing is guessed: an event
with no technique evidence is reported as *unmapped* rather than given a
plausible-looking tactic.
"""
import json
import os
import re
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

from core.config import BASE_DIR

MITRE_DIR = os.path.join(str(BASE_DIR), 'data', 'mitre')

# --- The 14 ATT&CK Enterprise tactics, in kill-chain order ---------------------
TACTICS: List[Dict[str, str]] = [
    {'id': 'TA0043', 'name': 'Reconnaissance'},
    {'id': 'TA0042', 'name': 'Resource Development'},
    {'id': 'TA0001', 'name': 'Initial Access'},
    {'id': 'TA0002', 'name': 'Execution'},
    {'id': 'TA0003', 'name': 'Persistence'},
    {'id': 'TA0004', 'name': 'Privilege Escalation'},
    {'id': 'TA0005', 'name': 'Defense Evasion'},
    {'id': 'TA0006', 'name': 'Credential Access'},
    {'id': 'TA0007', 'name': 'Discovery'},
    {'id': 'TA0008', 'name': 'Lateral Movement'},
    {'id': 'TA0009', 'name': 'Collection'},
    {'id': 'TA0011', 'name': 'Command and Control'},
    {'id': 'TA0010', 'name': 'Exfiltration'},
    {'id': 'TA0040', 'name': 'Impact'},
]
TACTIC_NAMES: List[str] = [t['name'] for t in TACTICS]
TACTIC_ORDER: Dict[str, int] = {n: i + 1 for i, n in enumerate(TACTIC_NAMES)}
_TACTIC_BY_ID = {t['id']: t['name'] for t in TACTICS}

# --- Lockheed Martin Cyber Kill Chain (7 phases) -------------------------------
KILL_CHAIN_PHASES: List[str] = [
    'Reconnaissance', 'Weaponization', 'Delivery', 'Exploitation',
    'Installation', 'Command & Control', 'Actions on Objectives',
]

# ATT&CK tactic -> kill-chain phase. ATT&CK describes post-compromise behaviour
# in more detail than the 2011 kill chain, so several tactics share a phase.
# Documented, deliberate mapping (see docs/MITRE_KILLCHAIN.md); edit here to tune.
TACTIC_TO_KILL_CHAIN: Dict[str, str] = {
    'Reconnaissance': 'Reconnaissance',
    'Resource Development': 'Weaponization',
    'Initial Access': 'Delivery',
    'Execution': 'Exploitation',
    'Privilege Escalation': 'Exploitation',
    'Persistence': 'Installation',
    'Defense Evasion': 'Installation',
    'Command and Control': 'Command & Control',
    'Credential Access': 'Actions on Objectives',
    'Discovery': 'Actions on Objectives',
    'Lateral Movement': 'Actions on Objectives',
    'Collection': 'Actions on Objectives',
    'Exfiltration': 'Actions on Objectives',
    'Impact': 'Actions on Objectives',
}

_TID_RE = re.compile(r'\bT\d{4}(?:\.\d{3})?\b')
_NORM_RE = re.compile(r'[^a-z0-9]+')

# Normalised tactic key -> canonical name. Handles "InitialAccess" (Sentinel),
# "initial-access" (ECS / STIX shortnames), "initial_access", "TA0001", etc.
_TACTIC_ALIASES: Dict[str, str] = {}
for _t in TACTIC_NAMES:
    _TACTIC_ALIASES[_NORM_RE.sub('', _t.lower())] = _t
_TACTIC_ALIASES.update({
    'c2': 'Command and Control',
    'commandcontrol': 'Command and Control',
    'commandandcontrol': 'Command and Control',
    'privilegeescalation': 'Privilege Escalation',
    'preattack': 'Reconnaissance',          # Sentinel's legacy "PreAttack" bucket
})

_catalog: Dict[str, Dict] = {}
_rule_map: Dict[str, List[str]] = {}
_loaded = False


def _load() -> None:
    global _loaded
    if _loaded:
        return
    cat_path = os.path.join(MITRE_DIR, 'techniques.txt')
    try:
        with open(cat_path, 'r', encoding='utf-8') as f:
            for raw in f:
                line = raw.strip()
                if not line or line.startswith('#'):
                    continue
                parts = [p.strip() for p in line.split('|')]
                if len(parts) < 3 or not _TID_RE.fullmatch(parts[0]):
                    continue
                tactics = [normalize_tactic(t) for t in parts[2].split(';')]
                tactics = [t for t in tactics if t]
                _catalog[parts[0]] = {'name': parts[1], 'tactics': tactics}
    except OSError as e:
        print(f"[MITRE] technique catalog not loaded ({cat_path}): {e}")
    map_path = os.path.join(MITRE_DIR, 'rule_technique_map.json')
    try:
        with open(map_path, 'r', encoding='utf-8') as f:
            _rule_map.update(json.load(f).get('map', {}))
    except (OSError, ValueError) as e:
        print(f"[MITRE] rule map not loaded ({map_path}): {e}")
    _loaded = True


# --- name helpers --------------------------------------------------------------
def normalize_tactic(name: Optional[str]) -> Optional[str]:
    """Canonical tactic name for any common spelling/ID, else None."""
    if not name:
        return None
    s = str(name).strip()
    if s.upper() in _TACTIC_BY_ID:
        return _TACTIC_BY_ID[s.upper()]
    return _TACTIC_ALIASES.get(_NORM_RE.sub('', s.lower()))


def extract_technique_ids(text: Optional[str]) -> List[str]:
    """All ATT&CK technique IDs mentioned in a string, de-duplicated, in order."""
    if not text:
        return []
    seen: List[str] = []
    for m in _TID_RE.findall(str(text)):
        if m not in seen:
            seen.append(m)
    return seen


def technique_info(tid: str) -> Optional[Dict]:
    """Catalog entry for a technique; sub-techniques fall back to their parent."""
    _load()
    if tid in _catalog:
        return _catalog[tid]
    parent = tid.split('.')[0]
    return _catalog.get(parent)


def technique_name(tid: str) -> str:
    info = technique_info(tid)
    return info['name'] if info else ''


# --- resolution ----------------------------------------------------------------
def kill_chain_for(tactics: Iterable[str]) -> List[str]:
    """Distinct kill-chain phases for tactics, in kill-chain order."""
    phases = {TACTIC_TO_KILL_CHAIN[t] for t in tactics if t in TACTIC_TO_KILL_CHAIN}
    return [p for p in KILL_CHAIN_PHASES if p in phases]


def resolve(technique_ids: Sequence[str] = (),
            tactic_hints: Sequence[str] = ()) -> Dict[str, object]:
    """Resolve evidence to {techniques, tactics, kill_chain, source}.

    - `technique_ids`: IDs from detection rules, signatures or a SIEM.
    - `tactic_hints`: tactic names a SIEM supplied (used when the technique is
      not in our catalog, and to put the SIEM's primary tactic first).
    Tactics come from the catalog; hints only add to them. If there is no
    technique evidence and no hint, the result is empty (unmapped).
    """
    _load()
    techniques: List[str] = []
    for t in technique_ids:
        t = str(t).strip().upper()
        if _TID_RE.fullmatch(t) and t not in techniques:
            techniques.append(t)
    tactics: List[str] = []
    for h in tactic_hints:
        n = normalize_tactic(h)
        if n and n not in tactics:
            tactics.append(n)
    from_catalog: List[str] = []
    for t in techniques:
        info = technique_info(t)
        if info:
            for tac in info['tactics']:
                if tac not in from_catalog:
                    from_catalog.append(tac)
    # Hinted (SIEM-provided) tactics lead when they are valid for the technique
    # (or the technique is unknown); then the catalog's remaining tactics.
    ordered: List[str] = []
    for tac in tactics:
        if not from_catalog or tac in from_catalog or not techniques:
            if tac not in ordered:
                ordered.append(tac)
    for tac in from_catalog:
        if tac not in ordered:
            ordered.append(tac)
    for tac in tactics:           # keep SIEM tactics even if catalog disagrees
        if tac not in ordered:
            ordered.append(tac)
    if techniques and from_catalog:
        source = 'technique'
    elif techniques:
        source = 'technique-uncatalogued'
    elif ordered:
        source = 'tactic-hint'
    else:
        source = 'none'
    return {
        'techniques': techniques,
        'tactics': ordered,
        'kill_chain': kill_chain_for(ordered),
        'source': source,
    }


def annotate(entry) -> None:
    """Fill entry.technique_id / tactic / kill_chain from all available evidence.

    Evidence, in order: technique IDs already attached by a rule or SIEM
    (entry.technique_ids), the ttp_match text, and TTP:/MITRE: tags. Tactic
    *names* are only taken from an explicit `tactic_hints` list (a SIEM's own
    tactic labels); a bare tactic-name tag is not evidence, because some
    non-attack signatures carry one for display only. Safe to call repeatedly.
    """
    ids: List[str] = list(getattr(entry, 'technique_ids', None) or [])
    for tid in extract_technique_ids(getattr(entry, 'ttp_match', None)):
        if tid not in ids:
            ids.append(tid)
    hints: List[str] = list(getattr(entry, 'tactic_hints', None) or [])
    for tag in getattr(entry, 'tags', None) or []:
        tag = str(tag)
        if tag.upper().startswith(('TTP:', 'MITRE:')):
            for tid in extract_technique_ids(tag):
                if tid not in ids:
                    ids.append(tid)
    res = resolve(ids, hints)
    entry.technique_ids = res['techniques']
    entry.technique_id = ','.join(res['techniques'])
    entry.tactic = ','.join(res['tactics'])
    entry.kill_chain = ','.join(res['kill_chain'])


# --- legacy rule enrichment ----------------------------------------------------
_VARIANT_RE = re.compile(r'\s*-\s*Variant\s*\d+\s*$', re.IGNORECASE)


def base_rule_name(name: str) -> str:
    return _VARIANT_RE.sub('', name or '').strip()


def rule_techniques(rule: Dict) -> Optional[List[str]]:
    """Technique IDs for a playbook rule, or None when the map has no decision."""
    _load()
    if rule.get('mitre'):
        return [str(t) for t in rule['mitre']]
    base = base_rule_name(rule.get('name', ''))
    if base in _rule_map:
        return list(_rule_map[base])
    return None


def enrich_rules(rules: List[Dict]) -> Dict[str, int]:
    """Attach `mitre` (technique IDs) to playbook rules in place; return counts."""
    _load()
    stats = {'tagged': 0, 'operational': 0, 'undecided': 0}
    for r in rules:
        techs = rule_techniques(r)
        if techs is None:
            stats['undecided'] += 1
            continue
        r['mitre'] = techs
        stats['tagged' if techs else 'operational'] += 1
    return stats


# --- reporting / tests ---------------------------------------------------------
def catalog_tactic_coverage() -> Dict[str, int]:
    """Number of catalog techniques per tactic (every one of the 14 must be > 0)."""
    _load()
    counts = {t: 0 for t in TACTIC_NAMES}
    for info in _catalog.values():
        for tac in info['tactics']:
            if tac in counts:
                counts[tac] += 1
    return counts


def catalog_size() -> int:
    _load()
    return len(_catalog)


def rule_map() -> Dict[str, List[str]]:
    _load()
    return dict(_rule_map)
