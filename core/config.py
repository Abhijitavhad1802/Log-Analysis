"""Central runtime configuration.

Every deployment-specific value (network binding, paths, thresholds, limits,
credentials, API keys) comes from the environment, optionally via a `.env` file
in the project root. Nothing here is a secret and nothing secret is hardcoded:
the defaults are safe, non-credential values (e.g. bind to loopback only).

Precedence: real environment variables > `.env` file > built-in default.
See `.env.example` for every supported variable.
"""
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, List, Optional

BASE_DIR = Path(__file__).resolve().parent.parent


def _load_dotenv(path: Path) -> None:
    """Minimal .env reader (KEY=VALUE, '#' comments, optional quotes).

    Never overrides a variable that is already set in the real environment.
    """
    try:
        if not path.is_file():
            return
        for raw in path.read_text(encoding='utf-8').splitlines():
            line = raw.strip()
            if not line or line.startswith('#') or '=' not in line:
                continue
            key, _, value = line.partition('=')
            key = key.strip()
            value = value.strip()
            if len(value) >= 2 and value[0] == value[-1] and value[0] in ('"', "'"):
                value = value[1:-1]
            if key and key not in os.environ:
                os.environ[key] = value
    except OSError:
        pass


def _get(name: str, default, cast: Callable = str):
    raw = os.environ.get(name)
    if raw is None or str(raw).strip() == '':
        return default
    try:
        if cast is bool:
            return str(raw).strip().lower() in ('1', 'true', 'yes', 'on')
        return cast(str(raw).strip())
    except (TypeError, ValueError):
        raise ValueError(f"Invalid value for environment variable {name}: {raw!r}")


def _list(name: str, default: List[str]) -> List[str]:
    raw = os.environ.get(name)
    if raw is None or raw.strip() == '':
        return list(default)
    return [p.strip() for p in raw.replace(os.pathsep, ',').split(',') if p.strip()]


@dataclass
class Settings:
    # --- network / process ---------------------------------------------------
    host: str = '127.0.0.1'
    port: int = 5000
    debug: bool = False
    force_https: bool = False

    # --- storage -------------------------------------------------------------
    db_path: str = 'logs.db'
    upload_staging_dir: str = 'uploads'      # web uploads are staged here, never watched
    watch_dirs: List[str] = field(default_factory=lambda: ['watch'])
    report_dir: str = 'reports'
    secret_key_file: str = '.flask_secret_key'
    threat_intel_feed: str = ''              # optional explicit IOC feed path

    # --- authentication ------------------------------------------------------
    admin_username: str = 'admin'
    admin_password: Optional[str] = None     # None -> random one-time password
    admin_email: str = 'admin@localhost'
    session_hours: int = 8
    login_max_attempts: int = 5
    login_window_seconds: int = 300

    # --- ingestion -----------------------------------------------------------
    ingest_api_keys: List[str] = field(default_factory=list)
    ingest_batch_size: int = 5000
    ingest_max_body_mb: int = 50
    max_upload_mb: int = 100
    watch_poll_seconds: float = 2.0
    watch_partial_flush_seconds: float = 5.0
    watch_extensions: List[str] = field(
        default_factory=lambda: ['.log', '.txt', '.json', '.ndjson', '.jsonl', '.csv'])

    # --- detection thresholds -----------------------------------------------
    ddos_threshold_per_min: int = 200
    ddos_critical_multiplier: int = 3
    large_transfer_mb: int = 100
    after_hours_start: int = 22
    after_hours_end: int = 5
    high_port_threshold: int = 49152

    # --- correlation thresholds (minutes / counts) --------------------------
    corr_window_account_compromise: int = 30
    corr_window_kill_chain: int = 120
    corr_window_lateral: int = 60
    corr_window_exfiltration: int = 60
    corr_window_persistence: int = 60
    corr_window_ddos: int = 5
    corr_ddos_events: int = 20
    corr_bruteforce_failures: int = 3

    # --- analytics -----------------------------------------------------------
    ioc_lookback_days: int = 7
    retention_days: int = 30
    app_name: str = 'Log Analyzer'


