import os
import sys
import re
import json
import csv
import sqlite3
import hashlib
import secrets
import hmac
import threading
import queue
import time
import zipfile
import io
import base64
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any
from typing import Dict, List, Optional, Tuple, Any, Union
from dataclasses import dataclass, field, asdict
from dataclasses import dataclass, field as dc_field, asdict
from collections import defaultdict
from contextlib import contextmanager
from functools import wraps
import html

# HTML templates (extracted to app_templates.py — Track C)
from web.templates import (
    BASE_TEMPLATE, INDEX_TEMPLATE, LOGIN_TEMPLATE, REGISTER_TEMPLATE,
    CHANGE_PASSWORD_TEMPLATE, DASHBOARD_TEMPLATE, UPLOAD_TEMPLATE, LOGS_TEMPLATE,
    THREATS_TEMPLATE, PLAYBOOKS_TEMPLATE, RUNBOOK_TEMPLATE, ALERTS_TEMPLATE,
    REPORTS_TEMPLATE, RULES_TEMPLATE, VIEW_RULES_TEMPLATE, EDIT_PLAYBOOK_TEMPLATE,
    ANALYTICS_TEMPLATE, SETTINGS_TEMPLATE, IOC_DETECTION_TEMPLATE, TTP_DETECTION_TEMPLATE,
    INCIDENTS_TEMPLATE, INCIDENT_DETAIL_TEMPLATE,
)

# ---------------------------------------------------------------------------
# Dependency bootstrap (auto-install).
# These are PYTHON packages, so they install with pip — Node.js / npm cannot
# install Python libraries. Running this file will install anything missing
# into the current interpreter and then continue; it is a no-op when all the
# packages are already present.
# ---------------------------------------------------------------------------
REQUIRED_PACKAGES = ['flask', 'werkzeug', 'plotly', 'watchdog', 'reportlab']


def _ensure_dependencies(packages=REQUIRED_PACKAGES):
    """Install any missing required packages with pip, then return."""
    import importlib.util
    missing = [p for p in packages if importlib.util.find_spec(p) is None]
    if not missing:
        return
    print(f"[Setup] Missing packages detected: {', '.join(missing)}")
    print("[Setup] Installing with pip (first run only)...")
    import subprocess
    try:
        subprocess.check_call([sys.executable, '-m', 'pip', 'install', '--upgrade', 'pip'])
    except Exception:
        pass  # upgrading pip itself is best-effort
    try:
        subprocess.check_call([sys.executable, '-m', 'pip', 'install', *missing])
        print("[Setup] Dependencies installed successfully.")
    except Exception as e:
        print(f"[Setup] Automatic install failed: {e}")
        print("[Setup] Install them manually:  pip install " + ' '.join(packages))


_ensure_dependencies()

# Third-party imports check
try:
    from flask import Flask, render_template_string, request, redirect, url_for, flash, send_file, jsonify, session, Response, make_response
    from flask.typing import ResponseReturnValue
    from werkzeug.security import generate_password_hash, check_password_hash
    from werkzeug.utils import secure_filename
    import plotly.graph_objects as go
    import plotly.io as pio
    from watchdog.observers import Observer
    from watchdog.events import FileSystemEventHandler
    try:
        from reportlab.lib.pagesizes import letter, A4
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import inch
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak
        from reportlab.lib import colors
        HAS_REPORTLAB = True
    except ImportError:
        HAS_REPORTLAB = False
    HAS_DEPS = True
except ImportError as e:
    print(f"Missing dependencies: {e}")
    print("\nInstall required packages:")
    print("pip install flask werkzeug plotly watchdog reportlab")
    HAS_DEPS = False
    sys.exit(1)

    # ============================================================================
    # PLAYBOOKS AND RUNBOOKS (Embedded)
    # ============================================================================

    PLAYBOOKS = [
        {
            "id": "PB-001",
            "name": "Brute Force Authentication Attempts",
            "description": "Detects repeated failed login attempts from same IP or against same user within a short window.",
            "event_types": ["auth_failure", "windows_4625", "linux_auth"],
            "conditions": {"failed_threshold": 5, "window_minutes": 5},
            "mitre": ["T1110"],
            "severity": "High",
            "category": "Authentication Attack",
        },
        {
            "id": "PB-002",
            "name": "Successful Login After Brute Force",
            "description": "Detects successful login immediately after multiple failures.",
            "event_types": ["auth_success", "windows_4624"],
            "conditions": {"min_failed_attempts_before": 5, "time_delta_minutes": 2},
            "mitre": ["T1110"],
            "severity": "Critical",
            "category": "Account Compromise",
        },
        {
            "id": "PB-003",
            "name": "Suspicious Admin Privilege Assignment",
            "description": "Detects sudden assignment of admin/root privileges.",
            "event_types": ["windows_4728", "linux_sudoers_edit"],
            "conditions": {},
            "mitre": ["T1068"],
            "severity": "High",
            "category": "Privilege Escalation",
        },
        {
            "id": "PB-004",
            "name": "Unauthorized SUDO Attempt",
            "description": "Repeated unauthorized sudo attempts on Linux hosts.",
            "event_types": ["linux_sudo_failure"],
            "conditions": {"threshold": 3, "window_minutes": 5},
            "mitre": ["T1069"],
            "severity": "Medium",
            "category": "Authorization Abuse",
        },
        {
            "id": "PB-005",
            "name": "VPN Login From New Geo-Location",
            "description": "Detects VPN login from suspicious or impossible geo locations.",
            "event_types": ["vpn_login"],
            "conditions": {"impossible_travel": True},
            "mitre": ["T1078"],
            "severity": "High",
            "category": "Credential Misuse",
        },
        {
            "id": "PB-006",
            "name": "Firewall Port Scan Detection",
            "description": "Detects multiple port hits from same source IP.",
            "event_types": ["firewall_conn_attempt"],
            "conditions": {"distinct_ports": 10, "window_minutes": 2},
            "mitre": ["T1595"],
            "severity": "Medium",
            "category": "Reconnaissance",
        },
        {
            "id": "PB-007",
            "name": "Web Directory Brute Forcing",
            "description": "Detects rapid multiple 404/403 responses from same IP.",
            "event_types": ["apache_access", "nginx_access"],
            "conditions": {"error_rate": 10, "window_minutes": 2},
            "mitre": ["T1190"],
            "severity": "Medium",
            "category": "Web Recon",
        },
        {
            "id": "PB-008",
            "name": "Malware Download Activity",
            "description": "Detects users downloading .exe/.dll/.bat/.ps1 files.",
            "event_types": ["http_request"],
            "conditions": {"url_regex": ".*(\\.(exe|dll|ps1|bat))$"},
            "mitre": ["T1105"],
            "severity": "High",
            "category": "Malware Delivery",
        },
        {
            "id": "PB-009",
            "name": "PowerShell Suspicious Execution",
            "description": "Detects obfuscated or encoded PowerShell commands.",
            "event_types": ["windows_4104"],
            "conditions": {"contains_base64": True, "contains_obfuscation": True},
            "mitre": ["T1059.001"],
            "severity": "High",
            "category": "Execution",
        },
        {
            "id": "PB-010",
            "name": "Possible Data Exfiltration",
            "description": "Detects large outbound data transfers.",
            "event_types": ["firewall_traffic"],
            "conditions": {"min_mb": 500, "direction": "outbound"},
            "mitre": ["T1041"],
            "severity": "Critical",
            "category": "Data Exfiltration",
        },
        {
            "id": "PB-011",
            "name": "Suricata High-Severity Alert",
            "description": "Triggers on Suricata alerts with severity >= 3.",
            "event_types": ["suricata_alert"],
            "conditions": {"severity": 3},
            "mitre": ["T1203"],
            "severity": "Critical",
            "category": "Exploit Attempt",
        },
        {
            "id": "PB-012",
            "name": "Zeek Suspicious SSL Certificate",
            "description": "Detects self-signed, expired, or mismatched SSL certificates.",
            "event_types": ["zeek_ssl"],
            "conditions": {"certificate_issue": True},
            "mitre": ["T1553"],
            "severity": "Medium",
            "category": "Network Threat",
        },
        {
            "id": "PB-013",
            "name": "Fortigate Intrusion Event",
            "description": "Detects intrusion events from Fortigate logs.",
            "event_types": ["fortigate_attack"],
            "conditions": {"severity": ["high", "critical"]},
            "mitre": ["T1190"],
            "severity": "Critical",
            "category": "Firewall Threat",
        },
        {
            "id": "PB-014",
            "name": "SQL Injection Attempt",
            "description": "Detects SQL injection patterns in web logs.",
            "event_types": ["apache_access", "nginx_access", "waf"],
            "conditions": {"payload_regex": "(union.*select|sleep\\(| or 1=1)"},
            "mitre": ["T1190"],
            "severity": "High",
            "category": "Web Exploitation",
        },
        {
            "id": "PB-015",
            "name": "XSS Injection Attempt",
            "description": "Detects XSS payloads in web requests.",
            "event_types": ["web_request"],
            "conditions": {"payload_regex": "<script>|onerror=|alert\\("},
            "mitre": ["T1059"],
            "severity": "Medium",
            "category": "Web Exploitation",
        },
        {
            "id": "PB-016",
            "name": "Suspicious LDAP Query",
            "description": "Detects LDAP enumeration queries.",
            "event_types": ["ldap_query"],
            "conditions": {"query_type": "enumeration"},
            "mitre": ["T1087"],
            "severity": "Medium",
            "category": "Privilege Discovery",
        },
    ]

    RUNBOOKS = {
        "PB-001": {
            "title": "Brute Force Authentication Investigation",
            "steps": [
                "Count failed login attempts by source IP and username.",
                "Check time window between failures.",
                "Check for successful login following failures.",
                "Extract OS, user agent, and authentication method.",
                "Recommend locking account, blocking IP, and enabling MFA.",
            ],
        },
        "PB-002": {
            "title": "Compromised Account Validation",
            "steps": [
                "Identify failed attempts preceding a successful login.",
                "Determine if login came from unusual location.",
                "Check whether privileged operations followed immediately.",
                "Flag the account for forced password rotation.",
                "Verify if lateral movement occurred.",
            ],
        },
        "PB-003": {
            "title": "Privilege Escalation Review",
            "steps": [
                "Extract event assigning admin/root privileges.",
                "Verify who initiated the change.",
                "Check if the user was previously privileged.",
                "Review recent login history of the actor account.",
                "Recommend revoking access and investigating motivation.",
            ],
        },
        "PB-004": {
            "title": "Unauthorized SUDO Attempt",
            "steps": [
                "List all failed sudo events for this account.",
                "Identify commands attempted.",
                "Check for brute force sudo password attempts.",
                "Review user's group membership.",
                "Suggest restricting sudo usage or enabling MFA.",
            ],
        },
        "PB-005": {
            "title": "VPN Geo-Location Anomaly Investigation",
            "steps": [
                "Compare last login geo-location with current login.",
                "Calculate impossible-travel time and distance.",
                "Check for known VPN/proxy IP ranges.",
                "Recommend step-up authentication.",
                "Flag account as suspicious.",
            ],
        },
        "PB-006": {
            "title": "Port Scan Detection Workflow",
            "steps": [
                "Group connection attempts by source IP.",
                "Count distinct ports targeted.",
                "Check for known scanning tools (masscan/nmap).",
                "Recommend firewall rate-limiting.",
                "Block attacker IP.",
            ],
        },
        "PB-007": {
            "title": "Web Recon Activity Investigation",
            "steps": [
                "Analyze 404/403 patterns.",
                "Extract targeted directories.",
                "Check for automated scanner signatures.",
                "Advise enabling WAF rules and blocking source IP.",
            ],
        },
        "PB-008": {
            "title": "Malware Download Investigation",
            "steps": [
                "Extract URL, file name, and requesting user.",
                "Check for unusual user agents.",
                "Check if file executed after download.",
                "Run hash against threat intel.",
                "Recommend blocking domain and scanning host.",
            ],
        },
        "PB-009": {
            "title": "Suspicious PowerShell Activity Investigation",
            "steps": [
                "Decode Base64 command if present.",
                "Identify obfuscation techniques.",
                "Check for outbound connections.",
                "Verify if script created any persistence.",
                "Recommend endpoint isolation.",
            ],
        },
        "PB-010": {
            "title": "Data Exfiltration Runbook",
            "steps": [
                "Identify source system initiating large outbound transfers.",
                "Check destination IP reputation.",
                "Determine protocol used (DNS/HTTPS/FTP/etc).",
                "Correlate with host process logs.",
                "Recommend blocking transfer method and isolating host.",
            ],
        },
        "PB-011": {
            "title": "Suricata Alert Validation",
            "steps": [
                "Extract rule signature and attack category.",
                "Check if multiple alerts came from same actor.",
                "Correlate alerts with firewall logs.",
                "Determine impact and exploitation likelihood.",
            ],
        },
    }
# ============================================================================
# UTILITY FUNCTIONS
# ============================================================================


# Domain layer (extracted to modules — Track C)
from core.models import formatFileSize, LogEntry, CustomRule, ThreatSignature
from core.database import Database, ThreatDatabase
from core.parsers import LogParser
from core.detection import ThreatDetector
from core.manager import LogManager
from core.watcher import TailWatcher
from core.config import settings as cfg, resolve_path
from core.ingest import integrity_report
from core import playbook_store
from core import paths
from core import mitre
from core import siem
from core import reporting
import uuid

