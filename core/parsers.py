"""Log parsing: multi-format LogParser (Track C)."""
import os, sys, re, json, csv, sqlite3, hashlib, threading, queue, time, zipfile, io, base64, html
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any, Union
from dataclasses import dataclass, field as dc_field, asdict
from collections import defaultdict
from contextlib import contextmanager
from functools import wraps
from core.models import formatFileSize, LogEntry, CustomRule, ThreatSignature
from core import siem


class LogParser:
    """Multi-format log parser with automatic detection."""
    
    SYSLOG_PATTERN = re.compile(
        r'^(?P<timestamp>\w{3}\s+\d{1,2}\s+\d{2}:\d{2}:\d{2})\s+'
        r'(?P<host>\S+)\s+(?P<service>\S+?)(?:\[\d+\])?:\s*(?P<message>.*)$'
    )
    
    WINDOWS_EVENT_PATTERN = re.compile(
        r'(?P<timestamp>\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2})\s+'
        r'(?P<level>\w+)\s+(?P<source>\S+)\s+(?P<event_id>\d+)\s+(?P<message>.*)'
    )
    
    APACHE_COMBINED_PATTERN = re.compile(
        r'^(?P<ip>\S+)\s+\S+\s+(?P<user>\S+)\s+'
        r'\[(?P<timestamp>[^\]]+)\]\s+"(?P<request>[^"]+)"\s+'
        r'(?P<status>\d+)\s+(?P<size>\S+)'
    )
    
    OCFS_PATTERN = re.compile(
        r'^\[(?P<timestamp>\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2}\.\d+)\]\s+'
        r'(?P<level>\w+)\s+(?P<subsystem>\w+):\s+(?P<node_info>\S+)?\s*(?P<message>.*)$|'
        r'^(?P<ts2>\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2})\s+'
        r'(?P<lev2>\w+)\s+(?P<source2>\S+):\s+(?P<msg2>.*)$'
    )
    
    # OCSF (Open Cybersecurity Schema Framework) Pattern - JSON-based security event format
    OCSF_PATTERN = re.compile(r'^\s*\{.*"class_uid"\s*:\s*\d+.*\}\s*$')
    
    IP_PATTERN = re.compile(r'\b(?:\d{1,3}\.){3}\d{1,3}\b')
    
    @classmethod
    def parse_line(cls, line: str, log_format: str, source_name: str) -> Optional[LogEntry]:
        """Parse a single log line into normalized format."""
        line = line.strip()
        if not line:
            return None

        try:
            # Enterprise SIEM shapes (Wazuh / QRadar / ELK / Sentinel; LEEF, CEF).
            # OCSF is excluded here: it has its own parser below.
            if log_format in siem.SUPPORTED or log_format in ('auto', 'json', 'leef', 'cef'):
                if (line.startswith('{') and not cls.OCSF_PATTERN.match(line)) \
                        or 'LEEF:' in line or 'CEF:' in line:
                    entry = siem.normalize_line(line, log_format if log_format in siem.SUPPORTED else None)
                    if entry is not None:
                        return entry
            if log_format == "ocsf" or (log_format == "auto" and cls.OCSF_PATTERN.match(line)):
                return cls._parse_ocsf(line, source_name)
            elif log_format == "json" or (log_format == "auto" and line.startswith("{")):
                return cls._parse_json(line, source_name)
            elif log_format == "ocfs" or (log_format == "auto" and cls.OCFS_PATTERN.match(line)):
                return cls._parse_ocfs(line, source_name)
            elif log_format == "syslog" or (log_format == "auto" and cls.SYSLOG_PATTERN.match(line)):
                return cls._parse_syslog(line, source_name)
            elif log_format == "windows" or (log_format == "auto" and cls.WINDOWS_EVENT_PATTERN.match(line)):
                return cls._parse_windows(line, source_name)
            elif log_format == "apache" or (log_format == "auto" and cls.APACHE_COMBINED_PATTERN.match(line)):
                return cls._parse_apache(line, source_name)
            elif log_format == "csv" or (log_format == "auto" and line.count(',') >= 3):
                return cls._parse_csv(line, source_name)
            else:
                return cls._parse_generic(line, source_name)
        except Exception:
            return cls._parse_generic(line, source_name)
    
    @classmethod
    def _parse_ocsf(cls, line: str, source: str) -> LogEntry:
        """Parse OCSF (Open Cybersecurity Schema Framework) JSON logs."""
        try:
            data = json.loads(line)
            
            # Extract OCSF-specific fields
            class_uid = data.get('class_uid', 0)
            category_name = data.get('category_name', 'Unknown')
            class_name = data.get('class_name', 'Unknown')
            severity_id = data.get('severity_id', 1)
            activity_name = data.get('activity_name', 'Unknown')
            
            # Map OCSF severity (1-6) to our severity levels
            severity_map = {1: 'INFO', 2: 'LOW', 3: 'MEDIUM', 4: 'HIGH', 5: 'CRITICAL', 6: 'CRITICAL'}
            severity = severity_map.get(severity_id, 'INFO')
            
            # Extract actor information
            actor = data.get('actor', {})
            user = actor.get('user', {}).get('name') or actor.get('user', {}).get('uid')
            
            # Extract network information
            src_endpoint = data.get('src_endpoint', {})
            dst_endpoint = data.get('dst_endpoint', {})
            source_ip = src_endpoint.get('ip') or src_endpoint.get('ip_address')
            dest_ip = dst_endpoint.get('ip') or dst_endpoint.get('ip_address')
            
            # Build message from OCSF fields
            message_parts = []
            if activity_name and activity_name != 'Unknown':
                message_parts.append(f"Activity: {activity_name}")
            if data.get('message'):
                message_parts.append(data['message'])
            elif data.get('activity_id'):
                message_parts.append(f"Activity ID: {data['activity_id']}")
            
            message = ' | '.join(message_parts) if message_parts else f"{class_name} event"
            
            # Extract timestamp (OCSF uses Unix milliseconds)
            time_val = data.get('time', data.get('timestamp', 0))
            if isinstance(time_val, (int, float)) and time_val > 1000000000000:
                timestamp = datetime.fromtimestamp(time_val / 1000.0)
            elif isinstance(time_val, str):
                timestamp = cls._parse_timestamp(time_val)
            else:
                timestamp = datetime.now()
            
            return LogEntry(
                timestamp=timestamp,
                source=f"{source}:OCSF:{class_name}",
                severity=severity,
                event_type=f"ocsf_{category_name.lower().replace(' ', '_')}",
                message=message[:500],
                raw_log=line[:1000],
                source_ip=source_ip,
                dest_ip=dest_ip,
                user=user,
                tags=['OCSF', category_name, class_name],
            )
        except json.JSONDecodeError:
            return cls._parse_generic(line, source)
        except Exception as e:
            return cls._parse_generic(line, source)
    
    @classmethod
    def _parse_json(cls, line: str, source: str) -> LogEntry:
        try:
            data = json.loads(line)
            timestamp = cls._parse_timestamp(data.get('timestamp', ''))
            return LogEntry(
                timestamp=timestamp,
                source=source,
                severity=cls._normalize_severity(data.get('level', 'INFO')),
                event_type=data.get('event_type', 'log'),
                message=data.get('message', line[:500]),
                raw_log=line[:1000],
                source_ip=data.get('source_ip') or cls._extract_ip(line),
                dest_ip=data.get('dest_ip'),
                user=data.get('user'),
            )
        except json.JSONDecodeError:
            return cls._parse_generic(line, source)
    
    @classmethod
    def _parse_syslog(cls, line: str, source: str) -> LogEntry:
        match = cls.SYSLOG_PATTERN.match(line)
        if match:
            return LogEntry(
                timestamp=cls._parse_timestamp(match.group('timestamp')),
                source=f"{source}:{match.group('service')}",
                severity=cls._infer_severity(match.group('message')),
                event_type="syslog",
                message=match.group('message')[:500],
                raw_log=line[:1000],
                source_ip=cls._extract_ip(line),
            )
        return cls._parse_generic(line, source)
    
    @classmethod
    def _parse_windows(cls, line: str, source: str) -> LogEntry:
        match = cls.WINDOWS_EVENT_PATTERN.match(line)
        if match:
            return LogEntry(
                timestamp=cls._parse_timestamp(match.group('timestamp')),
                source=f"{source}:{match.group('source')}",
                severity=cls._normalize_severity(match.group('level')),
                event_type=f"windows_event_{match.group('event_id')}",
                message=match.group('message')[:500],
                raw_log=line[:1000],
            )
        return cls._parse_generic(line, source)
    
    @classmethod
    def _parse_apache(cls, line: str, source: str) -> LogEntry:
        match = cls.APACHE_COMBINED_PATTERN.match(line)
        if match:
            status = int(match.group('status'))
            severity = "INFO"
            if status >= 400:
                severity = "MEDIUM" if status < 500 else "HIGH"
            
            return LogEntry(
                timestamp=cls._parse_timestamp(match.group('timestamp')),
                source=source,
                severity=severity,
                event_type="http_access",
                message=match.group('request')[:500],
                raw_log=line[:1000],
                source_ip=match.group('ip'),
                user=match.group('user') if match.group('user') != '-' else None,
            )
        return cls._parse_generic(line, source)
    
    @classmethod
    def _parse_ocfs(cls, line: str, source: str) -> LogEntry:
        """Parse Oracle Cluster File System (OCFS) log entries."""
        match = cls.OCFS_PATTERN.match(line)
        if match:
            # Try primary pattern first, fall back to secondary
            timestamp = match.group('timestamp') or match.group('ts2')
            level = match.group('level') or match.group('lev2')
            subsystem = match.group('subsystem') or match.group('source2') or 'ocfs'
            message = match.group('message') or match.group('msg2') or ''
            node_info = match.group('node_info')
            
            # Extract node name from node_info if present
            source_detail = f"{source}:{subsystem}"
            if node_info:
                source_detail = f"{source}:{node_info}:{subsystem}"
            
            return LogEntry(
                timestamp=cls._parse_timestamp(timestamp),
                source=source_detail,
                severity=cls._normalize_severity(level),
                event_type="ocfs_cluster_log",
                message=message[:500],
                raw_log=line[:1000],
                source_ip=cls._extract_ip(line),
                tags=['OCFS', 'Cluster'],
            )
        return cls._parse_generic(line, source)
    
    @classmethod
    def _parse_csv(cls, line: str, source: str) -> LogEntry:
        try:
            parts = list(csv.reader([line]))[0]
            if len(parts) >= 3:
                return LogEntry(
                    timestamp=cls._parse_timestamp(parts[0]),
                    source=source,
                    severity=cls._normalize_severity(parts[1]) if len(parts) > 1 else "INFO",
                    event_type="csv_log",
                    message=' | '.join(parts[2:])[:500] if len(parts) > 2 else parts[-1][:500],
                    raw_log=line[:1000],
                    source_ip=cls._extract_ip(line),
                )
        except Exception:
            pass
        return cls._parse_generic(line, source)
    
    @classmethod
    def _parse_generic(cls, line: str, source: str) -> LogEntry:
        return LogEntry(
            timestamp=cls._parse_timestamp(line[:23]) if len(line) >= 23 else datetime.now(),
            source=source,
            severity=cls._infer_severity(line),
            event_type="generic",
            message=line[:500],
            raw_log=line[:1000],
            source_ip=cls._extract_ip(line),
        )
    
    @classmethod
    def _parse_timestamp(cls, ts_string: str) -> datetime:
        """Parse various timestamp formats."""
        formats = [
            "%Y-%m-%d %H:%M:%S",
            "%Y-%m-%dT%H:%M:%S",
            "%Y-%m-%dT%H:%M:%SZ",
            "%b %d %H:%M:%S",
            "%d/%b/%Y:%H:%M:%S %z",
            "%Y/%m/%d %H:%M:%S",
            "%d-%b-%Y %H:%M:%S",
            "%Y%m%d %H:%M:%S",
        ]
        for fmt in formats:
            try:
                dt = datetime.strptime(ts_string.strip(), fmt)
                if dt.year == 1900:
                    dt = dt.replace(year=datetime.now().year)
                return dt
            except ValueError:
                continue
        return datetime.now()
    
    @classmethod
    def _normalize_severity(cls, level: str) -> str:
        level = str(level).upper()
        mapping = {
            'CRITICAL': 'CRITICAL', 'FATAL': 'CRITICAL', 'EMERGENCY': 'CRITICAL',
            'ERROR': 'HIGH', 'ERR': 'HIGH', 'SEVERE': 'HIGH', 'ALERT': 'HIGH',
            'WARNING': 'MEDIUM', 'WARN': 'MEDIUM',
            'NOTICE': 'LOW', 'INFO': 'INFO', 'DEBUG': 'INFO', 'TRACE': 'INFO',
        }
        return mapping.get(level, 'INFO')
    
    @classmethod
    def _infer_severity(cls, message: str) -> str:
        message_lower = message.lower()
        if any(w in message_lower for w in ['critical', 'fatal', 'emergency', 'exploit']):
            return 'CRITICAL'
        if any(w in message_lower for w in ['error', 'fail', 'denied', 'attack', 'malicious']):
            return 'HIGH'
        if any(w in message_lower for w in ['warning', 'warn', 'suspicious', 'unusual']):
            return 'MEDIUM'
        if any(w in message_lower for w in ['notice', 'attention']):
            return 'LOW'
        return 'INFO'
    
    @classmethod
    def _extract_ip(cls, text: str) -> Optional[str]:
        match = cls.IP_PATTERN.search(text)
        return match.group() if match else None

# ============================================================================
# THREAT DETECTOR
