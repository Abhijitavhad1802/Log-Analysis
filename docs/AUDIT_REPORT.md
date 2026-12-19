# Enterprise audit report

Scope: end-to-end functional test, security review and production refactor of the
Log Analyzer web platform. Verified on 2026-12-19 against a live instance with a
temporary database.

## 1. Bugs found and fixed

| # | Bug | Fix |
|---|---|---|
| 1 | The watcher re-read the whole file on every change event, so lines were ingested again and again | Per-file byte-offset tailing, persisted in `ingest_offsets` |
| 2 | An upload landed in a watched folder and was ingested twice (upload + watcher) | Uploads go to an unwatched staging dir and are deleted after ingest |
| 3 | One malformed line aborted the whole file | Per-record isolation; failures counted, never fatal |
| 4 | One alert per file, severity hard-coded HIGH, no link to events | Alerts grouped per batch by technique and severity, linked through `alert_entries` in the same transaction |
| 5 | `watcher_refresh` was destructive | Removed; the watcher is non-destructive and restartable |
| 6 | Settings reset on every restart (`INSERT OR REPLACE`) | `INSERT OR IGNORE`; user settings persist |
| 7 | Playbook severity "High" vs "HIGH" mismatch lost matches | Case-insensitive normalisation |
| 8 | CSV header row ingested as an event | Header detected and skipped (counted) |
| 9 | "Open uploads folder" button had no CSRF token and was a desktop-style feature | Route and button removed |
| 10 | Upload response always reported `threats_detected = 0` | Real counts returned |
| 11 | Two uploads in the same second collided on filename | UUID-named staging files |
| 12 | Detection stages shared one try/except; one failure silenced the rest | Each stage isolated |
| 13 | Log detail and threat feed pages inserted log-derived text into `innerHTML` unescaped (stored XSS) | Escaped on output (`escapeHtml` / `esc`); TTP buttons use `data-` attributes |
| 14 | Hard-coded admin account | First user from `ADMIN_*` variables, otherwise a random one-time password |
| 15 | Server bound to all interfaces by default | Default `127.0.0.1` |
| 16 | A name collision (`settings` route vs config import) caused a 500 on ingest endpoints | Caught by the E2E test; config renamed `cfg` |

## 2. Dead GUI code and desktop artefacts removed

- `Launcher.py` (Tkinter chooser) and `LogCollector_GUI.py` (desktop collector, pywin32).
- GUI/launcher inclusion in the package builder and the `pywin32` install lines.
- README, architecture and progress docs no longer describe a desktop mode.

## 3. Hard-coded and mock data eliminated

- No credentials in code; no default password banner.
- Host, port, debug, DB path, watch dirs, upload staging, secret-key file, session
  length, login throttle, ingest keys, batch size, upload limits, DDoS and rate
  thresholds, large-transfer size, after-hours window, high-port threshold,
  correlation windows, retention and the IOC look-back all come from
  `core/config.py` (environment or `.env`). See `.env.example`.
- The `-7 days` look-back literals in analytics queries now use the configured window.
- Playbook types are discovered from disk instead of a hard-coded list.
- Tracked sample data, a committed database and generated uploads/reports are removed
  from the repository and git-ignored. All dashboards read from the database only.

## 4. Alert integrity

Invariant enforced and tested: `received == stored + duplicates + failed`, and
every HIGH/CRITICAL stored event is linked to an alert. `GET /api/ingest/stats`
returns the live check. In the E2E run: 4301 received = 3801 stored + 500
duplicates + 0 failed; 1286 HIGH/CRITICAL events, 0 without an alert.

## 5. Test evidence

- `python -m unittest discover -s tests`: 26 tests pass.
- E2E against the live app (login, CSRF, all main pages, ingest auth, four SIEM
  formats, idempotent redelivery, 3000-line upload, watcher append, filters,
  package build): 39 of 39 checks pass on a fresh database.

## 6. Known limits (stated honestly)

- SIEM normalizers are tested against format-level fixtures, not live platform connections.
- Re-uploading the same non-SIEM file creates duplicates (only SIEM events have a stable external id).
- Legacy database rows from before `alert_entries` are not back-linked.
- `LogParser._parse_timestamp` still falls back to the current time silently when a timestamp cannot be parsed.
- About 9,400 legacy playbook rules are mostly "Variant N" clones (about 1,200 distinct patterns); they are kept and de-duplicated in the matcher.
- Reconnaissance and Resource Development detection from internal telemetry is lower fidelity.
- Operational OCFS rules are intentionally not mapped to ATT&CK.
