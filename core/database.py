"""SQLite database layer: Database + ThreatDatabase (Track C)."""
import os, sys, re, json, csv, sqlite3, hashlib, threading, queue, time, zipfile, io, base64, html
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any, Union
from dataclasses import dataclass, field as dc_field, asdict
from collections import defaultdict
from contextlib import contextmanager
from functools import wraps
from werkzeug.security import generate_password_hash, check_password_hash
import secrets
from core.models import formatFileSize, LogEntry, CustomRule, ThreatSignature, Incident
from core.config import settings, resolve_path


# Columns added after the original schema; applied to existing databases in place.
_LOG_ENTRY_MIGRATIONS = (
    ('host', 'TEXT'),
    ('external_id', 'TEXT'),
    ('siem_source', 'TEXT'),
    ('technique_id', 'TEXT'),
    ('tactic', 'TEXT'),
    ('kill_chain', 'TEXT'),
)


_ALERT_MIGRATIONS = (
    ('technique_id', 'TEXT'),
    ('tactic', 'TEXT'),
    ('kill_chain', 'TEXT'),
    ('event_count', 'INTEGER DEFAULT 0'),
    ('source_name', 'TEXT'),
)


class Database:
    """SQLite database manager with thread-safe connections."""

    def __init__(self, db_path=None):
        self.db_path = db_path or resolve_path(settings.db_path)
        parent = os.path.dirname(os.path.abspath(self.db_path))
        if parent:
            os.makedirs(parent, exist_ok=True)
        self._init_db()

    def clear_log_data(self):
        """Clear existing logs and related alerts for a fresh upload."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            # Remove log entries, alerts and incidents to avoid mixing old data
            # with new uploads (incidents reference log_entry ids).
            cursor.execute('DELETE FROM alert_entries')
            cursor.execute('DELETE FROM alerts')
            cursor.execute('DELETE FROM log_entries')
            try:
                cursor.execute('DELETE FROM incidents')
            except sqlite3.OperationalError:
                pass  # table may not exist yet on very old databases
    
    @contextmanager
    def get_connection(self):
        """Context manager for database connections."""
        conn = sqlite3.connect(self.db_path, timeout=10.0, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        # SQL helper so analytics queries use the configured look-back window
        # (IOC_LOOKBACK_DAYS) instead of a literal '-7 days'.
        conn.create_function('lookback_mod', 0, lambda: f'-{max(1, int(settings.ioc_lookback_days))} days')
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()
    
    def _init_db(self):
        """Initialize database tables."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # Users table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT UNIQUE NOT NULL,
                    email TEXT UNIQUE NOT NULL,
                    password_hash TEXT NOT NULL,
                    full_name TEXT,
                    role TEXT DEFAULT 'analyst',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    last_login TIMESTAMP,
                    is_active BOOLEAN DEFAULT 1
                )
            ''')
            
            # Log entries table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS log_entries (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TIMESTAMP NOT NULL,
                    source_name TEXT NOT NULL,
                    severity TEXT NOT NULL,
                    event_type TEXT,
                    message TEXT,
                    raw_log TEXT,
                    source_ip TEXT,
                    dest_ip TEXT,
                    user TEXT,
                    port INTEGER,
                    protocol TEXT,
                    tags TEXT,
                    ttp_match TEXT,
                    anomaly_score REAL DEFAULT 0.0,
                    imported_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # Create indexes
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_log_entries_timestamp ON log_entries(timestamp)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_log_entries_severity ON log_entries(severity)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_log_entries_source_ip ON log_entries(source_ip)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_log_entries_ttp ON log_entries(ttp_match)')

            # In-place migration for databases created before the enterprise schema.
            existing = {r[1] for r in cursor.execute('PRAGMA table_info(log_entries)').fetchall()}
            for col, ctype in _LOG_ENTRY_MIGRATIONS:
                if col not in existing:
                    cursor.execute(f'ALTER TABLE log_entries ADD COLUMN {col} {ctype}')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_log_entries_tactic ON log_entries(tactic)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_log_entries_host ON log_entries(host)')
            # Idempotent SIEM ingestion: the same (platform, id) can only be stored once.
            cursor.execute('''
                CREATE UNIQUE INDEX IF NOT EXISTS uq_log_entries_siem
                ON log_entries(siem_source, external_id)
                WHERE external_id IS NOT NULL AND siem_source IS NOT NULL
            ''')

            # Alert <-> event linkage (every HIGH/CRITICAL event belongs to an alert)
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS alert_entries (
                    alert_id INTEGER NOT NULL,
                    log_entry_id INTEGER NOT NULL,
                    PRIMARY KEY (alert_id, log_entry_id)
                )
            ''')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_alert_entries_entry ON alert_entries(log_entry_id)')

            # Per-file read position for the tailing watcher (survives restarts)
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS ingest_offsets (
                    path TEXT PRIMARY KEY,
                    offset INTEGER NOT NULL DEFAULT 0,
                    size INTEGER NOT NULL DEFAULT 0,
                    inode TEXT,
                    line_count INTEGER NOT NULL DEFAULT 0,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')

            # Alerts table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS alerts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    description TEXT,
                    severity TEXT NOT NULL,
                    log_entry_ids TEXT,
                    source_ips TEXT,
                    affected_hosts TEXT,
                    threat_type TEXT,
                    ttp_match TEXT,
                    status TEXT DEFAULT 'new',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP,
                    resolved_at TIMESTAMP
                )
            ''')
            
            existing_alert_cols = {r[1] for r in cursor.execute('PRAGMA table_info(alerts)').fetchall()}
            for col, ctype in _ALERT_MIGRATIONS:
                if col not in existing_alert_cols:
                    cursor.execute(f'ALTER TABLE alerts ADD COLUMN {col} {ctype}')

            # Settings table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS settings (
                    key TEXT PRIMARY KEY,
                    value TEXT,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')

            # Custom rules table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS custom_rules (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    description TEXT,
                    rule_type TEXT NOT NULL,
                    field TEXT NOT NULL,
                    pattern TEXT NOT NULL,
                    severity TEXT NOT NULL,
                    tags TEXT,
                    enabled BOOLEAN DEFAULT 1,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # Reports table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS reports (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    report_id TEXT UNIQUE NOT NULL,
                    report_type TEXT NOT NULL,
                    generated_by TEXT,
                    generated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    status TEXT DEFAULT 'pending',
                    file_path TEXT,
                    parameters TEXT
                )
            ''')

            # Incidents table (Track D: correlated multi-stage incidents)
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS incidents (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    fingerprint TEXT UNIQUE,
                    rule_id TEXT NOT NULL,
                    name TEXT NOT NULL,
                    severity TEXT NOT NULL,
                    entity TEXT,
                    description TEXT,
                    tactics TEXT,
                    techniques TEXT,
                    log_entry_ids TEXT,
                    event_count INTEGER DEFAULT 0,
                    first_seen TIMESTAMP,
                    last_seen TIMESTAMP,
                    recommended_runbook TEXT,
                    intel TEXT,
                    status TEXT DEFAULT 'open',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_incidents_severity ON incidents(severity)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_incidents_status ON incidents(status)')
            
            # Insert default admin user if not exists
            # No credential is shipped in the code. The first administrator comes from
            # ADMIN_USERNAME / ADMIN_PASSWORD / ADMIN_EMAIL (env or .env). With no
            # ADMIN_PASSWORD a random one-time password is generated and printed once.
            cursor.execute("SELECT COUNT(*) FROM users")
            if cursor.fetchone()[0] == 0:
                admin_user = settings.admin_username
                admin_pw = settings.admin_password
                generated = not admin_pw
                if generated:
                    admin_pw = secrets.token_urlsafe(12)
                cursor.execute('''
                    INSERT INTO users (username, email, password_hash, full_name, role)
                    VALUES (?, ?, ?, ?, ?)
                ''', (admin_user, settings.admin_email, generate_password_hash(admin_pw),
                      'Administrator', 'admin'))
                # Generated passwords are flagged so the UI nags until it is changed
                cursor.execute('''
                    INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)
                ''', ('admin_default_pw', '1' if generated else '0'))
                if generated:
                    print('=' * 64)
                    print(f'  First start: administrator account created.')
                    print(f'  Username: {admin_user}')
                    print(f'  One-time password: {admin_pw}')
                    print('  Shown once. Set ADMIN_PASSWORD to choose your own, or change it in Settings.')
                    print('=' * 64)

            # Existing installs keep whatever flag they had; OR IGNORE preserves a
            # previously cleared '0' across restarts.
            cursor.execute("INSERT OR IGNORE INTO settings (key, value) VALUES ('admin_default_pw', '0')")

            # Default settings are seeded once. OR IGNORE keeps operator changes
            # across restarts (OR REPLACE used to silently reset them on every boot).
            default_settings = [
                ('app_name', settings.app_name),
                ('app_version', '2.0.0'),
                ('retention_days', str(settings.retention_days)),
                ('max_upload_size', str(settings.max_upload_mb)),  # MB
                ('auto_monitor', '1'),
                ('active_playbook_type', 'all'),
                ('ddos_threshold_per_min', str(settings.ddos_threshold_per_min)),
            ]

            for key, value in default_settings:
                cursor.execute('''
                    INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)
                ''', (key, value))

    def get_custom_rules(self, include_disabled: bool = False) -> List[sqlite3.Row]:
        """Fetch custom detection rules."""
        query = "SELECT * FROM custom_rules"
        if not include_disabled:
            query += " WHERE enabled = 1"
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query)
            return cursor.fetchall()

    def add_custom_rule(self, rule: CustomRule) -> None:
        """Insert a new custom rule."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO custom_rules (name, description, rule_type, field, pattern, severity, tags, enabled)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                rule.name,
                rule.description,
                rule.rule_type,
                rule.field,
                rule.pattern,
                rule.severity,
                ','.join(rule.tags),
                1 if rule.enabled else 0
            ))

    # -- Incidents (Track D) --------------------------------------------------
    @staticmethod
    def _incident_fingerprint(inc: Incident) -> str:
        ids = ','.join(str(i) for i in sorted(inc.log_entry_ids))
        raw = f"{inc.rule_id}|{inc.entity}|{ids}"
        return hashlib.sha1(raw.encode('utf-8')).hexdigest()

    def save_incidents(self, incidents: List[Incident]) -> int:
        """Persist correlated incidents. De-duplicates on a stable fingerprint so
        re-running correlation does not create duplicates and analyst status
        changes on existing incidents are preserved. Returns count newly added."""
        added = 0
        with self.get_connection() as conn:
            cursor = conn.cursor()
            for inc in incidents:
                fp = self._incident_fingerprint(inc)
                cursor.execute('''
                    INSERT OR IGNORE INTO incidents
                        (fingerprint, rule_id, name, severity, entity, description,
                         tactics, techniques, log_entry_ids, event_count,
                         first_seen, last_seen, recommended_runbook, intel, status)
                    VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                ''', (
                    fp, inc.rule_id, inc.name, inc.severity, inc.entity, inc.description,
                    json.dumps(inc.tactics), json.dumps(inc.techniques),
                    json.dumps(inc.log_entry_ids), inc.event_count,
                    inc.first_seen.isoformat() if inc.first_seen else None,
                    inc.last_seen.isoformat() if inc.last_seen else None,
                    inc.recommended_runbook, json.dumps(inc.intel), inc.status,
                ))
                added += cursor.rowcount
        return added

    def get_incidents(self, status: Optional[str] = None, limit: int = 500) -> List[sqlite3.Row]:
        """Fetch incidents, most severe then most recent first."""
        query = "SELECT * FROM incidents"
        params: List[Any] = []
        if status and status != 'all':
            query += " WHERE status = ?"
            params.append(status)
        query += '''
            ORDER BY CASE severity
                WHEN 'CRITICAL' THEN 4 WHEN 'HIGH' THEN 3 WHEN 'MEDIUM' THEN 2
                WHEN 'LOW' THEN 1 ELSE 0 END DESC,
                last_seen DESC
            LIMIT ?'''
        params.append(limit)
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            return cursor.fetchall()

    def get_incident(self, incident_id: int) -> Optional[sqlite3.Row]:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM incidents WHERE id = ?", (incident_id,))
            return cursor.fetchone()

    def update_incident_status(self, incident_id: int, status: str) -> None:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("UPDATE incidents SET status = ? WHERE id = ?", (status, incident_id))

    def get_incident_counts(self) -> Dict[str, int]:
        """Counts for dashboards/badges: total, open, and by severity."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM incidents")
            total = cursor.fetchone()[0]
            cursor.execute("SELECT COUNT(*) FROM incidents WHERE status IN ('open','investigating')")
            open_count = cursor.fetchone()[0]
            cursor.execute("SELECT COUNT(*) FROM incidents WHERE severity = 'CRITICAL'")
            critical = cursor.fetchone()[0]
            return {'total': total, 'open': open_count, 'critical': critical}

    def get_log_entries_by_ids(self, ids: List[int]) -> List[sqlite3.Row]:
        """Fetch specific log entries (constituent events of an incident)."""
        if not ids:
            return []
        placeholders = ','.join('?' for _ in ids)
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                f"SELECT * FROM log_entries WHERE id IN ({placeholders}) ORDER BY timestamp",
                list(ids))
            return cursor.fetchall()

