<div align="center">

# ⚡ CYBER // LOG ANALYZER ⚡

### Turn raw security telemetry into an actionable incident story.

**A defensive security operations platform for log intelligence, threat detection, MITRE ATT&CK mapping, and forensic reporting.**

[![Python](https://img.shields.io/badge/Python-3.10%2B-00e5ff?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Flask](https://img.shields.io/badge/Flask-3.0-ff1744?style=for-the-badge&logo=flask&logoColor=white)](https://flask.palletsprojects.com/)
[![SQLite](https://img.shields.io/badge/SQLite-Local%20First-00c853?style=for-the-badge&logo=sqlite&logoColor=white)](https://www.sqlite.org/)
[![MITRE ATT&CK](https://img.shields.io/badge/MITRE-ATT%26CK-7c4dff?style=for-the-badge)](https://attack.mitre.org/)

<br />

`COLLECT` → `CORRELATE` → `DETECT` → `INVESTIGATE` → `RESPOND`

</div>

---

> [!IMPORTANT]
> This project is intended for authorized defensive security monitoring, log review, and incident investigation only. Use it responsibly and in accordance with your organization's policies and applicable law.

## 🛰️ Why this project?

Security logs are noisy. **CYBER // LOG ANALYZER** helps analysts find the signal:

- Detects suspicious authentication, privilege escalation, exploitation, reconnaissance, malware, and exfiltration activity.
- Maps detections to structured playbooks and MITRE ATT&CK behaviors.
- Supports Windows, Linux, macOS, Apache, Nginx, IIS, DNS, proxy, Fortinet, syslog, and OSFC-style telemetry.
- Web-only: everything runs in the browser UI served by the Flask app (no desktop/GUI components).
- Ingests **Wazuh, IBM QRadar, Elastic (ELK/ECS) and Microsoft Sentinel** events natively, over an authenticated HTTP API or as files.
- Tags every event, alert and IOC with a **MITRE ATT&CK tactic, technique ID and Lockheed Martin Kill Chain stage**.
- Generates analyst-friendly CSV, HTML, and PDF reports.
- Tails configured directories byte-by-byte for near-real-time analysis with no dropped or double-counted lines.

## 🔥 Feature matrix

| Capability | What you get |
|---|---|
| **Multi-platform ingestion** | Analyze logs from operating systems, web servers, network devices, DNS, and security appliances. |
| **Playbook detection engine** | JSON-driven rules and response guidance for repeatable investigations. |
| **ATT&CK context** | Connect suspicious activity to tactics, techniques, and investigation steps. |
| **Interactive dashboard** | Explore trends, event details, detections, and reports in a local web interface. |
| **Forensic reporting** | Export findings for analysts, responders, and stakeholders. |
| **Portable operation** | Run locally with a Python environment and no external database service. |

## 🧰 Requirements

- Python **3.10 or newer**
- `pip`
- Windows, Linux, or macOS
- Recommended: a virtual environment

## 🚀 Quick start

### 1. Clone the repository

```bash
git clone https://github.com/Abhijeetavhad1802/Log-Analysis.git
cd Log-Analysis
```

### 2. Create and activate a virtual environment

**Windows PowerShell**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**Windows Command Prompt**

```bat
python -m venv .venv
.venv\Scripts\activate
```

**Linux/macOS**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Launch the analyzer

```bash
python Log_Analyzer.py
```

On first start, any missing Python packages (flask, werkzeug, plotly, watchdog, reportlab) are installed automatically with **pip**. `python run_portable.py` is an equivalent thin wrapper for packaged copies.

Open **http://127.0.0.1:5000** in your browser (the default bind address is loopback; set `HOST=0.0.0.0` to expose it deliberately).

### First login

Set `ADMIN_USERNAME` / `ADMIN_PASSWORD` (see `.env.example`) before the first start. If `ADMIN_PASSWORD` is not set, a random one-time password is generated, printed once in the console and the account is forced to change it on first login. No credentials are hard-coded.

## 🔌 SIEM integration

Push events from your SIEM to the analyzer. Set `INGEST_API_KEYS` (comma-separated) and send the key as `X-API-Key` or `Authorization: Bearer`:

```bash
curl -X POST http://127.0.0.1:5000/api/ingest/wazuh -H "X-API-Key: $KEY" -H "Content-Type: application/json" --data @alerts.json
```

Supported formats: `wazuh`, `qradar` (JSON / LEEF / CEF), `elk` (ECS and Kibana alerts), `sentinel` (SecurityAlert / SecurityEvent), plus `auto`, `leef`, `cef`, `json`. Re-delivery is idempotent (unique on source + external id). `GET /api/ingest/stats` reports counters and an alert-integrity check (every HIGH/CRITICAL event is linked to an alert).

## 🎯 ATT&CK and Kill Chain coverage

All 14 ATT&CK Enterprise tactics are covered by the enterprise rule pack (`data/playbooks/playbooks_enterprise.json`, 128 rules, each with explicit technique IDs and self-test samples). Tactics map to Kill Chain phases in `core/mitre.py`. See [`docs/MITRE_KILLCHAIN.md`](docs/MITRE_KILLCHAIN.md).

## 🧪 Tests

```bash
python -m unittest discover -s tests
```

## ⚙️ Configuration

All runtime configuration comes from environment variables or a `.env` file (environment wins). Every variable is documented in [`.env.example`](.env.example): host/port, database path, watch directories, upload size limits, detection thresholds, correlation windows, IOC look-back, retention, session and login-throttle settings, ingest API keys. Nothing is hard-coded.

## 🗂️ Project map

```text
├── Log_Analyzer.py             # Main entry point: Flask app, routes, wiring
├── core/                       # Logic and data layer
│   ├── models.py               #   LogEntry, CustomRule, ThreatSignature, Incident
│   ├── database.py             #   SQLite layer + built-in MITRE signatures
│   ├── parsers.py              #   Multi-format log parsing
│   ├── detection.py            #   Signature / heuristic / playbook detection
│   ├── correlation.py          #   Multi-stage incident correlation engine
│   ├── threat_intel.py         #   IP classification + IOC feed enrichment
│   ├── manager.py              #   Statistics, reports, correlation orchestration
│   ├── config.py               #   Environment-driven settings (no hard-coded values)
│   ├── mitre.py                #   ATT&CK tactics/techniques + Kill Chain mapping
│   ├── siem.py                 #   Wazuh / QRadar / ELK / Sentinel normalizers
│   ├── ingest.py               #   Batch ingest pipeline + integrity report
│   ├── watcher.py              #   Offset-tracking tail watcher
│   ├── playbook_store.py       #   Shared in-memory playbooks/runbooks
│   └── paths.py                #   Data-file path resolution
├── web/                        # Presentation layer
│   └── templates.py            #   All HTML templates
├── data/
│   ├── playbooks/              #   playbooks_*.json (incl. playbooks_enterprise.json), runbooks.json
│   └── mitre/                  #   Technique catalog + rule→technique map
├── docs/                       # Architecture, security, ATT&CK/Kill Chain, audit report
├── tests/                      # Unit tests (SIH normalizers, ingest pipeline, watcher)
├── run_portable.py             # Thin wrapper around Log_Analyzer.main()
├── .env.example                # Every configuration variable, documented
├── watch/                      # Default directory tailed for new log data
├── uploads/                    # Transient staging for browser uploads
├── reports/                    # Generated reports
└── logs.db                     # Local SQLite database (created at runtime, git-ignored)
```

## 🛡️ Responsible use

Use this software only on systems and logs you are authorized to inspect. Treat uploaded logs and generated reports as potentially sensitive: they may contain usernames, IP addresses, hostnames, and security events.

## 🌌 Project status

This is an actively evolving security analytics project. Contributions, issue reports, detection improvements, and platform-specific playbook ideas are welcome.

<div align="center">

### **See the signal. Hunt the threat. Secure the system.**

</div>