class LogAnalyzerApp:
    """Main application class."""
    
    def __init__(self):
        self.app = Flask(__name__)
        # Persistent, non-guessable secret (env > generated file). Never hardcoded.
        self.app.secret_key = self._load_or_create_secret_key()
        self.app.config.update(
            # Largest accepted request body: the bigger of the upload and ingest-API limits.
            MAX_CONTENT_LENGTH=max(cfg.max_upload_mb, cfg.ingest_max_body_mb) * 1024 * 1024,
            SESSION_COOKIE_HTTPONLY=True,            # JS cannot read the session cookie
            SESSION_COOKIE_SAMESITE='Lax',           # baseline CSRF mitigation
            SESSION_COOKIE_SECURE=cfg.force_https,
            PERMANENT_SESSION_LIFETIME=timedelta(hours=cfg.session_hours),
        )
        self.app.jinja_env.filters['safetruncate'] = self._safe_truncate

        # --- Brute-force login throttling state (in-memory, per IP+username) ---
        self._login_attempts = {}
        self._login_lock = threading.Lock()

        # --- Ensure a per-session CSRF token exists (enforcement added below) ---
        @self.app.before_request
        def _ensure_csrf_token():
            if 'csrf_token' not in session:
                session['csrf_token'] = secrets.token_hex(32)

        # --- CSRF enforcement for state-changing requests ---
        @self.app.before_request
        def _csrf_protect():
            # Machine-to-machine SIEM push endpoints authenticate with an API key
            # (never the browser session), so CSRF does not apply to them.
            if request.path.startswith('/api/ingest/'):
                return None
            if request.method in ('POST', 'PUT', 'PATCH', 'DELETE'):
                sent = (request.form.get('csrf_token')
                        or request.headers.get('X-CSRFToken')
                        or request.headers.get('X-CSRF-Token'))
                if not sent and request.is_json:
                    payload = request.get_json(silent=True) or {}
                    if isinstance(payload, dict):
                        sent = payload.get('csrf_token')
                expected = session.get('csrf_token', '')
                if not sent or not expected or not hmac.compare_digest(str(sent), str(expected)):
                    return ('CSRF validation failed. Please refresh the page and try again.', 400)

        # Make the CSRF token available to every template
        @self.app.context_processor
        def _inject_csrf_token():
            return {'csrf_token': session.get('csrf_token', '')}

        # Disable browser caching + apply security headers on every response
        @self.app.after_request
        def add_security_and_cache_headers(response):
            response.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
            response.headers['Pragma'] = 'no-cache'
            response.headers['Expires'] = '0'
            response.headers['X-Content-Type-Options'] = 'nosniff'
            response.headers['X-Frame-Options'] = 'DENY'
            response.headers['Referrer-Policy'] = 'no-referrer'
            response.headers['Permissions-Policy'] = 'geolocation=(), microphone=(), camera=()'
            response.headers['Content-Security-Policy'] = (
                "default-src 'self'; "
                "script-src 'self' 'unsafe-inline' 'unsafe-eval' https://cdn.jsdelivr.net "
                "https://cdnjs.cloudflare.com https://code.jquery.com https://cdn.plot.ly; "
                "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net "
                "https://cdnjs.cloudflare.com https://fonts.googleapis.com; "
                "font-src 'self' data: https://fonts.gstatic.com https://cdnjs.cloudflare.com; "
                "img-src 'self' data: blob:; connect-src 'self'; worker-src 'self' blob:; "
                "frame-ancestors 'none'; base-uri 'self'; object-src 'none'"
            )
            if request.is_secure:
                response.headers['Strict-Transport-Security'] = 'max-age=31536000; includeSubDomains'
            return response
        
        # Uploads are staged here and are NEVER watched (the watcher uses WATCH_DIRS),
        # so an uploaded file cannot be ingested twice.
        self.upload_dir = resolve_path(cfg.upload_staging_dir)
        os.makedirs(self.upload_dir, exist_ok=True)

        # Initialize database first so settings can be read
        self.db = Database()

        # Load external playbooks/runbooks if present
        self._load_external_playbooks()
        
        # Check for manifest.json in deployed package
        manifest = self._load_manifest_if_exists()
        
        # Determine which playbook set should be active and limit rules accordingly
        self.active_playbook_type = self._load_active_playbook_type()
        self.active_playbook_types = [self.active_playbook_type]  # Default to single type
        
        # Priority: manifest > env vars > database settings
        if manifest and 'selected_types' in manifest:
            # Package was deployed with specific playbook types
            self.active_playbook_types = manifest['selected_types']
            self.active_playbook_type = self.active_playbook_types[0]
            print(f"[System] Using manifest types: {self.active_playbook_types}")
        else:
            # Check for environment overrides (support both single and multiple types)
            env_override = os.getenv('ACTIVE_PLAYBOOK_TYPES') or os.getenv('ACTIVE_PLAYBOOK_TYPE')
            print(f"[System] Environment override: {env_override}")
            if env_override:
                if ',' in env_override:
                    # Multiple types: ACTIVE_PLAYBOOK_TYPES=windows,linux
                    types = [t.strip().lower() for t in env_override.split(',') if t.strip()]
                    valid_types = [t for t in types if t == 'all' or t in self.playbooks_by_type]
                    if valid_types:
                        self.active_playbook_types = valid_types
                        self.active_playbook_type = valid_types[0]  # Primary type for compatibility
                        print(f"[System] Using env types (multiple): {self.active_playbook_types}")
                else:
                    # Single type: ACTIVE_PLAYBOOK_TYPE=windows
                    env_choice = env_override.strip().lower()
                    if env_choice == 'all' or env_choice in self.playbooks_by_type:
                        self.active_playbook_type = env_choice
                        self.active_playbook_types = [env_choice]
                        print(f"[System] Using env type (single): {env_choice}")
        
        # Get rules for all active playbook types
        active_rules = []
        for pb_type in self.active_playbook_types:
            active_rules.extend(self._get_rules_for_type(pb_type))
        
        print(f"[System] Active playbook types: {self.active_playbook_types}")
        print(f"[System] Active rules loaded: {len(active_rules)}")

        # Initialize components
        self.log_manager = LogManager(self.db, active_rules)
        self.file_watcher = None
        
        # Setup routes
        self._setup_routes()
        
        # Start file watcher
        self._start_file_watcher()

    def _load_external_playbooks(self) -> None:
        """Load playbooks/runbooks from uploads or workspace root if JSON files exist."""
        # Initialize storage for all playbook rules
        self.all_playbook_rules = []
        self.playbooks_by_type = {}
        
        try:
            workspace_root = os.path.abspath('.')
            
            # Load all specialized playbook files
            playbook_types = paths.discover_playbook_types()

            for ptype in playbook_types:
                playbook_file = paths.playbook_file(f'playbooks_{ptype}.json')
                if os.path.exists(playbook_file):
                    try:
                        with open(playbook_file, 'r', encoding='utf-8') as f:
                            playbook_data = json.load(f)
                            if 'rules' in playbook_data:
                                rules = playbook_data['rules']
                                self.playbooks_by_type[ptype] = {
                                    'name': playbook_data.get('name', f'{ptype.upper()} Playbook'),
                                    'description': playbook_data.get('description', ''),
                                    'log_type': playbook_data.get('log_type', ptype),
                                    'rule_count': len(rules),
                                    'rules': rules
                                }
                                self.all_playbook_rules.extend(rules)
                                print(f"[System] Loaded {len(rules)} rules from {ptype} playbook")
                    except Exception as e:
                        print(f"[System] Failed to load {ptype} playbook: {e}")
            
            print(f"[System] Total playbook rules loaded: {len(self.all_playbook_rules)} from {len(self.playbooks_by_type)} playbooks")
            
            # Load legacy playbooks.json
            pb_candidates = [
                os.path.join(self.upload_dir, 'playbooks.json'),
                paths.playbook_file('playbooks.json'),
            ]
            rb_candidates = [
                os.path.join(self.upload_dir, 'runbooks.json'),
                paths.playbook_file('runbooks.json'),
            ]
            pb_path = next((p for p in pb_candidates if os.path.exists(p)), None)
            rb_path = next((p for p in rb_candidates if os.path.exists(p)), None)
            if pb_path:
                with open(pb_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    if isinstance(data, dict) and 'playbooks' in data:
                        playbook_store.PLAYBOOKS = data['playbooks']
                    elif isinstance(data, list):
                        playbook_store.PLAYBOOKS = data
            if rb_path:
                with open(rb_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    if isinstance(data, dict) and 'runbooks' in data:
                        playbook_store.RUNBOOKS = data['runbooks']
                    elif isinstance(data, dict):
                        playbook_store.RUNBOOKS = data
        except Exception as e:
            print(f"[System] Failed to load external playbooks: {e}")

    def _load_manifest_if_exists(self) -> Optional[Dict[str, Any]]:
        """Load manifest.json if this is a deployed package (for multi-playbook support)."""
        manifest_path = Path(__file__).parent / 'manifest.json'
        if manifest_path.exists():
            try:
                with open(manifest_path, 'r', encoding='utf-8') as f:
                    manifest = json.load(f)
                    print(f"[System] Manifest loaded: {manifest}")
                    return manifest
            except Exception as e:
                print(f"[System] Could not read manifest: {e}")
                return None
        return None

    def _load_active_playbook_type(self) -> str:
        """Fetch the persisted active playbook scope (defaults to 'all')."""
        active_type = 'all'
        try:
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT value FROM settings WHERE key = 'active_playbook_type'")
                row = cursor.fetchone()
                if row and row['value']:
                    active_type = str(row['value']).strip().lower()
        except Exception:
            active_type = 'all'

        # Fallback if the stored value is not available
        if active_type != 'all' and active_type not in self.playbooks_by_type:
            active_type = 'all'
        return active_type

    def _get_rules_for_type(self, playbook_type: str) -> List[Dict[str, Any]]:
        """Return rules for a specific playbook type or all rules."""
        always = self.playbooks_by_type.get(paths.ALWAYS_ON_PLAYBOOK, {}).get('rules', [])
        playbook_type = (playbook_type or 'all').lower()
        if playbook_type == 'all' or playbook_type not in self.playbooks_by_type:
            # Enterprise rules first: detection is first-match, and these carry explicit,
            # curated ATT&CK technique IDs, so they must win over the generic legacy rules.
            always_ids = {id(r) for r in always}
            others = [r for r in self.all_playbook_rules if id(r) not in always_ids]
            return list(always) + list(others)
        rules = list(self.playbooks_by_type[playbook_type].get('rules', []))
        if playbook_type != paths.ALWAYS_ON_PLAYBOOK:
            # Organisation-wide enterprise rules stay active whatever device scope is chosen.
            rules = list(always) + rules
        return rules

    def _apply_playbook_selection(self, playbook_type: str) -> Dict[str, Any]:
        """Persist and activate the chosen playbook scope for real-time monitoring."""
        selected_type = (playbook_type or 'all').lower()
        if selected_type != 'all' and selected_type not in self.playbooks_by_type:
            raise ValueError(f"Unknown playbook type: {selected_type}")

        rules = self._get_rules_for_type(selected_type)
        self.log_manager.update_playbook_rules(rules)
        self.active_playbook_type = selected_type

        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT OR REPLACE INTO settings (key, value)
                VALUES (?, ?)
            """, ('active_playbook_type', selected_type))
            conn.commit()

        return {
            'active_playbook_type': selected_type,
            'rule_count': len(rules)
        }

    def _collect_logs_for_playbook(self, playbook_type: str, limit: int = 5000) -> List[Dict[str, Any]]:
        """Return recent logs filtered for a playbook type (substring match), capped for package size."""
        query = "SELECT * FROM log_entries"
        params: List[Any] = []

        if playbook_type and playbook_type != 'all':
            pattern = f"%{playbook_type.lower()}%"
            query += " WHERE LOWER(source_name) LIKE ? OR LOWER(event_type) LIKE ?"
            params.extend([pattern, pattern])

        query += " ORDER BY timestamp DESC LIMIT ?"
        params.append(limit)

        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            return [dict(row) for row in cursor.fetchall()]

    @staticmethod
    def _summarize_logs(logs: List[Dict[str, Any]], playbook_type: str) -> Dict[str, Any]:
        """Create a compact summary for packaged reports."""
        severity_counts: Dict[str, int] = defaultdict(int)
        for log in logs:
            sev = str(log.get('severity', 'INFO')).upper()
            severity_counts[sev] += 1

        return {
            'playbook_type': playbook_type,
            'generated_at': datetime.now().isoformat(),
            'total_logs': len(logs),
            'severity': dict(severity_counts)
        }

    def _build_playbook_package(self, playbook_type: str, playbook_payload: Dict[str, Any],
                                 logs: List[Dict[str, Any]], summary: Dict[str, Any],
                                 selected_types: Optional[List[str]] = None) -> io.BytesIO:
        """Assemble a plug-and-play ZIP with playbook rules, logs, and a summary."""
        buffer = io.BytesIO()
        if selected_types is None:
            selected_types = [playbook_type] if playbook_type != 'all' else list(self.playbooks_by_type.keys())
        
        manifest = {
            'playbook_type': playbook_type,
            'selected_types': selected_types,
            'generated_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'rule_count': len(playbook_payload.get('rules', [])) if playbook_payload else 0,
            'log_count': len(logs)
        }

        with zipfile.ZipFile(buffer, 'w', zipfile.ZIP_DEFLATED) as zf:
            # Manifest and metadata
            zf.writestr('manifest.json', json.dumps(manifest, indent=2))
            zf.writestr('report_summary.json', json.dumps(summary, indent=2))

            # Playbook content
            if playbook_payload:
                pb_filename = f"playbooks_{playbook_type}.json" if playbook_type != 'all' else 'playbooks_all.json'
                zf.writestr(pb_filename, json.dumps(playbook_payload, indent=2))

            # Logs CSV export
            output = io.StringIO()
            writer = csv.writer(output)
            writer.writerow(['ID', 'Timestamp', 'Source', 'Severity', 'Message', 'Source IP', 'Destination IP', 'User', 'Event Type', 'TTP Match'])
            for log in logs:
                writer.writerow([
                    log.get('id', ''),
                    log.get('timestamp', ''),
                    log.get('source_name', ''),
                    log.get('severity', ''),
                    (log.get('message', '') or '')[:500],
                    log.get('source_ip', ''),
                    log.get('dest_ip', ''),
                    log.get('user', ''),
                    log.get('event_type', ''),
                    log.get('ttp_match', '')
                ])
            zf.writestr('logs.csv', output.getvalue())

            # Include source and portable runner for quick start / PyInstaller
            try:
                analyzer_path = Path(__file__).resolve()
                zf.writestr('Log_Analyzer.py', analyzer_path.read_text(encoding='utf-8'))
            except Exception:
                pass

            # Include the application packages (core/ logic layer, web/ templates).
            # Log_Analyzer.py imports them, so a package without them cannot start.
            try:
                app_root = Path(__file__).resolve().parent
                for pkg in ('core', 'web'):
                    for src in sorted((app_root / pkg).rglob('*')):
                        if src.is_file() and '__pycache__' not in src.parts and src.suffix != '.pyc':
                            zf.write(src, src.relative_to(app_root).as_posix())
            except Exception as e:
                print(f"[Warning] Failed to include application packages: {e}")

            # Static data the detection engine needs (ATT&CK catalog + rule mapping)
            # and the configuration template.
            try:
                app_root = Path(__file__).resolve().parent
                for src in sorted((app_root / 'data' / 'mitre').rglob('*')):
                    if src.is_file():
                        zf.write(src, src.relative_to(app_root).as_posix())
                env_example = app_root / '.env.example'
                if env_example.exists():
                    zf.write(env_example, '.env.example')
            except Exception as e:
                print(f"[Warning] Failed to include MITRE data: {e}")

            # Build environment variable setting for selected types
            # Always use selected_types (not playbook_type which might be concatenated)
            types_env = ','.join(sorted(selected_types)) if selected_types and selected_types != ['all'] else 'all'
            
            # Web-only entry point. Host/port/paths come from the environment (.env),
            # exactly like the main application; nothing is hardcoded here.
            runner_script = (
                "#!/usr/bin/env python\n"
                "import os, sys\n"
                f"os.environ.setdefault('ACTIVE_PLAYBOOK_TYPES', '{types_env}')\n"
                "from Log_Analyzer import main\n"
                "if __name__ == '__main__':\n"
                "    sys.exit(main())\n"
            )
            zf.writestr('run_portable.py', runner_script)

            start_bat = (
                "@echo off\n"
                "setlocal\n"
                "if not exist venv (python -m venv venv)\n"
                "call venv\\Scripts\\activate.bat\n"
                "echo Installing dependencies...\n"
                "python -m pip install --upgrade pip --quiet 2>nul || true\n"
                "python -m pip install flask werkzeug plotly watchdog reportlab --quiet 2>nul\n"
                "echo Starting Log Analyzer...\n"
                f"set ACTIVE_PLAYBOOK_TYPES={types_env}\n"
                "python run_portable.py\n"
                "pause\n"
            )
            zf.writestr('start_portable.bat', start_bat)

            # Include Linux/Mac launcher
            start_sh = (
                "#!/bin/bash\n"
                "set -e\n"
                "SCRIPT_DIR=\"$( cd \"$( dirname \"${BASH_SOURCE[0]}\" )\" && pwd )\"\n"
                "cd \"$SCRIPT_DIR\"\n"
                "if ! command -v python3 &> /dev/null; then\n"
                "    echo \"Error: Python 3 is not installed.\"\n"
                "    exit 1\n"
                "fi\n"
                "if [ ! -d \"venv\" ]; then\n"
                "    echo \"Creating Python virtual environment...\"\n"
                "    python3 -m venv venv\n"
                "fi\n"
                "source venv/bin/activate\n"
                "echo \"Installing dependencies...\"\n"
                "python -m pip install --upgrade pip --quiet 2>/dev/null || true\n"
                "python -m pip install flask werkzeug plotly watchdog reportlab --quiet 2>/dev/null\n"
                f"export ACTIVE_PLAYBOOK_TYPES=\"{types_env}\"\n"
                "echo \"\"\n"
                "echo \"==========================================\"\n"
                "echo \"  Log Analyzer - Portable Edition\"\n"
                "echo \"==========================================\"\n"
                "echo \"Active Playbooks: $ACTIVE_PLAYBOOK_TYPES\"\n"
                "echo \"Web UI: http://${HOST:-127.0.0.1}:${PORT:-5000}\"\n"
                "echo \"\"\n"
                "echo \"Press Ctrl+C to stop\"\n"
                "echo \"==========================================\"\n"
                "echo \"\"\n"
                "python run_portable.py\n"
            )
            zf.writestr('start_portable.sh', start_sh)

            reqs = "flask\nwerkzeug\nplotly\nwatchdog\nreportlab\n"
            zf.writestr('requirements.txt', reqs)

            # Include ONLY the selected playbook JSON files (not all of them)
            # This ensures the portable package only has the rules for selected types
            try:
                # Files are read from data/playbooks/ but written to the package
                # root (arcname), which is where the portable app looks for them.
                # The always-on enterprise playbook ships with every package.
                shipped = list(selected_types)
                if paths.ALWAYS_ON_PLAYBOOK not in shipped and 'all' not in shipped:
                    shipped.append(paths.ALWAYS_ON_PLAYBOOK)
                for selected_type in shipped:
                    if selected_type == 'all':
                        # Include all playbook files if 'all' is selected
                        for ptype in paths.discover_playbook_types():
                            playbook_file = Path(paths.playbook_file(f'playbooks_{ptype}.json'))
                            if playbook_file.exists():
                                zf.write(playbook_file, f'playbooks_{ptype}.json')
                        break  # Don't process other types if 'all' is selected
                    else:
                        # Include only this specific playbook file
                        playbook_file = Path(paths.playbook_file(f'playbooks_{selected_type}.json'))
                        if playbook_file.exists():
                            zf.write(playbook_file, f'playbooks_{selected_type}.json')
                        else:
                            print(f"[Warning] Playbook file not found: playbooks_{selected_type}.json")
            except Exception as e:
                print(f"[Warning] Failed to include playbook files: {e}")

            # Readme for quick use
            playbook_list = ', '.join(selected_types) if selected_types and selected_types != ['all'] else 'ALL'
            readme = (
                "=== Portable Log Analyzer (web) ===\n"
                f"Active Playbooks: {playbook_list}\n"
                f"Package Type: {playbook_type}\n\n"
                "QUICK START:\n"
                "1. Unzip this folder\n"
                "2. Copy '.env.example' to '.env' and set ADMIN_PASSWORD (optional: without it a\n"
                "   one-time admin password is generated and printed on first start)\n"
                "3. Windows: run 'start_portable.bat'.  Linux/macOS: run 'start_portable.sh'.\n"
                "   (First run installs the Python packages listed in requirements.txt)\n"
                "4. Open the address printed in the console (default http://127.0.0.1:5000)\n\n"
                "FEATURES:\n"
                "  - Browser-based SOC console: logs, threats, alerts, incidents, IOC, MITRE ATT&CK / kill chain\n"
                "  - Upload log files, or drop them in the watched directory (WATCH_DIRS)\n"
                "  - Wazuh / QRadar / ELK / Sentinel ingestion API (INGEST_API_KEYS)\n"
                "  - Playbook management and multi-user authentication\n\n"
                "PACKAGE CONTENTS:\n"
                "- Log_Analyzer.py : Web application entry point\n"
                "- core/, web/ : Application modules and templates\n"
                "- data/mitre/ : ATT&CK technique catalog and rule-to-technique mapping\n"
                "- run_portable.py : Python entry point\n"
                "- start_portable.bat / start_portable.sh : Auto-setup and launch\n"
                f"- playbooks_*.json : Detection rules for {playbook_list} playbooks (+ enterprise)\n"
                "- logs.csv : Log export at packaging time\n"
                "- report_summary.json : Stats snapshot\n"
                "- manifest.json : Package metadata (includes selected playbook types)\n"
                "- requirements.txt : Python dependencies\n\n"
                "NOTES:\n"
                f"- This package includes ONLY the selected playbooks: {playbook_list}\n"
                "- First run auto-installs Python packages (requires internet)\n"
                "- All collected logs stay local (SQLite database)\n"
                "- Host, port, paths and thresholds are configured with environment variables / .env\n"
            )
            zf.writestr('README.txt', readme)

        buffer.seek(0)
        return buffer
    
    def _setup_routes(self):
        """Setup all application routes."""
        
        # ========== AUTHENTICATION ROUTES ==========
        
        @self.app.route('/')
        def index():
            if 'user_id' not in session:
                return redirect(url_for('login'))
            return self._render_template('index.html', **self._get_base_context())
        
        @self.app.route('/login', methods=['GET', 'POST'])
        def login():
            if request.method == 'POST':
                username = request.form.get('username', '')
                password = request.form.get('password', '')
                ip = request.remote_addr or 'unknown'

                locked, wait = self._check_login_throttle(ip, username)
                if locked:
                    flash(f'Too many failed login attempts. Try again in {wait} seconds.', 'danger')
                    return self._render_template('login.html')

                with self.db.get_connection() as conn:
                    cursor = conn.cursor()
                    cursor.execute('SELECT * FROM users WHERE username = ?', (username,))
                    user = cursor.fetchone()

                    if user and password and check_password_hash(user['password_hash'], password):
                        session['user_id'] = user['id']
                        session['username'] = user['username']
                        session['role'] = user['role']
                        self._clear_login_throttle(ip, username)

                        # Update last login
                        cursor.execute('UPDATE users SET last_login = CURRENT_TIMESTAMP WHERE id = ?', (user['id'],))

                        flash('Login successful!', 'success')
                        return redirect(url_for('index'))
                    else:
                        self._record_login_failure(ip, username)
                        flash('Invalid username or password', 'danger')
            
            if 'user_id' in session:
                return redirect(url_for('index'))
            
            return self._render_template('login.html')
        
        @self.app.route('/logout')
        def logout():
            session.clear()
            flash('You have been logged out.', 'info')
            return redirect(url_for('login'))
        
        @self.app.route('/register', methods=['GET', 'POST'])
        def register():
            if 'user_id' in session:
                return redirect(url_for('index'))
            
            if request.method == 'POST':
                username = request.form.get('username', '')
                email = request.form.get('email', '')
                password = request.form.get('password', '')
                confirm_password = request.form.get('confirm_password', '')
                full_name = request.form.get('full_name', '')
                
                # Validation
                if not all([username, email, password, confirm_password]):
                    flash('All fields are required', 'danger')
                elif password != confirm_password:
                    flash('Passwords do not match', 'danger')
                elif len(password) < 6:
                    flash('Password must be at least 6 characters', 'danger')
                else:
                    try:
                        with self.db.get_connection() as conn:
                            cursor = conn.cursor()
                            password_hash = generate_password_hash(password)
                            cursor.execute('''
                                INSERT INTO users (username, email, password_hash, full_name)
                                VALUES (?, ?, ?, ?)
                            ''', (username, email, password_hash, full_name))
                        
                        flash('Registration successful! Please login.', 'success')
                        return redirect(url_for('login'))
                    except sqlite3.IntegrityError:
                        flash('Username or email already exists', 'danger')
            
            return self._render_template('register.html')

        @self.app.route('/change-password', methods=['GET', 'POST'])
        def change_password():
            if 'user_id' not in session:
                return redirect(url_for('login'))
            if request.method == 'POST':
                current = request.form.get('current_password', '')
                new = request.form.get('new_password', '')
                confirm = request.form.get('confirm_password', '')
                with self.db.get_connection() as conn:
                    cursor = conn.cursor()
                    cursor.execute('SELECT * FROM users WHERE id = ?', (session['user_id'],))
                    user = cursor.fetchone()
                    if not user or not check_password_hash(user['password_hash'], current):
                        flash('Current password is incorrect.', 'danger')
                    elif len(new) < 8:
                        flash('New password must be at least 8 characters.', 'danger')
                    elif new != confirm:
                        flash('New passwords do not match.', 'danger')
                    elif new == current:
                        flash('New password must be different from the current one.', 'danger')
                    else:
                        cursor.execute('UPDATE users SET password_hash = ? WHERE id = ?',
                                       (generate_password_hash(new), session['user_id']))
                        if session.get('role') == 'admin':
                            cursor.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('admin_default_pw', '0')")
                        flash('Password changed successfully.', 'success')
                        return redirect(url_for('index'))
            return self._render_template('change_password.html', **self._get_base_context())

        # ========== MAIN APPLICATION ROUTES ==========
        
        @self.app.route('/dashboard')
        def dashboard():
            if 'user_id' not in session:
                return redirect(url_for('login'))
            
            stats = self.log_manager.get_statistics()
            
            # Ensure severity_dist has default severities even if empty
            if not stats.get('severity_dist'):
                stats['severity_dist'] = {
                    'CRITICAL': 0,
                    'HIGH': 0, 
                    'MEDIUM': 0,
                    'LOW': 0,
                    'INFO': 0
                }
            else:
                # Ensure all severity levels exist in the dictionary
                for severity in ['CRITICAL', 'HIGH', 'MEDIUM', 'LOW', 'INFO']:
                    if severity not in stats['severity_dist']:
                        stats['severity_dist'][severity] = 0
            
            # Create charts data with proper defaults
            severity_labels = ['CRITICAL', 'HIGH', 'MEDIUM', 'LOW', 'INFO']
            severity_values = [stats['severity_dist'].get(label, 0) for label in severity_labels]
            
            # Prepare hourly distribution with defaults
            hourly_dist = stats.get('hourly_dist', [])
            if hourly_dist:
                hourly_labels = [str(h[0]).zfill(2) + ':00' for h in hourly_dist]
                hourly_values = [h[1] for h in hourly_dist]
            else:
                # Create empty hourly data
                hourly_labels = [f"{i:02d}:00" for i in range(24)]
                hourly_values = [0] * 24
            
            # Recent logs
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    SELECT id, timestamp, source_name, severity, message 
                    FROM log_entries 
                    ORDER BY timestamp DESC 
                    LIMIT 10
                ''')
                recent_logs = [dict(row) for row in cursor.fetchall()]
            
            # Top sources by threat count
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    SELECT source_name, COUNT(*) as count,
                        SUM(CASE WHEN severity='CRITICAL' THEN 1 ELSE 0 END) as critical_count,
                        SUM(CASE WHEN severity='HIGH' THEN 1 ELSE 0 END) as high_count
                    FROM log_entries 
                    GROUP BY source_name 
                    ORDER BY critical_count DESC, high_count DESC
                    LIMIT 5
                ''')
                top_sources = [dict(row) for row in cursor.fetchall()]
            
            # Get alerts count for the header
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT COUNT(*) FROM alerts WHERE status = 'new'")
                alerts_count = cursor.fetchone()[0]
            
            context = {
                'user': {
                    'username': session.get('username', 'Guest'),
                    'role': session.get('role', 'guest')
                },
                'alerts_count': alerts_count,
                'now': datetime.now(),
                'stats': stats,
                'recent_logs': recent_logs,
                'top_sources': top_sources,
                'has_data': stats.get('total_logs', 0) > 0,
                'severity_labels': json.dumps(severity_labels),
                'severity_values': json.dumps(severity_values),
                'hourly_labels': json.dumps(hourly_labels),
                'hourly_values': json.dumps(hourly_values),
            }
            
            return self._render_template('dashboard.html', **context)

        @self.app.route('/upload', methods=['GET', 'POST'])
        def upload():
            if 'user_id' not in session:
                return redirect(url_for('login'))

            if request.method == 'POST':
                # Support multiple files
                if 'log_files' not in request.files:
                    flash('No files selected. Please choose log files to upload.', 'danger')
                    return redirect(request.url)

                files = request.files.getlist('log_files')
                if not files or all(f.filename == '' for f in files):
                    flash('No files selected. Please choose log files to upload.', 'danger')
                    return redirect(request.url)

                # Get upload parameters (apply to all files)
                log_format = request.form.get('log_format', 'auto').strip()

                success_count = 0
                error_count = 0
                total_entries = 0
                total_ttp_matches = 0
                total_threats = 0
                total_dupes = 0
                errors = []

                try:
                    for file in files:
                        if not file.filename:
                            continue
                        result, error = self._stage_and_ingest(file, log_format)
                        if error:
                            errors.append(f"{file.filename}: {error}")
                            error_count += 1
                            continue
                        success_count += 1
                        total_entries += result['count']
                        total_ttp_matches += result['ttp_matches']
                        total_threats += result.get('critical_count', 0) + result.get('high_count', 0)
                        total_dupes += result.get('duplicates', 0)
                        if result.get('failed'):
                            errors.append(f"{file.filename}: {result['failed']} record(s) could not be stored "
                                          f"(first error: {(result.get('errors') or ['unknown'])[0]})")

                    # Display comprehensive summary
                    if success_count > 0:
                        success_msg = (
                            f"✓ Successfully processed {success_count} file(s) with {total_entries} log entries. "
                            f"Detected {total_ttp_matches} TTP matches and {total_threats} high/critical events"
                            + (f" ({total_dupes} duplicate record(s) skipped)." if total_dupes else ".")
                        )
                        flash(success_msg, 'success')

                    if errors:
                        for error in errors:
                            flash(f"⚠ {error}", 'warning')

                    # Redirect to dashboard
                    return redirect(url_for('dashboard'))

                except Exception as e:
                    flash(f'Upload error: {str(e)}', 'danger')
                    return redirect(request.url)

            context = self._get_base_context()
            return self._render_template('upload.html', **context)

        @self.app.route('/api/upload-multiple', methods=['POST'])
        def api_upload_multiple():
            """API endpoint for batch file upload with progress tracking"""
            if 'user_id' not in session:
                return jsonify({'error': 'Unauthorized'}), 401

            if 'files' not in request.files:
                return jsonify({'error': 'No files provided'}), 400

            files = request.files.getlist('files')
            log_format = request.form.get('log_format', 'auto')

            if not files:
                return jsonify({'error': 'No files selected'}), 400

            results = {
                'processed': 0,
                'failed': 0,
                'total_entries': 0,
                'total_threats': 0,
                'duplicates': 0,
                'files': []
            }

            for file in files:
                if file.filename == '':
                    continue

                file_result = {
                    'filename': file.filename,
                    'status': 'success',
                    'entries': 0,
                    'error': None
                }

                try:
                    result, error = self._stage_and_ingest(file, log_format)
                    if error:
                        file_result['status'] = 'error'
                        file_result['error'] = error
                        results['failed'] += 1
                    else:
                        file_result['entries'] = result['count']
                        file_result['duplicates'] = result.get('duplicates', 0)
                        file_result['failed_records'] = result.get('failed', 0)
                        results['processed'] += 1
                        results['total_entries'] += result['count']
                        results['duplicates'] += result.get('duplicates', 0)
                        results['total_threats'] += result.get('critical_count', 0) + result.get('high_count', 0)
                except Exception as e:
                    file_result['status'] = 'error'
                    file_result['error'] = str(e)
                    results['failed'] += 1

                results['files'].append(file_result)

            return jsonify(results)
        # ========== SIEM INGESTION API (API-key authenticated, no browser session) ==========

        @self.app.route('/healthz')
        def healthz():
            """Unauthenticated liveness/readiness probe (no data returned)."""
            try:
                with self.db.get_connection() as conn:
                    conn.execute('SELECT 1').fetchone()
                watcher_ok = bool(self.file_watcher and self.file_watcher._observer
                                  and self.file_watcher._observer.is_alive())
                return jsonify({'status': 'ok', 'database': 'ok', 'watcher': 'ok' if watcher_ok else 'down'})
            except Exception as e:
                return jsonify({'status': 'error', 'error': type(e).__name__}), 503

        def _ingest_authorized() -> Optional[Any]:
            """None when the request carries a valid key, else an error response."""
            keys = cfg.ingest_api_keys
            if not keys:
                return jsonify({'error': 'SIEM ingestion is disabled: set INGEST_API_KEYS'}), 503
            supplied = request.headers.get('X-API-Key', '')
            auth = request.headers.get('Authorization', '')
            if not supplied and auth.lower().startswith('bearer '):
                supplied = auth[7:].strip()
            if not supplied or not any(hmac.compare_digest(supplied, k) for k in keys):
                return jsonify({'error': 'Invalid or missing API key'}), 401
            return None

        @self.app.route('/api/ingest/<fmt>', methods=['POST'])
        def api_ingest(fmt):
            """Push events from Wazuh / QRadar / ELK / Sentinel (or `auto`, `leef`, `cef`, `json`).

            Body: JSON object, JSON array, NDJSON, Elasticsearch hits, or LEEF/CEF lines.
            Response always accounts for every record: received = stored + duplicates + failed.
            """
            denied = _ingest_authorized()
            if denied is not None:
                return denied
            fmt = fmt.lower()
            if fmt not in (*siem.SUPPORTED, 'auto', 'leef', 'cef', 'json'):
                return jsonify({'error': f'Unsupported format "{fmt}"',
                                'supported': [*siem.SUPPORTED, 'auto', 'leef', 'cef', 'json']}), 400
            body = request.get_data(cache=False, as_text=True)
            if not body.strip():
                return jsonify({'error': 'Empty request body'}), 400
            source = request.headers.get('X-Source-Name') or f'{fmt}-push'
            source = re.sub(r'[^A-Za-z0-9_.:-]', '_', source)[:64]
            result = self.log_manager.ingest_siem(body, None if fmt in ('auto', 'json') else fmt, source)
            if not result.get('success'):
                return jsonify(result), 500
            result.pop('count', None)
            return jsonify(result), 200

        @self.app.route('/api/ingest/stats')
        def api_ingest_stats():
            """Ingestion counters + database-side alert-integrity proof (session or API key)."""
            if 'user_id' not in session:
                denied = _ingest_authorized()
                if denied is not None:
                    return denied
            return jsonify({
                'ingest': self.log_manager.ingestor.stats.snapshot(),
                'integrity': integrity_report(self.db),
                'watcher': self.file_watcher.status() if self.file_watcher else None,
                'siem_formats': [*siem.SUPPORTED, 'auto', 'leef', 'cef', 'json'],
            })

        @self.app.route('/logs')
        def logs():
            if 'user_id' not in session:
                return redirect(url_for('login'))
            
            # Get search parameters with defaults
            search_params = {
                'search_query': request.args.get('search', '').strip(),
                'severity': request.args.get('severity', 'all'),
                'source': request.args.get('source', '').strip(),
                'source_ip': request.args.get('source_ip', '').strip(),
                'user': request.args.get('user', '').strip(),
                'event_type': request.args.get('event_type', '').strip(),
                'date_from': request.args.get('date_from', ''),
                'date_to': request.args.get('date_to', ''),
                'page': int(request.args.get('page', 1)),
                'per_page': int(request.args.get('per_page', 50))
            }
            
            # Get logs with search
            logs_list, total = self.log_manager.search_logs(search_params)
            
            # Get unique values for dropdowns
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                
                # Get unique sources
                cursor.execute("SELECT DISTINCT source_name FROM log_entries WHERE source_name IS NOT NULL ORDER BY source_name")
                unique_sources = [row['source_name'] for row in cursor.fetchall()]
                
                # Get unique source IPs
                cursor.execute("SELECT DISTINCT source_ip FROM log_entries WHERE source_ip IS NOT NULL AND source_ip != '' ORDER BY source_ip")
                unique_source_ips = [row['source_ip'] for row in cursor.fetchall()]
                
                # Get unique users
                cursor.execute("SELECT DISTINCT user FROM log_entries WHERE user IS NOT NULL AND user != '' ORDER BY user")
                unique_users = [row['user'] for row in cursor.fetchall()]
                
                # Get unique event types
                cursor.execute("SELECT DISTINCT event_type FROM log_entries WHERE event_type IS NOT NULL AND event_type != '' ORDER BY event_type")
                unique_event_types = [row['event_type'] for row in cursor.fetchall()]
                
                # Get unique tags
                cursor.execute("SELECT tags FROM log_entries WHERE tags IS NOT NULL AND tags != ''")
                all_tags = set()
                for row in cursor.fetchall():
                    if row['tags']:
                        tags_list = row['tags'].split(',')
                        all_tags.update(tags_list)
                unique_tags = sorted(all_tags)
            
            # Calculate pagination
            total_pages = max(1, (total + search_params['per_page'] - 1) // search_params['per_page'])
            search_params['page'] = min(search_params['page'], total_pages)
            
            context = self._get_base_context()
            context.update({
                'logs': logs_list,
                'search_params': search_params,
                'total': total,
                'total_pages': total_pages,
                'current_page': search_params['page'],
                'per_page_options': [10, 25, 50, 100, 200],
                'unique_sources': unique_sources[:50],  # Limit for dropdown
                'unique_source_ips': unique_source_ips[:50],
                'unique_users': unique_users[:50],
                'unique_event_types': unique_event_types[:50],
                'unique_tags': unique_tags[:50],
                'severity_levels': ['CRITICAL', 'HIGH', 'MEDIUM', 'LOW', 'INFO'],
                'export_formats': ['csv', 'json', 'pdf']
            })
            
            return self._render_template('logs.html', **context)
        
        @self.app.route('/api/logs/<int:log_id>')
        def api_get_log(log_id):
            """Get detailed information about a specific log entry."""
            if 'user_id' not in session:
                return jsonify({'error': 'Unauthorized'}), 401
            
            try:
                with self.db.get_connection() as conn:
                    cursor = conn.cursor()
                    cursor.execute('SELECT * FROM log_entries WHERE id = ?', (log_id,))
                    log = cursor.fetchone()
                    
                    if log:
                        log_dict = dict(log)
                        # Parse tags
                        if log_dict['tags']:
                            log_dict['tags_list'] = [t.strip() for t in log_dict['tags'].split(',') if t.strip()]
                        else:
                            log_dict['tags_list'] = []
                        
                        # Get related logs (same source IP within 1 hour)
                        cursor.execute('''
                            SELECT id, timestamp, severity, message, ttp_match 
                            FROM log_entries 
                            WHERE source_ip = ? 
                            AND timestamp BETWEEN datetime(?, '-1 hour') AND datetime(?, '+1 hour')
                            AND id != ?
                            ORDER BY timestamp DESC
                            LIMIT 10
                        ''', (log_dict['source_ip'], log_dict['timestamp'], log_dict['timestamp'], log_id))
                        
                        related_logs = [dict(row) for row in cursor.fetchall()]
                        log_dict['related_logs'] = related_logs
                        
                        return jsonify(log_dict)
                    else:
                        return jsonify({'error': 'Log not found'}), 404
            except Exception as e:
                return jsonify({'error': str(e)}), 500

        @self.app.route('/api/logs/export', methods=['POST'])
        def api_export_logs():
            """Export logs in various formats."""
            if 'user_id' not in session:
                return jsonify({'error': 'Unauthorized'}), 401
            
            try:
                data = request.get_json(silent=True) or {}
                format_type = data.get('format', 'csv')
                search_params = data.get('search_params', {})
                raw_ids = data.get('log_ids', [])
                log_ids = [int(log_id) for log_id in raw_ids if str(log_id).strip().isdigit()]
                
                # Get logs based on search params or specific IDs
                if log_ids:
                    with sqlite3.connect(self.db.db_path) as conn:
                        conn.row_factory = sqlite3.Row
                        cursor = conn.cursor()
                        cursor.execute(
                            f"SELECT * FROM log_entries WHERE id IN ({','.join(['?']*len(log_ids))}) ORDER BY timestamp DESC",
                            log_ids
                        )
                        rows = cursor.fetchall()
                        logs_list = [dict(row) for row in rows]
                else:
                    logs_list, total = self.log_manager.search_logs(search_params)
                
                if format_type == 'csv':
                    # Generate CSV
                    output = io.StringIO()
                    writer = csv.writer(output)
                    
                    # Write header
                    writer.writerow(['ID', 'Timestamp', 'Source', 'Severity', 'Message', 
                                'Source IP', 'Destination IP', 'User', 'Event Type', 
                                'TTP Match', 'Tags', 'Anomaly Score'])
                    
                    # Write data
                    for log in logs_list:
                        writer.writerow([
                            log.get('id', ''),
                            log.get('timestamp', ''),
                            log.get('source_name', ''),
                            log.get('severity', ''),
                            log.get('message', ''),
                            log.get('source_ip', ''),
                            log.get('dest_ip', ''),
                            log.get('user', ''),
                            log.get('event_type', ''),
                            log.get('ttp_match', ''),
                            log.get('tags', ''),
                            log.get('anomaly_score', '')
                        ])
                    
                    response = make_response(output.getvalue())
                    response.headers['Content-Disposition'] = f'attachment; filename=logs_export_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv'
                    response.headers['Content-Type'] = 'text/csv'
                    return response
                    
                elif format_type == 'json':
                    # Generate JSON
                    response = make_response(json.dumps(logs_list, indent=2, default=str))
                    response.headers['Content-Disposition'] = f'attachment; filename=logs_export_{datetime.now().strftime("%Y%m%d_%H%M%S")}.json'
                    response.headers['Content-Type'] = 'application/json'
                    return response

                elif format_type == 'pdf':
                    if not HAS_REPORTLAB:
                        return jsonify({'error': 'PDF export requires reportlab dependency'}), 400
                    buffer = io.BytesIO()
                    doc = SimpleDocTemplate(buffer, pagesize=A4)
                    table_data = [['ID', 'Timestamp', 'Source', 'Severity', 'Message', 'Source IP', 'Dest IP', 'User']]
                    for log in logs_list:
                        table_data.append([
                            str(log.get('id', '')),
                            str(log.get('timestamp', '')),
                            str(log.get('source_name', '')),
                            str(log.get('severity', '')),
                            str(log.get('message', ''))[:120],
                            str(log.get('source_ip', '')),
                            str(log.get('dest_ip', '')),
                            str(log.get('user', '')),
                        ])
                    table = Table(table_data, repeatRows=1)
                    table.setStyle(TableStyle([
                        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#2c3e50')),
                        ('TEXTCOLOR', (0,0), (-1,0), colors.whitesmoke),
                        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
                        ('FONTSIZE', (0,0), (-1,0), 9),
                        ('GRID', (0,0), (-1,-1), 0.25, colors.grey),
                        ('VALIGN', (0,0), (-1,-1), 'TOP'),
                        ('FONTSIZE', (0,1), (-1,-1), 8),
                    ]))
                    elements: list = [table]
                    doc.build(elements)
                    buffer.seek(0)
                    response = make_response(buffer.getvalue())
                    response.headers['Content-Disposition'] = f'attachment; filename=logs_export_{datetime.now().strftime("%Y%m%d_%H%M%S")}.pdf'
                    response.headers['Content-Type'] = 'application/pdf'
                    return response
                    
                else:
                    return jsonify({'error': 'Unsupported format'}), 400
                    
            except Exception as e:
                return jsonify({'error': str(e)}), 500

        @self.app.route('/api/logs/bulk-actions', methods=['POST'])
        def api_logs_bulk_actions():
            """Perform bulk actions on logs (delete, tag, etc.)"""
            if 'user_id' not in session:
                return jsonify({'error': 'Unauthorized'}), 401
            
            try:
                data = request.get_json(silent=True) or {}
                action = data.get('action')
                raw_log_ids = data.get('log_ids', [])
                log_ids = [int(log_id) for log_id in raw_log_ids if str(log_id).strip().isdigit()]
                
                if not action or not log_ids:
                    return jsonify({'error': 'Missing action or log IDs'}), 400
                
                with sqlite3.connect(self.db.db_path) as conn:
                    cursor = conn.cursor()
                    
                    if action == 'delete':
                        cursor.execute(f"DELETE FROM log_entries WHERE id IN ({','.join(['?']*len(log_ids))})", log_ids)
                        conn.commit()
                        return jsonify({'status': 'success', 'message': f'Deleted {cursor.rowcount} logs'}), 200
                    
                    elif action == 'add_tags':
                        tags_to_add = data.get('tags', '')
                        
                        for log_id in log_ids:
                            cursor.execute("SELECT tags FROM log_entries WHERE id = ?", (log_id,))
                            row = cursor.fetchone()
                            if row:
                                existing_tags = row[0] or ''
                                # Merge and deduplicate tags
                                tag_set = set([t.strip() for t in existing_tags.split(',') if t.strip()])
                                tag_set.update([t.strip() for t in tags_to_add.split(',') if t.strip()])
                                new_tags = ', '.join(sorted(tag_set))
                                cursor.execute("UPDATE log_entries SET tags = ? WHERE id = ?", (new_tags, log_id))
                        conn.commit()
                        return jsonify({'status': 'success', 'message': f'Updated tags for {len(log_ids)} logs'}), 200
                    
                    else:
                        return jsonify({'error': 'Invalid action'}), 400
            except Exception as e:
                return jsonify({'error': str(e)}), 500

        @self.app.route('/threats')
        def threats():
            if 'user_id' not in session:
                return redirect(url_for('login'))
            
            context = self._get_base_context()
            return self._render_template('threats.html', **context)
        
        # ========== THREAT API ENDPOINTS ==========
        
        @self.app.route('/api/threats/summary')
        def api_threats_summary():
            if 'user_id' not in session:
                return jsonify({'error': 'Unauthorized'}), 401
            
            try:
                with self.db.get_connection() as conn:
                    cursor = conn.cursor()
                    
                    # Get active threats (last 24 hours)
                    cursor.execute('''
                        SELECT COUNT(*) as count
                        FROM log_entries
                        WHERE timestamp > datetime('now', '-24 hours')
                        AND severity IN ('CRITICAL', 'HIGH')
                    ''')
                    active_threats = cursor.fetchone()[0] or 0
                    
                    # Get critical events
                    cursor.execute('''
                        SELECT COUNT(*) as count
                        FROM log_entries
                        WHERE severity = 'CRITICAL'
                        AND timestamp > datetime('now', lookback_mod())
                    ''')
                    critical_events = cursor.fetchone()[0] or 0
                    
                    # Get unique TTPs
                    cursor.execute('''
                        SELECT COUNT(DISTINCT ttp_match) as count
                        FROM log_entries
                        WHERE ttp_match IS NOT NULL
                        AND ttp_match != ''
                    ''')
                    unique_ttps = cursor.fetchone()[0] or 0
                    
                    # Get top source IP
                    cursor.execute('''
                        SELECT source_ip, COUNT(*) as count
                        FROM log_entries
                        WHERE severity IN ('CRITICAL', 'HIGH')
                        AND source_ip IS NOT NULL
                        GROUP BY source_ip
                        ORDER BY count DESC
                        LIMIT 1
                    ''')
                    top_source = cursor.fetchone()
                    top_source_ip = top_source['source_ip'] if top_source else '-'
                    
                    # Get severity distribution
                    cursor.execute('''
                        SELECT severity, COUNT(*) as count
                        FROM log_entries
                        WHERE timestamp > datetime('now', lookback_mod())
                        GROUP BY severity
                    ''')
                    severity_rows = cursor.fetchall()
                    severity_data = {row['severity'].lower(): row['count'] for row in severity_rows}
                    
                    # Get total threats
                    cursor.execute('''
                        SELECT COUNT(*) as count
                        FROM log_entries
                        WHERE severity IN ('CRITICAL', 'HIGH', 'MEDIUM')
                    ''')
                    total_threats = cursor.fetchone()[0] or 0
                    
                    # Get unique sources
                    cursor.execute('''
                        SELECT COUNT(DISTINCT source_ip) as count
                        FROM log_entries
                        WHERE source_ip IS NOT NULL
                        AND severity IN ('CRITICAL', 'HIGH')
                    ''')
                    unique_sources = cursor.fetchone()[0] or 0
                    
                    # Get affected users
                    cursor.execute('''
                        SELECT COUNT(DISTINCT user) as count
                        FROM log_entries
                        WHERE user IS NOT NULL
                        AND severity IN ('CRITICAL', 'HIGH')
                    ''')
                    affected_users = cursor.fetchone()[0] or 0
                    
                    return jsonify({
                        'success': True,
                        'active_threats': active_threats,
                        'critical_events': critical_events,
                        'unique_ttps': unique_ttps,
                        'top_source_ip': top_source_ip,
                        'severity_distribution': {
                            'critical': severity_data.get('critical', 0),
                            'high': severity_data.get('high', 0),
                            'medium': severity_data.get('medium', 0),
                            'low': severity_data.get('low', 0),
                            'info': severity_data.get('info', 0)
                        },
                        'total_threats': total_threats,
                        'unique_sources': unique_sources,
                        'affected_users': affected_users,
                        'avg_severity': 'HIGH' if critical_events > 0 else ('MEDIUM' if active_threats > 0 else 'LOW')
                    })
                    
            except Exception as e:
                return jsonify({'error': str(e)}), 500
        
        @self.app.route('/api/threats/recent')
        def api_threats_recent():
            if 'user_id' not in session:
                return jsonify({'error': 'Unauthorized'}), 401
            
            try:
                with self.db.get_connection() as conn:
                    cursor = conn.cursor()
                    cursor.execute('''
                        SELECT timestamp, severity, message, source_ip, source_name, ttp_match,
                               technique_id, tactic, kill_chain
                        FROM log_entries
                        WHERE severity IN ('CRITICAL', 'HIGH', 'MEDIUM')
                        ORDER BY timestamp DESC
                        LIMIT 50
                    ''')
                    
                    threats = [dict(row) for row in cursor.fetchall()]
                    return jsonify(threats)
                    
            except Exception as e:
                return jsonify({'error': str(e)}), 500
        
        @self.app.route('/api/threats/ttp-detections')
        def api_threats_ttp_detections():
            if 'user_id' not in session:
                return jsonify({'error': 'Unauthorized'}), 401
            
            try:
                with self.db.get_connection() as conn:
                    cursor = conn.cursor()
                    cursor.execute('''
                        SELECT ttp_match, COUNT(*) as count,
                               MAX(severity) as severity,
                               MIN(timestamp) as first_seen,
                               MAX(timestamp) as last_seen,
                               GROUP_CONCAT(DISTINCT source_ip) as source_ips,
                               MAX(technique_id) as technique_id,
                               MAX(tactic) as tactic,
                               MAX(kill_chain) as kill_chain
                        FROM log_entries
                        WHERE ttp_match IS NOT NULL AND ttp_match != ''
                        GROUP BY ttp_match
                        ORDER BY count DESC
                    ''')
                    
                    ttps = []
                    for row in cursor.fetchall():
                        ttp_match = row['ttp_match']
                        ttp_parts = ttp_match.split(':', 1)
                        ttps.append({
                            'id': ttp_parts[0] if len(ttp_parts) > 0 else 'Unknown',
                            'name': ttp_parts[1] if len(ttp_parts) > 1 else ttp_match,
                            'description': f"MITRE ATT&CK Technique {ttp_parts[0]}" if ttp_parts[0] else 'Unknown technique',
                            'count': row['count'],
                            'severity': row['severity'],
                            'first_seen': row['first_seen'],
                            'last_seen': row['last_seen'],
                            'source_ips': row['source_ips'],
                            'technique_id': row['technique_id'],
                            'tactic': row['tactic'],
                            'kill_chain': row['kill_chain'],
                        })

                    return jsonify(ttps)
                    
            except Exception as e:
                return jsonify({'error': str(e)}), 500
        
        @self.app.route('/api/threats/timeline')
        def api_threats_timeline():
            if 'user_id' not in session:
                return jsonify({'error': 'Unauthorized'}), 401
            
            try:
                with self.db.get_connection() as conn:
                    cursor = conn.cursor()
                    cursor.execute('''
                        SELECT strftime('%Y-%m-%d', timestamp) as date,
                               COUNT(*) as count
                        FROM log_entries
                        WHERE timestamp > datetime('now', lookback_mod())
                        AND severity IN ('CRITICAL', 'HIGH', 'MEDIUM')
                        GROUP BY date
                        ORDER BY date
                    ''')
                    
                    timeline = [dict(row) for row in cursor.fetchall()]
                    return jsonify(timeline)
                    
            except Exception as e:
                return jsonify({'error': str(e)}), 500
        
        @self.app.route('/api/threats/intelligence')
        def api_threats_intelligence():
            if 'user_id' not in session:
                return jsonify({'error': 'Unauthorized'}), 401
            
            try:
                with self.db.get_connection() as conn:
                    cursor = conn.cursor()
                    cursor.execute('''
                        SELECT DISTINCT source_ip, COUNT(*) as count, MAX(severity) as max_severity
                        FROM log_entries
                        WHERE source_ip IS NOT NULL
                        AND severity IN ('CRITICAL', 'HIGH')
                        GROUP BY source_ip
                        ORDER BY count DESC
                        LIMIT 5
                    ''')
                    
                    top_threats = cursor.fetchall()
                    intelligence = []
                    
                    for threat in top_threats:
                        intelligence.append({
                            'title': f'Threat Actor: {threat["source_ip"]}',
                            'description': f'Detected {threat["count"]} high severity events from this IP',
                            'source': 'Internal Detection',
                            'date': datetime.now().strftime('%Y-%m-%d'),
                            'severity': threat['max_severity']
                        })
                    
                    # Add MITRE ATT&CK intelligence
                    cursor.execute('''
                        SELECT ttp_match, COUNT(*) as count
                        FROM log_entries
                        WHERE ttp_match IS NOT NULL
                        GROUP BY ttp_match
                        ORDER BY count DESC
                        LIMIT 3
                    ''')
                    
                    top_ttps = cursor.fetchall()
                    for ttp in top_ttps:
                        intelligence.append({
                            'title': f'Active TTP: {ttp["ttp_match"]}',
                            'description': f'Detected {ttp["count"]} times in your environment',
                            'source': 'MITRE ATT&CK',
                            'date': datetime.now().strftime('%Y-%m-%d'),
                            'severity': 'HIGH'
                        })
                    
                    return jsonify(intelligence)
                    
            except Exception as e:
                return jsonify({'error': str(e)}), 500
        
        @self.app.route('/api/threats/hunt', methods=['POST'])
        def api_threats_hunt():
            if 'user_id' not in session:
                return jsonify({'error': 'Unauthorized'}), 401
            
            try:
                found_threats = 0
                
                with self.db.get_connection() as conn:
                    cursor = conn.cursor()
                    
                    # Hunt for brute force patterns
                    cursor.execute('''
                        SELECT source_ip, COUNT(*) as attempts
                        FROM log_entries
                        WHERE (message LIKE '%failed%login%'
                           OR message LIKE '%authentication%failed%'
                           OR message LIKE '%invalid%password%')
                        AND source_ip IS NOT NULL
                        GROUP BY source_ip
                        HAVING attempts > 5
                    ''')
                    brute_force = cursor.fetchall()
                    found_threats += len(brute_force)
                    
                    # Hunt for port scanning
                    cursor.execute('''
                        SELECT source_ip, COUNT(DISTINCT dest_ip) as targets
                        FROM log_entries
                        WHERE source_ip IS NOT NULL AND dest_ip IS NOT NULL
                        GROUP BY source_ip
                        HAVING targets > 10
                    ''')
                    port_scans = cursor.fetchall()
                    found_threats += len(port_scans)
                    
                    # Create alerts for found threats
                    if found_threats > 0:
                        cursor.execute('''
                            INSERT INTO alerts (title, description, severity, threat_type)
                            VALUES (?, ?, ?, ?)
                        ''', (
                            f'Threat Hunt Results',
                            f'Found {found_threats} potential threats during automated hunt',
                            'HIGH',
                            'THREAT_HUNTING'
                        ))
                
                return jsonify({
                    'success': True,
                    'found': found_threats,
                    'message': f'Threat hunt completed: {found_threats} threats found'
                })
                
            except Exception as e:
                return jsonify({'error': str(e)}), 500
        
        @self.app.route('/api/threats/export')
        def api_threats_export():
            if 'user_id' not in session:
                return jsonify({'error': 'Unauthorized'}), 401
            
            try:
                format_type = request.args.get('format', 'csv')
                
                if format_type == 'pdf' and HAS_REPORTLAB:
                    # Generate PDF threat report
                    return self.log_manager.generate_threat_pdf_report()
                else:
                    # Default to CSV export
                    output = io.StringIO()
                    writer = csv.writer(output)
                    
                    # Write header
                    writer.writerow(['Threat Report', datetime.now().strftime('%Y-%m-%d %H:%M:%S')])
                    writer.writerow([])
                    writer.writerow(['Timestamp', 'Severity', 'Source IP', 'TTP Match', 'Message'])
                    
                    # Write data
                    with self.db.get_connection() as conn:
                        cursor = conn.cursor()
                        cursor.execute('''
                            SELECT timestamp, severity, source_ip, ttp_match, message
                            FROM log_entries
                            WHERE severity IN ('CRITICAL', 'HIGH')
                            ORDER BY timestamp DESC
                        ''')
                        
                        for row in cursor.fetchall():
                            writer.writerow([
                                row['timestamp'],
                                row['severity'],
                                row['source_ip'] or '',
                                row['ttp_match'] or '',
                                row['message'][:100]
                            ])
                    
                    response = make_response(output.getvalue())
                    response.headers['Content-Disposition'] = f'attachment; filename=threat_report_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv'
                    response.headers['Content-Type'] = 'text/csv'
                    return response
                    
            except Exception as e:
                return jsonify({'error': str(e)}), 500
        
        @self.app.route('/api/threats/report', methods=['POST'])
        def api_threats_generate_report():
            if 'user_id' not in session:
                return jsonify({'error': 'Unauthorized'}), 401
            
            try:
                report_id = f"THREAT_REPORT_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
                
                with self.db.get_connection() as conn:
                    cursor = conn.cursor()
                    cursor.execute('''
                        INSERT INTO reports (report_id, report_type, generated_by, status)
                        VALUES (?, ?, ?, ?)
                    ''', (report_id, 'threat', session.get('username'), 'generated'))
                
                return jsonify({
                    'success': True,
                    'report_id': report_id,
                    'message': 'Threat report generation started'
                })
                
            except Exception as e:
                return jsonify({'error': str(e)}), 500
        
        @self.app.route('/api/threats/isolate', methods=['POST'])
        def api_threats_isolate():
            if 'user_id' not in session:
                return jsonify({'error': 'Unauthorized'}), 401
            
            try:
                data = request.get_json()
                source_ip = data.get('source_ip')
                
                if not source_ip:
                    return jsonify({'error': 'Source IP required'}), 400
                
                with self.db.get_connection() as conn:
                    cursor = conn.cursor()
                    
                    # Create isolation rule
                    cursor.execute('''
                        INSERT INTO custom_rules (name, description, rule_type, field, pattern, severity, tags)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                    ''', (
                        f'Isolate {source_ip}',
                        f'Auto-generated isolation rule for malicious IP {source_ip}',
                        'signature',
                        'source_ip',
                        f'^{source_ip}$',
                        'CRITICAL',
                        'isolation,blocked,threat'
                    ))
                    
                    # Create alert
                    cursor.execute('''
                        INSERT INTO alerts (title, description, severity, source_ips, threat_type)
                        VALUES (?, ?, ?, ?, ?)
                    ''', (
                        f'IP Isolation: {source_ip}',
                        f'Source IP {source_ip} has been isolated due to threat activity',
                        'HIGH',
                        source_ip,
                        'THREAT_ISOLATION'
                    ))
                
                return jsonify({
                    'success': True,
                    'message': f'Source IP {source_ip} has been isolated'
                })
                
            except Exception as e:
                return jsonify({'error': str(e)}), 500
        
        @self.app.route('/api/threats/clear', methods=['POST'])
        def api_threats_clear():
            if 'user_id' not in session:
                return jsonify({'error': 'Unauthorized'}), 401
            
            try:
                with self.db.get_connection() as conn:
                    cursor = conn.cursor()
                    
                    # Clear resolved alerts
                    cursor.execute('DELETE FROM alerts WHERE status = "resolved"')
                    
                    # Update last threat check timestamp
                    cursor.execute('''
                        INSERT OR REPLACE INTO settings (key, value)
                        VALUES ('last_threat_check', ?)
                    ''', (datetime.now().isoformat(),))
                
                return jsonify({
                    'success': True,
                    'message': 'Threat data cleared successfully'
                })
                
            except Exception as e:
                return jsonify({'error': str(e)}), 500
        
        @self.app.route('/api/threats/ttp/<ttp_id>/create-rule', methods=['POST'])
        def api_threats_create_rule_from_ttp(ttp_id):
            if 'user_id' not in session:
                return jsonify({'error': 'Unauthorized'}), 401
            
            try:
                with self.db.get_connection() as conn:
                    cursor = conn.cursor()
                    cursor.execute('''
                        SELECT ttp_match, COUNT(*) as count
                        FROM log_entries
                        WHERE ttp_match LIKE ?
                        GROUP BY ttp_match
                        ORDER BY count DESC
                        LIMIT 1
                    ''', (f'%{ttp_id}%',))
                    
                    ttp_data = cursor.fetchone()
                    
                    if not ttp_data:
                        return jsonify({'error': 'TTP not found'}), 404
                    
                    # Create custom rule from TTP
                    rule_name = f"TTP Detection: {ttp_id}"
                    rule_description = f"Auto-generated rule for MITRE ATT&CK TTP {ttp_id}"
                    pattern = ttp_data['ttp_match'].split(':', 1)[1] if ':' in ttp_data['ttp_match'] else ttp_data['ttp_match']
                    
                    cursor.execute('''
                        INSERT INTO custom_rules (name, description, rule_type, field, pattern, severity, tags)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                    ''', (
                        rule_name,
                        rule_description,
                        'signature',
                        'message',
                        re.escape(pattern),
                        'HIGH',
                        f'mitre,ttp,{ttp_id},auto-generated'
                    ))
                
                return jsonify({
                    'success': True,
                    'message': f'Custom rule created for TTP {ttp_id}'
                })
                
            except Exception as e:
                return jsonify({'error': str(e)}), 500

        @self.app.route('/playbooks')
        def playbooks():
            if 'user_id' not in session:
                return redirect(url_for('login'))
            context = self._get_base_context()
            context.update({'playbooks': playbook_store.PLAYBOOKS})
            return self._render_template('playbooks.html', **context)
        
        @self.app.route('/view_rules')
        def view_rules():
            """Display all loaded playbook rules with statistics."""
            if 'user_id' not in session:
                return redirect(url_for('login'))
            
            # Check if viewing specific playbook
            playbook_type = request.args.get('playbook')
            
            if playbook_type and playbook_type in self.playbooks_by_type:
                # Show specific playbook editor
                playbook = self.playbooks_by_type[playbook_type]
                context = self._get_base_context()
                context.update({
                    'playbook_type': playbook_type,
                    'playbook': playbook,
                    'playbook_json': json.dumps(playbook, indent=2)
                })
                return self._render_template('edit_playbook.html', **context)
            
            # Get playbook statistics - showing ACTIVE playbooks only
            active_types = getattr(self, 'active_playbook_types', ['all'])
            playbook_stats = []
            
            for ptype, playbook in self.playbooks_by_type.items():
                # Only show if 'all' or if this type is in active list
                if 'all' not in active_types and ptype not in active_types:
                    continue
                    
                stats = {
                    'type': ptype,
                    'name': playbook['name'],
                    'description': playbook['description'],
                    'rule_count': playbook['rule_count'],
                    'log_type': playbook['log_type'],
                    'severity_breakdown': {
                        'Critical': sum(1 for r in playbook['rules'] if r.get('severity') == 'Critical'),
                        'High': sum(1 for r in playbook['rules'] if r.get('severity') == 'High'),
                        'Medium': sum(1 for r in playbook['rules'] if r.get('severity') == 'Medium'),
                        'Low': sum(1 for r in playbook['rules'] if r.get('severity') == 'Low')
                    },
                    'enabled_count': sum(1 for r in playbook['rules'] if r.get('enabled', True))
                }
                playbook_stats.append(stats)
            
            context = self._get_base_context()
            context.update({
                'playbook_stats': playbook_stats,
                'total_rules': len(self.log_manager.playbook_rules),
                'total_playbooks': len(playbook_stats),
                'active_playbook_types': active_types,
                'playbooks_by_type': self.playbooks_by_type,
                'active_playbook_type': getattr(self, 'active_playbook_type', 'all')
            })
            return self._render_template('view_rules.html', **context)

        @self.app.route('/api/playbooks/active', methods=['GET', 'POST'])
        def api_active_playbook():
            """Get or set the active playbook scope for real-time monitoring."""
            if 'user_id' not in session:
                return jsonify({'error': 'Unauthorized'}), 401

            # Only admins can change the active scope; everyone can read it
            is_admin = False
            try:
                with self.db.get_connection() as conn:
                    cursor = conn.cursor()
                    cursor.execute('SELECT role FROM users WHERE id = ?', (session['user_id'],))
                    row = cursor.fetchone()
                    is_admin = row and row['role'] == 'admin'
            except Exception:
                is_admin = False

            if request.method == 'GET':
                available = ['all'] + sorted(self.playbooks_by_type.keys())
                return jsonify({
                    'success': True,
                    'active_playbook_type': getattr(self, 'active_playbook_type', 'all'),
                    'active_playbook_types': getattr(self, 'active_playbook_types', ['all']),
                    'available_types': available,
                    'active_rules': len(self.log_manager.playbook_rules),
                    'playbooks': {k: {'rule_count': len(v.get('rules', []))} for k, v in self.playbooks_by_type.items()}
                })

            # POST branch: update selection (admin only)
            if not is_admin:
                return jsonify({'error': 'Admin access required'}), 403

            try:
                data = request.get_json(silent=True) or {}
                requested_type = data.get('playbook_type', 'all')
                result = self._apply_playbook_selection(requested_type)
                result['success'] = True
                return jsonify(result)
            except ValueError as ve:
                return jsonify({'error': str(ve)}), 400
            except Exception as e:
                return jsonify({'error': str(e)}), 500

        @self.app.route('/api/playbooks/package', methods=['GET', 'POST'])
        def api_playbook_package():
            """Generate a plug-and-play ZIP for selected playbook types with logs and summary."""
            if 'user_id' not in session:
                return jsonify({'error': 'Unauthorized'}), 401

            try:
                # Handle both GET and POST (POST for multiple selections)
                if request.method == 'POST':
                    data = request.get_json() or {}
                    selected_types = data.get('selected_types', [])
                    if isinstance(selected_types, str):
                        selected_types = [selected_types]
                    selected_types = [t.lower() for t in selected_types if t]
                else:
                    requested_type = request.args.get('type', getattr(self, 'active_playbook_type', 'all'))
                    selected_types = [requested_type.lower()] if requested_type else ['all']

                # Validate selected types
                for ptype in selected_types:
                    if ptype != 'all' and ptype not in self.playbooks_by_type:
                        return jsonify({'error': f'Invalid playbook type: {ptype}'}), 400

                # Build combined playbook payload
                if 'all' in selected_types or len(selected_types) == len(self.playbooks_by_type):
                    playbook_payload = {'playbooks': self.playbooks_by_type, 'rules': self.all_playbook_rules}
                    package_type = 'all'
                else:
                    selected_playbooks = {k: v for k, v in self.playbooks_by_type.items() if k in selected_types}
                    combined_rules = []
                    for pb_type in selected_types:
                        if pb_type in self.playbooks_by_type:
                            combined_rules.extend(self.playbooks_by_type[pb_type].get('rules', []))
                    playbook_payload = {'playbooks': selected_playbooks, 'rules': combined_rules}
                    package_type = '+'.join(sorted(selected_types))

                logs = self._collect_logs_for_playbook('+'.join(selected_types))
                summary = self._summarize_logs(logs, package_type)
                bundle = self._build_playbook_package(package_type, playbook_payload, logs, summary, selected_types)

                filename = f"plug_and_play_{package_type}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.zip"
                return send_file(bundle, mimetype='application/zip', as_attachment=True, download_name=filename)

            except Exception as e:
                return jsonify({'error': str(e)}), 500

        @self.app.route('/api/playbooks/logs', methods=['GET'])
        def api_playbook_logs():
            """Download logs CSV filtered by the selected playbook type (or all)."""
            if 'user_id' not in session:
                return jsonify({'error': 'Unauthorized'}), 401

            requested_type = request.args.get('type', getattr(self, 'active_playbook_type', 'all'))
            requested_type = (requested_type or 'all').lower()
            if requested_type != 'all' and requested_type not in self.playbooks_by_type:
                return jsonify({'error': 'Invalid playbook type'}), 400

            logs = self._collect_logs_for_playbook(requested_type)

            output = io.StringIO()
            writer = csv.writer(output)
            writer.writerow(['ID', 'Timestamp', 'Source', 'Severity', 'Message', 'Source IP', 'Destination IP', 'User', 'Event Type', 'TTP Match'])
            for log in logs:
                writer.writerow([
                    log.get('id', ''),
                    log.get('timestamp', ''),
                    log.get('source_name', ''),
                    log.get('severity', ''),
                    (log.get('message', '') or '')[:500],
                    log.get('source_ip', ''),
                    log.get('dest_ip', ''),
                    log.get('user', ''),
                    log.get('event_type', ''),
                    log.get('ttp_match', '')
                ])

            response = make_response(output.getvalue())
            response.headers['Content-Disposition'] = f"attachment; filename=logs_{requested_type}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
            response.headers['Content-Type'] = 'text/csv'
            return response

        @self.app.route('/runbooks/<pb_id>')
        def runbook(pb_id: str):
            if 'user_id' not in session:
                return redirect(url_for('login'))
            pb = next((p for p in playbook_store.PLAYBOOKS if p['id'] == pb_id), None)
            rb = playbook_store.RUNBOOKS.get(pb_id)
            if not pb or not rb:
                flash('Runbook not found', 'danger')
                return redirect(url_for('playbooks'))
            context = self._get_base_context()
            context.update({'playbook': pb, 'runbook': rb})
            return self._render_template('runbook.html', **context)
        
        @self.app.route('/alerts')
        def alerts():
            if 'user_id' not in session:
                return redirect(url_for('login'))
            
            alerts_list = self.log_manager.get_alerts()
            
            context = self._get_base_context()
            context.update({
                'alerts': alerts_list,
            })

            return self._render_template('alerts.html', **context)

        @self.app.route('/incidents')
        def incidents():
            if 'user_id' not in session:
                return redirect(url_for('login'))
            status = request.args.get('status', 'all')
            rows = self.log_manager.db.get_incidents(status=status)
            incidents_list = [self._incident_row_to_view(r) for r in rows]
            context = self._get_base_context()
            context.update({
                'incidents': incidents_list,
                'status_filter': status,
                'intel_summary': self.log_manager.threat_intel.summary(),
            })
            return self._render_template('incidents.html', **context)

        @self.app.route('/incidents/run', methods=['POST'])
        def incidents_run():
            if 'user_id' not in session:
                return redirect(url_for('login'))
            try:
                result = self.log_manager.run_correlation()
                flash(f"Correlation complete: {result['found']} incident(s) matched, "
                      f"{result['new']} new.", 'success')
            except Exception as e:
                flash(f'Correlation failed: {e}', 'danger')
            return redirect(url_for('incidents'))

        @self.app.route('/incidents/<int:incident_id>')
        def incident_detail(incident_id):
            if 'user_id' not in session:
                return redirect(url_for('login'))
            row = self.log_manager.db.get_incident(incident_id)
            if not row:
                flash('Incident not found', 'danger')
                return redirect(url_for('incidents'))
            inc = self._incident_row_to_view(row)
            events = self.log_manager.db.get_log_entries_by_ids(inc['log_entry_ids'])
            context = self._get_base_context()
            context.update({'incident': inc, 'events': events})
            return self._render_template('incident_detail.html', **context)

        @self.app.route('/incidents/<int:incident_id>/status', methods=['POST'])
        def incident_status(incident_id):
            if 'user_id' not in session:
                return redirect(url_for('login'))
            status = request.form.get('status', 'open')
            if status in ('open', 'investigating', 'resolved', 'false_positive'):
                self.log_manager.db.update_incident_status(incident_id, status)
                flash(f'Incident marked "{status.replace("_", " ")}".', 'success')
            return redirect(url_for('incident_detail', incident_id=incident_id))

        @self.app.route('/reports')
        def reports():
            if 'user_id' not in session:
                return redirect(url_for('login'))
            
            report_type = request.args.get('type', 'html')
            
            if report_type == 'csv':
                # Generate CSV report
                csv_content = self.log_manager.generate_report('csv')
                return Response(
                    csv_content,
                    mimetype='text/csv',
                    headers={'Content-Disposition': f'attachment;filename=report_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv'}
                )
            
            elif report_type == 'pdf':
                # Generate PDF report
                pdf_content = self.log_manager.generate_report('pdf')
                if isinstance(pdf_content, bytes):
                    return Response(
                        pdf_content,
                        mimetype='application/pdf',
                        headers={'Content-Disposition': f'attachment;filename=report_{datetime.now().strftime("%Y%m%d_%H%M%S")}.pdf'}
                    )
                else:
                    flash(f'PDF Generation Error: {pdf_content}', 'danger')

            # The dashboard itself is rendered client-side from /api/reports/summary.
            context = self._get_base_context()
            context.update({'ranges': list(reporting.RANGES.keys()),
                            'default_range': request.args.get('range', '7d')})
            return self._render_template('reports.html', **context)

        @self.app.route('/api/reports/summary')
        def api_reports_summary():
            if 'user_id' not in session:
                return jsonify({'error': 'Unauthorized'}), 401
            try:
                data = reporting.build_summary(self.db, request.args.get('range', '7d'))
            except Exception as e:  # never leak internals to the browser
                print(f"[Reports] summary failed: {type(e).__name__}: {e}")
                return jsonify({'error': 'Could not build the report'}), 500
            resp = jsonify(data)
            if request.args.get('download'):
                resp.headers['Content-Disposition'] = (
                    f'attachment; filename=security_summary_{data["range"]}_{datetime.now().strftime("%Y%m%d_%H%M%S")}.json')
            return resp
        
        @self.app.route('/api/stats')
        def api_stats():
            if 'user_id' not in session:
                return jsonify({'error': 'Unauthorized'}), 401
            
            stats = self.log_manager.get_statistics()
            return jsonify(stats)
        
        @self.app.route('/api/logs/recent')
        def api_recent_logs():
            if 'user_id' not in session:
                return jsonify({'error': 'Unauthorized'}), 401
            
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    SELECT timestamp, source_name, severity, message 
                    FROM log_entries 
                    ORDER BY timestamp DESC 
                    LIMIT 20
                ''')
                
                logs = [{
                    'timestamp': row['timestamp'],
                    'source': row['source_name'],
                    'severity': row['severity'],
                    'message': row['message'][:100]
                } for row in cursor.fetchall()]
            
            return jsonify(logs)

        @self.app.route('/rules', methods=['GET', 'POST'])
        def custom_rules():
            if 'user_id' not in session:
                return redirect(url_for('login'))
            
            if request.method == 'POST':
                # Get JSON rule from textarea
                json_rule = request.form.get('json_rule', '').strip()
                
                if not json_rule:
                    flash('JSON rule cannot be empty.', 'danger')
                else:
                    try:
                        # Parse JSON
                        rule_data = json.loads(json_rule)
                        
                        # Validate required fields
                        name = rule_data.get('name')
                        pattern = rule_data.get('pattern')
                        
                        if not name or not pattern:
                            flash('JSON must include "name" and "pattern" fields.', 'danger')
                        elif len(name) < 3:
                            flash('Rule name must be at least 3 characters long.', 'danger')
                        elif len(pattern) < 2:
                            flash('Pattern must be at least 2 characters long.', 'danger')
                        else:
                            # Validate regex pattern
                            try:
                                re.compile(pattern)
                            except re.error as e:
                                flash(f'Invalid regex pattern: {e}', 'danger')
                                context = self._get_base_context()
                                context.update({
                                    'rules': self.log_manager.get_custom_rules(include_disabled=True)
                                })
                                return self._render_template('rules.html', **context)
                            
                            # Extract optional fields with defaults
                            description = rule_data.get('description', '')
                            rule_type = rule_data.get('rule_type', 'signature')
                            field = rule_data.get('field', 'message')
                            severity = rule_data.get('severity', 'MEDIUM').upper()
                            tags_raw = rule_data.get('tags', [])
                            enabled = rule_data.get('enabled', True)
                            
                            # Handle tags as array or comma-separated string
                            if isinstance(tags_raw, str):
                                tags = [t.strip() for t in tags_raw.split(',') if t.strip()]
                            elif isinstance(tags_raw, list):
                                tags = [str(t).strip() for t in tags_raw if str(t).strip()]
                            else:
                                tags = []
                            
                            rule = CustomRule(
                                id=None,
                                name=name.strip(),
                                description=description.strip() if description else '',
                                rule_type=rule_type,
                                field=field,
                                pattern=pattern.strip(),
                                severity=severity,
                                tags=tags,
                                enabled=enabled
                            )
                            try:
                                self.log_manager.add_custom_rule(rule)
                                flash(f'✓ Custom rule "{name}" saved and activated successfully!', 'success')
                                return redirect(url_for('custom_rules'))
                            except Exception as exc:
                                flash(f'Failed to save rule: {exc}', 'danger')
                    
                    except json.JSONDecodeError as e:
                        flash(f'Invalid JSON format: {e}', 'danger')
                    except Exception as e:
                        flash(f'Error processing rule: {e}', 'danger')
            
            context = self._get_base_context()
            context.update({
                'rules': self.log_manager.get_custom_rules(include_disabled=True)
            })
            return self._render_template('rules.html', **context)

        @self.app.route('/api/alerts/resolve/<int:alert_id>', methods=['POST'])
        def api_resolve_alert(alert_id):
            if 'user_id' not in session:
                return jsonify({'error': 'Unauthorized'}), 401
            
            try:
                with self.db.get_connection() as conn:
                    cursor = conn.cursor()
                    cursor.execute('UPDATE alerts SET status = ? WHERE id = ?', ('resolved', alert_id))
                    conn.commit()
                    
                    if cursor.rowcount > 0:
                        return jsonify({'success': True, 'message': 'Alert marked as resolved'})
                    else:
                        return jsonify({'error': 'Alert not found'}), 404
            except Exception as e:
                return jsonify({'error': str(e)}), 500

        @self.app.route('/api/alerts/delete/<int:alert_id>', methods=['DELETE'])
        def api_delete_alert(alert_id):
            if 'user_id' not in session:
                return jsonify({'error': 'Unauthorized'}), 401
            
            try:
                with self.db.get_connection() as conn:
                    cursor = conn.cursor()
                    cursor.execute('DELETE FROM alerts WHERE id = ?', (alert_id,))
                    conn.commit()
                    
                    if cursor.rowcount > 0:
                        return jsonify({'success': True, 'message': 'Alert deleted successfully'})
                    else:
                        return jsonify({'error': 'Alert not found'}), 404
            except Exception as e:
                return jsonify({'error': str(e)}), 500

        @self.app.route('/api/alerts/mark-all-read', methods=['POST'])
        def api_mark_all_read():
            if 'user_id' not in session:
                return jsonify({'error': 'Unauthorized'}), 401
            
            try:
                with self.db.get_connection() as conn:
                    cursor = conn.cursor()
                    cursor.execute('UPDATE alerts SET status = ? WHERE status = ?', ('resolved', 'new'))
                    conn.commit()
                    
                    return jsonify({'success': True, 'message': f'{cursor.rowcount} alerts marked as read'})
            except Exception as e:
                return jsonify({'error': str(e)}), 500

        @self.app.route('/api/alerts/<int:alert_id>', methods=['GET'])
        def api_get_alert(alert_id):
            if 'user_id' not in session:
                return jsonify({'error': 'Unauthorized'}), 401
            
            try:
                with self.db.get_connection() as conn:
                    cursor = conn.cursor()
                    cursor.execute('SELECT * FROM alerts WHERE id = ?', (alert_id,))
                    alert = cursor.fetchone()
                    
                    if alert:
                        return jsonify(dict(alert))
                    else:
                        return jsonify({'error': 'Alert not found'}), 404
            except Exception as e:
                return jsonify({'error': str(e)}), 500

        @self.app.route('/api/playbooks/delete/<playbook_id>', methods=['DELETE'])
        def api_delete_playbook(playbook_id):
            if 'user_id' not in session:
                return jsonify({'error': 'Unauthorized'}), 401
            
            try:
                success = self.log_manager.delete_playbook_rule(playbook_id)
                
                if success:
                    return jsonify({'success': True, 'message': 'Playbook deleted successfully'})
                else:
                    return jsonify({'error': 'Failed to delete playbook'}), 500
                    
            except Exception as e:
                return jsonify({'error': str(e)}), 500

        @self.app.route('/api/playbook/save', methods=['POST'])
        def api_save_playbook():
            if 'user_id' not in session:
                return jsonify({'error': 'Unauthorized'}), 401
            
            try:
                data = request.get_json()
                playbook_type = data.get('playbook_type')
                content = data.get('content')
                
                if not playbook_type or not content:
                    return jsonify({'error': 'Missing playbook_type or content'}), 400
                
                # Validate playbook type
                valid_types = paths.discover_playbook_types()
                if playbook_type not in valid_types:
                    return jsonify({'error': 'Invalid playbook type'}), 400
                
                # Determine filename
                filename = paths.playbook_file(f'playbooks_{playbook_type}.json')
                
                # Validate JSON format
                try:
                    playbook_data = json.loads(content)
                except json.JSONDecodeError as e:
                    return jsonify({'error': f'Invalid JSON format: {str(e)}'}), 400
                
                # Save to file
                with open(filename, 'w', encoding='utf-8') as f:
                    f.write(content)
                
                # Reload playbook in memory
                self.playbooks_by_type[playbook_type] = playbook_data
                
                # Update all_playbook_rules
                self.all_playbook_rules = []
                for pb_type, pb in self.playbooks_by_type.items():
                    if 'rules' in pb:
                        self.all_playbook_rules.extend(pb['rules'])
                
                # Update LogManager with new rules
                if hasattr(self, 'log_manager'):
                    scoped_rules = self._get_rules_for_type(getattr(self, 'active_playbook_type', 'all'))
                    self.log_manager.update_playbook_rules(scoped_rules)
                
                return jsonify({
                    'success': True, 
                    'message': f'Successfully saved {filename}',
                    'total_rules': len(self.all_playbook_rules),
                    'active_playbook_type': getattr(self, 'active_playbook_type', 'all')
                })
                
            except Exception as e:
                return jsonify({'error': str(e)}), 500

        @self.app.route('/api/rules/test', methods=['POST'])
        def api_test_rule():
            if 'user_id' not in session:
                return jsonify({'error': 'Unauthorized'}), 401
            try:
                # Accept JSON body for spec-compliant testing
                payload = request.get_json(silent=True) or {}
                pattern = payload.get('pattern') or request.form.get('pattern', '')
                target_field = payload.get('target_field') or request.form.get('field', 'raw')
                sample_logs = payload.get('sample_logs')
                if sample_logs is None:
                    # Fallback to form textarea/file upload
                    sample_text = request.form.get('sample_text', '')
                    file = request.files.get('sample_file')
                    if sample_text:
                        sample_logs = [l for l in sample_text.splitlines() if l.strip()]
                    elif file:
                        content = file.read().decode('utf-8', errors='ignore')
                        sample_logs = [l for l in content.splitlines() if l.strip()]
                    else:
                        sample_logs = []

                # Implement spec: validate inputs
                if not sample_logs:
                    return jsonify({
                        'valid_regex': False,
                        'error': 'No sample logs provided.',
                        'matches': [],
                        'total_matches': 0
                    }), 400
                if not pattern:
                    return jsonify({
                        'valid_regex': False,
                        'error': 'Pattern is required.',
                        'matches': [],
                        'total_matches': 0
                    }), 400

                # Validate regex
                try:
                    compiled = re.compile(pattern, re.IGNORECASE)
                except re.error as e:
                    return jsonify({
                        'valid_regex': False,
                        'error': f'Invalid regex: {str(e)}',
                        'matches': [],
                        'total_matches': 0
                    }), 200

                # Limit to 2000 lines
                sample_logs = sample_logs[:2000]

                def extract_field(log_line: str, field: str) -> str:
                    if field.lower() == 'raw':
                        return log_line
                    elif field.lower() == 'message':
                        if ': ' in log_line:
                            return log_line.split(': ', 1)[1]
                        return log_line
                    else:
                        return log_line

                results = []
                match_count = 0
                for idx, line in enumerate(sample_logs, start=1):
                    field_text = extract_field(line, target_field)
                    m = compiled.search(field_text)
                    if m:
                        results.append({
                            'line_number': idx,
                            'text': line,
                            'matched': True,
                            'matched_text': m.group(0)
                        })
                        match_count += 1
                    else:
                        results.append({
                            'line_number': idx,
                            'text': line,
                            'matched': False,
                            'matched_text': ''
                        })

                return jsonify({
                    'valid_regex': True,
                    'error': '',
                    'matches': results,
                    'total_matches': match_count
                })
            except Exception as e:
                return jsonify({
                    'valid_regex': False,
                    'error': str(e),
                    'matches': [],
                    'total_matches': 0
                }), 500
        
        @self.app.route('/settings', methods=['GET', 'POST'])
        def settings():
            if 'user_id' not in session:
                return redirect(url_for('login'))
            
            if request.method == 'POST':
                # Update settings
                pass
            
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('SELECT * FROM settings')
                settings_list = {row['key']: row['value'] for row in cursor.fetchall()}
            
            context = self._get_base_context()
            context.update({
                'settings': settings_list,
                'available_playbook_types': ['all'] + sorted(self.playbooks_by_type.keys()),
                'active_playbook_type': getattr(self, 'active_playbook_type', 'all')
            })
            
            return self._render_template('settings.html', **context)
        
        @self.app.route('/analytics')
        def analytics():
            """Advanced analytics and threat intelligence dashboard"""
            if 'user_id' not in session:
                return redirect(url_for('login'))
            
            try:
                with self.db.get_connection() as conn:
                    cursor = conn.cursor()
                    
                    # 1. EVENT TRENDS (24-hour)
                    cursor.execute('''
                        SELECT strftime('%Y-%m-%d %H:00', timestamp) as hour,
                               COUNT(*) as count,
                               SUM(CASE WHEN severity='CRITICAL' THEN 1 ELSE 0 END) as critical,
                               SUM(CASE WHEN severity='HIGH' THEN 1 ELSE 0 END) as high,
                               SUM(CASE WHEN severity='MEDIUM' THEN 1 ELSE 0 END) as medium,
                               SUM(CASE WHEN severity='LOW' THEN 1 ELSE 0 END) as low
                        FROM log_entries
                        WHERE timestamp > datetime('now', '-24 hours')
                        GROUP BY hour
                        ORDER BY hour DESC
                    ''')
                    trends = [dict(row) for row in cursor.fetchall()]
                    
                    # 2. SEVERITY DISTRIBUTION PIE CHART
                    cursor.execute('''
                        SELECT severity, COUNT(*) as count
                        FROM log_entries
                        WHERE timestamp > datetime('now', lookback_mod())
                        GROUP BY severity
                    ''')
                    severity_dist = [dict(row) for row in cursor.fetchall()]
                    
                    # 3. TOP SOURCE IPs WITH THREAT SCORES
                    cursor.execute('''
                        SELECT source_ip, COUNT(*) as total_events,
                               SUM(CASE WHEN severity='CRITICAL' THEN 5 WHEN severity='HIGH' THEN 3 ELSE 1 END) as threat_score,
                               SUM(CASE WHEN severity='CRITICAL' THEN 1 ELSE 0 END) as critical_count,
                               SUM(CASE WHEN severity='HIGH' THEN 1 ELSE 0 END) as high_count,
                               GROUP_CONCAT(DISTINCT ttp_match) as ttp_patterns,
                               MAX(timestamp) as last_seen
                        FROM log_entries
                        WHERE source_ip IS NOT NULL AND timestamp > datetime('now', lookback_mod())
                        GROUP BY source_ip
                        ORDER BY threat_score DESC
                        LIMIT 25
                    ''')
                    source_dist = [dict(row) for row in cursor.fetchall()]
                    
                    # 4. EVENT TYPE DISTRIBUTION
                    cursor.execute('''
                        SELECT event_type, COUNT(*) as count,
                               SUM(CASE WHEN severity='CRITICAL' THEN 1 ELSE 0 END) as critical_count,
                               SUM(CASE WHEN severity='HIGH' THEN 1 ELSE 0 END) as high_count
                        FROM log_entries
                        WHERE event_type IS NOT NULL AND timestamp > datetime('now', lookback_mod())
                        GROUP BY event_type
                        ORDER BY count DESC
                        LIMIT 20
                    ''')
                    event_dist = [dict(row) for row in cursor.fetchall()]
                    
                    # 5. USER ACTIVITY ANALYSIS
                    cursor.execute('''
                        SELECT user, COUNT(*) as count,
                               SUM(CASE WHEN severity IN ('CRITICAL', 'HIGH') THEN 1 ELSE 0 END) as threat_count,
                               COUNT(DISTINCT source_ip) as source_ips,
                               COUNT(DISTINCT event_type) as event_types,
                               MAX(timestamp) as last_activity
                        FROM log_entries
                        WHERE user IS NOT NULL AND user != '' AND timestamp > datetime('now', lookback_mod())
                        GROUP BY user
                        ORDER BY threat_count DESC, count DESC
                        LIMIT 20
                    ''')
                    user_activity = [dict(row) for row in cursor.fetchall()]
                    
                    # 6. MITRE ATTACK MAPPING (Top TTPs)
                    cursor.execute('''
                        SELECT ttp_match, COUNT(*) as count,
                               SUM(CASE WHEN severity='CRITICAL' THEN 1 ELSE 0 END) as critical,
                               GROUP_CONCAT(DISTINCT source_ip) as sources
                        FROM log_entries
                        WHERE ttp_match IS NOT NULL AND ttp_match != '' AND timestamp > datetime('now', lookback_mod())
                        GROUP BY ttp_match
                        ORDER BY count DESC
                        LIMIT 15
                    ''')
                    ttp_mapping = [dict(row) for row in cursor.fetchall()]
                    
                    # 7. TEMPORAL ANALYSIS (Hour of Day)
                    cursor.execute('''
                        SELECT strftime('%H', timestamp) as hour_of_day,
                               COUNT(*) as count,
                               SUM(CASE WHEN severity='CRITICAL' THEN 1 ELSE 0 END) as critical
                        FROM log_entries
                        WHERE timestamp > datetime('now', lookback_mod())
                        GROUP BY hour_of_day
                        ORDER BY CAST(hour_of_day AS INTEGER)
                    ''')
                    hourly_dist = [dict(row) for row in cursor.fetchall()]
                    
                    # 8. ANOMALY SCORE TRACKING
                    cursor.execute('''
                        SELECT strftime('%Y-%m-%d', timestamp) as day,
                               COUNT(*) as event_count,
                               COUNT(DISTINCT source_ip) as unique_sources,
                               COUNT(DISTINCT user) as unique_users,
                               SUM(CASE WHEN severity='CRITICAL' THEN 1 ELSE 0 END) as critical_count
                        FROM log_entries
                        WHERE timestamp > datetime('now', '-30 days')
                        GROUP BY day
                        ORDER BY day DESC
                    ''')
                    daily_stats = [dict(row) for row in cursor.fetchall()]
                    
                    # 9. ALERT SEVERITY TIMELINE
                    cursor.execute('''
                        SELECT strftime('%Y-%m-%d %H:00', timestamp) as time_bucket,
                               severity,
                               COUNT(*) as count
                        FROM log_entries
                        WHERE timestamp > datetime('now', lookback_mod())
                        GROUP BY time_bucket, severity
                        ORDER BY time_bucket DESC
                    ''')
                    alert_timeline = [dict(row) for row in cursor.fetchall()]
                    
                    # 10. SOURCE IP vs DESTINATION ANALYSIS
                    cursor.execute('''
                        SELECT source_ip, source_name, COUNT(*) as count,
                               COUNT(DISTINCT event_type) as event_variety,
                               AVG(CASE WHEN severity='CRITICAL' THEN 1 WHEN severity='HIGH' THEN 0.5 ELSE 0.1 END) as avg_severity
                        FROM log_entries
                        WHERE source_ip IS NOT NULL AND timestamp > datetime('now', lookback_mod())
                        GROUP BY source_ip, source_name
                        ORDER BY count DESC
                        LIMIT 15
                    ''')
                    source_dest = [dict(row) for row in cursor.fetchall()]
                    
                    # 11. OVERALL STATISTICS
                    cursor.execute('''
                        SELECT 
                            COUNT(*) as total_events,
                            COUNT(DISTINCT source_ip) as unique_sources,
                            COUNT(DISTINCT user) as unique_users,
                            SUM(CASE WHEN severity='CRITICAL' THEN 1 ELSE 0 END) as critical_events,
                            SUM(CASE WHEN severity='HIGH' THEN 1 ELSE 0 END) as high_events,
                            COUNT(DISTINCT event_type) as unique_event_types
                        FROM log_entries
                        WHERE timestamp > datetime('now', lookback_mod())
                    ''')
                    overall_stats = dict(cursor.fetchone())
                    
                    # 12. ALERT COUNTS BY STATUS
                    cursor.execute('''
                        SELECT status, COUNT(*) as count,
                               SUM(CASE WHEN severity='CRITICAL' THEN 1 ELSE 0 END) as critical
                        FROM alerts
                        WHERE created_at > datetime('now', lookback_mod())
                        GROUP BY status
                    ''')
                    alert_status = [dict(row) for row in cursor.fetchall()]
                    
                    # 13. TOP THREATS (by frequency)
                    cursor.execute('''
                        SELECT ttp_match as threat, COUNT(*) as frequency,
                               SUM(CASE WHEN severity='CRITICAL' THEN 1 ELSE 0 END) as critical_count,
                               MAX(timestamp) as last_occurrence
                        FROM log_entries
                        WHERE ttp_match IS NOT NULL AND ttp_match != ''
                        GROUP BY ttp_match
                        ORDER BY frequency DESC
                        LIMIT 10
                    ''')
                    top_threats = [dict(row) for row in cursor.fetchall()]
                
                context = self._get_base_context()
                context.update({
                    'trends': json.dumps(trends[:12]),
                    'severity_dist': severity_dist,
                    'source_dist': source_dist,
                    'event_dist': event_dist,
                    'user_activity': user_activity,
                    'ttp_mapping': ttp_mapping,
                    'hourly_dist': hourly_dist,
                    'daily_stats': daily_stats,
                    'alert_timeline': json.dumps(alert_timeline),
                    'source_dest': source_dest,
                    'overall_stats': overall_stats,
                    'alert_status': alert_status,
                    'top_threats': top_threats,
                })
                
                return self._render_template('analytics.html', **context)
            except Exception as e:
                flash(f'Error loading analytics: {str(e)}', 'danger')
                return redirect(url_for('dashboard'))
        
        @self.app.route('/ioc_detection')
        def ioc_detection():
            """IOC (Indicators of Compromise) Detection Dashboard - Real-time Behavioral Analysis"""
            if 'user_id' not in session:
                return redirect(url_for('login'))
            
            try:
                with self.db.get_connection() as conn:
                    cursor = conn.cursor()
                    
                    # 1. DYNAMIC MALICIOUS IP DETECTION - Behavioral Analysis
                    # Calculate threat score based on multiple behavioral factors
                    cursor.execute('''
                        WITH ip_behavior AS (
                            SELECT 
                                source_ip,
                                COUNT(*) as total_events,
                                COUNT(*) as occurrences,
                                COUNT(DISTINCT event_type) as unique_event_types,
                                COUNT(DISTINCT dest_ip) as unique_destinations,
                                COUNT(DISTINCT strftime('%H', timestamp)) as active_hours,
                                SUM(CASE WHEN severity='CRITICAL' THEN 10 
                                    WHEN severity='HIGH' THEN 5 
                                    WHEN severity='MEDIUM' THEN 2 ELSE 1 END) as severity_score,
                                COUNT(DISTINCT user) as unique_users,
                                MIN(timestamp) as first_seen,
                                MAX(timestamp) as last_seen,
                                GROUP_CONCAT(DISTINCT severity) as severities,
                                GROUP_CONCAT(DISTINCT event_type) as event_types,
                                SUM(CASE WHEN severity='CRITICAL' THEN 1 ELSE 0 END) as critical_count,
                                SUM(CASE WHEN severity='HIGH' THEN 1 ELSE 0 END) as high_count
                            FROM log_entries
                            WHERE source_ip IS NOT NULL
                                AND timestamp > datetime('now', lookback_mod())
                            GROUP BY source_ip
                        )
                        SELECT *,
                               (severity_score * 0.4 + 
                                total_events * 0.1 + 
                                unique_event_types * 5 + 
                                unique_destinations * 2 +
                                (CASE WHEN active_hours > 20 THEN 20 ELSE 0 END)) as threat_score,
                               CASE 
                                   WHEN critical_count > 5 OR severity_score > 100 THEN 'CRITICAL'
                                   WHEN high_count > 10 OR severity_score > 50 THEN 'HIGH'
                                   WHEN total_events > 100 THEN 'MEDIUM'
                                   ELSE 'LOW'
                               END as threat_level
                        FROM ip_behavior
                        WHERE total_events > 10 OR severity_score > 20
                        ORDER BY threat_score DESC
                        LIMIT 50
                    ''')
                    malicious_ips = [dict(row) for row in cursor.fetchall()]
                    
                    # 2. REAL-TIME SUSPICIOUS URL/DOMAIN EXTRACTION
                    # Extract URLs from messages and analyze patterns
                    cursor.execute('''
                        WITH url_patterns AS (
                            SELECT 
                                message,
                                source_name,
                                source_ip,
                                timestamp,
                                severity,
                                CASE 
                                    WHEN message LIKE '%http://%' THEN substr(message, instr(message, 'http://'), 100)
                                    WHEN message LIKE '%https://%' THEN substr(message, instr(message, 'https://'), 100)
                                    ELSE NULL
                                END as extracted_url,
                                CASE
                                    WHEN message LIKE '%:80%' OR message LIKE '%:443%' THEN 0
                                    WHEN message LIKE '%:8080%' OR message LIKE '%:8443%' OR message LIKE '%:4444%' THEN 5
                                    WHEN message LIKE '%:3389%' OR message LIKE '%:22%' THEN 3
                                    ELSE 0
                                END as suspicious_port_score
                            FROM log_entries
                            WHERE (message LIKE '%http://%' OR message LIKE '%https://%' OR message LIKE '%.com%' OR message LIKE '%.net%')
                                AND timestamp > datetime('now', lookback_mod())
                        )
                        SELECT *,
                               LENGTH(extracted_url) - LENGTH(REPLACE(extracted_url, '/', '')) as url_depth,
                               CASE
                                   WHEN extracted_url LIKE '%.onion%' THEN 10
                                   WHEN extracted_url LIKE '%bit.ly%' OR extracted_url LIKE '%tinyurl%' THEN 7
                                   WHEN extracted_url LIKE '%pastebin%' OR extracted_url LIKE '%paste.%' THEN 6
                                   WHEN suspicious_port_score > 0 THEN suspicious_port_score
                                   WHEN severity IN ('CRITICAL', 'HIGH') THEN 5
                                   ELSE 1
                               END as url_risk_score
                        FROM url_patterns
                        WHERE extracted_url IS NOT NULL
                        ORDER BY url_risk_score DESC, timestamp DESC
                        LIMIT 50
                    ''')
                    suspicious_urls = [dict(row) for row in cursor.fetchall()]
                    
                    # 3. DYNAMIC FILE HASH EXTRACTION AND ANALYSIS
                    cursor.execute('''
                        WITH hash_patterns AS (
                            SELECT 
                                message,
                                source_name,
                                source_ip,
                                timestamp,
                                severity,
                                CASE
                                    WHEN message LIKE '%md5%:%' THEN substr(message, instr(lower(message), 'md5'), 40)
                                    WHEN message LIKE '%sha256%:%' THEN substr(message, instr(lower(message), 'sha256'), 70)
                                    WHEN message LIKE '%sha1%:%' THEN substr(message, instr(lower(message), 'sha1'), 50)
                                    ELSE NULL
                                END as hash_value,
                                CASE
                                    WHEN message LIKE '%md5%' THEN 'MD5'
                                    WHEN message LIKE '%sha256%' THEN 'SHA256'
                                    WHEN message LIKE '%sha1%' THEN 'SHA1'
                                    ELSE 'UNKNOWN'
                                END as hash_type
                            FROM log_entries
                            WHERE (message LIKE '%md5%' OR message LIKE '%sha%' OR message LIKE '%hash%')
                                AND timestamp > datetime('now', lookback_mod())
                        )
                        SELECT *, 
                               COUNT(*) OVER (PARTITION BY hash_value) as hash_frequency
                        FROM hash_patterns
                        WHERE hash_value IS NOT NULL
                        ORDER BY severity DESC, timestamp DESC
                        LIMIT 30
                    ''')
                    file_hashes = [dict(row) for row in cursor.fetchall()]
                    
                    # 4. INTELLIGENT PORT SCANNING DETECTION
                    # Detect rapid connections to multiple ports or services
                    cursor.execute('''
                        WITH port_activity AS (
                            SELECT 
                                source_ip,
                                dest_ip,
                                strftime('%Y-%m-%d %H:%M', timestamp) as time_window,
                                COUNT(DISTINCT CASE 
                                    WHEN message LIKE '%port%' OR message LIKE '%:%' 
                                    THEN substr(message, -10, 5) 
                                END) as unique_patterns,
                                COUNT(DISTINCT CASE 
                                    WHEN message LIKE '%port%' OR message LIKE '%:%' 
                                    THEN substr(message, -10, 5) 
                                END) as unique_ports,
                                COUNT(*) as total_attempts,
                                MIN(timestamp) as first_seen,
                                MAX(timestamp) as last_seen,
                                (julianday(MAX(timestamp)) - julianday(MIN(timestamp))) * 86400 as duration_seconds
                            FROM log_entries
                            WHERE source_ip IS NOT NULL
                                AND timestamp > datetime('now', '-24 hours')
                            GROUP BY source_ip, dest_ip, time_window
                        )
                        SELECT *,
                               CASE
                                   WHEN unique_patterns > 20 AND duration_seconds < 60 THEN 'CRITICAL'
                                   WHEN unique_patterns > 10 AND duration_seconds < 300 THEN 'HIGH'
                                   WHEN unique_patterns > 5 THEN 'MEDIUM'
                                   ELSE 'LOW'
                               END as scan_severity,
                               ROUND(unique_patterns / NULLIF(duration_seconds, 0) * 60, 2) as scan_rate_per_minute
                        FROM port_activity
                        WHERE unique_patterns >= 5
                        ORDER BY unique_patterns DESC, duration_seconds ASC
                        LIMIT 30
                    ''')
                    port_scans = [dict(row) for row in cursor.fetchall()]
                    
                    # 5. BEHAVIORAL BRUTE FORCE DETECTION
                    # Detect authentication failures with timing analysis
                    cursor.execute('''
                        WITH auth_failures AS (
                            SELECT 
                                source_ip,
                                COALESCE(user, 'unknown') as user,
                                COUNT(*) as attempts,
                                MIN(timestamp) as first_attempt,
                                MAX(timestamp) as last_attempt,
                                (julianday(MAX(timestamp)) - julianday(MIN(timestamp))) * 86400 as duration_seconds,
                                COUNT(DISTINCT user) as unique_users_targeted,
                                GROUP_CONCAT(DISTINCT event_type) as event_types
                            FROM log_entries
                            WHERE (message LIKE '%fail%' AND (message LIKE '%login%' OR message LIKE '%auth%'))
                                OR (message LIKE '%denied%' AND message LIKE '%access%')
                                OR (message LIKE '%invalid%' AND (message LIKE '%password%' OR message LIKE '%credentials%'))
                                OR severity IN ('HIGH', 'CRITICAL')
                            GROUP BY source_ip, user
                        )
                        SELECT *,
                               ROUND(attempts / NULLIF(duration_seconds, 0) * 60, 2) as attempts_per_minute,
                               CASE
                                   WHEN attempts > 50 THEN 'CRITICAL'
                                   WHEN attempts > 20 OR unique_users_targeted > 5 THEN 'HIGH'
                                   WHEN attempts > 10 THEN 'MEDIUM'
                                   ELSE 'LOW'
                               END as attack_severity
                        FROM auth_failures
                        WHERE attempts >= 5
                        ORDER BY attempts DESC, duration_seconds ASC
                        LIMIT 30
                    ''')
                    brute_force = [dict(row) for row in cursor.fetchall()]
                    
                    # 6. DATA EXFILTRATION BEHAVIORAL ANALYSIS
                    cursor.execute('''
                        WITH transfer_patterns AS (
                            SELECT 
                                source_ip,
                                dest_ip,
                                COUNT(*) as transfer_count,
                                SUM(CASE WHEN message LIKE '%upload%' OR message LIKE '%PUT%' OR message LIKE '%POST%' THEN 1 ELSE 0 END) as upload_count,
                                SUM(CASE WHEN message LIKE '%download%' OR message LIKE '%GET%' THEN 1 ELSE 0 END) as download_count,
                                GROUP_CONCAT(DISTINCT substr(message, 1, 100)) as patterns,
                                MIN(timestamp) as first_transfer,
                                MAX(timestamp) as last_transfer,
                                COUNT(DISTINCT strftime('%H', timestamp)) as active_hours
                            FROM log_entries
                            WHERE (message LIKE '%transfer%' OR message LIKE '%upload%' OR message LIKE '%download%'
                                   OR message LIKE '%scp%' OR message LIKE '%ftp%' OR message LIKE '%sftp%'
                                   OR message LIKE '%http%' OR message LIKE '%curl%' OR message LIKE '%wget%')
                                AND timestamp > datetime('now', lookback_mod())
                            GROUP BY source_ip, dest_ip
                        )
                        SELECT *,
                               CASE
                                   WHEN upload_count > 20 AND active_hours > 12 THEN 'CRITICAL'
                                   WHEN upload_count > 10 THEN 'HIGH'
                                   WHEN transfer_count > 50 THEN 'MEDIUM'
                                   ELSE 'LOW'
                               END as exfiltration_risk
                        FROM transfer_patterns
                        WHERE transfer_count > 5
                        ORDER BY upload_count DESC, transfer_count DESC
                        LIMIT 30
                    ''')
                    exfiltration = [dict(row) for row in cursor.fetchall()]
                    
                    # 7. DYNAMIC MALWARE SIGNATURE DETECTION
                    # Pattern-based detection using actual log content
                    cursor.execute('''
                        WITH malware_indicators AS (
                            SELECT 
                                message,
                                source_name,
                                source_ip,
                                timestamp,
                                severity,
                                CASE
                                    WHEN message LIKE '%ransom%' OR message LIKE '%encrypt%files%' THEN 'Ransomware'
                                    WHEN message LIKE '%trojan%' OR message LIKE '%backdoor%' THEN 'Trojan/Backdoor'
                                    WHEN message LIKE '%worm%' OR message LIKE '%spread%' THEN 'Worm'
                                    WHEN message LIKE '%keylog%' OR message LIKE '%capture%keystroke%' THEN 'Keylogger'
                                    WHEN message LIKE '%rootkit%' OR message LIKE '%privilege%escal%' THEN 'Rootkit'
                                    WHEN message LIKE '%botnet%' OR message LIKE '%c2%' OR message LIKE '%command%control%' THEN 'Botnet/C2'
                                    WHEN message LIKE '%malware%' OR message LIKE '%virus%' OR message LIKE '%malicious%' THEN 'Generic Malware'
                                    WHEN message LIKE '%suspicious%file%' OR message LIKE '%unknown%process%' THEN 'Suspicious Activity'
                                    ELSE 'Unknown Threat'
                                END as malware_type,
                                CASE
                                    WHEN severity = 'CRITICAL' THEN 10
                                    WHEN severity = 'HIGH' THEN 7
                                    WHEN severity = 'MEDIUM' THEN 4
                                    ELSE 2
                                END as risk_score
                            FROM log_entries
                            WHERE (message LIKE '%malware%' OR message LIKE '%virus%' OR message LIKE '%trojan%'
                                   OR message LIKE '%ransom%' OR message LIKE '%worm%' OR message LIKE '%rootkit%'
                                   OR message LIKE '%keylog%' OR message LIKE '%botnet%' OR message LIKE '%suspicious%'
                                   OR message LIKE '%malicious%' OR message LIKE '%infected%')
                                AND timestamp > datetime('now', lookback_mod())
                        )
                        SELECT *, COUNT(*) OVER (PARTITION BY malware_type) as type_frequency
                        FROM malware_indicators
                        ORDER BY risk_score DESC, timestamp DESC
                        LIMIT 50
                    ''')
                    malware_signatures = [dict(row) for row in cursor.fetchall()]
                    
                    # 8. DYNAMIC IOC STATISTICS
                    cursor.execute('''
                        SELECT 
                            COUNT(DISTINCT source_ip) as unique_malicious_ips,
                            COUNT(DISTINCT CASE WHEN message LIKE '%http%' OR message LIKE '%.com%' THEN source_ip END) as suspicious_url_count,
                            SUM(CASE WHEN message LIKE '%fail%' AND message LIKE '%login%' THEN 1 ELSE 0 END) as failed_login_attempts,
                            SUM(CASE WHEN message LIKE '%malware%' OR message LIKE '%virus%' OR message LIKE '%trojan%' THEN 1 ELSE 0 END) as malware_detections,
                            AVG(CASE WHEN severity='CRITICAL' THEN 10 WHEN severity='HIGH' THEN 5 ELSE 1 END) as avg_severity_score
                        FROM log_entries
                        WHERE timestamp > datetime('now', lookback_mod())
                    ''')
                    ioc_stats = dict(cursor.fetchone())

                    # 9. ATT&CK / KILL-CHAIN ENRICHMENT
                    # Every indicator row is mapped to the tactics, technique IDs
                    # and kill-chain stages observed for its source IP.
                    cursor.execute('''
                        SELECT source_ip,
                               GROUP_CONCAT(DISTINCT technique_id) AS techniques,
                               GROUP_CONCAT(DISTINCT tactic) AS tactics,
                               GROUP_CONCAT(DISTINCT kill_chain) AS kill_chains
                        FROM log_entries
                        WHERE source_ip IS NOT NULL AND tactic IS NOT NULL AND tactic != ''
                          AND timestamp > datetime('now', lookback_mod())
                        GROUP BY source_ip
                    ''')
                    attack_by_ip = {}
                    for r in cursor.fetchall():
                        split = lambda v: [x for x in (v or '').split(',') if x]
                        attack_by_ip[r['source_ip']] = {
                            'techniques': split(r['techniques'])[:6],
                            'tactics': split(r['tactics']),
                            'kill_chains': split(r['kill_chains']),
                        }
                    for rows in (malicious_ips, port_scans, brute_force, malware_signatures,
                                 suspicious_urls, exfiltration):
                        for row in rows:
                            row.update(attack_by_ip.get(row.get('source_ip'),
                                                        {'techniques': [], 'tactics': [], 'kill_chains': []}))

                context = self._get_base_context()
                context.update({
                    'malicious_ips': malicious_ips,
                    'suspicious_urls': suspicious_urls,
                    'file_hashes': file_hashes,
                    'port_scans': port_scans,
                    'brute_force': brute_force,
                    'exfiltration': exfiltration,
                    'malware_signatures': malware_signatures,
                    'ioc_stats': ioc_stats,
                })
                
                return self._render_template('ioc_detection.html', **context)
            except Exception as e:
                flash(f'Error loading IOC detection: {str(e)}', 'danger')
                return redirect(url_for('dashboard'))
        
        @self.app.route('/ttp_detection')
        def ttp_detection():
            """TTP (Tactics, Techniques, and Procedures) Detection - Real-time MITRE ATT&CK Analysis"""
            if 'user_id' not in session:
                return redirect(url_for('login'))
            
            try:
                with self.db.get_connection() as conn:
                    cursor = conn.cursor()
                    
                    # 1. DYNAMIC TTP DETECTION WITH BEHAVIORAL SCORING
                    cursor.execute('''
                        WITH ttp_analysis AS (
                            SELECT 
                                ttp_match,
                                COUNT(*) as detection_count,
                                COUNT(DISTINCT source_ip) as unique_sources,
                                COUNT(DISTINCT dest_ip) as unique_targets,
                                GROUP_CONCAT(DISTINCT source_ip) as source_ips,
                                GROUP_CONCAT(DISTINCT source_name) as sources,
                                MIN(timestamp) as first_detected,
                                MAX(timestamp) as last_detected,
                                SUM(CASE WHEN severity='CRITICAL' THEN 1 ELSE 0 END) as critical_detections,
                                SUM(CASE WHEN severity='HIGH' THEN 1 ELSE 0 END) as high_detections,
                                (julianday(MAX(timestamp)) - julianday(MIN(timestamp))) * 24 as duration_hours,
                                COUNT(DISTINCT strftime('%Y-%m-%d', timestamp)) as active_days
                            FROM log_entries
                            WHERE ttp_match IS NOT NULL AND ttp_match != ''
                                AND timestamp > datetime('now', '-30 days')
                            GROUP BY ttp_match
                        )
                        SELECT *,
                               ROUND(detection_count / NULLIF(duration_hours, 0), 2) as detections_per_hour,
                               CASE
                                   WHEN critical_detections > 10 THEN 'CRITICAL'
                                   WHEN high_detections > 20 OR detection_count > 100 THEN 'HIGH'
                                   WHEN detection_count > 50 THEN 'MEDIUM'
                                   ELSE 'LOW'
                               END as ttp_severity,
                               (detection_count * 0.3 + 
                                unique_sources * 5 + 
                                unique_targets * 3 + 
                                critical_detections * 10 +
                                high_detections * 5) as ttp_threat_score
                        FROM ttp_analysis
                        ORDER BY ttp_threat_score DESC, detection_count DESC
                    ''')
                    ttp_detections = [dict(row) for row in cursor.fetchall()]
                    
                    # 2. REAL-TIME TTP ACTIVITY WITH CONTEXT
                    cursor.execute('''
                        SELECT 
                            timestamp,
                            ttp_match,
                            message,
                            source_name,
                            source_ip,
                            dest_ip,
                            user,
                            severity,
                            event_type,
                            CASE
                                WHEN LAG(ttp_match) OVER (PARTITION BY source_ip ORDER BY timestamp) = ttp_match 
                                THEN 'REPEATED'
                                ELSE 'NEW'
                            END as pattern_type
                        FROM log_entries
                        WHERE ttp_match IS NOT NULL AND ttp_match != ''
                            AND timestamp > datetime('now', '-48 hours')
                        ORDER BY timestamp DESC
                        LIMIT 100
                    ''')
                    recent_ttps = [dict(row) for row in cursor.fetchall()]
                    
                    # 3. INTELLIGENT TTP CORRELATION (Temporal and Spatial)
                    cursor.execute('''
                        WITH ttp_pairs AS (
                            SELECT 
                                l1.ttp_match as ttp1,
                                l2.ttp_match as ttp2,
                                COUNT(*) as correlation_count,
                                AVG(ABS(strftime('%s', l1.timestamp) - strftime('%s', l2.timestamp))) as avg_time_delta,
                                COUNT(DISTINCT l1.source_ip) as unique_attackers,
                                MIN(l1.timestamp) as first_correlation,
                                MAX(l2.timestamp) as last_correlation
                            FROM log_entries l1
                            JOIN log_entries l2 
                                ON l1.source_ip = l2.source_ip 
                                AND l1.id < l2.id
                                AND ABS(strftime('%s', l1.timestamp) - strftime('%s', l2.timestamp)) < 600
                            WHERE l1.ttp_match IS NOT NULL 
                                AND l2.ttp_match IS NOT NULL
                                AND l1.ttp_match != l2.ttp_match
                                AND l1.timestamp > datetime('now', lookback_mod())
                            GROUP BY l1.ttp_match, l2.ttp_match
                        )
                        SELECT *,
                               CASE
                                   WHEN avg_time_delta < 60 THEN 'IMMEDIATE'
                                   WHEN avg_time_delta < 300 THEN 'RAPID'
                                   ELSE 'DELAYED'
                               END as correlation_timing,
                               CASE
                                   WHEN correlation_count > 20 THEN 'STRONG'
                                   WHEN correlation_count > 10 THEN 'MODERATE'
                                   ELSE 'WEAK'
                               END as correlation_strength
                        FROM ttp_pairs
                        WHERE correlation_count >= 3
                        ORDER BY correlation_count DESC, avg_time_delta ASC
                        LIMIT 50
                    ''')
                    ttp_correlations = [dict(row) for row in cursor.fetchall()]
                    
                    # 4. ATTACK CHAIN RECONSTRUCTION
                    cursor.execute('''
                        WITH ordered_ttps AS (
                            SELECT 
                                source_ip,
                                ttp_match,
                                timestamp,
                                message,
                                severity,
                                ROW_NUMBER() OVER (PARTITION BY source_ip ORDER BY timestamp) as sequence_num
                            FROM log_entries
                            WHERE ttp_match IS NOT NULL 
                                AND source_ip IS NOT NULL
                                AND timestamp > datetime('now', lookback_mod())
                        )
                        SELECT 
                            source_ip,
                            GROUP_CONCAT(ttp_match || ' (' || strftime('%H:%M:%S', timestamp) || ')', ' → ') as attack_chain,
                            COUNT(DISTINCT ttp_match) as ttp_count,
                            COUNT(*) as total_events,
                            MIN(timestamp) as chain_start,
                            MAX(timestamp) as chain_end,
                            (julianday(MAX(timestamp)) - julianday(MIN(timestamp))) * 86400 as chain_duration_seconds,
                            SUM(CASE WHEN severity='CRITICAL' THEN 1 ELSE 0 END) as critical_in_chain,
                            GROUP_CONCAT(DISTINCT severity) as severities_in_chain
                        FROM ordered_ttps
                        GROUP BY source_ip
                        HAVING ttp_count >= 2
                        ORDER BY ttp_count DESC, chain_duration_seconds ASC
                        LIMIT 20
                    ''')
                    attack_chains = [dict(row) for row in cursor.fetchall()]
                    
                    # 5. TTP SEVERITY MATRIX WITH TREND ANALYSIS
                    cursor.execute('''
                        WITH ttp_severity_trends AS (
                            SELECT 
                                severity,
                                ttp_match,
                                COUNT(*) as count,
                                strftime('%Y-%m-%d', timestamp) as detection_date,
                                COUNT(*) - LAG(COUNT(*)) OVER (
                                    PARTITION BY ttp_match, severity 
                                    ORDER BY strftime('%Y-%m-%d', timestamp)
                                ) as daily_change
                            FROM log_entries
                            WHERE ttp_match IS NOT NULL
                                AND timestamp > datetime('now', lookback_mod())
                            GROUP BY severity, ttp_match, detection_date
                        )
                        SELECT 
                            severity,
                            ttp_match,
                            SUM(count) as total_count,
                            AVG(count) as avg_daily_count,
                            MAX(count) as peak_daily_count,
                            SUM(CASE WHEN daily_change > 0 THEN daily_change ELSE 0 END) as increasing_trend,
                            CASE
                                WHEN AVG(daily_change) > 5 THEN 'ESCALATING'
                                WHEN AVG(daily_change) > 0 THEN 'INCREASING'
                                WHEN AVG(daily_change) < -5 THEN 'DECLINING'
                                ELSE 'STABLE'
                            END as trend_status
                        FROM ttp_severity_trends
                        GROUP BY severity, ttp_match
                        ORDER BY 
                            CASE severity 
                                WHEN 'CRITICAL' THEN 1 
                                WHEN 'HIGH' THEN 2 
                                WHEN 'MEDIUM' THEN 3 
                                ELSE 4 
                            END,
                            total_count DESC
                    ''')
                    ttp_by_severity = [dict(row) for row in cursor.fetchall()]
                    
                    # 6. TARGETED ASSET ANALYSIS WITH ATTACK PROFILE
                    cursor.execute('''
                        WITH asset_attacks AS (
                            SELECT 
                                dest_ip,
                                COUNT(DISTINCT ttp_match) as unique_ttps,
                                COUNT(*) as total_attacks,
                                COUNT(DISTINCT source_ip) as unique_attackers,
                                GROUP_CONCAT(DISTINCT ttp_match) as attack_techniques,
                                MIN(timestamp) as first_attack,
                                MAX(timestamp) as last_attack,
                                SUM(CASE WHEN severity='CRITICAL' THEN 1 ELSE 0 END) as critical_attacks,
                                COUNT(DISTINCT strftime('%Y-%m-%d', timestamp)) as attack_days
                            FROM log_entries
                            WHERE ttp_match IS NOT NULL 
                                AND dest_ip IS NOT NULL
                                AND timestamp > datetime('now', lookback_mod())
                            GROUP BY dest_ip
                        )
                        SELECT *,
                               ROUND(total_attacks / NULLIF(attack_days, 0), 2) as attacks_per_day,
                               CASE
                                   WHEN unique_ttps >= 10 AND critical_attacks > 5 THEN 'CRITICAL'
                                   WHEN unique_ttps >= 5 OR critical_attacks > 2 THEN 'HIGH'
                                   WHEN unique_ttps >= 3 THEN 'MEDIUM'
                                   ELSE 'LOW'
                               END as asset_risk_level
                        FROM asset_attacks
                        ORDER BY unique_ttps DESC, total_attacks DESC
                        LIMIT 30
                    ''')
                    targeted_assets = [dict(row) for row in cursor.fetchall()]
                    
                    # 7. ATTACK VELOCITY AND INTENSITY ANALYSIS
                    cursor.execute('''
                        SELECT 
                            strftime('%Y-%m-%d %H:00', timestamp) as hour,
                            COUNT(DISTINCT ttp_match) as unique_ttps,
                            COUNT(*) as total_detections,
                            COUNT(DISTINCT source_ip) as unique_sources,
                            SUM(CASE WHEN severity='CRITICAL' THEN 1 ELSE 0 END) as critical_events,
                            GROUP_CONCAT(DISTINCT ttp_match) as ttps_detected,
                            CASE
                                WHEN COUNT(DISTINCT ttp_match) > 10 THEN 'HIGH INTENSITY'
                                WHEN COUNT(DISTINCT ttp_match) > 5 THEN 'MODERATE'
                                ELSE 'LOW'
                            END as attack_intensity
                        FROM log_entries
                        WHERE ttp_match IS NOT NULL 
                            AND timestamp > datetime('now', '-24 hours')
                        GROUP BY hour
                        ORDER BY hour DESC
                    ''')
                    attack_velocity = [dict(row) for row in cursor.fetchall()]
                    
                    # 8. COMPREHENSIVE TTP STATISTICS WITH TRENDS
                    cursor.execute('''
                        SELECT 
                            COUNT(DISTINCT ttp_match) as unique_ttps,
                            COUNT(*) as total_ttp_detections,
                            COUNT(DISTINCT source_ip) as attacking_ips,
                            COUNT(DISTINCT dest_ip) as targeted_assets,
                            ROUND(AVG(CASE WHEN severity='CRITICAL' THEN 10 
                                          WHEN severity='HIGH' THEN 5 
                                          ELSE 1 END), 2) as avg_severity_score,
                            SUM(CASE WHEN timestamp > datetime('now', '-24 hours') THEN 1 ELSE 0 END) as last_24h_detections,
                            SUM(CASE WHEN timestamp BETWEEN datetime('now', '-48 hours') AND datetime('now', '-24 hours') THEN 1 ELSE 0 END) as previous_24h_detections
                        FROM log_entries
                        WHERE ttp_match IS NOT NULL
                            AND timestamp > datetime('now', lookback_mod())
                    ''')
                    ttp_stats_raw = dict(cursor.fetchone())
                    
                    # Calculate trend
                    ttp_stats = ttp_stats_raw.copy()
                    if ttp_stats_raw['previous_24h_detections'] and ttp_stats_raw['previous_24h_detections'] > 0:
                        trend = ((ttp_stats_raw['last_24h_detections'] - ttp_stats_raw['previous_24h_detections']) / 
                                ttp_stats_raw['previous_24h_detections'] * 100)
                        ttp_stats['trend_percentage'] = round(trend, 1)
                        ttp_stats['trend_direction'] = 'UP' if trend > 0 else 'DOWN' if trend < 0 else 'STABLE'
                    else:
                        ttp_stats['trend_percentage'] = 0
                        ttp_stats['trend_direction'] = 'STABLE'
                    
                    # Map TTP detections to MITRE ATT&CK framework metadata
                    for ttp in ttp_detections:
                        ttp_id = ttp['ttp_match'].split(':')[0].strip() if ttp['ttp_match'] else ''
                        # Find matching playbooks
                        ttp['playbooks'] = [pb for pb in playbook_store.PLAYBOOKS if any(m in ttp_id for m in pb.get('mitre', []))]
                
                context = self._get_base_context()
                context.update({
                    'ttp_detections': ttp_detections,
                    'recent_ttps': recent_ttps,
                    'ttp_correlations': ttp_correlations,
                    'attack_chains': attack_chains,
                    'ttp_by_severity': ttp_by_severity,
                    'targeted_assets': targeted_assets,
                    'attack_velocity': json.dumps(attack_velocity),
                    'ttp_stats': ttp_stats,
                })
                
                return self._render_template('ttp_detection.html', **context)
            except Exception as e:
                flash(f'Error loading TTP detection: {str(e)}', 'danger')
                return redirect(url_for('dashboard'))
        
        # ========================================
        # NEW: ADVANCED ADMIN ENDPOINTS
        # ========================================
        
        @self.app.route('/api/admin/users', methods=['GET', 'POST'])
        def api_users() -> ResponseReturnValue:
            """Manage users with real database operations"""
            if 'user_id' not in session:
                return jsonify({'error': 'Unauthorized'}), 401
            
            # Check if admin
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('SELECT role FROM users WHERE id = ?', (session['user_id'],))
                user = cursor.fetchone()
                if not user or user['role'] != 'admin':
                    return jsonify({'error': 'Admin access required'}), 403
            
            if request.method == 'GET':
                # List all users with activity
                with self.db.get_connection() as conn:
                    cursor = conn.cursor()
                    cursor.execute('''
                        SELECT id, username, email, role, last_login, created_at
                        FROM users
                        ORDER BY created_at DESC
                    ''')
                    users = [dict(row) for row in cursor.fetchall()]
                return jsonify({'success': True, 'users': users})
            
            elif request.method == 'POST':
                data = request.get_json()
                action = data.get('action')
                
                if action == 'create':
                    username = data.get('username', '').strip()
                    email = data.get('email', '').strip()
                    password = data.get('password', '').strip()
                    role = data.get('role', 'analyst')
                    
                    if not all([username, email, password]):
                        return jsonify({'error': 'Missing required fields'}), 400
                    
                    try:
                        with self.db.get_connection() as conn:
                            cursor = conn.cursor()
                            cursor.execute('SELECT id FROM users WHERE username = ?', (username,))
                            if cursor.fetchone():
                                return jsonify({'error': 'Username already exists'}), 400
                            
                            hashed = generate_password_hash(password)
                            cursor.execute('''
                                INSERT INTO users (username, email, password_hash, role)
                                VALUES (?, ?, ?, ?)
                            ''', (username, email, hashed, role))
                            conn.commit()
                        return jsonify({'success': True, 'message': 'User created'})
                    except Exception as e:
                        return jsonify({'error': str(e)}), 500
                
                if action == 'update_role':
                    user_id = data.get('user_id')
                    new_role = data.get('role')
                    
                    try:
                        with self.db.get_connection() as conn:
                            cursor = conn.cursor()
                            cursor.execute('UPDATE users SET role = ? WHERE id = ?', (new_role, user_id))
                            conn.commit()
                        return jsonify({'success': True, 'message': 'User role updated'})
                    except Exception as e:
                        return jsonify({'error': str(e)}), 500

                if action == 'delete':
                    user_id = data.get('user_id')
                    if user_id == session['user_id']:
                        return jsonify({'error': 'Cannot delete yourself'}), 400
                    
                    try:
                        with self.db.get_connection() as conn:
                            cursor = conn.cursor()
                            cursor.execute('DELETE FROM users WHERE id = ?', (user_id,))
                            conn.commit()
                        return jsonify({'success': True, 'message': 'User deleted'})
                    except Exception as e:
                        return jsonify({'error': str(e)}), 500

                return jsonify({'error': 'Invalid action'}), 400

            return jsonify({'error': 'Method not allowed'}), 405
        
        @self.app.route('/api/admin/database', methods=['GET', 'POST'])
        def api_database() -> ResponseReturnValue:
            """Database management endpoints"""
            if 'user_id' not in session:
                return jsonify({'error': 'Unauthorized'}), 401
            
            # Verify admin
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('SELECT role FROM users WHERE id = ?', (session['user_id'],))
                user = cursor.fetchone()
                if not user or user['role'] != 'admin':
                    return jsonify({'error': 'Admin access required'}), 403
            
            if request.method == 'GET':
                try:
                    with self.db.get_connection() as conn:
                        cursor = conn.cursor()
                        
                        # Get database stats
                        cursor.execute('SELECT COUNT(*) as count FROM log_entries')
                        log_count = cursor.fetchone()['count']
                        
                        cursor.execute('SELECT COUNT(*) as count FROM alerts')
                        alert_count = cursor.fetchone()['count']
                        
                        cursor.execute('SELECT COUNT(*) as count FROM users')
                        user_count = cursor.fetchone()['count']
                        
                        # Get database file size
                        db_path = self.db.db_path
                        db_size = os.path.getsize(db_path) if os.path.exists(db_path) else 0
                        
                        return jsonify({
                            'success': True,
                            'stats': {
                                'log_entries': log_count,
                                'alerts': alert_count,
                                'users': user_count,
                                'database_size_mb': db_size / (1024*1024),
                                'database_path': db_path
                            }
                        })
                except Exception as e:
                    return jsonify({'error': str(e)}), 500
            
            elif request.method == 'POST':
                action = request.get_json().get('action')
                
                if action == 'backup':
                    try:
                        import shutil
                        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                        backup_name = f"backup_{timestamp}.db"
                        backup_path = os.path.join('backups', backup_name)
                        os.makedirs('backups', exist_ok=True)
                        
                        shutil.copy2(self.db.db_path, backup_path)
                        return jsonify({'success': True, 'backup_file': backup_name})
                    except Exception as e:
                        return jsonify({'error': str(e)}), 500
                
                elif action == 'optimize':
                    try:
                        with self.db.get_connection() as conn:
                            conn.execute('VACUUM')
                            conn.execute('ANALYZE')
                            conn.commit()
                        return jsonify({'success': True, 'message': 'Database optimized'})
                    except Exception as e:
                        return jsonify({'error': str(e)}), 500
                
                elif action == 'clear_old_logs':
                    try:
                        days = int(request.get_json().get('days', 30))
                        with self.db.get_connection() as conn:
                            cursor = conn.cursor()
                            # Delete logs older than specified days
                            cutoff = datetime.now() - timedelta(days=days)
                            cursor.execute('''
                                DELETE FROM log_entries 
                                WHERE timestamp < ?
                            ''', (cutoff.isoformat(),))
                            deleted = cursor.rowcount
                            conn.commit()
                        return jsonify({'success': True, 'deleted': deleted})
                    except Exception as e:
                        return jsonify({'error': str(e)}), 500
                
                return jsonify({'error': 'Invalid action'}), 400

            return jsonify({'error': 'Method not allowed'}), 405
        
        @self.app.route('/api/admin/settings', methods=['GET', 'POST'])
        def api_settings() -> ResponseReturnValue:
            """System settings management"""
            if 'user_id' not in session:
                return jsonify({'error': 'Unauthorized'}), 401
            
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('SELECT role FROM users WHERE id = ?', (session['user_id'],))
                user = cursor.fetchone()
                if not user or user['role'] != 'admin':
                    return jsonify({'error': 'Admin access required'}), 403
            
            if request.method == 'GET':
                try:
                    with self.db.get_connection() as conn:
                        cursor = conn.cursor()
                        cursor.execute('SELECT key, value FROM settings')
                        settings_dict = {row['key']: row['value'] for row in cursor.fetchall()}
                    return jsonify({'success': True, 'settings': settings_dict})
                except Exception as e:
                    return jsonify({'error': str(e)}), 500

            if request.method == 'POST':
                try:
                    data = request.get_json() or {}
                    requested_playbook_type = data.get('active_playbook_type')

                    with self.db.get_connection() as conn:
                        cursor = conn.cursor()
                        for key, value in data.items():
                            cursor.execute('''
                                INSERT OR REPLACE INTO settings (key, value)
                                VALUES (?, ?)
                            ''', (key, str(value)))
                        conn.commit()
                    if requested_playbook_type is not None:
                        try:
                            self._apply_playbook_selection(requested_playbook_type)
                        except Exception as e:
                            return jsonify({'error': f'Failed to apply playbook selection: {e}'}), 400

                    return jsonify({
                        'success': True,
                        'message': 'Settings updated',
                        'active_playbook_type': getattr(self, 'active_playbook_type', 'all')
                    })
                except Exception as e:
                    return jsonify({'error': str(e)}), 500

            return jsonify({'error': 'Method not allowed'}), 405
        
        @self.app.route('/api/anomaly-detection', methods=['GET'])
        def api_anomaly_detection():
            """Detect anomalies in log patterns"""
            if 'user_id' not in session:
                return jsonify({'error': 'Unauthorized'}), 401
            
            try:
                with self.db.get_connection() as conn:
                    cursor = conn.cursor()
                    
                    # Detect anomalies: IPs with unusual activity
                    cursor.execute('''
                        SELECT source_ip, COUNT(*) as count, 
                               GROUP_CONCAT(DISTINCT severity) as severities
                        FROM log_entries
                        WHERE source_ip IS NOT NULL
                        GROUP BY source_ip
                        HAVING count > 50
                        ORDER BY count DESC
                        LIMIT 20
                    ''')
                    ip_anomalies = [dict(row) for row in cursor.fetchall()]
                    
                    # Time-based anomalies
                    cursor.execute('''
                        SELECT strftime('%H', timestamp) as hour,
                               COUNT(*) as count,
                               AVG(CASE WHEN severity IN ('CRITICAL', 'HIGH') THEN 1 ELSE 0 END) * 100 as threat_percentage
                        FROM log_entries
                        GROUP BY hour
                        ORDER BY threat_percentage DESC
                    ''')
                    time_anomalies = [dict(row) for row in cursor.fetchall()]
                    
                    # User activity anomalies
                    cursor.execute('''
                        SELECT user, COUNT(*) as count,
                               SUM(CASE WHEN severity IN ('CRITICAL', 'HIGH') THEN 1 ELSE 0 END) as threat_events
                        FROM log_entries
                        WHERE user IS NOT NULL AND user != ''
                        GROUP BY user
                        HAVING count > 100 OR threat_events > 5
                        ORDER BY threat_events DESC
                    ''')
                    user_anomalies = [dict(row) for row in cursor.fetchall()]
                    
                    return jsonify({
                        'success': True,
                        'ip_anomalies': ip_anomalies,
                        'time_anomalies': time_anomalies,
                        'user_anomalies': user_anomalies
                    })
            except Exception as e:
                return jsonify({'error': str(e)}), 500
        
        @self.app.route('/api/threat-intelligence', methods=['GET'])
        def api_threat_intelligence():
            """Get threat intelligence summary"""
            if 'user_id' not in session:
                return jsonify({'error': 'Unauthorized'}), 401
            
            try:
                with self.db.get_connection() as conn:
                    cursor = conn.cursor()
                    
                    # Top threat patterns
                    cursor.execute('''
                        SELECT ttp_match, COUNT(*) as frequency,
                               GROUP_CONCAT(DISTINCT severity) as severities,
                               MAX(timestamp) as last_seen
                        FROM log_entries
                        WHERE ttp_match IS NOT NULL
                        GROUP BY ttp_match
                        ORDER BY frequency DESC
                        LIMIT 10
                    ''')
                    threat_patterns = [dict(row) for row in cursor.fetchall()]
                    
                    # Malicious IPs
                    cursor.execute('''
                        SELECT source_ip, COUNT(*) as event_count,
                               SUM(CASE WHEN severity = 'CRITICAL' THEN 1 ELSE 0 END) as critical_events,
                               GROUP_CONCAT(DISTINCT ttp_match) as patterns
                        FROM log_entries
                        WHERE source_ip IS NOT NULL AND severity IN ('CRITICAL', 'HIGH')
                        GROUP BY source_ip
                        ORDER BY critical_events DESC
                        LIMIT 15
                    ''')
                    malicious_ips = [dict(row) for row in cursor.fetchall()]
                    
                    return jsonify({
                        'success': True,
                        'threat_patterns': threat_patterns,
                        'malicious_ips': malicious_ips
                    })
            except Exception as e:
                return jsonify({'error': str(e)}), 500
        
        @self.app.route('/api/behavioral-analysis', methods=['GET'])
        def api_behavioral_analysis():
            """Get behavioral anomalies"""
            if 'user_id' not in session:
                return jsonify({'error': 'Unauthorized'}), 401
            
            try:
                behavioral = self.log_manager.detect_behavioral_anomalies()
                privilege_esc = self.log_manager.detect_privilege_escalation()
                lateral_mv = self.log_manager.detect_lateral_movement()
                data_exfil = self.log_manager.detect_data_exfiltration()
                
                return jsonify({
                    'success': True,
                    'behavioral_anomalies': behavioral,
                    'privilege_escalation': privilege_esc[:10],
                    'lateral_movement': lateral_mv,
                    'data_exfiltration': data_exfil[:10]
                })
            except Exception as e:
                return jsonify({'error': str(e)}), 500
        
        @self.app.route('/api/threat-timeline', methods=['GET'])
        def api_threat_timeline():
            """Get threat events timeline"""
            if 'user_id' not in session:
                return jsonify({'error': 'Unauthorized'}), 401
            
            try:
                days = request.args.get('days', 7, type=int)
                timeline = self.log_manager.get_threat_timeline(days)
                
                return jsonify({
                    'success': True,
                    'timeline': timeline
                })
            except Exception as e:
                return jsonify({'error': str(e)}), 500
        
        @self.app.route('/api/export/full-report', methods=['GET'])
        def api_export_full_report():
            """Export comprehensive analysis report"""
            if 'user_id' not in session:
                return jsonify({'error': 'Unauthorized'}), 401
            
            try:
                with self.db.get_connection() as conn:
                    cursor = conn.cursor()
                    
                    # Get all data
                    cursor.execute('''
                        SELECT * FROM log_entries
                        ORDER BY timestamp DESC
                    ''')
                    logs = [dict(row) for row in cursor.fetchall()]
                    
                    cursor.execute('''
                        SELECT * FROM alerts
                        ORDER BY created_at DESC
                    ''')
                    alerts = [dict(row) for row in cursor.fetchall()]
                    
                    stats = self.log_manager.get_statistics()
                
                # Create comprehensive report
                report_data = {
                    'generated_at': datetime.now().isoformat(),
                    'summary': stats,
                    'logs': logs,
                    'alerts': alerts,
                    'total_records': len(logs) + len(alerts)
                }
                
                # Generate CSV export
                output = io.StringIO()
                writer = csv.writer(output)
                
                # Write summary
                writer.writerow(['LOG ANALYSIS REPORT'])
                writer.writerow(['Generated:', datetime.now().strftime('%Y-%m-%d %H:%M:%S')])
                writer.writerow([])
                writer.writerow(['SUMMARY STATISTICS'])
                writer.writerow(['Total Logs', stats.get('total_logs', 0)])
                writer.writerow(['TTP Matches', stats.get('ttp_matches', 0)])
                writer.writerow([])
                writer.writerow(['LOG ENTRIES'])
                writer.writerow(['Timestamp', 'Source', 'Severity', 'Message', 'TTP Match'])
                
                for log in logs[:1000]:  # Limit to 1000 rows
                    writer.writerow([
                        log.get('timestamp', ''),
                        log.get('source_name', ''),
                        log.get('severity', ''),
                        log.get('message', '')[:100],
                        log.get('ttp_match', '')
                    ])
                
                # Return as download
                response = make_response(output.getvalue())
                response.headers['Content-Disposition'] = f'attachment; filename=report_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv'
                response.headers['Content-Type'] = 'text/csv'
                return response
                
            except Exception as e:
                return jsonify({'error': str(e)}), 500
    
    def _start_file_watcher(self):
        """Start file watcher for real-time log monitoring."""
        try:
            # Watch the configured directories (WATCH_DIRS), never the upload staging area.
            # The watcher tails files by byte offset, so appends are ingested exactly once
            # and existing data is never wiped.
            dirs = [resolve_path(d) for d in cfg.watch_dirs]
            self.file_watcher = TailWatcher(self.log_manager, dirs)
            self.file_watcher.start()
            print(f"[System] Started file watcher on {', '.join(dirs)}")
        except Exception as e:
            print(f"[System] Failed to start file watcher: {e}")

    def _stage_and_ingest(self, file_storage, log_format: str):
        """Save an uploaded file to the (unwatched) staging dir, ingest it, remove it.

        Returns (result, error). `error` is a user-facing string or None.
        """
        limit = cfg.max_upload_mb * 1024 * 1024
        file_storage.seek(0, os.SEEK_END)
        size = file_storage.tell()
        file_storage.seek(0)
        if size > limit:
            return None, f'File is too large ({formatFileSize(size)}). Max {cfg.max_upload_mb}MB.'
        safe_name = secure_filename(file_storage.filename or '') or 'uploaded_file'
        source_name = safe_name.rsplit('.', 1)[0] or 'uploaded_file'
        # uuid prefix: two uploads of the same name in the same second no longer collide
        staged = os.path.join(self.upload_dir, f"{uuid.uuid4().hex[:12]}_{safe_name}")
        try:
            with open(staged, 'wb') as f:
                while True:
                    chunk = file_storage.read(1024 * 1024)
                    if not chunk:
                        break
                    f.write(chunk)
            result = self.log_manager.process_log_file(staged, source_name, log_format)
        finally:
            try:
                os.remove(staged)
            except OSError:
                pass
        if not result.get('success'):
            return None, result.get('error', 'Processing failed')
        return result, None
    
    def _load_or_create_secret_key(self) -> str:
        """Return a persistent, non-guessable Flask secret key.

        Priority: FLASK_SECRET_KEY env var, else a locally generated and
        persisted key file (.flask_secret_key) so sessions survive restarts
        without the key ever being a hardcoded constant in source.
        """
        env_key = os.getenv('FLASK_SECRET_KEY')
        if env_key:
            return env_key
        key_path = Path(resolve_path(cfg.secret_key_file))
        try:
            if key_path.exists():
                existing = key_path.read_text(encoding='utf-8').strip()
                if existing:
                    return existing
            new_key = secrets.token_hex(32)
            key_path.write_text(new_key, encoding='utf-8')
            try:
                os.chmod(key_path, 0o600)
            except Exception:
                pass
            return new_key
        except Exception:
            # Ephemeral key (sessions reset on restart) — still never a constant
            return secrets.token_hex(32)

    def _check_login_throttle(self, ip: str, username: str) -> Tuple[bool, int]:
        """Return (locked, seconds_to_wait) for brute-force protection."""
        max_attempts, window = cfg.login_max_attempts, cfg.login_window_seconds
        now = time.time()
        with self._login_lock:
            attempts = [t for t in self._login_attempts.get(ip, []) if now - t < window]
            self._login_attempts[ip] = attempts
            if len(attempts) >= max_attempts:
                return True, max(int(window - (now - attempts[0])), 1)
        return False, 0

    def _record_login_failure(self, ip: str, username: str) -> None:
        with self._login_lock:
            self._login_attempts.setdefault(ip, []).append(time.time())

    def _clear_login_throttle(self, ip: str, username: str) -> None:
        with self._login_lock:
            self._login_attempts.pop(ip, None)

    def _get_base_context(self) -> Dict:
        """Get base template context."""
        alerts_count = 0
        default_pw_warning = False
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM alerts WHERE status = 'new'")
            alerts_count = cursor.fetchone()[0]
            try:
                cursor.execute("SELECT value FROM settings WHERE key = 'admin_default_pw'")
                row = cursor.fetchone()
                default_pw_warning = bool(row and str(row[0]) == '1')
            except Exception:
                default_pw_warning = False

        try:
            incident_counts = self.db.get_incident_counts()
        except Exception:
            incident_counts = {'total': 0, 'open': 0, 'critical': 0}

        return {
            'user': {
                'username': session.get('username', 'Guest'),
                'role': session.get('role', 'guest')
            },
            'alerts_count': alerts_count,
            'incident_counts': incident_counts,
            'default_pw_warning': default_pw_warning,
            'now': datetime.now(),
        }

    def _incident_row_to_view(self, row) -> Dict:
        """Convert a stored incident row into a template-friendly dict."""
        def _loads(value, default):
            try:
                return json.loads(value) if value else default
            except Exception:
                return default
        return {
            'id': row['id'], 'rule_id': row['rule_id'], 'name': row['name'],
            'severity': row['severity'], 'entity': row['entity'],
            'description': row['description'],
            'tactics': _loads(row['tactics'], []),
            'techniques': _loads(row['techniques'], []),
            'log_entry_ids': _loads(row['log_entry_ids'], []),
            'event_count': row['event_count'],
            'first_seen': row['first_seen'], 'last_seen': row['last_seen'],
            'recommended_runbook': row['recommended_runbook'],
            'intel': _loads(row['intel'], []),
            'status': row['status'],
        }
    
    def _render_template(self, template_name: str, **context) -> str:
        """Render template with given context."""
        template_content = self._get_template(template_name)
        
        # Handle template inheritance manually
        if '{% extends "base.html" %}' in template_content:
            # Extract the content block
            import re
            title_match = re.search(r'{%\s*block\s+title\s*%}(.*?){%\s*endblock\s*%}', template_content, re.DOTALL)
            content_match = re.search(r'{%\s*block\s+content\s*%}(.*?){%\s*endblock\s*%}', template_content, re.DOTALL)
            scripts_match = re.search(r'{%\s*block\s+scripts\s*%}(.*?){%\s*endblock\s*%}', template_content, re.DOTALL)
            
            title = title_match.group(1).strip() if title_match else 'Dashboard'
            content = content_match.group(1).strip() if content_match else ''
            scripts = scripts_match.group(1).strip() if scripts_match else ''
            
            # Get base template and inject content
            base_template = self._get_template('base.html')
            base_template = base_template.replace('{% block title %}Dashboard{% endblock %}', title)
            base_template = base_template.replace('{% block content %}{% endblock %}', content)
            base_template = base_template.replace('{% block scripts %}{% endblock %}', scripts)
            
            return render_template_string(base_template, **context)
        else:
            return render_template_string(template_content, **context)

    @staticmethod
    def _safe_truncate(value, length: int = 50, end: str = '...') -> str:
        """Jinja filter that safely truncates any value without raising on None."""
        if value is None:
            return ''
        try:
            text = str(value)
            if len(text) <= length:
                return text
            return text[:length] + end
        except Exception:
            return ''
    
    def _get_template(self, template_name: str) -> str:
        """Get HTML template by name."""
        templates = {
            'base.html': BASE_TEMPLATE,
            'login.html': LOGIN_TEMPLATE,
            'register.html': REGISTER_TEMPLATE,
            'change_password.html': CHANGE_PASSWORD_TEMPLATE,
            'dashboard.html': DASHBOARD_TEMPLATE,
            'upload.html': UPLOAD_TEMPLATE,
            'logs.html': LOGS_TEMPLATE,
            'threats.html': THREATS_TEMPLATE,
            'alerts.html': ALERTS_TEMPLATE,
            'reports.html': REPORTS_TEMPLATE,
            'settings.html': SETTINGS_TEMPLATE,
            'rules.html': RULES_TEMPLATE,
            'view_rules.html': VIEW_RULES_TEMPLATE,
            'edit_playbook.html': EDIT_PLAYBOOK_TEMPLATE,
            'index.html': INDEX_TEMPLATE,
            'playbooks.html': PLAYBOOKS_TEMPLATE,
            'runbook.html': RUNBOOK_TEMPLATE,
            'analytics.html': ANALYTICS_TEMPLATE,
            'ioc_detection.html': IOC_DETECTION_TEMPLATE,
            'ttp_detection.html': TTP_DETECTION_TEMPLATE,
            'incidents.html': INCIDENTS_TEMPLATE,
            'incident_detail.html': INCIDENT_DETAIL_TEMPLATE,
        }
        return templates.get(template_name, f"<h1>Template {template_name} not found</h1>")
    
    def run(self, host=None, port=None, debug=None):
        """Run the application. Defaults come from HOST / PORT / DEBUG (env or .env)."""
        host = host or cfg.host
        port = port or cfg.port
        debug = cfg.debug if debug is None else debug
        print("\n" + "="*60)
        print(f"    {cfg.app_name.upper()}")
        print("="*60)
        print("\nFeatures:")
        print("• Multi-user authentication system")
        print("• SQLite database for portability")
        print("• Wazuh / QRadar / ELK / Sentinel + Syslog, Windows, Apache, JSON, CSV parsing")
        print("• MITRE ATT&CK (14 tactics) and Cyber Kill Chain tagging on every alert")
        print("• Real-time directory watcher and SIEM push API")
        print("• Comprehensive reporting and analytics")
        print(f"\nAdmin account: '{cfg.admin_username}' "
              + ("(password from ADMIN_PASSWORD)" if cfg.admin_password
                 else "(password printed once at first start, or set ADMIN_PASSWORD)"))
        if cfg.ingest_api_keys:
            print(f"SIEM ingestion API: enabled ({len(cfg.ingest_api_keys)} key(s))")
        else:
            print("SIEM ingestion API: disabled (set INGEST_API_KEYS to enable)")
        shown = 'localhost' if host in ('0.0.0.0', '::') else host
        print(f"\nAccess the application at: http://{shown}:{port}")
        print("="*60 + "\n")

        self.app.run(host=host, port=port, debug=debug, use_reloader=False)

# ============================================================================
# HTML TEMPLATES
# ============================================================================

# ============================================================================
# MAIN ENTRY POINT
# ============================================================================

def main():
    """Main entry point."""
    if not HAS_DEPS:
        print("Please install required dependencies:")
        print("pip install flask werkzeug plotly watchdog")
        return 1

    # Start the application (directories are created by the app from configuration)
    app = LogAnalyzerApp()
    app.run()
    return 0

if __name__ == '__main__':
    sys.exit(main())