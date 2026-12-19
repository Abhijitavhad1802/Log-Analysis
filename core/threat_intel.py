"""Threat-intelligence enrichment (Track D).

Enriches entities (IPs, users) and indicators with context an analyst wants at a
glance: how an IP is classified (RFC1918 private, loopback, reserved, CGNAT,
public...) and whether it matches a known-bad indicator feed.

The indicator feed is *user-supplied*, loaded from an optional `threat_intel.json`
in the workspace (or uploads/). Nothing here fabricates "known malicious" data:
with no feed present, enrichment falls back to factual network classification
only. Feed format:

    {"indicators": [
        {"value": "203.0.113.5", "type": "ip", "category": "c2",
         "source": "my-feed", "severity": "high"},
        {"value": "evil.example", "type": "domain", "category": "phishing"}
    ]}
"""
import os
import json
import ipaddress
from typing import Dict, List, Optional, Any

from core.config import settings, resolve_path, BASE_DIR


class ThreatIntel:
    """Loads an optional IOC feed and provides enrichment lookups."""

    FEED_NAMES = ('threat_intel.json', 'iocs.json')

    def __init__(self, workspace: Optional[str] = None, upload_dir: Optional[str] = None,
                 feed_path: Optional[str] = None):
        # Locations come from configuration (THREAT_INTEL_FEED, UPLOAD_STAGING_DIR).
        self.workspace = workspace if workspace is not None else str(BASE_DIR)
        self.upload_dir = upload_dir if upload_dir is not None else resolve_path(settings.upload_staging_dir)
        self.feed_path = feed_path if feed_path is not None else (
            resolve_path(settings.threat_intel_feed) if settings.threat_intel_feed else '')
        self.indicators: Dict[str, Dict[str, Any]] = {}  # normalized value -> meta
        self.feed_source: Optional[str] = None
        self._feed_mtime: float = 0.0
        self.load()

    # -- feed loading ---------------------------------------------------------
    def _candidates(self) -> List[str]:
        out = [self.feed_path] if self.feed_path else []
        for name in self.FEED_NAMES:
            out.append(os.path.join(self.upload_dir, name))
            out.append(os.path.join(self.workspace, name))
        return out

    def load(self, force: bool = True) -> None:
        """(Re)load the feed. With force=False it is a no-op unless the file changed."""
        candidates = self._candidates()
        if not force:
            current = next((p for p in candidates if os.path.exists(p)), None)
            mtime = os.path.getmtime(current) if current else 0.0
            if current == self.feed_source and mtime == self._feed_mtime:
                return
        self.indicators = {}
        self.feed_source = None
        self._feed_mtime = 0.0
        for path in candidates:
            if not os.path.exists(path):
                continue
            try:
                with open(path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                items = data.get('indicators', data) if isinstance(data, dict) else data
                for it in items or []:
                    if not isinstance(it, dict):
                        continue
                    val = str(it.get('value', '')).strip().lower()
                    if not val:
                        continue
                    self.indicators[val] = {
                        'type': it.get('type', 'unknown'),
                        'category': it.get('category', 'malicious'),
                        'source': it.get('source', os.path.basename(path)),
                        'severity': str(it.get('severity', 'high')).upper(),
                    }
                self.feed_source = path
                self._feed_mtime = os.path.getmtime(path)
                break  # first feed found wins
            except Exception as e:
                print(f"[ThreatIntel] failed to load {path}: {e}")

    @property
    def loaded_count(self) -> int:
        return len(self.indicators)

    # -- classification -------------------------------------------------------
    # RFC1918 private ranges and common special-use ranges, checked explicitly
    # because ipaddress.is_private is broad (it also covers documentation/test
    # and benchmarking ranges in modern Python) and we want accurate labels.
    _RFC1918 = ('10.0.0.0/8', '172.16.0.0/12', '192.168.0.0/16')
    _DOC_TEST = ('192.0.2.0/24', '198.51.100.0/24', '203.0.113.0/24', '198.18.0.0/15')

    @classmethod
    def classify_ip(cls, ip: str) -> Optional[str]:
        if not ip:
            return None
        try:
            addr = ipaddress.ip_address(ip.strip())
        except ValueError:
            return None
        if addr.is_loopback:
            return 'loopback'
        if addr.is_link_local:
            return 'link-local'
        if addr.is_multicast:
            return 'multicast'
        if addr.version == 4:
            for net in cls._RFC1918:
                if addr in ipaddress.ip_network(net):
                    return 'private (RFC1918)'
            if addr in ipaddress.ip_network('100.64.0.0/10'):
                return 'CGNAT'
            for net in cls._DOC_TEST:
                if addr in ipaddress.ip_network(net):
                    return 'reserved (documentation/test range)'
        elif addr.version == 6 and addr.is_private:
            return 'private'
        if addr.is_unspecified:
            return 'unspecified'
        if addr.is_reserved:
            return 'reserved'
        if addr.is_private:
            return 'special-use'
        return 'public'

    # -- lookups --------------------------------------------------------------
    def lookup(self, value: str) -> Optional[Dict[str, Any]]:
        """Exact indicator match against the loaded feed."""
        if not value:
            return None
        return self.indicators.get(str(value).strip().lower())

    def is_known_bad(self, value: str) -> bool:
        return self.lookup(value) is not None

    def enrich_ip(self, ip: str) -> List[str]:
        """Human-readable enrichment notes for an IP."""
        notes: List[str] = []
        cls = self.classify_ip(ip)
        if cls and cls != 'public':
            notes.append(f"{ip} is {cls}")
        elif cls == 'public':
            notes.append(f"{ip} is a public/external address")
        hit = self.lookup(ip)
        if hit:
            notes.append(
                f"⚠ {ip} matches IOC feed: {hit['category']} "
                f"(severity {hit['severity']}, source {hit['source']})")
        return notes

    def enrich_entity(self, entity: str) -> List[str]:
        """Enrich an incident entity string like 'ip:1.2.3.4' or 'user:bob'."""
        if not entity or ':' not in entity:
            return []
        kind, _, value = entity.partition(':')
        kind = kind.strip().lower()
        value = value.strip()
        if kind == 'ip':
            return self.enrich_ip(value)
        if kind == 'user':
            hit = self.lookup(value)
            if hit:
                return [f"⚠ user {value} matches IOC feed: {hit['category']}"]
        return []

    def summary(self) -> Dict[str, Any]:
        by_type: Dict[str, int] = {}
        for meta in self.indicators.values():
            by_type[meta['type']] = by_type.get(meta['type'], 0) + 1
        return {
            'loaded': self.loaded_count,
            'source': self.feed_source,
            'by_type': by_type,
        }