def load_settings() -> Settings:
    _load_dotenv(BASE_DIR / '.env')
    s = Settings(
        host=_get('HOST', '127.0.0.1'),
        port=_get('PORT', 5000, int),
        debug=_get('DEBUG', False, bool),
        force_https=_get('FORCE_HTTPS', False, bool),
        db_path=_get('DB_PATH', 'logs.db'),
        upload_staging_dir=_get('UPLOAD_STAGING_DIR', 'uploads'),
        watch_dirs=_list('WATCH_DIRS', ['watch']),
        report_dir=_get('REPORT_DIR', 'reports'),
        secret_key_file=_get('SECRET_KEY_FILE', '.flask_secret_key'),
        threat_intel_feed=_get('THREAT_INTEL_FEED', ''),
        admin_username=_get('ADMIN_USERNAME', 'admin'),
        admin_password=_get('ADMIN_PASSWORD', None),
        admin_email=_get('ADMIN_EMAIL', 'admin@localhost'),
        session_hours=_get('SESSION_HOURS', 8, int),
        login_max_attempts=_get('LOGIN_MAX_ATTEMPTS', 5, int),
        login_window_seconds=_get('LOGIN_WINDOW_SECONDS', 300, int),
        ingest_api_keys=_list('INGEST_API_KEYS', []),
        ingest_batch_size=_get('INGEST_BATCH_SIZE', 5000, int),
        ingest_max_body_mb=_get('INGEST_MAX_BODY_MB', 50, int),
        max_upload_mb=_get('MAX_UPLOAD_MB', 100, int),
        watch_poll_seconds=_get('WATCH_POLL_SECONDS', 2.0, float),
        watch_partial_flush_seconds=_get('WATCH_PARTIAL_FLUSH_SECONDS', 5.0, float),
        watch_extensions=[e if e.startswith('.') else '.' + e for e in _list(
            'WATCH_EXTENSIONS', ['.log', '.txt', '.json', '.ndjson', '.jsonl', '.csv'])],
        ddos_threshold_per_min=_get('DDOS_THRESHOLD_PER_MIN', 200, int),
        ddos_critical_multiplier=_get('DDOS_CRITICAL_MULTIPLIER', 3, int),
        large_transfer_mb=_get('LARGE_TRANSFER_MB', 100, int),
        after_hours_start=_get('AFTER_HOURS_START', 22, int),
        after_hours_end=_get('AFTER_HOURS_END', 5, int),
        high_port_threshold=_get('HIGH_PORT_THRESHOLD', 49152, int),
        corr_window_account_compromise=_get('CORR_WINDOW_ACCOUNT_COMPROMISE', 30, int),
        corr_window_kill_chain=_get('CORR_WINDOW_KILL_CHAIN', 120, int),
        corr_window_lateral=_get('CORR_WINDOW_LATERAL', 60, int),
        corr_window_exfiltration=_get('CORR_WINDOW_EXFILTRATION', 60, int),
        corr_window_persistence=_get('CORR_WINDOW_PERSISTENCE', 60, int),
        corr_window_ddos=_get('CORR_WINDOW_DDOS', 5, int),
        corr_ddos_events=_get('CORR_DDOS_EVENTS', 20, int),
        corr_bruteforce_failures=_get('CORR_BRUTEFORCE_FAILURES', 3, int),
        ioc_lookback_days=_get('IOC_LOOKBACK_DAYS', 7, int),
        retention_days=_get('RETENTION_DAYS', 30, int),
        app_name=_get('APP_NAME', 'Log Analyzer'),
    )
    if s.ingest_batch_size < 1:
        raise ValueError('INGEST_BATCH_SIZE must be >= 1')
    if not (1 <= s.port <= 65535):
        raise ValueError('PORT must be between 1 and 65535')
    return s


def resolve_path(value: str) -> str:
    """Resolve a configured path: absolute stays, relative anchors at the project root."""
    p = Path(value)
    return str(p if p.is_absolute() else (BASE_DIR / p))


# Module-level singleton. Tests may call reload() after changing the environment.
settings: Settings = load_settings()


def reload() -> Settings:
    """Re-read the environment into the shared `settings` object (in place)."""
    new = load_settings()
    for k, v in vars(new).items():
        setattr(settings, k, v)
    return settings
