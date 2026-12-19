# Project Architecture

How the Log Analyzer / SOC platform is structured after the Track C modular refactor.
It is a single-process **Flask 3** application (Python 3.12) with a SQLite backing store,
server-rendered HTML (Jinja via `render_template_string`), and client-side Plotly charts.
There is no bundler or build step. Code is organised into two Python packages
(`core/` and `web/`), imported with absolute names (`from core.models import ...`),
and the app is launched with `python Log_Analyzer.py` from the project root.

## Folder layout

```
Log_Analyzer.py        entry point: LogAnalyzerApp (Flask routes), request
                       hooks (CSRF, security headers), wiring, main()
run_portable.py, deployment_helper.py
                       web-only wrapper / packaging tool (import Log_Analyzer)

core/                  LOGIC + DATA LAYER
  ├─ models.py           LogEntry, CustomRule, ThreatSignature, Incident, helpers
  ├─ database.py         Database (SQLite, schema, users/settings/incidents)
  │                      + ThreatDatabase (built-in MITRE signatures)
  ├─ parsers.py          LogParser (multi-format line/file parsing → LogEntry)
  ├─ detection.py        ThreatDetector (signatures, heuristics, network
  │                      behavior, custom rules, playbook matching)
  ├─ correlation.py      CorrelationEngine (multi-stage kill-chain incidents)
  ├─ threat_intel.py     ThreatIntel (IP classification + IOC feed enrichment)
  ├─ manager.py          LogManager (reports, statistics, correlation orchestration;
  │                      delegates ingestion to Ingestor, watching to TailWatcher)
  ├─ config.py           env/.env driven Settings singleton (no hard-coded values)
  ├─ mitre.py            14 ATT&CK tactics, technique catalog, Kill Chain mapping,
  │                      annotate(entry) → technique_id / tactic / kill_chain
  ├─ siem.py             Wazuh / QRadar (JSON, LEEF, CEF) / ELK ECS / Sentinel
  │                      normalizers → LogEntry
  ├─ ingest.py           Ingestor: batched, transactional, idempotent pipeline;
  │                      received == stored + duplicates + failed; alert linkage
  ├─ watcher.py          TailWatcher: per-file byte offsets, partial-line buffering,
  │                      rotation/truncation handling, polling safety net
  ├─ playbook_store.py   shared in-memory PLAYBOOKS / RUNBOOKS (SOAR data)
  └─ paths.py            data-file resolution + playbook-type discovery

web/                   PRESENTATION LAYER
  ├─ templates.py        all HTML template string constants
  └─ playbook_selector_modal.html

data/
  ├─ playbooks/          playbooks_<type>.json (incl. playbooks_enterprise.json,
  │                      128 always-on ATT&CK-tagged rules), runbooks.json
  └─ mitre/              techniques.txt catalog, rule_technique_map.json

tests/                 unittest suite (SIEM normalizers, ingest pipeline, watcher)
docs/                  architecture, security, ATT&CK/Kill Chain, audit report
watch/  uploads/  reports/  logs.db   runtime data (git-ignored); config via .env
```

## Dependency rules

- **`core/models.py` is the leaf.** It has no project dependencies — only stdlib.
- `core/database.py`, `core/parsers.py`, `core/detection.py` depend on `core.models`
  (and `detection` also on `database` for `ThreatDatabase.SIGNATURES`).
- `core/manager.py` composes the data layer: it imports `database`, `parsers`,
  `detection`, `correlation`, `threat_intel`, `models`, `paths` and `playbook_store`.
- `Log_Analyzer.py` sits on top: it imports `core` and `web`, owns the Flask app, and
  renders templates from `web.templates`. Nothing in `core/` imports `web/` or the
  entry point, so the logic layer can be tested without Flask.
- `core/playbook_store.py` is a **shared leaf**: both `Log_Analyzer.py` (the loader that
  reads `playbooks.json` / `runbooks.json`) and `core/manager.py` (the recommendation
  engine) use it. There are **no circular imports.**

## Data files and portable packages

Playbook/runbook JSON is resolved through `core/paths.py` (`playbook_file(name)`),
which checks `data/playbooks/`, then the project root, then the working directory.
The root fallback exists because the portable packages the app builds
(`/api/playbooks/package`) ship the selected playbook files in the package root,
alongside copies of `core/` and `web/`. A package therefore runs standalone, with
no `data/` folder. New code should never hardcode a playbook path; call
`paths.playbook_file()`.

## Why `playbook_store` exists

