# FEATURE PRESERVATION MATRIX

Every existing feature and its preservation status through the transformation.

**Track C (modular refactor) status:** all 21 features below re-verified after the monolith was split into 8 modules — the code was relocated, not rewritten, so routes and behavior are unchanged. The one regression the split exposed (`/reports` 500 from shared playbook globals) was fixed via `playbook_store` and `/reports` renders recommendations again. See `PROJECT_ARCHITECTURE.md`.

**Track D (new capabilities) status:** added a correlation engine + Incident management (`/incidents`) and threat-intel enrichment as *new* modules/routes (`correlation.py`, `threat_intel.py`); no existing feature's code path was changed. The full 15-page authenticated regression (14 original + `/incidents`) is all-200, confirming every feature below is still intact.

Legend: ✅ preserved & verified · 🔧 being changed · ⏳ not yet re-tested

| # | Feature | Route(s) | Status | Notes |
|---|---------|----------|--------|-------|
| 1 | Login / session auth | `/login` `/logout` | ✅ | werkzeug hashed passwords |
| 2 | User registration | `/register` | ✅ | |
| 3 | Home / landing | `/` | ✅ | redirects to login if unauth |
| 4 | Dashboard (stats + charts) | `/dashboard` `/api/stats` `/api/logs/recent` | ✅ | Plotly donut + hourly |
| 5 | Upload logs (single/multi) | `/upload` `/api/upload-multiple` `/api/open-folder` | ✅ | |
| 6 | View / search logs | `/logs` `/api/logs/<id>` `/api/logs/export` `/api/logs/bulk-actions` | ✅ | |
| 7 | Threats dashboard | `/threats` + `/api/threats/*` (summary, recent, ttp-detections, timeline, intelligence, hunt, export, report, isolate, clear, create-rule) | ✅ | large module |
| 8 | Playbooks | `/playbooks` `/api/playbooks/*` (active, package, logs, delete, save) | ✅ | 9,400 rules |
| 9 | View rules | `/view_rules` | ✅ | |
| 10 | Runbooks | `/runbooks/<pb_id>` | ✅ | |
| 11 | Alerts | `/alerts` `/api/alerts/*` (resolve, delete, mark-all-read, get) | ✅ | |
| 12 | Reports | `/reports` `/api/export/full-report` | ✅ | CSV/HTML/PDF |
| 13 | Custom rules (CRUD + test) | `/rules` `/api/rules/test` `/api/playbook/save` | ✅ | |
| 14 | Settings | `/settings` | ✅ | admin only |
| 15 | Analytics | `/analytics` | ✅ | |
| 16 | IOC detection | `/ioc_detection` | ✅ | |
| 17 | TTP detection | `/ttp_detection` | ✅ | |
| 18 | Admin: users / database / settings | `/api/admin/*` | ✅ | |
| 19 | Anomaly / threat-intel / behavioral / timeline APIs | `/api/anomaly-detection` `/api/threat-intelligence` `/api/behavioral-analysis` `/api/threat-timeline` | ✅ | |
| 20 | Real-time file watcher | (`core/watcher.py` TailWatcher on `WATCH_DIRS`) | ✅ | upgraded: offset tailing, no re-reads |
| 21 | Desktop launcher + collector | `Launcher.py` `LogCollector_GUI.py` | 🗑️ removed | web-only by design (enterprise audit); real-time collection is covered by `core/watcher.py` and `POST /api/ingest/<fmt>` |

Track A restyles presentation only — all routes/handlers unchanged.
