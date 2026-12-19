<div align="center">

<img src="https://capsule-render.vercel.app/api?type=waving&color=0:0f172a,50:2563eb,100:19ff8c&height=210&section=header&text=Log%20Analyzer&fontSize=64&fontColor=ffffff&animation=fadeIn&fontAlignY=38&desc=Raw%20logs%20in.%20ATT%26CK-mapped%20incidents%20out.&descAlignY=60&descSize=20" alt="Log Analyzer banner" />

<a href="https://git.io/typing-svg"><img src="https://readme-typing-svg.demolab.com?font=JetBrains+Mono&weight=600&size=20&pause=1200&color=19FF8C&center=true&vCenter=true&width=720&lines=Self-hosted+SOC%2FSIEM+in+one+Python+command;Wazuh+%7C+QRadar+%7C+Elastic+%7C+Sentinel+ingest;128+ATT%26CK-tagged+rules+%2B+kill-chain+correlation;Four+themes.+Zero+build+step.+Zero+alert+loss." alt="Typing animation" /></a>

<br/>

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-3.x-000000?style=for-the-badge&logo=flask&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-Local--first-003B57?style=for-the-badge&logo=sqlite&logoColor=white)
![Bootstrap](https://img.shields.io/badge/Bootstrap-5-7952B3?style=for-the-badge&logo=bootstrap&logoColor=white)
![Plotly](https://img.shields.io/badge/Plotly-Charts-3F4F75?style=for-the-badge&logo=plotly&logoColor=white)
![Chart.js](https://img.shields.io/badge/Chart.js-Charts-FF6384?style=for-the-badge&logo=chartdotjs&logoColor=white)
![jQuery](https://img.shields.io/badge/jQuery-3.6-0769AD?style=for-the-badge&logo=jquery&logoColor=white)
![Font Awesome](https://img.shields.io/badge/Font_Awesome-6-528DD7?style=for-the-badge&logo=fontawesome&logoColor=white)
![MITRE ATT&CK](https://img.shields.io/badge/MITRE-ATT%26CK-E4002B?style=for-the-badge)

**🔍 Collect &nbsp;→&nbsp; 🧹 Normalize &nbsp;→&nbsp; 🎯 Detect &nbsp;→&nbsp; 🔗 Correlate &nbsp;→&nbsp; 📄 Report**

</div>

<img src="https://capsule-render.vercel.app/api?type=rect&color=gradient&customColorList=0,2,2,5,30&height=3&section=header" width="100%" alt="" />

## 📖 About the Project

**Log Analyzer** is a self-hosted web platform that turns raw security logs into scored alerts and
correlated incidents, each tagged with **MITRE ATT&CK** tactics, techniques and **Cyber Kill Chain** stages.
You start it with `python Log_Analyzer.py`. It stores everything in one SQLite file and needs no
database server, no message queue and no front-end build.

| Layer | What the repo actually uses |
| --- | --- |
| **Backend** | Python 3.10+, Flask 3, Werkzeug (PBKDF2 password hashing) |
| **Storage** | SQLite (`logs.db`), parameterized queries only |
| **Ingest** | `watchdog` folder tailing, file upload, authenticated SIEM push API |
| **Reports** | `reportlab` PDF threat reports |
| **Frontend** | Server-rendered Jinja templates (`web/templates.py`), Bootstrap 5, Font Awesome, jQuery, Plotly, Chart.js, all from CDNs |
| **Rules and data** | JSON playbook packs and runbooks in `data/`, ATT&CK map in `data/mitre/` |
| **Config** | Environment variables or a `.env` file (`core/config.py`) |
| **Tests** | 26 unit tests (`tests/`) with `unittest` |

<img src="https://capsule-render.vercel.app/api?type=rect&color=gradient&customColorList=0,2,2,5,30&height=3&section=header" width="100%" alt="" />

## 🎯 Purpose

> *"We have 2 million log lines and one analyst."* 😅

| | |
| --- | --- |
| **Problem** | Security logs arrive in a dozen formats, alerts are noisy, and analysts lose time reading lines instead of reading incidents. Commercial SIEMs are heavy, costly or need a network connection. |
| **Why it was built** | A portable, inspectable log-analysis tool for isolated or small environments (built for the SIH hackathon setting) that still speaks ATT&CK and the kill chain. |
| **Who it is for** | SOC analysts, blue teams, students and researchers, and small teams who need triage and reporting without standing up a full SIEM. |

<img src="https://capsule-render.vercel.app/api?type=rect&color=gradient&customColorList=0,2,2,5,30&height=3&section=header" width="100%" alt="" />

## 🌟 What Makes It Unique

> [!IMPORTANT]
> **One command, zero infrastructure, and an ingest pipeline you can audit.**
> Most log tools show you events. This one proves none were lost and tells you which attack stage they belong to.

| 🚀 Differentiator | What it means in this repo |
| --- | --- |
| 🧮 **Zero-loss ingest, enforced** | Every ingest reports `received == stored + duplicates + failed`. Every HIGH or CRITICAL stored event is linked to an alert. `GET /api/ingest/stats` shows the counters, and tests assert the rule. |
| 🛡️ **ATT&CK and kill chain on everything** | Logs, alerts, threats, TTP and IOC pages show tactic, technique and kill-chain badges. All 14 ATT&CK tactics and 7 kill-chain stages are covered. |
| 🔌 **Multi-SIEM in, one schema out** | Normalizers for Wazuh, QRadar, Elastic and Sentinel, plus CEF, LEEF, generic JSON and `auto` detection. Unrecognised records are kept as generic JSON, never dropped. |
| 🔗 **Incident correlation** | Six built-in rules turn scattered events into incidents: account compromise, kill chain, lateral movement, exfiltration, persistence and DDoS. |
| 📦 **Huge rule base, no setup** | 128 ATT&CK-tagged enterprise rules and 13 playbook packs (9,588 playbook entries) plus 50 runbooks ship in `data/`. |
| 🧷 **Safe re-reads** | The watcher tails each file by byte offset (stored in `ingest_offsets`), so restarts and file edits never re-ingest old lines. |
| 🎨 **Four themes** | Light, Dark, Night and Neon (five accents). Charts, tables and alerts re-skin instantly and the choice is remembered. |
| 🔒 **Secure by default** | Binds to `127.0.0.1`, random one-time admin password, CSRF on every write, login throttling, security headers. |

<img src="https://capsule-render.vercel.app/api?type=rect&color=gradient&customColorList=0,2,2,5,30&height=3&section=header" width="100%" alt="" />

## 🔄 How It Works

```mermaid
flowchart LR
    A["📁 Watched folder<br/>(watchdog, byte-offset tail)"] --> N
    B["⬆️ Web upload<br/>(staged, then deleted)"] --> N
    C["🔌 SIEM push API<br/>/api/ingest/&lt;format&gt;"] --> N
    N["🧹 Parse + normalize<br/>syslog, Windows, Apache, JSON,<br/>CSV, OCSF, CEF, LEEF, SIEM"] --> D
    D["🎯 Detect<br/>playbooks, custom rules,<br/>IOC + TTP matching"] --> T
    T["🏷️ Tag<br/>ATT&amp;CK tactic, technique,<br/>kill-chain stage"] --> DB[("🗄️ SQLite")]
    DB --> K["🔗 Correlate<br/>6 incident rules"]
    DB --> UI["📊 Dashboard, alerts,<br/>threats, analytics"]
    K --> UI
    UI --> R["📄 PDF + exports"]
```

<img src="https://capsule-render.vercel.app/api?type=rect&color=gradient&customColorList=0,2,2,5,30&height=3&section=header" width="100%" alt="" />

## ✨ Features Present

| Area | Feature |
| --- | --- |
| 📥 **Ingest** | 📂 Multi-file upload · 👀 Directory watcher (`.log .txt .json .ndjson .jsonl .csv`) · 🔌 Push API with `X-API-Key` or Bearer auth · ♻️ Idempotent, duplicates skipped · 🧱 One bad record never aborts a file |
| 🧹 **Parsing** | Syslog, Windows, Apache, JSON, CSV, OCSF, OCFS and a generic fallback · Wazuh, QRadar, Elastic, Sentinel, CEF and LEEF normalizers |
| 🎯 **Detection** | Playbook rule packs for Apache, DNS, Fortinet, IIS, Linux, macOS, Nginx, OSFC, proxy, syslog, Windows and enterprise · Custom rules page with a rule tester · IOC detection · TTP detection with one-click rule creation · Threat intel feed lookup · Threat hunting |
| 🔗 **Correlation** | Incidents with status tracking and detail pages · Tunable windows and thresholds through env vars |
| 🧭 **ATT&CK** | 14 tactics, techniques map and 7 kill-chain stages shown as badges |
| 🚨 **Alerts** | Grouped per batch by technique and severity · Linked to source events · Resolve, mark all read, delete |
| 📊 **Dashboards** | Dashboard, Logs (search and filter), Threats (live feed and timeline), Analytics, Reports · In-place live refresh · Responsive, mobile drawer |
| 📘 **Playbooks** | Playbook selector, runbooks, edit and save playbooks, active playbook packages |
| 📄 **Reports** | PDF threat report · Log and threat export · Full report export |
| 🔐 **Security** | PBKDF2 hashes · CSRF · CSP, X-Frame-Options, nosniff and Referrer-Policy headers · Login rate limit · Parameterized SQL · HttpOnly and SameSite cookies |
| 🧑‍💼 **Admin** | Users, settings and database admin APIs · Change password · Optional self-registration |
| 🩺 **Ops** | `/healthz` · Ingest stats endpoint · Retention window · 26 unit tests |

<img src="https://capsule-render.vercel.app/api?type=rect&color=gradient&customColorList=0,2,2,5,30&height=3&section=header" width="100%" alt="" />

## 🚀 How to Set Up

### ✅ Prerequisites

- Python **3.10+** and `pip`
- Internet access on first run (pip installs, plus CDN assets for the UI)

### ⚡ Quick start

```bash
git clone <your-repo-url>
cd Log-Analysis-main

# optional but recommended
python -m venv .venv
# Windows:  .venv\Scripts\activate
# Linux/Mac: source .venv/bin/activate

python Log_Analyzer.py
```

On first start the app installs any missing package from this list: `flask`, `werkzeug`, `plotly`,
`watchdog`, `reportlab`. To install them yourself: `pip install flask werkzeug plotly watchdog reportlab`.

Then open **http://127.0.0.1:5000** and sign in as `admin`.

> [!TIP]
> If you do not set `ADMIN_PASSWORD`, a **random one-time password is printed in the console at first start**. 👀 Copy it from there.

<details>
<summary><b>⚙️ Configuration (environment variables / <code>.env</code>)</b></summary>

<br/>

Copy `.env.example` to `.env`. Real environment variables always win over the file.

```bash
cp .env.example .env      # Windows: copy .env.example .env
```

| Group | Variables (default) |
| --- | --- |
| Network | `HOST` (127.0.0.1), `PORT` (5000), `DEBUG` (0), `FORCE_HTTPS` (0) |
| Storage | `DB_PATH` (logs.db), `UPLOAD_STAGING_DIR` (uploads), `WATCH_DIRS` (watch), `REPORT_DIR` (reports), `SECRET_KEY_FILE`, `FLASK_SECRET_KEY`, `THREAT_INTEL_FEED` |
| Auth | `ADMIN_USERNAME` (admin), `ADMIN_PASSWORD` (random if unset), `ADMIN_EMAIL`, `SESSION_HOURS` (8), `LOGIN_MAX_ATTEMPTS` (5), `LOGIN_WINDOW_SECONDS` (300) |
| Ingest | `INGEST_API_KEYS` (empty means push API disabled), `INGEST_BATCH_SIZE` (5000), `INGEST_MAX_BODY_MB` (50), `MAX_UPLOAD_MB` (100) |
| Watcher | `WATCH_POLL_SECONDS` (2), `WATCH_PARTIAL_FLUSH_SECONDS` (5), `WATCH_EXTENSIONS` |
| Detection | `DDOS_THRESHOLD_PER_MIN` (200), `LARGE_TRANSFER_MB` (100), `AFTER_HOURS_START` (22), `AFTER_HOURS_END` (5), `HIGH_PORT_THRESHOLD` (49152) |
| Correlation | `CORR_WINDOW_*` (minutes), `CORR_DDOS_EVENTS`, `CORR_BRUTEFORCE_FAILURES` |
| Analytics | `IOC_LOOKBACK_DAYS` (7), `RETENTION_DAYS` (30), `APP_NAME` |

Example `.env` for a LAN deployment behind TLS:

```bash
HOST=0.0.0.0
PORT=8443
FORCE_HTTPS=1
ADMIN_PASSWORD=choose-a-long-passphrase
INGEST_API_KEYS=key-one,key-two
```

</details>

<details>
<summary><b>🔌 Push logs from a SIEM</b></summary>

<br/>

Set `INGEST_API_KEYS`, restart, then send events with the key as `X-API-Key` or `Authorization: Bearer`.
Supported formats: `wazuh`, `qradar`, `elk`, `sentinel`, `leef`, `cef`, `json`, `auto`.

```bash
curl -X POST http://127.0.0.1:5000/api/ingest/auto \
  -H "X-API-Key: key-one" \
  -H "Content-Type: application/json" \
  --data @events.json
```

Check the counters:

```bash
curl -H "X-API-Key: key-one" http://127.0.0.1:5000/api/ingest/stats
```

</details>

<details>
<summary><b>📂 Watch a folder in real time</b></summary>

<br/>

Drop `.log`, `.txt`, `.json`, `.ndjson`, `.jsonl` or `.csv` files into `watch/` (or any folder in `WATCH_DIRS`).
Appended lines are ingested within a few seconds, and each file is tailed by offset so nothing is read twice.
Browser uploads use a separate staging folder that is never watched.

</details>

### 🧪 Verify it works

```bash
# 1. Unit tests (expect: Ran 26 tests ... OK)
python -m unittest discover -s tests

# 2. Health check (app must be running, no login needed)
curl http://127.0.0.1:5000/healthz
# -> {"status":"ok","database":"ok","watcher":"ok"}
```

1. Sign in, open **Upload Logs** and upload any `.log` file.
2. Open **Dashboard**: the totals and charts should update.
3. Open **Alerts** and **Threats** to see tactic and technique badges.
4. Open **Settings → Appearance** and try a theme. 🎨

<details>
<summary><b>🗺️ Project map</b></summary>

<br/>

```text
Log_Analyzer.py     entry point (also: python run_portable.py)
core/               config, database, ingest, parsers, detection, siem,
                    correlation, mitre, threat_intel, watcher, manager (routes)
web/templates.py    every page as a Jinja string, plus the theme engine
data/playbooks/     rule packs and runbooks (JSON)
data/mitre/         technique and rule-to-technique maps
docs/               architecture, audit, security, UI design system
tests/              unit tests
watch/ uploads/ reports/   runtime folders (git-ignored contents)
```

</details>

> [!WARNING]
> The app runs on Flask's built-in server. For production, put it behind a WSGI server and TLS and set `FORCE_HTTPS=1`.
> The UI loads its libraries from public CDNs, so a fully air-gapped network needs those assets vendored first.
> Use only for authorized, defensive security monitoring.

<div align="center">

**Made for analysts who would rather hunt threats than grep logs.** 🕵️‍♂️☕

<img src="https://capsule-render.vercel.app/api?type=waving&color=0:19ff8c,50:2563eb,100:0f172a&height=110&section=footer" alt="footer wave" />

</div>
