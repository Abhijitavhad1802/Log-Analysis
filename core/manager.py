"""Log management + file watcher: LogManager, LogFileHandler (Track C)."""
import os, sys, re, json, csv, sqlite3, hashlib, threading, queue, time, zipfile, io, base64, html
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any, Union
from dataclasses import dataclass, field as dc_field, asdict
from collections import defaultdict
from contextlib import contextmanager
from functools import wraps
from werkzeug.security import generate_password_hash, check_password_hash
# generate_threat_pdf_report() builds its HTTP response directly
from flask import jsonify, make_response
try:
    import plotly.graph_objects as go
    import plotly.io as pio
except Exception:
    go = None; pio = None
try:
    from reportlab.lib.pagesizes import letter, A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak
    from reportlab.lib import colors
    HAS_REPORTLAB = True
except ImportError:
    HAS_REPORTLAB = False
from core.models import formatFileSize, LogEntry, CustomRule, ThreatSignature, Incident
from core.database import Database, ThreatDatabase
from core.parsers import LogParser
from core.detection import ThreatDetector
from core.correlation import CorrelationEngine
from core.threat_intel import ThreatIntel
from core import playbook_store
from core import paths
from core.config import settings
from core.ingest import Ingestor


class LogManager:
    """Manages log collection, storage, and analysis."""
    
    def __init__(self, db: Database, playbook_rules: Optional[List[Dict]] = None):
        self.db = db
        self.custom_rules = self._load_custom_rules()
        self.playbook_rules = playbook_rules or []
        self.detector = ThreatDetector(self.custom_rules, self.playbook_rules)
        self.playbook_paths = {
            'windows': paths.playbook_file('playbooks_windows.json'),
            'linux': paths.playbook_file('playbooks_linux.json'),
            'mac': paths.playbook_file('playbooks_mac.json')
        }
        # Track D: correlation + threat-intel enrichment
        try:
            ddos_value = self.get_setting(
                'correlation_ddos_threshold',
                str(settings.corr_ddos_events)
            )
            ddos_thr = int(ddos_value) if ddos_value is not None else settings.corr_ddos_events
        except (TypeError, ValueError):
            ddos_thr = settings.corr_ddos_events
        self.correlation_engine = CorrelationEngine(ddos_threshold=ddos_thr)
        self.threat_intel = ThreatIntel()
        # Alert-safe ingestion pipeline shared by uploads, the watcher and the SIEM API
        self.ingestor = Ingestor(self)

    def get_setting(self, key: str, default: Optional[str] = None) -> Optional[str]:
        """Read a single value from the settings table (safe fallback)."""
        try:
            with self.db.get_connection() as conn:
                cur = conn.cursor()
                cur.execute("SELECT value FROM settings WHERE key = ?", (key,))
                row = cur.fetchone()
                return row[0] if row else default
        except Exception:
            return default

    # -- Correlation / incidents (Track D) ------------------------------------
    def run_correlation(self, limit: int = 5000) -> Dict[str, int]:
        """Correlate stored log events into incidents, enrich, and persist.

        Returns {'found': total correlated this run, 'new': newly stored}."""
        with self.db.get_connection() as conn:
            cur = conn.cursor()
            cur.execute('''
                SELECT id, timestamp, source_ip, dest_ip, user, severity,
                       event_type, message, raw_log, tags, ttp_match,
                       tactic, technique_id, kill_chain, host
                FROM log_entries
                ORDER BY timestamp DESC
                LIMIT ?
            ''', (limit,))
            rows = [dict(r) for r in cur.fetchall()]
        incidents = self.correlation_engine.correlate(rows)
        # pick up any newly-added IOC feed without a restart
        try:
            self.threat_intel.load(force=False)   # reloads only when the feed file changed
        except Exception:
            pass
        for inc in incidents:
            self._enrich_incident(inc)
        new = self.db.save_incidents(incidents)
        return {'found': len(incidents), 'new': new}

    def _enrich_incident(self, inc: Incident) -> None:
        """Attach threat-intel notes and a recommended runbook to an incident."""
        try:
            inc.intel = self.threat_intel.enrich_entity(inc.entity)
        except Exception:
            inc.intel = []
        try:
            for pb in playbook_store.PLAYBOOKS:
                mitre = pb.get('mitre', []) or []
                if any(any(t == m or t.startswith(m) for m in mitre) for t in inc.techniques):
                    inc.recommended_runbook = pb.get('id')
                    break
        except Exception:
            pass
    
    def update_playbook_rules(self, playbook_rules: List[Dict]):
        """Update playbook rules in the detector."""
        self.playbook_rules = playbook_rules
        self.detector.update_playbook_rules(playbook_rules)

    def _load_custom_rules(self) -> List[CustomRule]:
        """Load enabled custom rules from database."""
        rows = self.db.get_custom_rules(include_disabled=False)
        rules: List[CustomRule] = []
        for row in rows:
            rules.append(CustomRule(
                id=row['id'],
                name=row['name'],
                description=row['description'] or '',
                rule_type=row['rule_type'],
                field=row['field'],
                pattern=row['pattern'],
                severity=row['severity'],
                tags=[t for t in (row['tags'] or '').split(',') if t],
                enabled=bool(row['enabled']),
            ))
        return rules

    def add_custom_rule(self, rule: CustomRule):
        """Persist a new custom rule and refresh detector."""
        self.db.add_custom_rule(rule)
        self.custom_rules = self._load_custom_rules()
        self.detector.update_custom_rules(self.custom_rules)

    def get_custom_rules(self, include_disabled: bool = True) -> List[CustomRule]:
        rows = self.db.get_custom_rules(include_disabled)
        rules: List[CustomRule] = []
        for row in rows:
            rules.append(CustomRule(
                id=row['id'],
                name=row['name'],
                description=row['description'] or '',
                rule_type=row['rule_type'],
                field=row['field'],
                pattern=row['pattern'],
                severity=row['severity'],
                tags=[t for t in (row['tags'] or '').split(',') if t],
                enabled=bool(row['enabled']),
            ))
        return rules
    
    def get_playbook_rules(self, os_filter: str = 'all') -> List[Dict]:
        """Load playbook rules from playbooks.json file."""
        all_rules = []
        
        playbook_file = paths.playbook_file('playbooks.json')
        if not os.path.exists(playbook_file):
            return []
        
        try:
            with open(playbook_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
                playbooks = data.get('playbooks', [])
                
                for pb in playbooks:
                    # Extract OS type from event_types
                    event_types = pb.get('event_types', [])
                    os_types = set()
                    
                    if any(et in ['windows_event', 'windows_security', 'windows'] for et in event_types):
                        os_types.add('windows')
                    if any(et in ['linux_syslog', 'linux_auth', 'linux'] for et in event_types):
                        os_types.add('linux')
                    if any(et in ['macos_unified', 'macos_system', 'macos'] for et in event_types):
                        os_types.add('mac')
                    
                    # If multiple OS or generic events, mark as applicable to filtered OS
                    if not os_types or len(event_types) > 3:
                        os_types = {'windows', 'linux', 'mac'}
                    
                    # Filter based on os_filter
                    if os_filter != 'all':
                        if os_filter.lower() not in os_types:
                            continue
                    
                    # Create rule entry
                    rule = {
                        'id': pb.get('id', ''),
                        'name': pb.get('name', ''),
                        'description': pb.get('description', ''),
                        'severity': pb.get('severity', 'Medium'),
                        'category': pb.get('category', 'General'),
                        'pattern': str(pb.get('conditions', {})),
                        'event_types': event_types,
                        'mitre': pb.get('mitre', []),
                        'tags': pb.get('tags', []),
                        'enabled': True,
                        'os': ', '.join(sorted(os_types)),
                        'remediation': pb.get('remediation', [])
                    }
                    all_rules.append(rule)
                    
        except Exception as e:
            print(f"Error loading playbooks from {playbook_file}: {e}")
            import traceback
            traceback.print_exc()
        
        return all_rules
    
    def update_playbook_rule(self, rule_data: Dict) -> bool:
        """Update a playbook rule in the appropriate OS-specific file."""
        try:
            os_type = rule_data.get('os', '').lower()
            if os_type not in self.playbook_paths:
                return False
            
            filepath = self.playbook_paths[os_type]
            if not os.path.exists(filepath):
                return False
            
            with open(filepath, 'r') as f:
                data = json.load(f)
            
            # Find and update the rule
            rules = data.get('rules', [])
            for i, rule in enumerate(rules):
                if rule.get('id') == rule_data.get('id'):
                    # Update fields
                    rules[i].update({
                        'name': rule_data.get('name'),
                        'description': rule_data.get('description'),
                        'severity': rule_data.get('severity'),
                        'category': rule_data.get('category'),
                        'pattern': rule_data.get('pattern'),
                        'enabled': rule_data.get('enabled', True)
                    })
                    break
            
            # Save back to file
            data['rules'] = rules
            with open(filepath, 'w') as f:
                json.dump(data, f, indent=2)
            
            return True
        except Exception as e:
            print(f"Error updating playbook rule: {e}")
            return False
    
    def delete_playbook_rule(self, rule_id: str, os_type: Optional[str] = 'all') -> bool:
        """Delete a playbook rule from one or more OS-specific files.

        If `os_type` is 'all' or None, attempt deletion from all known playbook files.
        Returns True if at least one deletion succeeded.
        """
        try:
            deleted_any = False
            targets = []
            if not os_type or str(os_type).lower() == 'all':
                targets = list(self.playbook_paths.values())
            else:
                ot = str(os_type).lower()
                if ot in self.playbook_paths:
                    targets = [self.playbook_paths[ot]]
                else:
                    return False

            for filepath in targets:
                try:
                    if not os.path.exists(filepath):
                        continue
                    with open(filepath, 'r', encoding='utf-8') as f:
                        data = json.load(f)

                    rules = data.get('rules', [])
                    new_rules = [r for r in rules if r.get('id') != rule_id]
                    if len(new_rules) != len(rules):
                        data['rules'] = new_rules
                        with open(filepath, 'w', encoding='utf-8') as f:
                            json.dump(data, f, indent=2)
                        deleted_any = True
                except Exception:
                    continue

            return deleted_any
        except Exception as e:
            print(f"Error deleting playbook rule: {e}")
            return False
    
    def process_log_file(self, file_path: str, source_name: str, log_format: str = 'auto',
                         refresh: bool = False) -> Dict:
        """Ingest a whole log file through the alert-safe pipeline.

        The file is streamed (bounded memory). Return keys are a superset of the
        historical ones: success, count, source, critical_count, high_count,
        ttp_matches, plus received/stored/duplicates/failed/alerts accounting.
        """
        try:
            if refresh:
                self.db.clear_log_data()
            skip_header = str(file_path).lower().endswith('.csv')
            with open(file_path, 'r', encoding='utf-8', errors='replace') as f:
                result = self.ingestor.ingest_lines(f, source_name, log_format, skip_csv_header=skip_header)
            result['source'] = source_name
            return result
        except Exception as e:
            return {'success': False, 'error': str(e)}

    def ingest_siem(self, payload: str, fmt: Optional[str], source_name: str) -> Dict:
        """Ingest a SIEM push/export payload (Wazuh, QRadar, ELK, Sentinel, LEEF, CEF)."""
        try:
            return self.ingestor.ingest_siem_payload(payload, fmt, source_name)
        except Exception as e:
            return {'success': False, 'error': str(e)}
    def search_logs(self, search_params: Dict) -> Tuple[List[Dict], int]:
        """Search logs based on parameters with enhanced filtering."""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            
            # Build query with proper parameter handling
            query = "SELECT * FROM log_entries WHERE 1=1"
            params = []
            
            if search_params.get('search_query'):
                query += " AND (LOWER(message) LIKE ? OR LOWER(raw_log) LIKE ? OR LOWER(source_name) LIKE ?)"
                search_term = f"%{search_params['search_query'].lower()}%"
                params.extend([search_term, search_term, search_term])
            
            if search_params.get('severity') and search_params['severity'] != 'all':
                query += " AND severity = ?"
                params.append(search_params['severity'].upper())
            
            if search_params.get('source'):
                query += " AND source_name LIKE ?"
                params.append(f"%{search_params['source']}%")
            
            if search_params.get('source_ip'):
                query += " AND source_ip LIKE ?"
                params.append(f"%{search_params['source_ip']}%")
            
            if search_params.get('user'):
                query += " AND user LIKE ?"
                params.append(f"%{search_params['user']}%")
            
            if search_params.get('event_type'):
                query += " AND event_type LIKE ?"
                params.append(f"%{search_params['event_type']}%")
            
            if search_params.get('date_from'):
                query += " AND DATE(timestamp) >= ?"
                params.append(search_params['date_from'])
            
            if search_params.get('date_to'):
                query += " AND DATE(timestamp) <= ?"
                params.append(search_params['date_to'])
            
            # Handle tags search
            if search_params.get('tags'):
                tags = search_params['tags'].split(',')
                tag_conditions = []
                for tag in tags:
                    if tag.strip():
                        tag_conditions.append("tags LIKE ?")
                        params.append(f"%{tag.strip()}%")
                if tag_conditions:
                    query += " AND (" + " OR ".join(tag_conditions) + ")"
            
            # Get total count for pagination
            count_query = f"SELECT COUNT(*) FROM ({query})"
            cursor.execute(count_query, params)
            total = cursor.fetchone()[0]
            
            # Add sorting
            sort_field = search_params.get('sort', 'timestamp')
            sort_order = search_params.get('order', 'desc')
            valid_sort_fields = ['timestamp', 'severity', 'source_name', 'source_ip', 'user']
            if sort_field not in valid_sort_fields:
                sort_field = 'timestamp'
            query += f" ORDER BY {sort_field} {sort_order.upper()}"
            
            # Add pagination
            page = search_params.get('page', 1)
            per_page = search_params.get('per_page', 50)
            offset = (page - 1) * per_page
            query += " LIMIT ? OFFSET ?"
            params.extend([per_page, offset])
            
            # Execute query
            cursor.execute(query, params)
            logs = [dict(row) for row in cursor.fetchall()]
            
            # Parse tags and add additional fields
            for log in logs:
                if log['tags']:
                    log['tags_list'] = [t.strip() for t in log['tags'].split(',') if t.strip()]
                else:
                    log['tags_list'] = []
                
                # Format timestamp for display
                if log['timestamp']:
                    try:
                        log['display_time'] = log['timestamp'].split('.')[0]  # Remove milliseconds
                    except:
                        log['display_time'] = log['timestamp']
                
                # Truncate message for display
                if log['message'] and len(log['message']) > 200:
                    log['short_message'] = log['message'][:197] + "..."
                else:
                    log['short_message'] = log['message'] or ""
            
            return logs, total

    def get_statistics(self) -> Dict:
        """Get log statistics."""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            
            stats = {}
            
            # Total logs count
            cursor.execute("SELECT COUNT(*) FROM log_entries")
            stats['total_logs'] = cursor.fetchone()[0] or 0
            
            # Severity distribution - ensure all severities are included
            cursor.execute("SELECT severity, COUNT(*) FROM log_entries GROUP BY severity")
            severity_data = dict(cursor.fetchall())
            
            # Ensure all severity levels exist in the result
            for severity in ['CRITICAL', 'HIGH', 'MEDIUM', 'LOW', 'INFO']:
                if severity not in severity_data:
                    severity_data[severity] = 0
            
            stats['severity_dist'] = severity_data
            
            # Rest of the existing code remains the same...
            # Top sources
            cursor.execute("SELECT source_name, COUNT(*) FROM log_entries GROUP BY source_name ORDER BY COUNT(*) DESC LIMIT 10")
            stats['top_sources'] = cursor.fetchall()
            
            # TTP matches
            cursor.execute("SELECT COUNT(*) FROM log_entries WHERE ttp_match IS NOT NULL")
            stats['ttp_matches'] = cursor.fetchone()[0] or 0
            
            # Recent threats
            cursor.execute('''
                SELECT timestamp, source_name, severity, message, ttp_match 
                FROM log_entries 
                WHERE severity IN ('CRITICAL', 'HIGH') 
                ORDER BY timestamp DESC LIMIT 10
            ''')
            stats['recent_threats'] = cursor.fetchall()
            
            # Hourly distribution
            cursor.execute("SELECT strftime('%H', timestamp) as hour, COUNT(*) FROM log_entries GROUP BY hour ORDER BY hour")
            stats['hourly_dist'] = cursor.fetchall()
            
            return stats
    
    def get_alerts(self, limit: int = 50) -> List[Dict]:
        """Get recent alerts."""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT * FROM alerts 
                ORDER BY created_at DESC 
                LIMIT ?
            ''', (limit,))
            return [dict(row) for row in cursor.fetchall()]
    
    def _get_detailed_threat_analysis(self) -> Dict:
        """Get detailed threat analysis including patterns and recommendations."""
        try:
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                
                # Get threat details by TTP
                cursor.execute('''
                    SELECT ttp_match, COUNT(*) as count, 
                           GROUP_CONCAT(DISTINCT severity) as severities,
                           GROUP_CONCAT(DISTINCT source_ip) as source_ips,
                           MAX(timestamp) as latest
                    FROM log_entries
                    WHERE ttp_match IS NOT NULL
                    GROUP BY ttp_match
                    ORDER BY count DESC
                ''')
                
                ttp_analysis = {}
                for row in cursor.fetchall():
                    ttp_analysis[row['ttp_match']] = {
                        'count': row['count'],
                        'severities': row['severities'].split(',') if row['severities'] else [],
                        'source_ips': row['source_ips'].split(',')[:5] if row['source_ips'] else [],
                        'latest': row['latest']
                    }
                
                # Get source IP statistics
                cursor.execute('''
                    SELECT source_ip, COUNT(*) as count, 
                           COUNT(CASE WHEN severity='CRITICAL' THEN 1 END) as critical_count,
                           COUNT(CASE WHEN severity='HIGH' THEN 1 END) as high_count
                    FROM log_entries
                    WHERE source_ip IS NOT NULL
                    GROUP BY source_ip
                    ORDER BY count DESC
                    LIMIT 20
                ''')
                
                source_analysis = [dict(row) for row in cursor.fetchall()]
                
                # Get event type distribution
                cursor.execute('''
                    SELECT event_type, COUNT(*) as count,
                           COUNT(CASE WHEN severity='CRITICAL' THEN 1 END) as critical_count
                    FROM log_entries
                    GROUP BY event_type
                    ORDER BY count DESC
                    LIMIT 15
                ''')
                
                event_analysis = [dict(row) for row in cursor.fetchall()]
                
                # Get user activity
                cursor.execute('''
                    SELECT user, COUNT(*) as count,
                           COUNT(CASE WHEN severity IN ('CRITICAL', 'HIGH') THEN 1 END) as threat_count
                    FROM log_entries
                    WHERE user IS NOT NULL
                    GROUP BY user
                    ORDER BY count DESC
                    LIMIT 15
                ''')
                
                user_activity = [dict(row) for row in cursor.fetchall()]
                
                # Get time-based analysis
                cursor.execute('''
                    SELECT strftime('%H', timestamp) as hour, COUNT(*) as count,
                           COUNT(CASE WHEN severity='CRITICAL' THEN 1 END) as critical_count
                    FROM log_entries
                    GROUP BY hour
                    ORDER BY hour
                ''')
                
                hourly_analysis = [dict(row) for row in cursor.fetchall()]
                
                return {
                    'ttp_analysis': ttp_analysis,
                    'source_analysis': source_analysis,
                    'event_analysis': event_analysis,
                    'user_activity': user_activity,
                    'hourly_analysis': hourly_analysis
                }
        except Exception as e:
            print(f"Error getting detailed analysis: {e}")
            return {'ttp_analysis': {}, 'source_analysis': [], 'event_analysis': [], 'user_activity': [], 'hourly_analysis': []}

    def _get_runbook_recommendations(self, detailed: Dict) -> List[str]:
        """Generate recommendations from matching runbooks based on detected TTPs."""
        recommendations = []
        runbook_set = set()

        # Match detected TTPs to playbooks
        for ttp_id in detailed['ttp_analysis'].keys():
            for playbook in playbook_store.PLAYBOOKS:
                # Check if playbook MITRE techniques match detected TTPs
                for mitre in playbook.get('mitre', []):
                    if mitre in ttp_id or ttp_id.startswith(mitre):
                        pb_id = playbook['id']
                        if pb_id in playbook_store.RUNBOOKS and pb_id not in runbook_set:
                            runbook = playbook_store.RUNBOOKS[pb_id]
                            runbook_set.add(pb_id)
                            
                            # Extract key recommendations from runbook steps
                            steps = runbook.get('steps', [])
                            if steps:
                                # Get the most actionable step (usually one with isolation, block, or action)
                                for step in steps:
                                    if any(keyword in step.lower() for keyword in 
                                          ['block', 'isolate', 'disable', 'remove', 'force', 'enable', 'implement']):
                                        recommendations.append(
                                            f"<b>[{pb_id}]</b> {playbook['name']}: {step.strip()}"
                                        )
                                        break
                                else:
                                    # If no action step found, use the first step
                                    if steps:
                                        recommendations.append(
                                            f"<b>[{pb_id}]</b> {playbook['name']}: {steps[0].strip()}"
                                        )
        
        return recommendations[:10]  # Return top 10 recommendations
    
    def _get_best_recommendations(self, stats: Dict, detailed: Dict) -> List[str]:
        """Generate best recommendations prioritized by severity and TTP match frequency."""
        recommendations = []
        
        total_critical = stats['severity_dist'].get('CRITICAL', 0)
        total_high = stats['severity_dist'].get('HIGH', 0)
        
        # Priority 1: Critical events
        if total_critical > 0:
            recommendations.append(
                f"<b>🔴 PRIORITY 1 - CRITICAL:</b> Immediately respond to {total_critical} critical severity events. "
                f"Isolate affected systems, preserve evidence, and initiate incident response procedures."
            )
        
        # Priority 2: High events  
        if total_high > 0:
            recommendations.append(
                f"<b>🟠 PRIORITY 2 - HIGH SEVERITY:</b> Address {total_high} high severity events within 24 hours. "
                f"Conduct rapid investigation and implement containment measures."
            )
        
        # Priority 3: Top threat pattern
        if detailed['ttp_analysis']:
            top_ttp = max(detailed['ttp_analysis'].items(), key=lambda x: x[1]['count'])
            ttp_id = top_ttp[0]
            ttp_count = top_ttp[1]['count']
            recommendations.append(
                f"<b>🟡 PRIORITY 3 - TOP THREAT:</b> Pattern {ttp_id} detected {ttp_count} times. "
                f"Deploy targeted detection rules and implement specific mitigations for this attack vector."
            )
        
        # Priority 4: Source control
        if detailed['source_analysis']:
            top_sources = [s['source_ip'] for s in detailed['source_analysis'][:3]]
            critical_sources = [s for s in detailed['source_analysis'][:5] if s['critical_count'] > 0]
            
            if critical_sources:
                recommendations.append(
                    f"<b>🔵 PRIORITY 4 - SOURCE CONTROL:</b> Block malicious IPs: {', '.join([s['source_ip'] for s in critical_sources])}. "
                    f"Implement firewall rules and update threat intelligence feeds."
                )
            else:
                recommendations.append(
                    f"<b>🔵 PRIORITY 4 - SOURCE CONTROL:</b> Monitor top {min(5, len(detailed['source_analysis']))} source IPs: "
                    f"{', '.join(top_sources)}. Implement rate limiting and additional logging."
                )
        
        # Priority 5: Runbook-based recommendations
        runbook_recs = self._get_runbook_recommendations(detailed)
        if runbook_recs:
            recommendations.append("<b>📋 RUNBOOK RECOMMENDATIONS:</b>")
            for rec in runbook_recs[:3]:
                recommendations.append(f"  • {rec}")
        
        # Priority 6: Preventive measures
        recommendations.append(
            "<b>🟢 PRIORITY 5 - PREVENTION:</b> Implement real-time alerting for CRITICAL/HIGH events, "
            "enable MFA, strengthen access controls, and conduct security awareness training."
        )
        
        # Priority 7: Continuous monitoring
        recommendations.append(
            "<b>⚪ ONGOING:</b> Establish continuous monitoring, maintain updated threat intel, "
            "perform regular security assessments, and document all findings for compliance."
        )
        
        return recommendations

    def generate_report(self, report_type: str = 'summary') -> Union[str, bytes]:
        """Generate detailed analysis report in multiple formats."""
        stats = self.get_statistics()
        detailed = self._get_detailed_threat_analysis()
        
        if report_type == 'csv':
            # Generate CSV report (optimized with chunking for memory efficiency)
            output = io.StringIO()
            writer = csv.writer(output)
            writer.writerow(['Timestamp', 'Source', 'Severity', 'Event Type', 'Message',
                           'Source IP', 'Destination IP', 'User', 'TTP Match', 'Tags'])
            
            try:
                with self.db.get_connection() as conn:
                    cursor = conn.cursor()
                    cursor.execute('''
                        SELECT timestamp, source_name, severity, event_type, message, 
                               source_ip, dest_ip, user, ttp_match, tags
                        FROM log_entries
                        ORDER BY timestamp DESC
                    ''')
                    
                    # Process in chunks for memory efficiency
                    chunk_size = 5000
                    while True:
                        rows = cursor.fetchmany(chunk_size)
                        if not rows:
                            break
                        for row in rows:
                            writer.writerow(row)
            except Exception as e:
                print(f"Error generating CSV report: {e}")
            
            return output.getvalue()
        
        elif report_type == 'pdf':
            # Generate DETAILED PDF report
            if not HAS_REPORTLAB:
                return "PDF generation not available. Install reportlab: pip install reportlab"
            
            try:
                pdf_buffer = io.BytesIO()
                doc = SimpleDocTemplate(pdf_buffer, pagesize=letter, topMargin=0.4*inch, bottomMargin=0.4*inch)
                elements = []
                styles = getSampleStyleSheet()
                
                # Custom styles
                title_style = ParagraphStyle('CustomTitle', parent=styles['Heading1'], fontSize=26, 
                                            textColor=colors.HexColor('#1a1a1a'), spaceAfter=6, alignment=1)
                heading2_style = ParagraphStyle('CustomHeading2', parent=styles['Heading2'], fontSize=14,
                                              textColor=colors.HexColor('#2c3e50'), spaceAfter=8, spaceBefore=10)
                heading3_style = ParagraphStyle('CustomHeading3', parent=styles['Heading3'], fontSize=11,
                                              textColor=colors.HexColor('#34495e'), spaceAfter=6)
                
                # ===== PAGE 1: TITLE & EXECUTIVE SUMMARY =====
                elements.append(Paragraph('COMPREHENSIVE LOG ANALYSIS REPORT', title_style))
                elements.append(Paragraph(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", styles['Normal']))
                elements.append(Spacer(1, 0.2*inch))
                
                # Executive Summary
                elements.append(Paragraph('EXECUTIVE SUMMARY', heading2_style))
                total_critical = stats['severity_dist'].get('CRITICAL', 0)
                total_high = stats['severity_dist'].get('HIGH', 0)
                threat_level = 'CRITICAL' if total_critical > 0 else ('HIGH' if total_high > 0 else 'MEDIUM')
                
                summary_text = f"""
                This report provides a comprehensive analysis of {stats['total_logs']:,} log entries with {stats['ttp_matches']:,} identified threats.
                Overall Security Posture: <b>{threat_level}</b><br/>
                Critical Severity Events: {total_critical:,} | High Severity Events: {total_high:,}<br/>
                Unique Threat Patterns Detected: {len(detailed['ttp_analysis'])} | Suspicious Source IPs: {len(detailed['source_analysis'])}
                """
                elements.append(Paragraph(summary_text, styles['Normal']))
                elements.append(Spacer(1, 0.2*inch))
                
                # ===== DETAILED STATISTICS =====
                elements.append(Paragraph('DETAILED STATISTICS', heading2_style))
                summary_data = [
                    ['Metric', 'Value', 'Details'],
                    ['Total Log Entries', f"{stats['total_logs']:,}", 'All processed log entries'],
                    ['TTP Matches', f"{stats['ttp_matches']:,}", 'Entries matching threat patterns'],
                    ['Critical Events', f"{total_critical:,}", 'Highest severity incidents'],
                    ['High Events', f"{total_high:,}", 'High severity incidents'],
                    ['Medium Events', f"{stats['severity_dist'].get('MEDIUM', 0):,}", 'Medium severity events'],
                    ['Low Events', f"{stats['severity_dist'].get('LOW', 0):,}", 'Low severity events'],
                    ['Unique Sources', f"{len(detailed['source_analysis'])}", 'Distinct source IPs detected'],
                    ['Event Types', f"{len(detailed['event_analysis'])}", 'Different event categories'],
                ]
                
                summary_table = Table(summary_data, colWidths=[1.8*inch, 1.2*inch, 2.5*inch])
                summary_table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2c3e50')),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                    ('ALIGN', (0, 0), (0, -1), 'LEFT'),
                    ('ALIGN', (1, 0), (-1, -1), 'CENTER'),
                    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                    ('FONTSIZE', (0, 0), (-1, 0), 10),
                    ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
                    ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                    ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
                    ('FONTSIZE', (0, 1), (-1, -1), 9),
                ]))
                elements.append(summary_table)
                elements.append(Spacer(1, 0.2*inch))
                
                # ===== SEVERITY DISTRIBUTION =====
                elements.append(Paragraph('SEVERITY DISTRIBUTION ANALYSIS', heading2_style))
                severity_data = [['Severity Level', 'Count', 'Percentage', 'Risk Assessment']]
                risk_map = {'CRITICAL': 'IMMEDIATE ACTION REQUIRED', 'HIGH': 'URGENT', 
                           'MEDIUM': 'ATTENTION NEEDED', 'LOW': 'MONITOR'}
                
                for severity in ['CRITICAL', 'HIGH', 'MEDIUM', 'LOW']:
                    count = stats['severity_dist'].get(severity, 0)
                    percentage = (count / stats['total_logs'] * 100) if stats['total_logs'] > 0 else 0
                    severity_data.append([severity, str(count), f"{percentage:.2f}%", risk_map[severity]])
                
                severity_table = Table(severity_data, colWidths=[1.5*inch, 1*inch, 1.2*inch, 2*inch])
                severity_table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#e74c3c')),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                    ('FONTSIZE', (0, 0), (-1, 0), 10),
                    ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
                    ('BACKGROUND', (0, 1), (0, 1), colors.HexColor('#fadbd8')),
                    ('BACKGROUND', (0, 2), (0, 2), colors.HexColor('#f5b7b1')),
                    ('BACKGROUND', (0, 3), (0, 3), colors.HexColor('#f8d8d2')),
                    ('BACKGROUND', (0, 4), (0, 4), colors.HexColor('#fbefed')),
                    ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
                    ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                    ('FONTSIZE', (0, 1), (-1, -1), 9),
                ]))
                elements.append(severity_table)
                elements.append(PageBreak())
                
                # ===== PAGE 2: THREAT PATTERN ANALYSIS =====
                elements.append(Paragraph('THREAT PATTERN ANALYSIS (MITRE ATT&CK)', heading2_style))
                
                if detailed['ttp_analysis']:
                    ttp_data = [['TTP ID', 'Pattern Name', 'Occurrences', 'Severity Levels', 'Top Sources']]
                    for ttp_id, analysis in list(detailed['ttp_analysis'].items())[:12]:  # Top 12 TTPs
                        ttp_name = ttp_id.split('-')[-1] if '-' in ttp_id else ttp_id
                        sources = ', '.join(analysis['source_ips'][:2]) if analysis['source_ips'] else 'N/A'
                        severities = ', '.join(set(analysis['severities'])) if analysis['severities'] else 'N/A'
                        ttp_data.append([ttp_id, ttp_name, str(analysis['count']), severities, sources[:30]])
                    
                    ttp_table = Table(ttp_data, colWidths=[0.9*inch, 1.3*inch, 1*inch, 1.2*inch, 1.75*inch])
                    ttp_table.setStyle(TableStyle([
                        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#c0392b')),
                        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                        ('FONTSIZE', (0, 0), (-1, 0), 9),
                        ('BOTTOMPADDING', (0, 0), (-1, 0), 6),
                        ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#ffe6e6')),
                        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
                        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                        ('FONTSIZE', (0, 1), (-1, -1), 8),
                    ]))
                    elements.append(ttp_table)
                else:
                    elements.append(Paragraph('No threat patterns detected.', styles['Normal']))
                
                elements.append(Spacer(1, 0.2*inch))
                
                # ===== SOURCE IP ANALYSIS =====
                elements.append(Paragraph('SOURCE IP THREAT ANALYSIS', heading2_style))
                if detailed['source_analysis']:
                    source_data = [['Source IP', 'Total Events', 'Critical', 'High', 'Risk Level']]
                    for src in detailed['source_analysis'][:10]:
                        risk = 'CRITICAL' if src['critical_count'] > 0 else ('HIGH' if src['high_count'] > 0 else 'MEDIUM')
                        source_data.append([src['source_ip'][:20], str(src['count']), 
                                         str(src['critical_count']), str(src['high_count']), risk])
                    
                    source_table = Table(source_data, colWidths=[1.5*inch, 1.2*inch, 0.9*inch, 0.9*inch, 1.15*inch])
                    source_table.setStyle(TableStyle([
                        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#d35400')),
                        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                        ('FONTSIZE', (0, 0), (-1, 0), 9),
                        ('BOTTOMPADDING', (0, 0), (-1, 0), 6),
                        ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#fdebd0')),
                        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
                        ('ALIGN', (1, 1), (-1, -1), 'CENTER'),
                        ('FONTSIZE', (0, 1), (-1, -1), 8),
                    ]))
                    elements.append(source_table)
                else:
                    elements.append(Paragraph('No source IP data available.', styles['Normal']))
                
                elements.append(Spacer(1, 0.2*inch))
                
                # ===== EVENT TYPE DISTRIBUTION =====
                elements.append(Paragraph('EVENT TYPE DISTRIBUTION', heading2_style))
                if detailed['event_analysis']:
                    event_data = [['Event Type', 'Frequency', 'Critical Count', 'Percentage']]
                    for evt in detailed['event_analysis'][:12]:
                        pct = (evt['count'] / stats['total_logs'] * 100) if stats['total_logs'] > 0 else 0
                        event_data.append([evt['event_type'][:25], str(evt['count']), 
                                        str(evt['critical_count']), f"{pct:.1f}%"])
                    
                    event_table = Table(event_data, colWidths=[1.8*inch, 1.2*inch, 1.3*inch, 1*inch])
                    event_table.setStyle(TableStyle([
                        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#27ae60')),
                        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                        ('FONTSIZE', (0, 0), (-1, 0), 9),
                        ('BOTTOMPADDING', (0, 0), (-1, 0), 6),
                        ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#d5f4e6')),
                        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
                        ('ALIGN', (1, 1), (-1, -1), 'CENTER'),
                        ('FONTSIZE', (0, 1), (-1, -1), 8),
                    ]))
                    elements.append(event_table)
                else:
                    elements.append(Paragraph('No event type data available.', styles['Normal']))
                
                elements.append(PageBreak())
                
                # ===== PAGE 3: USER ACTIVITY & HOURLY ANALYSIS =====
                elements.append(Paragraph('USER ACTIVITY ANALYSIS', heading2_style))
                if detailed['user_activity']:
                    user_data = [['User', 'Total Events', 'Threat Events', 'Risk Status']]
                    for user in detailed['user_activity'][:12]:
                        risk = 'SUSPICIOUS' if user['threat_count'] > 0 else 'NORMAL'
                        user_data.append([user['user'][:20], str(user['count']), 
                                       str(user['threat_count']), risk])
                    
                    user_table = Table(user_data, colWidths=[1.8*inch, 1.4*inch, 1.4*inch, 1.4*inch])
                    user_table.setStyle(TableStyle([
                        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#8e44ad')),
                        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                        ('FONTSIZE', (0, 0), (-1, 0), 9),
                        ('BOTTOMPADDING', (0, 0), (-1, 0), 6),
                        ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#ebdef0')),
                        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
                        ('ALIGN', (1, 1), (-1, -1), 'CENTER'),
                        ('FONTSIZE', (0, 1), (-1, -1), 8),
                    ]))
                    elements.append(user_table)
                else:
                    elements.append(Paragraph('No user activity data available.', styles['Normal']))
                
                elements.append(Spacer(1, 0.2*inch))
                
                # ===== HOURLY ACTIVITY PATTERN =====
                elements.append(Paragraph('HOURLY ACTIVITY PATTERN', heading2_style))
                if detailed['hourly_analysis']:
                    hourly_data = [['Hour (UTC)', 'Total Events', 'Critical Events', 'Activity Level']]
                    for hour_data in detailed['hourly_analysis']:
                        hour = hour_data['hour']
                        count = hour_data['count']
                        critical = hour_data['critical_count']
                        avg_hourly = stats['total_logs'] / 24 if stats['total_logs'] > 0 else 1
                        activity = 'HIGH' if count > avg_hourly * 1.5 else ('LOW' if count < avg_hourly * 0.5 else 'NORMAL')
                        hourly_data.append([f"{hour}:00", str(count), str(critical), activity])
                    
                    hourly_table = Table(hourly_data, colWidths=[1.2*inch, 1.4*inch, 1.4*inch, 1.5*inch])
                    hourly_table.setStyle(TableStyle([
                        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2980b9')),
                        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                        ('FONTSIZE', (0, 0), (-1, 0), 9),
                        ('BOTTOMPADDING', (0, 0), (-1, 0), 6),
                        ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#d6eaf8')),
                        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
                        ('ALIGN', (1, 1), (-1, -1), 'CENTER'),
                        ('FONTSIZE', (0, 1), (-1, -1), 8),
                    ]))
                    elements.append(hourly_table)
                
                elements.append(Spacer(1, 0.2*inch))
                
                # ===== RECOMMENDATIONS =====
                elements.append(PageBreak())
                elements.append(Paragraph('SECURITY RECOMMENDATIONS & RUNBOOK ACTIONS', heading2_style))
                
                best_recommendations = self._get_best_recommendations(stats, detailed)
                for rec in best_recommendations:
                    elements.append(Paragraph(rec, styles['Normal']))
                    elements.append(Spacer(1, 0.12*inch))
                
                elements.append(Spacer(1, 0.3*inch))
                
                # ===== RECENT CRITICAL THREATS =====
                elements.append(Paragraph('TOP CRITICAL INCIDENTS', heading2_style))
                
                threat_data = [['Time', 'Source', 'Severity', 'Pattern', 'Description']]
                for threat in stats['recent_threats'][:15]:
                    threat_data.append([
                        threat[0][:16],
                        threat[1][:18],
                        threat[2],
                        threat[4][:12] if threat[4] else 'N/A',
                        threat[3][:35] + ('...' if len(threat[3]) > 35 else '')
                    ])
                
                threat_table = Table(threat_data, colWidths=[1*inch, 1.2*inch, 0.9*inch, 1*inch, 1.9*inch])
                threat_table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#7d3c0a')),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                    ('FONTSIZE', (0, 0), (-1, 0), 9),
                    ('BOTTOMPADDING', (0, 0), (-1, 0), 6),
                    ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#f4ecf7')),
                    ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
                    ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                    ('FONTSIZE', (0, 1), (-1, -1), 7),
                ]))
                elements.append(threat_table)
                
                # ===== FOOTER =====
                elements.append(Spacer(1, 0.3*inch))
                footer_text = f"Report Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | Confidential - For Authorized Use Only"
                elements.append(Paragraph(footer_text, ParagraphStyle('Footer', parent=styles['Normal'], 
                                                                     fontSize=8, textColor=colors.grey, alignment=2)))
                
                # Build PDF
                doc.build(elements)
                pdf_buffer.seek(0)
                return pdf_buffer.getvalue()
            except Exception as e:
                print(f"Error generating PDF report: {e}")
                return f"Error generating PDF: {str(e)}"
        
        else:  # HTML DETAILED report
            total_critical = stats['severity_dist'].get('CRITICAL', 0)
            total_high = stats['severity_dist'].get('HIGH', 0)
            
            html_content = f'''
            <!DOCTYPE html>
            <html>
            <head>
                <title>Comprehensive Log Analysis Report</title>
                <meta charset="UTF-8">
                <meta name="viewport" content="width=device-width, initial-scale=1.0">
                <style>
                    * {{ margin: 0; padding: 0; box-sizing: border-box; }}
                    body {{ font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background: #f5f5f5; color: #333; }}
                    .container {{ max-width: 1200px; margin: 0 auto; padding: 20px; }}
                    .header {{ background: linear-gradient(135deg, #2c3e50, #34495e); color: white; padding: 40px 30px; border-radius: 8px; margin-bottom: 30px; box-shadow: 0 4px 6px rgba(0,0,0,0.1); }}
                    .header h1 {{ font-size: 32px; margin-bottom: 10px; }}
                    .header p {{ font-size: 14px; opacity: 0.9; }}
                    
                    .executive-summary {{ background: white; padding: 25px; border-radius: 8px; margin-bottom: 30px; border-left: 5px solid #3498db; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }}
                    .executive-summary h2 {{ color: #2c3e50; margin-bottom: 15px; font-size: 20px; }}
                    .summary-text {{ line-height: 1.6; color: #555; }}
                    .threat-level {{ display: inline-block; padding: 5px 15px; border-radius: 20px; font-weight: bold; margin: 10px 0; }}
                    .threat-level.critical {{ background: #e74c3c; color: white; }}
                    .threat-level.high {{ background: #e67e22; color: white; }}
                    .threat-level.medium {{ background: #f39c12; color: white; }}
                    .threat-level.low {{ background: #27ae60; color: white; }}
                    
                    .stats-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(250px, 1fr)); gap: 20px; margin-bottom: 30px; }}
                    .stat-card {{ background: white; padding: 25px; border-radius: 8px; text-align: center; box-shadow: 0 2px 4px rgba(0,0,0,0.1); border-top: 4px solid #3498db; }}
                    .stat-card h3 {{ color: #7f8c8d; font-size: 14px; margin-bottom: 15px; text-transform: uppercase; letter-spacing: 1px; }}
                    .stat-card .value {{ font-size: 36px; font-weight: bold; color: #2c3e50; margin-bottom: 5px; }}
                    .stat-card .subtext {{ font-size: 12px; color: #95a5a6; }}
                    
                    .stat-card.critical {{ border-top-color: #e74c3c; }}
                    .stat-card.critical .value {{ color: #e74c3c; }}
                    .stat-card.high {{ border-top-color: #e67e22; }}
                    .stat-card.high .value {{ color: #e67e22; }}
                    
                    section {{ background: white; padding: 30px; border-radius: 8px; margin-bottom: 30px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }}
                    section h2 {{ color: #2c3e50; font-size: 22px; margin-bottom: 20px; padding-bottom: 10px; border-bottom: 2px solid #3498db; }}
                    section h3 {{ color: #34495e; font-size: 16px; margin-top: 20px; margin-bottom: 15px; }}
                    
                    table {{ width: 100%; border-collapse: collapse; margin-top: 15px; }}
                    table thead th {{ background: #34495e; color: white; padding: 12px; text-align: left; font-weight: 600; font-size: 13px; }}
                    table tbody tr {{ border-bottom: 1px solid #ecf0f1; }}
                    table tbody tr:hover {{ background: #f8f9fa; }}
                    table tbody td {{ padding: 12px; font-size: 13px; }}
                    table tbody tr:nth-child(even) {{ background: #f9fafb; }}
                    
                    .severity-critical {{ color: #e74c3c; font-weight: bold; }}
                    .severity-high {{ color: #e67e22; font-weight: bold; }}
                    .severity-medium {{ color: #f39c12; }}
                    .severity-low {{ color: #27ae60; }}
                    
                    .risk-critical {{ background: #fadbd8; padding: 8px 12px; border-radius: 4px; color: #a93226; font-weight: 600; }}
                    .risk-high {{ background: #fdebd0; padding: 8px 12px; border-radius: 4px; color: #ba4a00; font-weight: 600; }}
                    .risk-medium {{ background: #fef5e7; padding: 8px 12px; border-radius: 4px; color: #7d6608; }}
                    .risk-normal {{ background: #d5f4e6; padding: 8px 12px; border-radius: 4px; color: #0b5345; font-weight: 600; }}
                    .risk-suspicious {{ background: #fadbd8; padding: 8px 12px; border-radius: 4px; color: #a93226; font-weight: 600; }}
                    
                    .recommendations {{ background: #f0f3f4; padding: 20px; border-left: 4px solid #e74c3c; margin: 20px 0; border-radius: 4px; }}
                    .recommendations ol {{ margin-left: 20px; }}
                    .recommendations li {{ margin: 10px 0; line-height: 1.6; }}
                    
                    .footer {{ text-align: center; padding: 20px; color: #7f8c8d; font-size: 12px; border-top: 1px solid #ecf0f1; margin-top: 30px; }}
                    
                    @media print {{
                        body {{ background: white; }}
                        section {{ page-break-inside: avoid; }}
                    }}
                </style>
            </head>
            <body>
                <div class="container">
                    <!-- HEADER -->
                    <div class="header">
                        <h1>🔐 COMPREHENSIVE LOG ANALYSIS REPORT</h1>
                        <p>Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | Report Version 2.0</p>
                    </div>
                    
                    <!-- EXECUTIVE SUMMARY -->
                    <div class="executive-summary">
                        <h2>Executive Summary</h2>
                        <div class="summary-text">
                            <p>This comprehensive report analyzes <strong>{stats['total_logs']:,}</strong> log entries with <strong>{stats['ttp_matches']:,}</strong> identified threats using MITRE ATT&CK framework mappings.</p>
                            <p><strong>Overall Security Posture:</strong> 
                            <span class="threat-level {'critical' if total_critical > 0 else 'high' if total_high > 0 else 'low'}">
                                {'🔴 CRITICAL' if total_critical > 0 else '🟠 HIGH' if total_high > 0 else '🟢 LOW RISK'}
                            </span></p>
                            <p><strong>Key Metrics:</strong> {total_critical:,} critical events | {total_high:,} high events | {len(detailed['source_analysis'])} suspicious source IPs | {len(detailed['ttp_analysis'])} threat patterns detected</p>
                        </div>
                    </div>
                    
                    <!-- STATISTICS DASHBOARD -->
                    <div class="stats-grid">
                        <div class="stat-card">
                            <h3>Total Logs</h3>
                            <div class="value">{stats['total_logs']:,}</div>
                            <div class="subtext">All processed entries</div>
                        </div>
                        <div class="stat-card">
                            <h3>TTP Matches</h3>
                            <div class="value">{stats['ttp_matches']:,}</div>
                            <div class="subtext">Threat patterns detected</div>
                        </div>
                        <div class="stat-card critical">
                            <h3>Critical Events</h3>
                            <div class="value">{total_critical:,}</div>
                            <div class="subtext">Highest severity</div>
                        </div>
                        <div class="stat-card high">
                            <h3>High Events</h3>
                            <div class="value">{total_high:,}</div>
                            <div class="subtext">High severity</div>
                        </div>
                        <div class="stat-card">
                            <h3>Unique Sources</h3>
                            <div class="value">{len(detailed['source_analysis'])}</div>
                            <div class="subtext">Distinct source IPs</div>
                        </div>
                        <div class="stat-card">
                            <h3>Event Types</h3>
                            <div class="value">{len(detailed['event_analysis'])}</div>
                            <div class="subtext">Different categories</div>
                        </div>
                    </div>
                    
                    <!-- SEVERITY ANALYSIS -->
                    <section>
                        <h2>📊 Severity Distribution Analysis</h2>
                        <table>
                            <thead>
                                <tr>
                                    <th>Severity Level</th>
                                    <th>Count</th>
                                    <th>Percentage</th>
                                    <th>Risk Assessment</th>
                                </tr>
                            </thead>
                            <tbody>
            '''
            
            risk_map = {'CRITICAL': ('IMMEDIATE ACTION REQUIRED', '#e74c3c'), 
                       'HIGH': ('URGENT REVIEW', '#e67e22'),
                       'MEDIUM': ('ATTENTION NEEDED', '#f39c12'),
                       'LOW': ('MONITOR', '#27ae60')}
            
            for severity in ['CRITICAL', 'HIGH', 'MEDIUM', 'LOW']:
                count = stats['severity_dist'].get(severity, 0)
                percentage = (count / stats['total_logs'] * 100) if stats['total_logs'] > 0 else 0
                risk_text, risk_color = risk_map[severity]
                html_content += f'''
                                <tr>
                                    <td class="severity-{severity.lower()}">{severity}</td>
                                    <td><strong>{count:,}</strong></td>
                                    <td>{percentage:.2f}%</td>
                                    <td><div class="risk-{severity.lower()}">{risk_text}</div></td>
                                </tr>
                '''
            
            html_content += '''
                            </tbody>
                        </table>
                    </section>
                    
                    <!-- THREAT PATTERN ANALYSIS -->
                    <section>
                        <h2>🎯 Threat Pattern Analysis (MITRE ATT&CK)</h2>
            '''
            
            if detailed['ttp_analysis']:
                html_content += '''
                        <table>
                            <thead>
                                <tr>
                                    <th>TTP ID</th>
                                    <th>Pattern Name</th>
                                    <th>Occurrences</th>
                                    <th>Severity Levels</th>
                                    <th>Top Source IPs</th>
                                </tr>
                            </thead>
                            <tbody>
                '''
                for ttp_id, analysis in list(detailed['ttp_analysis'].items())[:15]:
                    ttp_name = ttp_id.split('-')[-1] if '-' in ttp_id else ttp_id
                    sources = ', '.join(analysis['source_ips'][:2]) if analysis['source_ips'] else 'N/A'
                    severities = ', '.join(sorted(set(analysis['severities']))) if analysis['severities'] else 'N/A'
                    html_content += f'''
                                <tr>
                                    <td><strong>{ttp_id}</strong></td>
                                    <td>{ttp_name}</td>
                                    <td><strong>{analysis['count']:,}</strong></td>
                                    <td>{severities}</td>
                                    <td>{sources[:40]}</td>
                                </tr>
                    '''
                html_content += '''
                            </tbody>
                        </table>
                '''
            else:
                html_content += '<p><em>No threat patterns detected.</em></p>'
            
                html_content += '''
                    </section>
                    
                    <!-- SOURCE IP ANALYSIS -->
                    <section>
                        <h2>🌐 Source IP Threat Analysis (Top 15)</h2>
            '''
            
            if detailed['source_analysis']:
                html_content += '''
                        <table>
                            <thead>
                                <tr>
                                    <th>Source IP</th>
                                    <th>Total Events</th>
                                    <th>Critical</th>
                                    <th>High</th>
                                    <th>Risk Level</th>
                                </tr>
                            </thead>
                            <tbody>
                '''
                for src in detailed['source_analysis'][:15]:
                    risk = 'CRITICAL' if src['critical_count'] > 0 else ('HIGH' if src['high_count'] > 0 else 'MEDIUM')
                    html_content += f'''
                                <tr>
                                    <td><strong>{src['source_ip']}</strong></td>
                                    <td>{src['count']:,}</td>
                                    <td class="severity-critical">{src['critical_count']}</td>
                                    <td class="severity-high">{src['high_count']}</td>
                                    <td><div class="risk-{risk.lower()}">{risk}</div></td>
                                </tr>
                    '''
                html_content += '''
                            </tbody>
                        </table>
                '''
            else:
                html_content += '<p><em>No source IP data available.</em></p>'
            
            html_content += '''
                    </section>
                    
                    <!-- EVENT TYPE DISTRIBUTION -->
                    <section>
                        <h2>📋 Event Type Distribution (Top 20)</h2>
            '''
            
            if detailed['event_analysis']:
                html_content += '''
                        <table>
                            <thead>
                                <tr>
                                    <th>Event Type</th>
                                    <th>Frequency</th>
                                    <th>Critical Count</th>
                                    <th>Percentage</th>
                                </tr>
                            </thead>
                            <tbody>
                '''
                for evt in detailed['event_analysis'][:20]:
                    pct = (evt['count'] / stats['total_logs'] * 100) if stats['total_logs'] > 0 else 0
                    html_content += f'''
                                <tr>
                                    <td>{evt['event_type']}</td>
                                    <td><strong>{evt['count']:,}</strong></td>
                                    <td class="severity-critical">{evt['critical_count']}</td>
                                    <td>{pct:.2f}%</td>
                                </tr>
                    '''
                html_content += '''
                            </tbody>
                        </table>
                '''
            else:
                html_content += '<p><em>No event type data available.</em></p>'
            
            html_content += '''
                    </section>
                    
                    <!-- USER ACTIVITY ANALYSIS -->
                    <section>
                        <h2>👤 User Activity Analysis (Top 20)</h2>
            '''
            
            if detailed['user_activity']:
                html_content += '''
                        <table>
                            <thead>
                                <tr>
                                    <th>User</th>
                                    <th>Total Events</th>
                                    <th>Threat Events</th>
                                    <th>Risk Status</th>
                                </tr>
                            </thead>
                            <tbody>
                '''
                for user in detailed['user_activity'][:20]:
                    risk = 'SUSPICIOUS' if user['threat_count'] > 0 else 'NORMAL'
                    html_content += f'''
                                <tr>
                                    <td>{user['user']}</td>
                                    <td>{user['count']:,}</td>
                                    <td><strong>{user['threat_count']}</strong></td>
                                    <td><div class="risk-{risk.lower()}">{risk}</div></td>
                                </tr>
                    '''
                html_content += '''
                            </tbody>
                        </table>
                '''
            else:
                html_content += '<p><em>No user activity data available.</em></p>'
            
            html_content += '''
                    </section>
                    
                    <!-- HOURLY DISTRIBUTION -->
                    <section>
                        <h2>⏰ Hourly Activity Pattern Analysis</h2>
            '''
            
            if detailed['hourly_analysis']:
                html_content += '''
                        <table>
                            <thead>
                                <tr>
                                    <th>Hour (UTC)</th>
                                    <th>Total Events</th>
                                    <th>Critical Events</th>
                                    <th>Activity Level</th>
                                </tr>
                            </thead>
                            <tbody>
                '''
                for hour_data in detailed['hourly_analysis']:
                    hour = hour_data['hour']
                    count = hour_data['count']
                    critical = hour_data['critical_count']
                    avg_hourly = stats['total_logs'] / 24 if stats['total_logs'] > 0 else 1
                    activity = 'HIGH' if count > avg_hourly * 1.5 else ('LOW' if count < avg_hourly * 0.5 else 'NORMAL')
                    html_content += f'''
                                <tr>
                                    <td><strong>{hour}:00</strong></td>
                                    <td>{count:,}</td>
                                    <td class="severity-critical">{critical}</td>
                                    <td>{activity}</td>
                                </tr>
                    '''
                html_content += '''
                            </tbody>
                        </table>
                '''
            
            html_content += '''
                    </section>
                    
                    <!-- SECURITY RECOMMENDATIONS -->
                    <section>
                        <h2>⚠️ Security Recommendations & Runbook Actions</h2>
                        <div class="recommendations">
                            <ol>
            '''
            
            # Get best recommendations
            best_recommendations = self._get_best_recommendations(stats, detailed)
            for i, rec in enumerate(best_recommendations, 1):
                # Remove HTML tags for display purposes and escape
                rec_text = html.escape(str(rec).replace('<b>', '').replace('</b>', '').replace('<strong>', '').replace('</strong>', ''))
                # Re-add some formatting
                if 'PRIORITY' in rec_text or 'RUNBOOK' in rec_text:
                    html_content += f"<li><strong style='color: #2c3e50;'>{rec_text}</strong></li>"
                else:
                    html_content += f"<li>{rec_text}</li>"
            
            html_content += '''
                    
                    <!-- TOP INCIDENTS -->
                    <section>
                        <h2>🚨 Top Critical Incidents (Most Recent)</h2>
                        <table>
                            <thead>
                                <tr>
                                    <th>Time</th>
                                    <th>Source IP</th>
                                    <th>Severity</th>
                                    <th>Pattern</th>
                                    <th>Description</th>
                                </tr>
                            </thead>
                            <tbody>
            '''
            
            for threat in stats['recent_threats'][:30]:
                severity_class = f"severity-{threat[2].lower()}"
                ttp = threat[4][:15] if threat[4] else '-'
                html_content += f'''
                                <tr>
                                    <td>{threat[0]}</td>
                                    <td><strong>{threat[1]}</strong></td>
                                    <td><span class="{severity_class}">{threat[2]}</span></td>
                                    <td>{ttp}</td>
                                    <td>{threat[3][:80]}{'...' if len(threat[3]) > 80 else ''}</td>
                                </tr>
                '''
            
            html_content += '''
                            </tbody>
                        </table>
                    </section>
                    
                    <!-- FOOTER -->
                    <div class="footer">
                        <p>Report Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | <strong>CONFIDENTIAL</strong> - For Authorized Use Only</p>
                        <p>This report contains sensitive security information. Distribute only to authorized personnel. Retention policy: 90 days.</p>
                    </div>
                </div>
            </body>
            </html>
            '''
            
            return html_content
    
    def detect_behavioral_anomalies(self) -> Dict:
        """Detect behavioral anomalies in log data."""
        try:
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                
                # Detect spike in events
                cursor.execute('''
                    SELECT strftime('%H', timestamp) as hour,
                           COUNT(*) as count
                    FROM log_entries
                    WHERE timestamp > datetime('now', '-24 hours')
                    GROUP BY hour
                    ORDER BY hour DESC
                ''')
                hourly_counts = [dict(row) for row in cursor.fetchall()]
                
                if hourly_counts:
                    avg_count = sum(h['count'] for h in hourly_counts) / len(hourly_counts)
                    spikes = [h for h in hourly_counts if h['count'] > avg_count * 2]
                else:
                    spikes = []
                
                # Detect unusual source activity
                cursor.execute('''
                    SELECT source_ip, COUNT(*) as count,
                           MIN(timestamp) as first_seen,
                           MAX(timestamp) as last_seen
                    FROM log_entries
                    WHERE source_ip IS NOT NULL
                    GROUP BY source_ip
                    HAVING count > 100
                    ORDER BY count DESC
                    LIMIT 20
                ''')
                unusual_sources = [dict(row) for row in cursor.fetchall()]
                
                return {
                    'event_spikes': spikes,
                    'unusual_sources': unusual_sources,
                    'average_hourly_events': avg_count if hourly_counts else 0
                }
        except Exception as e:
            print(f"Error detecting behavioral anomalies: {e}")
            return {}
    
    def detect_privilege_escalation(self) -> List[Dict]:
        """Detect potential privilege escalation attempts."""
        try:
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                
                # Look for patterns indicative of privilege escalation
                escalation_patterns = [
                    'sudo', 'runas', 'privilege', 'escalat', 'admin', 'root', 'setuid'
                ]
                
                query_parts = []
                for pattern in escalation_patterns:
                    query_parts.append(f"LOWER(message) LIKE '%{pattern}%'")
                
                query = '''
                    SELECT timestamp, source_name, user, message, severity, ttp_match
                    FROM log_entries
                    WHERE (''' + ' OR '.join(query_parts) + ''')
                    AND severity IN ('CRITICAL', 'HIGH')
                    ORDER BY timestamp DESC
                    LIMIT 50
                '''
                
                cursor.execute(query)
                escalations = [dict(row) for row in cursor.fetchall()]
                return escalations
        except Exception as e:
            print(f"Error detecting privilege escalation: {e}")
            return []
    
    def detect_lateral_movement(self) -> List[Dict]:
        """Detect potential lateral movement patterns."""
        try:
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                
                # Detect multiple connection attempts from single source to multiple destinations
                cursor.execute('''
                    SELECT source_ip, COUNT(DISTINCT source_name) as target_count,
                           GROUP_CONCAT(DISTINCT source_name) as targets,
                           COUNT(*) as total_events
                    FROM log_entries
                    WHERE source_ip IS NOT NULL
                    GROUP BY source_ip
                    HAVING target_count > 3 AND total_events > 20
                    ORDER BY total_events DESC
                    LIMIT 15
                ''')
                
                lateral_movements = [dict(row) for row in cursor.fetchall()]
                return lateral_movements
        except Exception as e:
            print(f"Error detecting lateral movement: {e}")
            return []
    
    def detect_data_exfiltration(self) -> List[Dict]:
        """Detect potential data exfiltration patterns."""
        try:
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                
                # Look for exfiltration indicators
                exfil_patterns = [
                    'upload', 'download', 'transfer', 'send', 'compress', 'zip', 'archive',
                    'encrypt', 'exfil', 'ftp', 'scp', 'sftp'
                ]
                
                query_parts = []
                for pattern in exfil_patterns:
                    query_parts.append(f"LOWER(message) LIKE '%{pattern}%'")
                
                query = '''
                    SELECT timestamp, source_ip, user, message, source_name
                    FROM log_entries
                    WHERE (''' + ' OR '.join(query_parts) + ''')
                    AND severity IN ('CRITICAL', 'HIGH')
                    ORDER BY timestamp DESC
                    LIMIT 50
                '''
                
                cursor.execute(query)
                exfiltrations = [dict(row) for row in cursor.fetchall()]
                return exfiltrations
        except Exception as e:
            print(f"Error detecting data exfiltration: {e}")
            return []
    
    def get_threat_timeline(self, days: int = 7) -> List[Dict]:
        """Get threat events timeline for visualization."""
        try:
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    SELECT strftime('%Y-%m-%d %H:00', timestamp) as time_bucket,
                           severity,
                           COUNT(*) as count,
                           GROUP_CONCAT(DISTINCT ttp_match) as patterns
                    FROM log_entries
                    WHERE timestamp > datetime('now', ? || ' days')
                    AND severity IN ('CRITICAL', 'HIGH')
                    GROUP BY time_bucket, severity
                    ORDER BY time_bucket DESC
                ''', (f'-{days}',))
                
                timeline = [dict(row) for row in cursor.fetchall()]
                return timeline
        except Exception as e:
            print(f"Error generating threat timeline: {e}")
            return []
    
    def generate_threat_pdf_report(self):
        """Generate a comprehensive PDF threat report."""
        if not HAS_REPORTLAB:
            return "PDF generation not available. Install reportlab: pip install reportlab"
        
        try:
            pdf_buffer = io.BytesIO()
            doc = SimpleDocTemplate(pdf_buffer, pagesize=letter)
            elements = []
            styles = getSampleStyleSheet()
            
            # Title
            elements.append(Paragraph('THREAT ANALYSIS REPORT', styles['Title']))
            elements.append(Paragraph(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", styles['Normal']))
            elements.append(Spacer(1, 0.5*inch))
            
            # Get threat data
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                
                # Executive Summary
                cursor.execute('''
                    SELECT 
                        COUNT(*) as total_threats,
                        SUM(CASE WHEN severity='CRITICAL' THEN 1 ELSE 0 END) as critical,
                        SUM(CASE WHEN severity='HIGH' THEN 1 ELSE 0 END) as high,
                        COUNT(DISTINCT source_ip) as unique_sources,
                        COUNT(DISTINCT ttp_match) as unique_ttps
                    FROM log_entries
                    WHERE severity IN ('CRITICAL', 'HIGH', 'MEDIUM')
                    AND timestamp > datetime('now', '-30 days')
                ''')
                
                row = cursor.fetchone()
                summary = {
                    'total_threats': row[0] or 0,
                    'critical': row[1] or 0,
                    'high': row[2] or 0,
                    'unique_sources': row[3] or 0,
                    'unique_ttps': row[4] or 0
                }
                
                # Add summary section
                elements.append(Paragraph('EXECUTIVE SUMMARY', styles['Heading2']))
                summary_text = f"""
                Total Threats: {summary['total_threats'] or 0}<br/>
                Critical Events: {summary['critical'] or 0}<br/>
                High Events: {summary['high'] or 0}<br/>
                Unique Sources: {summary['unique_sources'] or 0}<br/>
                MITRE TTPs: {summary['unique_ttps'] or 0}
                """
                elements.append(Paragraph(summary_text, styles['Normal']))
                elements.append(Spacer(1, 0.2*inch))
                
                # Top Threats
                cursor.execute('''
                    SELECT source_ip, COUNT(*) as count,
                           MAX(severity) as max_severity,
                           GROUP_CONCAT(DISTINCT ttp_match) as ttps
                    FROM log_entries
                    WHERE severity IN ('CRITICAL', 'HIGH')
                    AND source_ip IS NOT NULL
                    GROUP BY source_ip
                    ORDER BY count DESC
                    LIMIT 10
                ''')
                
                top_threats = cursor.fetchall()
                
                elements.append(Paragraph('TOP THREAT SOURCES', styles['Heading2']))
                threat_data = [['Source IP', 'Event Count', 'Max Severity', 'TTPs']]
                for threat in top_threats:
                    ttps_str = threat[3][:50] + '...' if threat[3] and len(threat[3]) > 50 else threat[3] or ''
                    threat_data.append([
                        threat[0],
                        str(threat[1]),
                        threat[2],
                        ttps_str
                    ])
                
                threat_table = Table(threat_data)
                threat_table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2c3e50')),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                    ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
                    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                    ('FONTSIZE', (0, 0), (-1, 0), 10),
                    ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                    ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                    ('GRID', (0, 0), (-1, -1), 1, colors.black),
                    ('FONTSIZE', (0, 1), (-1, -1), 8),
                ]))
                elements.append(threat_table)
            
            # Build PDF
            doc.build(elements)
            pdf_buffer.seek(0)
            
            # Return as Flask response
            response = make_response(pdf_buffer.getvalue())
            response.headers['Content-Disposition'] = f'attachment; filename=threat_report_{datetime.now().strftime("%Y%m%d_%H%M%S")}.pdf'
            response.headers['Content-Type'] = 'application/pdf'
            return response
            
        except Exception as e:
            print(f"Error generating threat PDF: {e}")
            return jsonify({'error': f'PDF generation failed: {str(e)}'}), 500

# ============================================================================
# FILE WATCHER
# ============================================================================
# The directory watcher lives in core/watcher.py (TailWatcher: per-file offset
# tailing, rotation handling, polling safety net). The previous LogFileHandler
# re-read whole files on every event and could wipe data; it was removed.
from core.watcher import TailWatcher  # noqa: E402,F401  (re-exported for callers)
# ============================================================================
# FLASK APPLICATION