In the monolith, `PLAYBOOKS` and `RUNBOOKS` were module-level globals: the app's
`_load_external_playbooks()` assigned them via `global`, and the recommendation code
read them from the same namespace. Splitting the reader into `manager.py` broke that
implicit sharing (`global` is per-module), so the reader must get the data from a
place the writer also updates. `playbook_store` is that place — the one source of
truth. **Always access it as an attribute** (`playbook_store.PLAYBOOKS`), never
`from playbook_store import PLAYBOOKS`, so the loader's reassignment is visible to
every reader.

## Template rendering

Templates are Python string constants in `web/templates.py`. `LogAnalyzerApp` keeps a
name→string map (`_get_template`) and `_render_template` performs manual block
inheritance: it regex-extracts each `{% block %}` body from a page template and
substitutes it into `BASE_TEMPLATE`, then calls Flask's `render_template_string`.
Flask context processors (e.g. the CSRF-token injector) still apply. Adding a page =
add a template constant in `web/templates.py`, import it in `Log_Analyzer.py`, and
register it in `_get_template`.

## Request lifecycle (security)

Every request passes through `before_request` hooks that mint/validate a CSRF token,
and an `after_request` hook that sets no-cache headers, CSP, `X-Frame-Options`,
`nosniff`, `Referrer-Policy`, `Permissions-Policy`, and HSTS (when served over HTTPS).
Login is IP-rate-limited. See `SECURITY.md` for the full control list.

## Correlation & incidents (Track D)

Detection (`detection.py`) tags *individual* events with TTPs. Correlation
(`correlation.py`) is the layer above it: the `CorrelationEngine` reads stored
events, maps each to a MITRE tactic / kill-chain stage (using the shipped
signature set to stay in sync), groups by entity (source IP, user), and applies
built-in rules to surface multi-stage attacks:

| Rule | Fires when |
|---|---|
| `CR-ACCOUNT-COMPROMISE` | ≥3 auth failures then a success from one IP/user in-window |
| `CR-KILL-CHAIN` | ≥3 distinct tactics from one IP progressing early→late |
| `CR-LATERAL-MOVEMENT` | ≥2 lateral-movement events from one IP |
| `CR-EXFILTRATION` | access/collection then exfiltration from one entity |
| `CR-PERSISTENCE` | persistence/priv-esc after execution from one IP |
| `CR-DDOS` | ≥ threshold Impact/DoS events within a short window |

The engine is pure logic (events in → `Incident` objects out), so it is unit
testable without Flask or a database. `LogManager.run_correlation()` fetches
events, runs the engine, enriches each incident via `threat_intel.py` (IP
classification + optional IOC-feed match) and a recommended runbook (matched to
`playbook_store` by MITRE technique), then persists via `Database.save_incidents`.
Incidents de-duplicate on a stable fingerprint (`rule_id | entity | member ids`),
so re-running correlation never double-counts and analyst status changes
(open → investigating → resolved / false_positive) survive re-runs. The
`/incidents` routes render the SOC triage queue and per-incident detail.

**Threat intel** is feed-driven: drop a `threat_intel.json` (or `iocs.json`) in
the workspace or `uploads/` and it is matched against observed indicators. With
no feed, enrichment falls back to factual IP classification only — nothing is
fabricated. The feed files are git-ignored (environment-specific).

## Data flow (ingest)

```
file / upload ──> LogParser.parse_*  ──> LogEntry[]
                                          │
                   ThreatDetector.analyze │  (signatures, heuristics,
                                          ▼   behavior, custom rules, TTPs)
                        Database.insert_*  ──> logs.db (SQLite)
                                          │
        LogManager.get_statistics / search / get_alerts / generate_report
                                          │
                              Flask routes ──> web/templates.py ──> browser
```

## Runtime notes

- `LogAnalyzerApp()` loads ~9,400 playbook rules from the `playbooks_*.json` files at
  startup, so first boot takes ~20–30s before the server accepts connections.
- The server runs with `debug=False` and no auto-reload; **restart after any change.**
- `_get_runbook_recommendations` references `playbook_store.PLAYBOOKS`; if the legacy
  `playbooks.json` / `runbooks.json` are absent the store stays empty and the feature
  degrades gracefully (no recommendations) rather than erroring.

## Conventions when extending

- New data structure → `core/models.py`. New parser format → `core/parsers.py`. New
  detection logic → `core/detection.py`. New correlation rule → `core/correlation.py`.
  New persistence/query → `core/database.py`. New orchestration or report →
  `core/manager.py`. New page/route → `Log_Analyzer.py` + a template in
  `web/templates.py`. New playbook data → `data/playbooks/` (read via `core/paths.py`).
- Keep the dependency direction pointing "down" (toward `models`). If a lower module
  needs something from a higher one, that shared thing probably belongs in a leaf
  module (as `playbook_store` does).
