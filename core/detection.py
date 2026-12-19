"""Threat detection engine: ThreatDetector (Track C)."""
import os, sys, re, json, csv, sqlite3, hashlib, threading, queue, time, zipfile, io, base64, html
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any, Union
from dataclasses import dataclass, field as dc_field, asdict
from collections import defaultdict
from contextlib import contextmanager
from functools import wraps
from core.models import formatFileSize, LogEntry, CustomRule, ThreatSignature
from core.database import Database, ThreatDatabase
from core.config import settings
from core import mitre


class ThreatDetector:
    """Real-time threat detection engine."""
    
    def __init__(self, custom_rules: Optional[List[CustomRule]] = None, playbook_rules: Optional[List[Dict]] = None):
        self.signatures = ThreatDatabase.SIGNATURES.copy()
        self.compiled_patterns = {
            sig.id: re.compile(sig.pattern, re.IGNORECASE)
            for sig in self.signatures
        }
        self.custom_rules: List[CustomRule] = custom_rules or []
        self.compiled_custom_rules = self._compile_custom_rules(self.custom_rules)
        
        # Playbook rules support
        self.playbook_rules = playbook_rules or []
        self.compiled_playbook_rules = self._compile_playbook_rules(self.playbook_rules)
    
    def analyze(self, entry: LogEntry) -> LogEntry:
        """Analyze log entry for threats and anomalies.

        Each stage is isolated: a bug or bad regex in one stage tags the event
        (INGEST:DETECT_ERROR:<stage>) and detection continues, so an event is
        never lost to a detector failure.
        """
        entry.severity = self._norm_severity(entry.severity)
        stages = (
            ('signatures', self._check_signatures),
            ('playbooks', self._check_playbook_rules),
            ('heuristics', self._check_heuristics),
            ('network', self._check_network_behavior),
            ('custom', self._check_custom_rules),
        )
        for name, stage in stages:
            try:
                entry = stage(entry)
            except Exception as exc:  # noqa: BLE001 - deliberate: never drop an event
                entry.tags.append(f"INGEST:DETECT_ERROR:{name}")
                print(f"[Detector] stage '{name}' failed: {type(exc).__name__}: {exc}")
        try:
            mitre.annotate(entry)       # technique -> tactic -> kill chain
        except Exception as exc:  # noqa: BLE001
            entry.tags.append("INGEST:DETECT_ERROR:mitre")
            print(f"[Detector] MITRE annotation failed: {type(exc).__name__}: {exc}")
        return entry

    def update_custom_rules(self, rules: List[CustomRule]):
        """Refresh custom rules and compiled patterns."""
        self.custom_rules = rules
        self.compiled_custom_rules = self._compile_custom_rules(rules)
    
    def update_playbook_rules(self, rules: List[Dict]):
        """Update playbook rules and recompile patterns."""
        self.playbook_rules = rules
        self.compiled_playbook_rules = self._compile_playbook_rules(rules)

    @staticmethod
    def _compile_custom_rules(rules: List[CustomRule]):
        compiled = []
        for rule in rules:
            try:
                compiled.append((rule, re.compile(rule.pattern, re.IGNORECASE)))
            except re.error:
                continue
        return compiled
    
    @staticmethod
    def _compile_playbook_rules(rules: List[Dict]):
        """Compile playbook rules for faster matching.

        The shipped playbooks contain many "<name> - Variant N" clones that share
        one identical regex. Detection stops at the first match, so a clone can
        never fire; compiling each distinct pattern once cuts the per-event cost
        from ~9,400 scans to ~1,200 without changing any result. (The clones stay
        visible in the rules UI; only the matcher skips them.) Rules are given
        their ATT&CK technique IDs here.
        """
        mitre.enrich_rules(rules)
        compiled = []
        seen = set()
        for rule in rules:
            if not rule.get('enabled', True):
                continue
            pattern = rule.get('pattern', '')
            if not pattern or pattern in seen:
                continue
            try:
                compiled.append((rule, re.compile(pattern, re.IGNORECASE)))
                seen.add(pattern)
            except re.error:
                continue
        return compiled

    def _check_playbook_rules(self, entry: LogEntry) -> LogEntry:
        """Match against playbook rules from all loaded playbooks."""
        for rule, pattern in self.compiled_playbook_rules:
            if pattern.search(entry.message) or pattern.search(entry.raw_log):
                rule_id = rule.get('id', 'UNKNOWN')
                rule_name = rule.get('name', 'Unknown Rule')
                severity = self._norm_severity(rule.get('severity', 'MEDIUM'))
                category = rule.get('category', 'Unknown')
                tags = rule.get('tags', [])

                # Add playbook match information
                if not entry.ttp_match:
                    entry.ttp_match = f"{rule_id}: {rule_name}"

                # Add tags
                entry.tags.append(f"PLAYBOOK:{rule_id}")
                entry.tags.append(f"CATEGORY:{category}")
                for tag in tags:
                    if tag not in entry.tags:
                        entry.tags.append(tag)

                # ATT&CK evidence comes from the curated rule map / the rule's own
                # `mitre` list - never from the free-text category.
                for tid in rule.get('mitre') or []:
                    if tid not in entry.technique_ids:
                        entry.technique_ids.append(tid)

                # Update severity if higher
                if self._severity_priority(severity) > self._severity_priority(entry.severity):
                    entry.severity = severity

                # Only match first rule to avoid excessive tagging
                break

        return entry

    @staticmethod
    def _norm_severity(severity: Optional[str]) -> str:
        """Canonical upper-case severity (playbooks ship 'High', the DB stores 'HIGH')."""
        s = str(severity or 'INFO').strip().upper()
        return s if s in ('INFO', 'LOW', 'MEDIUM', 'HIGH', 'CRITICAL') else 'INFO'
    
    def _check_signatures(self, entry: LogEntry) -> LogEntry:
        """Match against TTP signatures."""
        for sig in self.signatures:
            pattern = self.compiled_patterns.get(sig.id)
            if pattern and (pattern.search(entry.message) or pattern.search(entry.raw_log)):
                entry.ttp_match = f"{sig.id}: {sig.name}"
                entry.tags.append(f"TTP:{sig.id}")
                entry.tags.append(sig.tactic)
                # Only real ATT&CK signatures carry technique evidence. The
                # OCFS-* signatures are cluster-health events, not attacker
                # behaviour, so they are detected but not given a tactic.
                for tid in mitre.extract_technique_ids(sig.id):
                    if tid not in entry.technique_ids:
                        entry.technique_ids.append(tid)
                sig_sev = self._norm_severity(sig.severity)
                if self._severity_priority(sig_sev) > self._severity_priority(entry.severity):
                    entry.severity = sig_sev
                break
        return entry
    
    def _check_heuristics(self, entry: LogEntry) -> LogEntry:
        """Apply heuristic rules."""
        msg_lower = entry.message.lower()
        
        # Failed login detection
        if 'fail' in msg_lower and 'login' in msg_lower:
            entry.tags.append("HEURISTIC:FAILED_LOGIN")
            if entry.severity == "INFO":
                entry.severity = "MEDIUM"
        
        # Large data transfer
        size_match = re.search(r'(\d+)\s*(mb|gb|bytes)', msg_lower)
        if size_match:
            size = int(size_match.group(1))
            unit = size_match.group(2)
            if unit == 'gb' or (unit == 'mb' and size > settings.large_transfer_mb):
                entry.tags.append("HEURISTIC:LARGE_TRANSFER")

        # After hours activity
        if entry.timestamp.hour >= settings.after_hours_start or entry.timestamp.hour <= settings.after_hours_end:
            if 'login' in msg_lower or 'access' in msg_lower:
                entry.tags.append("HEURISTIC:AFTER_HOURS")
        
        return entry
    
    def _check_network_behavior(self, entry: LogEntry) -> LogEntry:
        """Analyze network-related behavior."""
        # Network behavior analysis based on patterns, not hardcoded lists
        # This allows for real-time learning from actual data
        
        # Check for private IP accessing from public IP (potential threat)
        if entry.source_ip:
            try:
                octets = entry.source_ip.split('.')
                if len(octets) == 4:
                    first_octet = int(octets[0])
                    # Detect potential suspicious patterns based on IP characteristics
                    if first_octet in [0, 127, 255]:  # Reserved/loopback/broadcast
                        entry.tags.append("NETWORK:UNUSUAL_IP")
            except (ValueError, IndexError):
                pass
        
        # Check for uncommon high ports that might indicate backdoors
        if entry.port and entry.port > settings.high_port_threshold:  # Dynamic/private port range
            msg_lower = entry.message.lower()
            if any(keyword in msg_lower for keyword in ['connection', 'listening', 'bind']):
                entry.tags.append("NETWORK:HIGH_PORT_ACTIVITY")
        
        return entry

    def _check_custom_rules(self, entry: LogEntry) -> LogEntry:
        """Apply user-defined rules (signature, heuristic, anomaly, behavior)."""
        field_map = {
            'message': entry.message,
            'raw_log': entry.raw_log,
            'source_ip': entry.source_ip,
            'dest_ip': entry.dest_ip,
            'user': entry.user,
            'tags': ','.join(entry.tags),
        }
        for rule, pattern in self.compiled_custom_rules:
            if not rule.enabled:
                continue
            target = field_map.get(rule.field, entry.message)
            target_text = '' if target is None else str(target)
            if not target_text:
                continue
            if pattern.search(target_text):
                entry.tags.append(f"CUSTOM:{rule.name}")
                # Analysts can map a custom rule to ATT&CK by putting technique
                # IDs (e.g. T1059.001) in its tags or name.
                for tid in mitre.extract_technique_ids(' '.join([rule.name or ''] + list(rule.tags or []))):
                    if tid not in entry.technique_ids:
                        entry.technique_ids.append(tid)
                if rule.rule_type == 'anomaly':
                    entry.anomaly_score = max(entry.anomaly_score, 0.7)
                if not entry.ttp_match and rule.rule_type in ('signature', 'behavior'):
                    entry.ttp_match = f"Custom: {rule.name}"
                if self._severity_priority(rule.severity) > self._severity_priority(entry.severity):
                    entry.severity = self._norm_severity(rule.severity)
        return entry
    
    @staticmethod
    def _severity_priority(severity: str) -> int:
        return {'INFO': 0, 'LOW': 1, 'MEDIUM': 2, 'HIGH': 3, 'CRITICAL': 4}.get(
            str(severity or '').strip().upper(), 0)

# ============================================================================
# LOG MANAGER