# ============================================================================
# THREAT INTELLIGENCE DATABASE
# ============================================================================

class ThreatDatabase:
    """Built-in threat intelligence and TTP signatures."""
    
    SIGNATURES: List[ThreatSignature] = [
        # ===== CREDENTIAL ACCESS =====
        ThreatSignature(
            id="T1110.001", name="Brute Force - Password Guessing",
            description="Multiple failed login attempts detected",
            tactic="Credential Access", technique="Brute Force",
            pattern=r"(failed|invalid|incorrect).*(login|password|auth)",
            severity="HIGH",
            indicators=["failed login", "invalid password", "authentication failure"]
        ),
        ThreatSignature(
            id="T1110.004", name="Password Spraying / Credential Stuffing",
            description="Many usernames attempted from same IP",
            tactic="Credential Access", technique="Brute Force",
            pattern=r"(authentication failure|failed password|invalid user|pam_authenticate).*user",
            severity="HIGH",
            indicators=["many users", "same IP", "auth failure"]
        ),
        ThreatSignature(
            id="T1110.002", name="Account Lockout Abuse",
            description="Account lockout or manipulation events",
            tactic="Credential Access", technique="Account Lockout",
            pattern=r"(account lock(ed|out)|too many failure|lockout threshold)",
            severity="MEDIUM",
            indicators=["lockout", "account disabled"]
        ),
        ThreatSignature(
            id="T1550.002", name="Pass-the-Hash Indicators",
            description="NTLM authentication failures indicative of PtH",
            tactic="Credential Access", technique="Pass the Hash",
            pattern=r"(NTLM|Kerberos).*fail|STATUS_LOGON_FAILURE|0xc000006d",
            severity="HIGH",
            indicators=["NTLM fail", "0xc000006d", "pass the hash"]
        ),
        
        # ===== EXECUTION / MALWARE =====
        ThreatSignature(
            id="T1059.001", name="Suspicious PowerShell Execution",
            description="PowerShell execution with suspicious parameters",
            tactic="Execution", technique="Command and Scripting Interpreter",
            pattern=r"powershell.*(-enc|-encodedcommand|-exec\s*bypass|-nop|iex|invoke-webrequest)",
            severity="CRITICAL",
            indicators=["powershell", "-encodedcommand", "bypass", "iex"]
        ),
        ThreatSignature(
            id="T1203", name="Exploit Signatures",
            description="Exploit attempts seen in logs",
            tactic="Initial Access", technique="Exploitation",
            pattern=r"(SURICATA|ET\s+PROTOCOL|ET\s+EXPLOIT|ALERT).*exploit",
            severity="CRITICAL",
            indicators=["SURICATA ALERT", "ET EXPLOIT"]
        ),
        ThreatSignature(
            id="T1055", name="Process Injection",
            description="Potential process injection detected",
            tactic="Defense Evasion", technique="Process Injection",
            pattern=r"(inject|hollowing|dll.*load|createremotethread)",
            severity="CRITICAL",
            indicators=["injection", "hollowing", "remote thread"]
        ),
        ThreatSignature(
            id="T1105", name="Executable Download",
            description="Download of PE/Executable files",
            tactic="Command and Control", technique="Ingress Tool Transfer",
            pattern=r"(GET|POST)\s+[^\s]*\.(exe|dll|msi|bat|ps1)(\s|$)|application/x-msdownload",
            severity="HIGH",
            indicators=[".exe", ".dll", "x-msdownload"]
        ),
        
        # ===== PERSISTENCE / PRIVILEGE ESCALATION =====
        ThreatSignature(
            id="T1053.005", name="Scheduled Task Creation",
            description="New scheduled task created - persistence indicator",
            tactic="Persistence", technique="Scheduled Task",
            pattern=r"(schtasks|at\.exe|cron).*(/create|add)",
            severity="MEDIUM",
            indicators=["schtasks", "task scheduler", "cron"]
        ),
        ThreatSignature(
            id="T1547", name="Registry Run Persistence",
            description="Registry Run/RunOnce modification",
            tactic="Persistence", technique="Boot or Logon Autostart Execution",
            pattern=r"(HK(LM|CU)\\Software\\Microsoft\\Windows\\CurrentVersion\\Run|RunOnce)",
            severity="HIGH",
            indicators=["Run key", "autorun"]
        ),
        ThreatSignature(
            id="T1136.001", name="Local Account Creation",
            description="New local user account created",
            tactic="Persistence", technique="Create Account",
            pattern=r"(net\s+user|useradd|adduser).*(/add|create)",
            severity="HIGH",
            indicators=["net user", "account created"]
        ),
        ThreatSignature(
            id="T1098", name="Account Manipulation",
            description="Account privileges modified or granted",
            tactic="Persistence", technique="Account Manipulation",
            pattern=r"(net\s+localgroup\s+administrators\s+.+/add|usermod\s+-aG\s+sudo)",
            severity="HIGH",
            indicators=["Administrators group", "sudoers"]
        ),
        
        # ===== LATERAL MOVEMENT =====
        ThreatSignature(
            id="T1021.001", name="RDP Exploitation",
            description="RDP connection attempt detected",
            tactic="Lateral Movement", technique="Remote Services",
            pattern=r"(rdp|remote desktop|3389|mstsc|ms-wbt-server)",
            severity="MEDIUM",
            indicators=["RDP", "port 3389", "mstsc"]
        ),
        ThreatSignature(
            id="T1021.002", name="SMB/ADMIN$ Lateral Movement",
            description="Access to admin shares or SMB exec",
            tactic="Lateral Movement", technique="SMB/Windows Admin Shares",
            pattern=r"(ADMIN\$|C\$|smbclient\s+-L|psexec|wmic\s+.*process\s+call\s+create|winrm)",
            severity="HIGH",
            indicators=["ADMIN$", "psexec", "wmic", "winrm"]
        ),
        ThreatSignature(
            id="T1570", name="Lateral Tool Transfer",
            description="Tools being transferred for lateral movement",
            tactic="Lateral Movement", technique="Lateral Tool Transfer",
            pattern=r"(mimikatz|psexec|nmap|hashcat|wce\.exe|fgdump)",
            severity="HIGH",
            indicators=["mimikatz", "psexec", "nmap"]
        ),
        
        # ===== DISCOVERY / RECONNAISSANCE =====
        ThreatSignature(
            id="T1046", name="Port Scanning",
            description="Multiple ports probed from single source",
            tactic="Discovery", technique="Network Service Scanning",
            pattern=r"(nmap|masscan|zmap|SYN\s+scan)",
            severity="MEDIUM",
            indicators=["nmap", "SYN scan", "port scan"]
        ),
        ThreatSignature(
            id="T1018", name="Host/Ping Sweep",
            description="ICMP echo requests to multiple hosts",
            tactic="Discovery", technique="Remote System Discovery",
            pattern=r"(ICMP\s+(echo|ping)|ping\s+-c|fping)",
            severity="MEDIUM",
            indicators=["ICMP echo", "ping sweep"]
        ),
        ThreatSignature(
            id="T1592", name="Service Enumeration",
            description="Service/version detection probes",
            tactic="Discovery", technique="Service Discovery",
            pattern=r"(enum4linux|rpcinfo|snmpwalk|ldapsearch)",
            severity="MEDIUM",
            indicators=["enum4linux", "snmpwalk", "ldapsearch"]
        ),
        ThreatSignature(
            id="T1087", name="Web Directory Scanning",
            description="Bursts of 404s indicative of dir scanning",
            tactic="Discovery", technique="Web Enumeration",
            pattern=r"robots\.txt|admin\.php|wp-login\.php|\.git/HEAD",
            severity="MEDIUM",
            indicators=["404 burst", "robots.txt", "admin.php"]
        ),
        
        # ===== WEB ATTACKS =====
        ThreatSignature(
            id="T1190-SQLi", name="SQL Injection Attempt",
            description="SQL injection payloads detected",
            tactic="Initial Access", technique="Exploit Public-Facing Application",
            pattern=r"(\bUNION\s+SELECT\b|information_schema|or\s+1=1|sleep\(|benchmark\(|--|;\s*shutdown)",
            severity="HIGH",
            indicators=["UNION SELECT", "1=1", "information_schema"]
        ),
        ThreatSignature(
            id="T1190-XSS", name="Cross-site Scripting",
            description="XSS attack patterns detected",
            tactic="Initial Access", technique="Exploit Public-Facing Application",
            pattern=r"(<script|onerror=|onload=|javascript:|data:text|%3Cscript%3E|alert\()",
            severity="HIGH",
            indicators=["<script>", "onerror", "alert("]
        ),
        ThreatSignature(
            id="T1190-CMDI", name="Command Injection",
            description="Command injection metacharacters detected",
            tactic="Initial Access", technique="Exploit Public-Facing Application",
            pattern=r"(;|\|\||\|\s*whoami|`[^`]+`|\$\([^)]+\))",
            severity="HIGH",
            indicators=[";", "||", "command injection"]
        ),
        ThreatSignature(
            id="T1006", name="Path Traversal",
            description="Directory traversal sequences detected",
            tactic="Discovery", technique="Direct Volume Access",
            pattern=r"\.\./|%2e%2e/|\b/etc/passwd\b|C:\\Windows\\System32\\config\\SAM",
            severity="HIGH",
            indicators=["../", "/etc/passwd", "path traversal"]
        ),
        ThreatSignature(
            id="T1190-Upload", name="File Upload Abuse",
            description="Suspicious file upload attempts",
            tactic="Exfiltration", technique="Web Service",
            pattern=r"(multipart/form-data|POST\s+.*(upload|file|image).*(\.php|\.asp|\.jsp))",
            severity="HIGH",
            indicators=["multipart", "upload", ".php"]
        ),
        
        # ===== DENIAL OF SERVICE =====
        ThreatSignature(
            id="T1498", name="Network Denial of Service",
            description="Indicators of DoS/DDoS present in logs",
            tactic="Impact", technique="Network Denial of Service",
            pattern=r"(syn\s*flood|udp\s*flood|icmp\s*flood|slowloris|http\s*flood|rud(y|y)|ddos|denial\s+of\s+service|dos\s+attack|rate\s*limit\s*exceeded|too\s*many\s*connections|503\s*service\s*unavailable)",
            severity="CRITICAL",
            indicators=["SYN flood", "UDP flood", "DDoS", "Rate limit exceeded"]
        ),
        ThreatSignature(
            id="T1498.002", name="Reflection/Amplification DoS",
            description="Reflection/amplification patterns observed",
            tactic="Impact", technique="Reflection/Amplification",
            pattern=r"(ntp\s+monlist|ssdp|dns\s+amplification|chargen|memcached\s+amplification)",
            severity="CRITICAL",
            indicators=["NTP monlist", "SSDP", "DNS amplification", "Chargen"]
        ),
        
        # ===== COMMAND & CONTROL =====
        ThreatSignature(
            id="T1071.001", name="C2 Beaconing Over HTTP",
            description="C2 communication over HTTP/HTTPS",
            tactic="Command and Control", technique="Application Layer Protocol",
            pattern=r"(beacon|call\s*back|\bc2\b|command[ .-]?control|c2\.)",
            severity="CRITICAL",
            indicators=["beacon", "callback", "C2 server"]
        ),
        ThreatSignature(
            id="T1048.001", name="DNS Tunneling",
            description="DNS exfiltration or tunneling detected",
            tactic="Exfiltration", technique="DNS Tunneling",
            pattern=r"([a-z0-9\-]{8,}\.){4,}[a-z]{2,}|dns.*tunnel|dns.*exfil",
            severity="HIGH",
            indicators=["DNS tunnel", "long DNS query"]
        ),
        
        # ===== EXFILTRATION =====
        ThreatSignature(
            id="T1048.003", name="Data Exfiltration",
            description="Large data transfer or archive detected",
            tactic="Exfiltration", technique="Exfiltration Over Alternative Protocol",
            pattern=r"(upload|exfil|transfer).*(\d{6,}|large|bulk|mb|gb)|\.(zip|rar|7z|tar\.gz)",
            severity="CRITICAL",
            indicators=["large transfer", "bulk upload", ".zip"]
        ),
        ThreatSignature(
            id="T1030", name="Mass File Deletion",
            description="Bulk file deletion suspicious pattern",
            tactic="Impact", technique="Data Destruction",
            pattern=r"(delete.*\*|rm\s+-rf|format|cipher\s+/w)",
            severity="HIGH",
            indicators=["mass delete", "cipher /w"]
        ),
        
        # ===== DEFENSE EVASION / IMPACT =====
        ThreatSignature(
            id="T1498", name="DDoS - Flood Attack",
            description="SYN/UDP/ICMP flood patterns detected",
            tactic="Impact", technique="Network Denial of Service",
            pattern=r"(\bSYN\b|\bUDP\b|\bICMP\b).*flood|DDoS|DoS",
            severity="HIGH",
            indicators=["SYN flood", "UDP flood", "DDoS"]
        ),
        ThreatSignature(
            id="T1561", name="HTTP Flood/Application DDoS",
            description="HTTP POST/GET flood from single source",
            tactic="Impact", technique="Denial of Service",
            pattern=r"(POST|GET).*flood|http.*dos",
            severity="HIGH",
            indicators=["HTTP flood", "POST flood"]
        ),
        ThreatSignature(
            id="T1562", name="Security Tool Disabling",
            description="Antivirus or security tools disabled",
            tactic="Defense Evasion", technique="Impair Defenses",
            pattern=r"(Defender.*(disabled|turned off)|antivirus.*disabled|firewall.*disabled)",
            severity="CRITICAL",
            indicators=["Defender disabled", "AV disabled"]
        ),
        ThreatSignature(
            id="T1070.006", name="System Time Tampering",
            description="System time modified or changed",
            tactic="Defense Evasion", technique="Timestomp",
            pattern=r"(system time (changed|modified)|w32tm|time service)",
            severity="MEDIUM",
            indicators=["time changed", "w32tm"]
        ),
        
        # ===== INSIDER / MISUSE =====
        ThreatSignature(
            id="T1020", name="Insider Threat - Mass File Access",
            description="Bulk file access or data collection",
            tactic="Collection", technique="Data Collection",
            pattern=r"(opened file|read file|copied)\s+.*\.(docx|xlsx|pdf|csv|pptx)",
            severity="MEDIUM",
            indicators=["mass access", "bulk copy"]
        ),
        ThreatSignature(
            id="T1052", name="USB/Removable Media",
            description="USB storage device usage",
            tactic="Exfiltration", technique="Physical Medium",
            pattern=r"(USBSTOR|USB.*(installed|connected)|Removable.*Storage)",
            severity="MEDIUM",
            indicators=["USB device", "device install"]
        ),
        
        # ===== MISCONFIGURATION =====
        ThreatSignature(
            id="T1909", name="Weak Cryptography",
            description="Weak TLS/SSL or encryption detected",
            tactic="Defense Evasion", technique="",
            pattern=r"(TLS\s*1\.0|TLS\s*1\.1|SSLv3|weak cipher|md5|sha1)",
            severity="MEDIUM",
            indicators=["TLS1.0", "SSLv3", "weak cipher"]
        ),
        ThreatSignature(
            id="T1914", name="Firewall Misconfiguration",
            description="Allow-all or overly permissive rules",
            tactic="Defense Evasion", technique="",
            pattern=r"(ACCEPT\s+all|permit\s+ip\s+any\s+any|0\.0\.0\.0/0\s+allow)",
            severity="MEDIUM",
            indicators=["any any", "ACCEPT all", "0.0.0.0"]
        ),
        
        # ===== OCFS (ORACLE CLUSTER FILE SYSTEM) SPECIFIC =====
        ThreatSignature(
            id="OCFS-001", name="OCFS Node Eviction",
            description="Cluster node evicted due to communication failure or recovery",
            tactic="Impact", technique="Service Disruption",
            pattern=r"(node.*evicted|evict node|heartbeat.*failed|node.*offline|cluster.*split)",
            severity="HIGH",
            indicators=["node evicted", "heartbeat failed", "cluster split"]
        ),
        ThreatSignature(
            id="OCFS-002", name="OCFS Disk Lock Timeout",
            description="DLM lock timeout or deadlock detected in cluster",
            tactic="Impact", technique="Denial of Service",
            pattern=r"(lock timeout|dlm.*timeout|deadlock|lock.*wait|recovery.*failed)",
            severity="HIGH",
            indicators=["lock timeout", "deadlock", "dlm timeout"]
        ),
        ThreatSignature(
            id="OCFS-003", name="OCFS Recovery Failure",
            description="Cluster recovery failed or inconsistency detected",
            tactic="Impact", technique="Data Destruction",
            pattern=r"(recovery failed|inconsistent state|unable to recover|recovery.*error|fsck)",
            severity="CRITICAL",
            indicators=["recovery failed", "inconsistent state", "fsck error"]
        ),
        ThreatSignature(
            id="OCFS-004", name="OCFS Permission Violation",
            description="Unauthorized OCFS resource access attempt",
            tactic="Credential Access", technique="Unauthorized Access",
            pattern=r"(permission denied|EACCES|not authorized|access denied).*ocfs",
            severity="MEDIUM",
            indicators=["permission denied", "not authorized"]
        ),
        ThreatSignature(
            id="OCFS-005", name="OCFS Heartbeat Loss",
            description="Cluster member lost heartbeat communication",
            tactic="Impact", technique="Service Disruption",
            pattern=r"(heartbeat.*lost|no heartbeat|network.*unreachable|connection.*timeout)",
            severity="HIGH",
            indicators=["heartbeat lost", "no heartbeat", "network unreachable"]
        ),
        ThreatSignature(
            id="OCFS-006", name="OCFS Quorum Failure",
            description="Cluster lost quorum or majority",
            tactic="Impact", technique="Denial of Service",
            pattern=r"(quorum.*fail|lost quorum|no quorum|majority fail|minority partition)",
            severity="CRITICAL",
            indicators=["quorum fail", "lost quorum", "minority partition"]
        ),
        ThreatSignature(
            id="OCFS-007", name="OCFS File Corruption",
            description="Corrupted inodes or block group descriptors detected",
            tactic="Impact", technique="Data Destruction",
            pattern=r"(inode.*corrupt|block.*corrupt|checksum.*fail|bad block|bad inode)",
            severity="CRITICAL",
            indicators=["inode corrupt", "checksum fail", "bad block"]
        ),
        ThreatSignature(
            id="OCFS-008", name="OCFS Disk Space Critical",
            description="Cluster filesystem running critically low on space",
            tactic="Impact", technique="Resource Exhaustion",
            pattern=r"(disk space|out of space|ENOSPC|no space left|filesystem full)",
            severity="HIGH",
            indicators=["out of space", "ENOSPC", "filesystem full"]
        ),
    ]
    
    KNOWN_MALICIOUS_IPS = set()
    SUSPICIOUS_PORTS = set()

# ============================================================================
# LOG PARSER
