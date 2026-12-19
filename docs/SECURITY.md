# Security

Defensive controls implemented in the Log Analyzer platform. This is a project
security overview, not a compliance certification.

## Authentication & sessions
- Passwords stored with `werkzeug` PBKDF2 hashing (never plaintext).
- **Flask secret key** is persistent and non-guessable: taken from `FLASK_SECRET_KEY`
  env var, else generated once via `secrets.token_hex(32)` and stored in a
  git-ignored `.flask_secret_key` file. Never hardcoded.
- Session cookie flags: `HttpOnly`, `SameSite=Lax`, and `Secure` when
  `FORCE_HTTPS=1`. Session lifetime capped at 8 hours.
- Login is generic on failure ("Invalid username or password") to avoid user
  enumeration.

## Default admin credentials
- An `admin` account is created on first run. Its password comes from the
  `ADMIN_PASSWORD` environment variable; if unset, a random one-time password is
  generated and printed to the console once.
- While the default password is in use, admins see a persistent **warning banner**
  with a link to `/change-password`. Changing it clears the warning.
- **Operators should change the default password (or set `ADMIN_PASSWORD`) before
  any real deployment.**

## CSRF protection
- Every session gets a per-session CSRF token.
- All state-changing requests (`POST`/`PUT`/`PATCH`/`DELETE`) are validated
  (constant-time compare) against a token sent as a form field `csrf_token` or an
  `X-CSRFToken` header; requests without a valid token get HTTP 400.
- The token is injected automatically into all POST forms, jQuery AJAX, and
  `fetch()` calls, so application code needs no changes.

## Brute-force protection
- Login is rate-limited per client IP: 5 failed attempts within 5 minutes locks
  further attempts for the remainder of the window.

## Transport & browser hardening (security headers)
Sent on every response:
- `Content-Security-Policy` (restricts sources to self + the known CDNs/fonts)
- `X-Frame-Options: DENY` and CSP `frame-ancestors 'none'` (anti-clickjacking)
- `X-Content-Type-Options: nosniff`
- `Referrer-Policy: no-referrer`
- `Permissions-Policy` disabling geolocation/microphone/camera
- `Strict-Transport-Security` when served over HTTPS

## SQL & data access
- All database access uses parameterized queries (no string-built SQL).

## Operational notes / known limitations
- The app runs on Flask's development server; for production, front it with a
  WSGI server (gunicorn/waitress) behind TLS and set `FORCE_HTTPS=1`.
- Front-end libraries load from public CDNs; for a truly isolated/air-gapped
  network these should be vendored locally (tracked for a later task).
- Open self-registration (`/register`) creates non-admin users; disable it at the
  reverse proxy if not desired.

## Reporting
For a real deployment, route security findings to the owning security team.
