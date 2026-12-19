"""Domain data models and small helpers (Track C extraction)."""
import os, sys, re, json, csv, sqlite3, hashlib, threading, queue, time, zipfile, io, base64, html
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any, Union
from dataclasses import dataclass, field as dc_field, asdict
from collections import defaultdict
from contextlib import contextmanager
from functools import wraps


def formatFileSize(bytes_size: int) -> str:
    """Convert bytes to human-readable file size format."""
    if bytes_size == 0:
        return '0 Bytes'
    size_names = ('Bytes', 'KB', 'MB', 'GB', 'TB')
    size_index = 0
    size_float = float(bytes_size)
    while size_float >= 1024 and size_index < len(size_names) - 1:
        size_float /= 1024
        size_index += 1
    return f"{size_float:.2f} {size_names[size_index]}"

# ============================================================================
# DATA MODELS
# ============================================================================

@dataclass
class LogEntry:
    """Normalized log entry structure."""
    timestamp: datetime
    source: str
    severity: str
    event_type: str
    message: str
    raw_log: str
    source_ip: Optional[str] = None
    dest_ip: Optional[str] = None
    user: Optional[str] = None
    port: Optional[int] = None
    protocol: Optional[str] = None
    tags: List[str] = dc_field(default_factory=list)
    ttp_match: Optional[str] = None
    anomaly_score: float = 0.0
    # --- normalized enterprise fields (SIEM ingestion + ATT&CK tagging) ---
    host: Optional[str] = None            # reporting host / agent / computer
    external_id: Optional[str] = None     # id assigned by the source SIEM (idempotency key)
    siem_source: Optional[str] = None     # wazuh | qradar | elk | sentinel | None (native)
    technique_ids: List[str] = dc_field(default_factory=list)   # ATT&CK technique IDs
    tactic_hints: List[str] = dc_field(default_factory=list)    # tactic names a SIEM supplied
    technique_id: str = ''                # comma-joined technique IDs (stored)
    tactic: str = ''                      # comma-joined ATT&CK tactics, primary first
    kill_chain: str = ''                  # comma-joined Cyber Kill Chain phases


@dataclass
class CustomRule:
    """User-defined detection rule."""
    id: Optional[int]
    name: str
    description: str
    rule_type: str  # signature | heuristic | anomaly | behavior
    field: str      # message | raw_log | source_ip | dest_ip | user | tags
    pattern: str
    severity: str
    tags: List[str] = dc_field(default_factory=list)
    enabled: bool = True

@dataclass
class ThreatSignature:
    """Threat detection signature based on MITRE ATT&CK TTPs."""
    id: str
    name: str
    description: str
    tactic: str
    technique: str
    pattern: str
    severity: str
    indicators: List[str]


@dataclass
class Incident:
    """A correlated, multi-stage security incident (Track D).

    Produced by the CorrelationEngine when several related log events from the
    same entity line up into an attack chain. Higher-order than a single alert:
    it ties individual TTP detections into one triage-able story.
    """
    rule_id: str                      # correlation rule that fired, e.g. CR-ACCOUNT-COMPROMISE
    name: str                         # human title
    severity: str                     # escalated severity (INFO..CRITICAL)
    entity: str                       # correlating key, e.g. "ip:10.0.0.9" or "user:bob"
    description: str                  # what the chain looks like
    tactics: List[str] = dc_field(default_factory=list)   # kill-chain tactics, in order seen
    techniques: List[str] = dc_field(default_factory=list)  # MITRE technique ids involved
    log_entry_ids: List[int] = dc_field(default_factory=list)  # constituent events
    event_count: int = 0
    first_seen: Optional[datetime] = None
    last_seen: Optional[datetime] = None
    recommended_runbook: Optional[str] = None  # playbook/runbook id (e.g. PB-001)
    intel: List[str] = dc_field(default_factory=list)  # threat-intel enrichment notes
    status: str = 'open'              # open | investigating | resolved | false_positive
    id: Optional[int] = None

# ============================================================================
# DATABASE MANAGER
