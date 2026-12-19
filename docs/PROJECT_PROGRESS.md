# PROJECT PROGRESS

Living log of the enterprise SOC/SIEM transformation. Updated as work proceeds.
**Golden rule:** preserve 100% of existing functionality. Improve, never remove.

## Baseline (verified 2026-12-19)

- **Stack:** Python 3.12 + Flask 3, SQLite (`logs.db`), Plotly, watchdog, reportlab. Bootstrap 5 / Font Awesome / jQuery via CDN.
- **Entry points (at baseline):** `Log_Analyzer.py` (web), `Launcher.py` + `LogCollector_GUI.py` (desktop GUI, **removed in the enterprise audit**, see `AUDIT_REPORT.md`), `run_portable.py`.
- **Architecture:** single 12,995-line `Log_Analyzer.py`. One `BASE_TEMPLATE` + ~18 page-template strings using `{% extends "base.html" %}`. 51 Flask routes. Detection engine: signatures + heuristics + network behavior + custom rules + 9,400 playbook rules (11 platforms). MITRE TTP/IOC detection, behavioral/privesc/lateral/exfil analysis, CSV/HTML/PDF reports.
- **Status:** runs cleanly on http://localhost:5000. Login `admin`/`admin123`. Dashboard shows real data from `logs.db` (164 logs, 64 TTP matches).

### Confirmed weaknesses (addressed in later tracks)
- Hardcoded Flask `secret_key` (line ~3243) — Track B.
- Default `admin`/`admin123` auto-created — Track B.
- No CSRF / rate limiting / security headers — Track B.
- `run()` defaults `debug=True` (line ~6870) — Track B.
- Entire app in one file — Track C.
- Duplicate `THREATS_TEMPLATE` (lines ~9166 and ~12008; second wins) — Track C dead-code cleanup.
- Sidebar `d-none d-md-block` → **no navigation on mobile** — Track A (fixing now).
- CDN-only assets break on isolated networks — later (production readiness).

## Plan (user-chosen order)
- **Track A — GUI redesign** ✅ COMPLETE
- **Track B — Security hardening** ✅ COMPLETE
- **Track C — Backend refactor** (next — split monolith, no behavior change)
- **Track D — New SOC/SIEM features**

## Track B — Security hardening (done & verified)
See `SECURITY.md` for the full control list. All changes preserve existing behavior.
Implemented & tested:
- Persistent, non-guessable Flask secret key (env `FLASK_SECRET_KEY` > generated `.flask_secret_key`; git-ignored). Verified sessions survive restart.
- Session cookie hardening: `HttpOnly`, `SameSite=Lax`, `Secure` when `FORCE_HTTPS=1`, 8h lifetime. Verified in `Set-Cookie`.
- Security headers on every response: CSP (self + known CDNs/fonts), `X-Frame-Options: DENY`, `nosniff`, `Referrer-Policy`, `Permissions-Policy`, HSTS on HTTPS. Verified via headers.
- CSRF protection: per-session token, enforced on all mutating methods (constant-time compare), auto-attached to forms + jQuery + fetch. Verified: tokenless POST → 400; form POST + AJAX POST with token → pass.
- Login brute-force rate limiting (5 failures / 5 min per IP). Verified lock on 6th attempt + recovery after restart.
- Default-admin hardening: `ADMIN_PASSWORD` env override; persistent warning banner while default in use; new `/change-password` page clears it. Verified.
- `run()` now defaults `debug=False`.
Regression: all 14 pages return 200 after changes (authenticated sweep).

New files: `SECURITY.md`. New route: `/change-password`. New template: `CHANGE_PASSWORD_TEMPLATE`.

## Track A — GUI redesign (done & verified)
Design concept: "operations console" — calm graphite-blue chrome, saturated color reserved for threat severity. IBM Plex Sans (UI) + IBM Plex Mono (data). All changes are presentation-only in `Log_Analyzer.py`; no routes, handlers, queries or logic changed.

