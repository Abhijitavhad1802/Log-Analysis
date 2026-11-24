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
- Provides browser-based analysis plus a desktop launcher for local workflows.
- Generates analyst-friendly CSV, HTML, and PDF reports.
- Watches configured upload directories for near-real-time analysis.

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

### 3. Install dependencies

```bash
python -m pip install --upgrade pip
python -m pip install flask werkzeug plotly watchdog reportlab
```

### 4. Launch the analyzer

```bash
python run_portable.py
```

Alternative entry points:

```bash
python Launcher.py
python Log_Analyzer.py
```

Open **http://localhost:5000** in your browser.

## 🧪 Try it with the included data

The repository includes sample telemetry and platform-specific playbooks. Use the dashboard to upload:

- `sample_ocfs.log`
- `uploads/test_apache.log`
- `uploads/test_linux.log`
- `uploads/test_windows.log`

Generated reports are written to `reports/` according to `config.json`.

## ⚙️ Configuration

Edit [`config.json`](config.json) to change:

- Watched upload directories
- Real-time analysis settings
- Batch size and analysis interval
- Report format and output directory
- Web host and port

The default web address is `http://localhost:5000`.

## 🗂️ Project map

```text
├── Log_Analyzer.py             # Main web application and analysis engine
├── LogCollector_GUI.py         # Desktop collection interface
├── Launcher.py                 # Desktop launcher
├── run_portable.py             # Portable startup entry point
├── config.json                 # Runtime configuration
├── playbooks*.json             # Detection playbooks by platform/source
├── runbooks.json               # Response and investigation guidance
├── uploads/                    # Sample and incoming log files
├── reports/                    # Generated reports
└── logs.db                     # Local application database
```

## 🛡️ Responsible use

Use this software only on systems and logs you are authorized to inspect. Treat uploaded logs and generated reports as potentially sensitive: they may contain usernames, IP addresses, hostnames, and security events.

## 🌌 Project status

This is an actively evolving security analytics project. Contributions, issue reports, detection improvements, and platform-specific playbook ideas are welcome.

<div align="center">

### **See the signal. Hunt the threat. Secure the system.**

</div>