Implemented:
- New design-system CSS layered at the end of `BASE_TEMPLATE`'s `<style>` (cascades app-wide): tokens, dark surfaces, severity scale, tables, forms, buttons, badges, modals, alerts, scrollbars, focus-visible, reduced-motion.
- Top command bar (wordmark, real-time status pill, live clock).
- **Fixed broken mobile navigation** — sidebar was `d-none d-md-block` (no nav on mobile). Now an off-canvas drawer with hamburger toggle + overlay (`toggleSidebar()`), closes on nav.
- Global Plotly dark theme patch (one place, applies to every chart on every page).
- Redesigned the standalone Login and Register pages (they don't extend base).

Bugs found & fixed during testing:
- Native `<select>` caret was tiling across the field (missing `no-repeat`/position) — fixed.
- bootstrap-select widget showed light-triangle artifacts + double caret — themed + Bootstrap `::after` hidden.
- Plain Bootstrap `.alert-*` boxes stayed light cyan — all alert variants now dark.
- `.table-warning`/`.table-danger` row classes had light backgrounds (unreadable alert rows) — remapped to dark severity tints.
- Date-picker calendar icons were dark-on-dark — inverted.

Pages verified by screenshot (desktop): Login, Register, Dashboard, View Logs, Threats, Analytics, Settings, Upload, IOC Detection, Reports, Alerts, View Rules, TTP Detection. Mobile verified: Dashboard + off-canvas drawer.
Note (intentional): generated HTML report preview keeps a light "document" look since reports export/print as standalone HTML.

## Track C — Backend refactor / modular architecture (done & verified)
Goal: split the ~13,657-line `Log_Analyzer.py` monolith into focused modules **with no behavior change**, testing after each step. The app has no bundler or package tooling, so modules are plain sibling files imported by name.

What moved (byte-for-byte relocation, no logic rewrites):

| Module | Lines | Contents |
|---|---|---|
| `app_templates.py` | ~6,185 | All 20 HTML template string constants (UI layer) |
| `manager.py` | ~1,752 | `LogManager`, `LogFileHandler` (orchestration, reports, file watch) |
| `database.py` | ~609 | `Database`, `ThreatDatabase` (SQLite + signature data) |
| `parsers.py` | ~313 | `LogParser` (multi-format log parsing) |
| `detection.py` | ~203 | `ThreatDetector` (signatures, heuristics, behavior) |
| `models.py` | ~65 | `LogEntry`, `CustomRule`, `ThreatSignature`, `formatFileSize` |
| `playbook_store.py` | ~11 | Shared in-memory `PLAYBOOKS` / `RUNBOOKS` store |
| `Log_Analyzer.py` | ~4,062 | `LogAnalyzerApp` (51 Flask routes), wiring, `main()` |

Dependency direction (no cycles): `models` ← `database`/`parsers`/`detection` ← `manager` ← `Log_Analyzer`; `playbook_store` is a leaf shared by `manager` and `Log_Analyzer`.

Bug found & fixed during testing (a real regression the split exposed):
- `PLAYBOOKS`/`RUNBOOKS` were module globals written by the app's loader and read by `LogManager._get_runbook_recommendations`. Once the reader moved to `manager.py`, its `global` no longer saw the app module's binding → `/reports` threw `NameError` (500). Fixed by introducing `playbook_store` as the single source of truth that the loader writes and both layers read. `/reports` now renders runbook recommendations again. This also removed a latent fragility (the data was shared via a bare module global across 3,000 lines).

Cleanup:
- Removed a dead duplicate `THREATS_TEMPLATE` (the first of two identical-name definitions was shadowed by the second; 181 dead lines deleted). The live template is unchanged.

Verification: every file compiles; whole module graph imports with no circular-import errors; `LogParser.parse_line` unit-checked (extracts severity/IP correctly); authenticated 14-page regression all 200 after each extraction; `/reports` and `/runbooks/<id>` confirmed to render playbook/runbook content; `/threats` visually confirmed after the dedup. Track A theme and Track B security controls remain intact.

## Track D — New SOC/SIEM capabilities (done & verified)
Goal: add genuinely new, enterprise-grade detection value on top of the existing engine, in the modular style from Track C, preserving all existing features.

Flagship feature — **Correlation engine + incident management**:
- `correlation.py` (`CorrelationEngine`): maps each stored event to a MITRE tactic / kill-chain stage and applies 6 built-in multi-stage rules (account compromise, kill-chain progression, lateral movement, exfiltration, persistence-after-execution, DDoS surge) to turn individual detections into **incidents**. Pure logic, unit-testable.
- `models.py`: new `Incident` dataclass.
- `database.py`: new `incidents` table (+ indexes), `save_incidents` (fingerprint de-dup so re-runs don't duplicate and analyst status survives), `get_incidents`/`get_incident`/`update_incident_status`/`get_incident_counts`/`get_log_entries_by_ids`. Incidents are cleared alongside logs on fresh upload.
- `threat_intel.py` (`ThreatIntel`): factual IP classification (RFC1918 / documentation-test / CGNAT / loopback / link-local / public) + optional user-supplied IOC feed (`threat_intel.json` / `iocs.json`, git-ignored) matched against observed indicators. No fabricated "known-bad" data.
- `manager.py`: `run_correlation()` (fetch → correlate → enrich with intel + recommended runbook from `playbook_store` → persist) and `get_setting()` helper.
- `Log_Analyzer.py`: routes `/incidents`, `/incidents/run` (POST), `/incidents/<id>`, `/incidents/<id>/status` (POST); incident counts added to base context; `_incident_row_to_view` helper.
- `app_templates.py`: `INCIDENTS_TEMPLATE` (triage queue: stat cards, status filter, table) and `INCIDENT_DETAIL_TEMPLATE` (kill-chain tactics, techniques, threat-intel notes, recommended runbook, constituent events, status workflow). New **Incidents** sidebar item with an open-count badge.

Testing:
- Correlation engine unit-tested with synthetic multi-stage data: account-compromise (by IP + user), kill-chain (4 tactics), DDoS surge all fire; dedup + severity sort verified.
- `threat_intel` unit-tested: IP classification correct across RFC1918/doc-test/public/CGNAT/loopback/link-local; IOC feed load + match + enrichment verified.
- End-to-end through the running app: inserted a clearly-marked synthetic attack sample, ran `/incidents/run` → 3 incidents created, list + detail pages render (kill-chain chips, techniques T1046/T1059.001/T1021.002/T1071.001, matched Runbook PB-003, threat-intel notes), status workflow (open→investigating) works; then the synthetic data was deleted to restore the DB exactly (164 logs, 0 incidents).
- Correlation on the real seeded data correctly yields 0 incidents (the sample is single detections scattered across 60 IPs — no multi-stage chains — so no false positives). Incidents appear once multi-stage logs are ingested and **Run Correlation** is clicked.

Note: a bug fixed during Track D — `ThreatIntel.classify_ip` initially labelled documentation/test ranges as "RFC1918" because Python 3.12's `is_private` is broad; now classified accurately.

## Changelog
- 2026-12-19: Baseline captured, app run & verified, progress docs created.
- 2026-12-19: **Track A complete.** Dark operations-console design system, mobile nav fix, Plotly theming, login/register redesign; 13 pages verified. Functionality preserved (presentation-only).
- 2026-12-19: **Track B complete.** Secret key, cookie hardening, security headers/CSP, CSRF (forms+AJAX), login rate limiting, default-cred warning + change-password, debug=False. All verified; 14-page regression green. `SECURITY.md` added.
- 2026-12-19: **Track C complete.** Monolith split into 8 modules (`app_templates`, `manager`, `database`, `parsers`, `detection`, `models`, `playbook_store`, `Log_Analyzer`) with no behavior change. Fixed a `/reports` 500 the split exposed (shared playbook state → `playbook_store`); removed 181 lines of dead duplicate template. 14-page regression green; module graph imports cleanly. `PROJECT_ARCHITECTURE.md` added.
- 2026-12-19: **Track D complete.** Correlation engine (`correlation.py`, 6 kill-chain rules) turning detections into incidents; `incidents` table + management workflow; threat-intel enrichment (`threat_intel.py`, IP classification + IOC feed); `/incidents` queue + detail UI with sidebar badge. Unit + end-to-end tested (3 incidents from a synthetic attack sample, then cleaned up); 15-page regression green. New modules: `correlation.py`, `threat_intel.py`.
- 2026-12-19: **Folder restructure.** The flat root (code, 13 playbook JSON files, docs all mixed) was reorganised into `core/` (logic + data layer), `web/` (templates), `data/playbooks/` + `data/samples/`, and `docs/`. `Log_Analyzer.py` and the launchers stay in the root so `python Log_Analyzer.py` is unchanged. Imports became absolute (`from core.x import ...`); playbook lookups go through the new `core/paths.py` (data/playbooks → root fallback). Also fixed a bug from Track C: the portable-package builder zipped only `Log_Analyzer.py`, so generated packages lacked every module and could not start; it now bundles `core/` and `web/`. Verified: all compile, import graph clean, 16-route regression all-200 (120 playbooks, runbook recommendations intact), and an extracted portable package starts standalone and loads its 2,300 rules.
