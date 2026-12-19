"""HTML template string constants for the Log Analyzer web UI.

Extracted verbatim from Log_Analyzer.py (Track C refactor) with no content
changes. These are plain strings rendered via Flask render_template_string;
Jinja placeholders ({{ }}, {% %}) are template text, not Python.
"""

BASE_TEMPLATE = '''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Log Analyzer - {% block title %}Dashboard{% endblock %}</title>
    <meta name="color-scheme" content="light dark">
    <meta name="csrf-token" content="{{ csrf_token }}">
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/css/bootstrap.min.css" rel="stylesheet">
    <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.5.2/css/all.min.css" rel="stylesheet">
    <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/bootstrap-select@1.14.0-beta3/dist/css/bootstrap-select.min.css">
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500;600;700&family=IBM+Plex+Mono:wght@400;500;600&display=swap" rel="stylesheet">
    <script>
        /* Apply the saved theme before first paint so there is no flash. */
        (function () {
            var d = document.documentElement, theme = null, accent = null;
            try { theme = localStorage.getItem('la-theme'); accent = localStorage.getItem('la-accent'); } catch (e) {}
            if (['light', 'dark', 'night', 'neon'].indexOf(theme) < 0) {
                theme = (window.matchMedia && window.matchMedia('(prefers-color-scheme: light)').matches) ? 'light' : 'dark';
            }
            if (['red', 'blue', 'green', 'purple', 'yellow'].indexOf(accent) < 0) accent = 'blue';
            d.setAttribute('data-theme', theme);
            d.setAttribute('data-accent', accent);
        })();
    </script>
    <style>
        /* =====================================================================
           LOG ANALYZER DESIGN SYSTEM
           One token layer, four themes (light / dark / night / neon), no
           hard-coded colors below the token block. Switch with
           <html data-theme="..." data-accent="...">.
           ===================================================================== */

        /* ---------- 1. Tokens ---------- */
        :root {
            color-scheme: dark;
            --font-ui:   'IBM Plex Sans', 'Segoe UI', system-ui, -apple-system, sans-serif;
            --font-mono: 'IBM Plex Mono', 'SFMono-Regular', Consolas, monospace;
            --radius-sm: 8px;
            --radius:    12px;
            --radius-lg: 18px;
            --sidebar-w: 260px;
            --topbar-h:  60px;
            --ease:      cubic-bezier(.2, .7, .2, 1);
            --t-fast:    120ms;
            --t:         200ms;

            /* DARK (default) */
            --bg:#0e131b; --surface:#141a24; --surface-2:#1a212d; --surface-3:#232c3b;
            --border:#283244; --border-soft:#202a3a;
            --text:#e7ecf3; --text-muted:#98a5b8; --text-dim:#6b7a90;
            --brand-rgb:88,142,255; --brand-strong:#a9c6ff; --on-brand:#ffffff;
            --sev-critical-rgb:255,93,108; --sev-high-rgb:255,159,69; --sev-medium-rgb:240,193,62;
            --sev-low-rgb:61,214,152;     --sev-info-rgb:152,165,184; --info-rgb:86,190,214;
            --shadow-sm:0 1px 2px rgba(0,0,0,.35);
            --shadow:0 1px 2px rgba(0,0,0,.4), 0 10px 30px rgba(0,0,0,.28);
            --shadow-lg:0 28px 70px rgba(0,0,0,.55);
            --glow:none;
            --scroll-thumb:#2d384b; --scroll-hover:#3b4960;
            --page-glow:none;
            --c1:#588eff; --c2:#3dd698; --c3:#ff9f45; --c4:#ff5d6c;
            --c5:#f0c13e; --c6:#56bed6; --c7:#a78bfa; --c8:#98a5b8;
        }
        html[data-theme="light"] {
            color-scheme: light;
            --bg:#f3f5f9; --surface:#ffffff; --surface-2:#f2f5fa; --surface-3:#e6ebf3;
            --border:#dde3ed; --border-soft:#e8edf4;
            --text:#162033; --text-muted:#53627a; --text-dim:#8793a7;
            --brand-rgb:37,99,235; --brand-strong:#1d4ed8; --on-brand:#ffffff;
            --sev-critical-rgb:215,40,60; --sev-high-rgb:206,104,10; --sev-medium-rgb:161,114,0;
            --sev-low-rgb:14,142,92;      --sev-info-rgb:83,98,122;  --info-rgb:8,133,165;
            --shadow-sm:0 1px 2px rgba(22,32,51,.06);
            --shadow:0 1px 2px rgba(22,32,51,.06), 0 8px 24px rgba(22,32,51,.07);
            --shadow-lg:0 24px 60px rgba(22,32,51,.18);
            --scroll-thumb:#c8d1df; --scroll-hover:#aeb9cb;
            --c1:#2563eb; --c2:#0e8e5c; --c3:#ce680a; --c4:#d7283c;
            --c5:#b88500; --c6:#0885a5; --c7:#7c3aed; --c8:#53627a;
        }
        html[data-theme="night"] {
            color-scheme: dark;
            --bg:#05070b; --surface:#0a0e15; --surface-2:#0f141d; --surface-3:#161d29;
            --border:#1a2231; --border-soft:#121925;
            --text:#bcc6d6; --text-muted:#72809a; --text-dim:#4e5a6e;
            --brand-rgb:118,138,240; --brand-strong:#b5c0ff; --on-brand:#0a0e15;
            --sev-critical-rgb:226,100,114; --sev-high-rgb:219,150,86; --sev-medium-rgb:201,172,86;
            --sev-low-rgb:84,184,144;       --sev-info-rgb:114,128,154; --info-rgb:84,164,186;
            --shadow-sm:none; --shadow:0 12px 32px rgba(0,0,0,.55); --shadow-lg:0 28px 70px rgba(0,0,0,.7);
            --scroll-thumb:#1d2636; --scroll-hover:#2a3548;
            --c1:#768af0; --c2:#54b890; --c3:#db9656; --c4:#e26472;
            --c5:#c9ac56; --c6:#54a4ba; --c7:#9b87e0; --c8:#72809a;
        }
        html[data-theme="neon"] {
            color-scheme: dark;
            --brand-rgb:0,176,255; --brand-strong:rgb(var(--brand-rgb)); --on-brand:#04070d;
            --bg:#04050a; --surface:#0a0c14; --surface-2:#10131e; --surface-3:#171b2a;
            --border:rgba(var(--brand-rgb),.24); --border-soft:rgba(var(--brand-rgb),.12);
            --text:#eef1fb; --text-muted:#9aa4c2; --text-dim:#667091;
            --sev-critical-rgb:255,59,92; --sev-high-rgb:255,138,42; --sev-medium-rgb:255,228,51;
            --sev-low-rgb:25,255,140;     --sev-info-rgb:154,164,194; --info-rgb:0,214,255;
            --shadow-sm:0 0 0 1px rgba(var(--brand-rgb),.08);
            --shadow:0 0 0 1px rgba(var(--brand-rgb),.14), 0 0 28px rgba(var(--brand-rgb),.10);
            --shadow-lg:0 0 0 1px rgba(var(--brand-rgb),.3), 0 0 60px rgba(var(--brand-rgb),.22);
            --glow:0 0 14px rgba(var(--brand-rgb),.55);
            --scroll-thumb:rgba(var(--brand-rgb),.35); --scroll-hover:rgba(var(--brand-rgb),.6);
            --page-glow:radial-gradient(900px 480px at 85% -10%, rgba(var(--brand-rgb),.16), transparent 65%),
                        radial-gradient(700px 420px at -5% 105%, rgba(var(--brand-rgb),.09), transparent 65%);
            --c1:rgb(var(--brand-rgb)); --c2:#19ff8c; --c3:#ff8a2a; --c4:#ff3b5c;
            --c5:#ffe433; --c6:#00d6ff; --c7:#b66dff; --c8:#9aa4c2;
        }
        html[data-theme="neon"][data-accent="red"]    { --brand-rgb:255,45,85;  --on-brand:#ffffff; }
        html[data-theme="neon"][data-accent="blue"]   { --brand-rgb:0,176,255;  --on-brand:#04070d; }
        html[data-theme="neon"][data-accent="green"]  { --brand-rgb:25,255,140; --on-brand:#03100a; }
        html[data-theme="neon"][data-accent="purple"] { --brand-rgb:182,109,255;--on-brand:#0d0618; }
        html[data-theme="neon"][data-accent="yellow"] { --brand-rgb:255,228,51; --on-brand:#161200; }

        /* Derived tokens: resolved on <html>, so they follow whichever theme/accent is active */
        :root {
            --brand:        rgb(var(--brand-rgb));
            --brand-soft:   rgba(var(--brand-rgb), .13);
            --brand-line:   rgba(var(--brand-rgb), .38);
            --critical:     rgb(var(--sev-critical-rgb));
            --high:         rgb(var(--sev-high-rgb));
            --medium:       rgb(var(--sev-medium-rgb));
            --low:          rgb(var(--sev-low-rgb));
            --info:         rgb(var(--info-rgb));
            --sev-critical: rgb(var(--sev-critical-rgb));
            --sev-high:     rgb(var(--sev-high-rgb));
            --sev-medium:   rgb(var(--sev-medium-rgb));
            --sev-low:      rgb(var(--sev-low-rgb));
            --sev-info:     rgb(var(--sev-info-rgb));
            --surface-hover: var(--surface-2);
            /* legacy names still referenced by a few page templates */
            --primary: var(--text); --secondary: var(--brand); --danger: var(--critical);
            --warning: var(--high); --success: var(--low); --light: var(--surface-2); --dark: var(--text);
        }

        /* ---------- 2. Base ---------- */
        *, *::before, *::after { box-sizing: border-box; }
        html { scroll-behavior: smooth; background: var(--bg); -webkit-text-size-adjust: 100%; }
        html, body { margin: 0; padding: 0; width: 100%; min-height: 100%; overflow-x: hidden; }
        body {
            font-family: var(--font-ui); font-size: 14px; line-height: 1.55;
            color: var(--text); background: var(--bg);
            -webkit-font-smoothing: antialiased; text-rendering: optimizeLegibility;
            transition: background-color var(--t) var(--ease), color var(--t) var(--ease);
        }
        body::before { content: ''; position: fixed; inset: 0; background: var(--page-glow); pointer-events: none; z-index: 0; }
        ::selection { background: rgba(var(--brand-rgb), .3); }
        h1,h2,h3,h4,h5,h6 { color: var(--text); font-weight: 600; letter-spacing: -.012em; line-height: 1.25; }
        h2 { font-size: 1.45rem; letter-spacing: -.02em; }
        h2 > i.fas, h2 > i.far { color: var(--brand); font-size: .82em; opacity: .9; }
        h5 { font-size: .98rem; }
        h6 { font-size: .82rem; }
        a { color: var(--brand); text-decoration: none; transition: color var(--t-fast); }
        a:hover { color: var(--brand-strong); }
        small { font-size: .86em; }
        hr { border-color: var(--border); opacity: 1; }
        code {
            font-family: var(--font-mono); font-size: .84em; color: var(--brand-strong);
            background: var(--brand-soft); padding: 1px 6px; border-radius: 5px;
            word-break: break-all; white-space: pre-wrap;
        }
        pre { color: var(--text); font-family: var(--font-mono); }
        img { max-width: 100%; height: auto; }
        .text-muted { color: var(--text-muted) !important; }
        .text-dark  { color: var(--text) !important; }
        .text-light { color: var(--text) !important; }
        .text-danger  { color: var(--critical) !important; }
        .text-warning { color: var(--high) !important; }
        .text-success { color: var(--low) !important; }
        .text-info    { color: var(--info) !important; }
        .text-primary { color: var(--brand) !important; }
        .text-secondary { color: var(--text-muted) !important; }
        .bg-light, .bg-white { background: var(--surface-2) !important; color: var(--text); }
        .bg-dark { background: var(--surface-3) !important; color: var(--text) !important; }
        .bg-dark .text-white, .bg-dark.text-white, .bg-dark.text-light { color: var(--text) !important; }
        .rounded { border-radius: var(--radius-sm) !important; }
        .border, .border-top, .border-bottom, .border-start, .border-end { border-color: var(--border) !important; }
        :focus-visible { outline: 2px solid var(--brand); outline-offset: 2px; border-radius: 4px; }
        .container-fluid { padding: 0; margin: 0; max-width: 100%; }

        /* ---------- 3. App shell ---------- */
        .sidebar {
            position: fixed; top: 0; left: 0; z-index: 1040;
            width: var(--sidebar-w); height: 100vh; overflow-y: auto; overflow-x: hidden;
            display: flex; flex-direction: column;
            background: var(--surface); border-right: 1px solid var(--border);
            transition: transform var(--t) var(--ease), background-color var(--t);
        }
        .sidebar-brand {
            display: flex; align-items: center; gap: 12px; flex: 0 0 auto;
            height: var(--topbar-h); padding: 0 18px; border-bottom: 1px solid var(--border-soft);
        }
        .brand-mark {
            width: 34px; height: 34px; border-radius: 10px; flex: 0 0 34px;
            display: grid; place-items: center; font-size: .95rem;
            color: var(--on-brand); background: var(--brand); box-shadow: var(--glow);
        }
        .brand-text { line-height: 1.2; min-width: 0; }
        .brand-name { font-weight: 650; font-size: .98rem; letter-spacing: -.01em; color: var(--text); }
        .brand-sub  { font-size: .72rem; color: var(--text-dim); }
        .sidebar-nav { flex: 1 1 auto; padding: 10px 10px 16px; overflow-y: auto; }
        .nav-group { margin: 14px 0 4px; padding: 0 10px; font-size: .72rem; font-weight: 600; color: var(--text-dim); letter-spacing: .02em; }
        .nav-group:first-child { margin-top: 4px; }
        .sidebar .nav-link {
            position: relative; display: flex; align-items: center; gap: 11px;
            padding: 8px 10px; margin: 1px 0; border-radius: var(--radius-sm);
            color: var(--text-muted); font-size: .88rem; font-weight: 500;
            transition: background-color var(--t-fast), color var(--t-fast), transform var(--t-fast);
        }
        .sidebar .nav-link i { width: 18px; text-align: center; font-size: .9rem; color: var(--text-dim); transition: color var(--t-fast); }
        .sidebar .nav-link:hover { background: var(--surface-2); color: var(--text); }
        .sidebar .nav-link:hover i { color: var(--text-muted); }
        .sidebar .nav-link:active { transform: scale(.985); }
        .sidebar .nav-link.active { background: var(--brand-soft); color: var(--brand-strong); font-weight: 600; }
        .sidebar .nav-link.active i { color: var(--brand); }
        .sidebar .nav-link.active::before {
            content: ''; position: absolute; left: -10px; top: 7px; bottom: 7px; width: 3px;
            border-radius: 0 3px 3px 0; background: var(--brand); box-shadow: var(--glow);
        }
        .sidebar .nav-link .badge { margin-left: auto; font-family: var(--font-mono); }
        .sidebar-user {
            flex: 0 0 auto; display: flex; align-items: center; gap: 10px;
            margin: 0 10px 12px; padding: 10px; border: 1px solid var(--border-soft);
            border-radius: var(--radius); background: var(--surface-2);
        }
        .avatar {
            width: 34px; height: 34px; flex: 0 0 34px; border-radius: 50%;
            display: grid; place-items: center; font-weight: 650; font-size: .86rem;
            color: var(--brand-strong); background: var(--brand-soft); border: 1px solid var(--brand-line);
        }
        .sidebar-user .who { flex: 1 1 auto; min-width: 0; line-height: 1.25; }
        .sidebar-user .who strong { display: block; font-size: .86rem; color: var(--text); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
        .sidebar-user .who small { color: var(--text-dim); }
        .icon-btn {
            display: inline-grid; place-items: center; width: 34px; height: 34px; padding: 0;
            border: 1px solid transparent; border-radius: var(--radius-sm); background: transparent;
            color: var(--text-muted); cursor: pointer;
            transition: background-color var(--t-fast), color var(--t-fast), border-color var(--t-fast), transform var(--t-fast);
        }
        .icon-btn:hover { background: var(--surface-3); color: var(--text); }
        .icon-btn:active { transform: scale(.94); }

        .main-content { position: relative; z-index: 1; margin-left: var(--sidebar-w); width: calc(100% - var(--sidebar-w)); min-height: 100vh; padding: 0; background: transparent; overflow-x: hidden; }
        .content-body { max-width: 1680px; margin: 0 auto; padding: 24px 28px 48px; animation: pageIn .32s var(--ease) both; }
        @keyframes pageIn { from { opacity: 0; transform: translateY(6px); } to { opacity: 1; transform: none; } }

        .topbar {
            position: sticky; top: 0; z-index: 1030; height: var(--topbar-h);
            display: flex; align-items: center; gap: 12px; padding: 0 28px;
            background: color-mix(in srgb, var(--bg) 82%, transparent);
            -webkit-backdrop-filter: saturate(1.4) blur(14px); backdrop-filter: saturate(1.4) blur(14px);
            border-bottom: 1px solid var(--border-soft);
        }
        .topbar .nav-toggle { display: none; }
        .topbar-title { font-size: .98rem; font-weight: 600; color: var(--text); letter-spacing: -.01em; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
        .topbar-title span { color: var(--text-dim); font-weight: 400; margin-right: 8px; }
        .topbar-spacer { flex: 1 1 auto; }
        .chip {
            display: inline-flex; align-items: center; gap: 8px; padding: 5px 12px; height: 32px;
            border: 1px solid var(--border); border-radius: 999px; background: var(--surface);
            color: var(--text-muted); font-size: .78rem; font-weight: 500; cursor: default; white-space: nowrap;
            transition: border-color var(--t-fast), background-color var(--t-fast), color var(--t-fast);
        }
        button.chip { cursor: pointer; font-family: inherit; }
        button.chip:hover { border-color: var(--brand-line); color: var(--text); }
        .chip .dot { width: 7px; height: 7px; border-radius: 50%; background: var(--low); box-shadow: 0 0 0 3px rgba(var(--sev-low-rgb), .18); }
        .chip.is-paused .dot { background: var(--text-dim); box-shadow: none; }
        .chip.is-busy .dot { animation: pulse 1s ease-in-out infinite; }
        @keyframes pulse { 50% { transform: scale(1.5); opacity: .5; } }
        .topbar-clock { font-family: var(--font-mono); font-size: .78rem; color: var(--text-muted); font-variant-numeric: tabular-nums; }

        .sidebar-overlay { display: none; position: fixed; inset: 0; z-index: 1035; background: rgba(2,4,8,.6); -webkit-backdrop-filter: blur(3px); backdrop-filter: blur(3px); opacity: 0; transition: opacity var(--t); }
        .sidebar-overlay.show { display: block; opacity: 1; }

        /* ---------- 4. Panels & stat cards ---------- */
        .stat-card, .table-container, .card, .panel {
            background: var(--surface); color: var(--text);
            border: 1px solid var(--border); border-radius: var(--radius); box-shadow: var(--shadow-sm);
            transition: border-color var(--t) var(--ease), box-shadow var(--t) var(--ease), transform var(--t) var(--ease), background-color var(--t);
        }
        .table-container { padding: 20px 22px; margin-bottom: 20px; width: 100%; overflow-x: auto; }
        .table-container:has(> form), .table-container:has(.bootstrap-select) { overflow: visible; }
        .table-container > h5, .table-container > .d-flex > h5 { display: flex; align-items: center; gap: 8px; margin-bottom: 16px; font-weight: 600; color: var(--text); }
        .table-container > h5 > i, .table-container h5 > i.fas { color: var(--text-dim); font-size: .85em; }
        .stat-card {
            --accent: var(--brand);
            position: relative; overflow: hidden; width: 100%; padding: 18px 20px; margin-bottom: 20px;
        }
        .stat-card::before { content: ''; position: absolute; left: 0; top: 16px; bottom: 16px; width: 3px; border-radius: 0 3px 3px 0; background: var(--accent); box-shadow: var(--glow); }
        .stat-card.critical, .stat-card.danger  { --accent: var(--critical); }
        .stat-card.high, .stat-card.warning     { --accent: var(--high); }
        .stat-card.success                      { --accent: var(--low); }
        .stat-card.info                         { --accent: var(--info); }
        .stat-card:hover { transform: translateY(-2px); border-color: var(--brand-line); box-shadow: var(--shadow); }
        .stat-card h6 { margin: 0 0 2px; color: var(--text-muted); font-weight: 500; }
        .stat-card h3, .stat-card h2, .stat-value {
            margin: 4px 0 6px; font-size: 1.9rem; font-weight: 650; letter-spacing: -.03em; line-height: 1.1;
            font-variant-numeric: tabular-nums; color: var(--text) !important; word-break: break-word;
        }
        .stat-card small { color: var(--text-muted) !important; }
        .stat-card .d-flex > i.fa-3x, .stat-card .d-flex > i.fa-2x {
            font-size: 1.15rem !important; flex: 0 0 auto; width: 44px; height: 44px; display: grid; place-items: center;
            border-radius: 12px; background: color-mix(in srgb, currentColor 13%, transparent);
        }
        [class*="col"].mb-3 > .stat-card, [class*="col"].mb-4 > .stat-card,
        [class*="col"].mb-3 > .table-container, [class*="col"].mb-4 > .table-container { margin-bottom: 0; }
        .card-header { background: var(--surface-2); color: var(--text); border-bottom: 1px solid var(--border); font-weight: 600; }
        .card-footer { background: var(--surface-2); border-top: 1px solid var(--border); }
        .card-body { color: var(--text); }
        .dashboard-header h2 { margin-bottom: 4px; }
        .dashboard-header p { margin: 0; color: var(--text-muted); }

        /* ---------- 5. Tables ---------- */
        .table { --bs-table-bg: transparent; --bs-table-color: var(--text); --bs-table-hover-color: var(--text); width: 100%; margin: 0; color: var(--text); border-color: var(--border-soft); }
        .table > :not(caption) > * > * { background-color: transparent; color: inherit; border-bottom: 1px solid var(--border-soft); box-shadow: none; }
        .table thead th {
            padding: .65rem .9rem; white-space: nowrap; background: var(--surface-2); color: var(--text-muted);
            font-size: .75rem; font-weight: 600; letter-spacing: .01em; border-bottom: 1px solid var(--border);
        }
        .table thead th:first-child { border-top-left-radius: var(--radius-sm); }
        .table thead th:last-child  { border-top-right-radius: var(--radius-sm); }
        .table tbody td { padding: .7rem .9rem; vertical-align: middle; }
        .table tbody tr { transition: background-color var(--t-fast); }
        .table-hover > tbody > tr:hover > * { background-color: var(--surface-2) !important; color: var(--text); }
        .table-striped > tbody > tr:nth-of-type(odd) > * { background-color: rgba(var(--brand-rgb), .035); color: var(--text); }
        .table-responsive { overflow-x: auto; -webkit-overflow-scrolling: touch; }
        .table-danger  > *, tr.table-danger  > * { background-color: rgba(var(--sev-critical-rgb), .09) !important; }
        .table-warning > *, tr.table-warning > * { background-color: rgba(var(--sev-high-rgb), .09) !important; }
        .table-success > *, tr.table-success > * { background-color: rgba(var(--sev-low-rgb), .09) !important; }
        .table-info    > *, tr.table-info    > * { background-color: rgba(var(--info-rgb), .09) !important; }
        .table-primary > *, tr.table-primary > * { background-color: var(--brand-soft) !important; }
        .table-secondary > *, .table-light > *, tr.table-active > * { background-color: var(--surface-2) !important; }
        tr.table-danger:hover > *  { background-color: rgba(var(--sev-critical-rgb), .15) !important; }
        tr.table-warning:hover > * { background-color: rgba(var(--sev-high-rgb), .15) !important; }
        .table code, .mono { font-family: var(--font-mono); }
        .log-row { cursor: pointer; }
        .rules-table-wrapper { max-height: 620px; overflow: auto; }
        .table-fixed-header thead { position: sticky; top: 0; z-index: 5; }

        /* ---------- 6. Badges & severity ---------- */
        .badge { padding: .36em .7em; font-weight: 600; font-size: .72rem; letter-spacing: .01em; border-radius: 999px; white-space: nowrap; border: 1px solid transparent; }
        .severity-badge {
            display: inline-flex; align-items: center; padding: 3px 10px; border-radius: 999px; white-space: nowrap;
            font-size: .7rem; font-weight: 650; letter-spacing: .02em; text-transform: uppercase; border: 1px solid transparent;
        }
        .severity-critical { background: rgba(var(--sev-critical-rgb), .13); color: var(--critical); border-color: rgba(var(--sev-critical-rgb), .32); }
        .severity-high     { background: rgba(var(--sev-high-rgb), .13);     color: var(--high);     border-color: rgba(var(--sev-high-rgb), .32); }
        .severity-medium   { background: rgba(var(--sev-medium-rgb), .13);   color: var(--medium);   border-color: rgba(var(--sev-medium-rgb), .32); }
        .severity-low      { background: rgba(var(--sev-low-rgb), .13);      color: var(--low);      border-color: rgba(var(--sev-low-rgb), .32); }
        .severity-info     { background: rgba(var(--sev-info-rgb), .13);     color: var(--sev-info); border-color: rgba(var(--sev-info-rgb), .32); }
        .badge.bg-danger    { background: rgba(var(--sev-critical-rgb), .14) !important; color: var(--critical) !important; border-color: rgba(var(--sev-critical-rgb), .3); }
        .badge.bg-warning   { background: rgba(var(--sev-high-rgb), .14) !important;     color: var(--high) !important;     border-color: rgba(var(--sev-high-rgb), .3); }
        .badge.bg-success   { background: rgba(var(--sev-low-rgb), .14) !important;      color: var(--low) !important;      border-color: rgba(var(--sev-low-rgb), .3); }
        .badge.bg-info      { background: rgba(var(--info-rgb), .14) !important;         color: var(--info) !important;     border-color: rgba(var(--info-rgb), .3); }
        .badge.bg-primary   { background: var(--brand-soft) !important;                  color: var(--brand-strong) !important; border-color: var(--brand-line); }
        .badge.bg-secondary { background: var(--surface-3) !important;                   color: var(--text-muted) !important; border-color: var(--border); }
        .badge.bg-dark      { background: var(--surface-3) !important;                   color: var(--text) !important;       border-color: var(--border); }
        .badge.bg-light     { background: var(--surface-2) !important;                   color: var(--text-muted) !important; border-color: var(--border); }
        .badge.text-dark    { color: inherit !important; }
        .badge.bg-warning.text-dark { color: var(--high) !important; }
        .filter-tag, .ttp-badge {
            display: inline-block; margin: 2px; padding: 3px 10px; border-radius: 999px; font-size: .78rem;
            background: var(--surface-3); color: var(--text-muted); border: 1px solid var(--border);
        }
        .ttp-badge { background: rgba(var(--sev-critical-rgb), .12); color: var(--critical); border-color: rgba(var(--sev-critical-rgb), .3); }

        /* ---------- 7. Forms ---------- */
        .form-label { margin-bottom: .4rem; color: var(--text-muted); font-weight: 500; font-size: .8rem; display: block; }
        .form-control, .form-select, textarea.form-control {
            width: 100%; max-width: 100%; padding: .55rem .85rem; min-height: 38px;
            color: var(--text); background-color: var(--surface-2); border: 1px solid var(--border); border-radius: 10px;
            transition: border-color var(--t-fast), box-shadow var(--t-fast), background-color var(--t-fast);
        }
        .form-control:hover, .form-select:hover { border-color: var(--brand-line); }
        .form-control:focus, .form-select:focus { color: var(--text); background-color: var(--surface-2); border-color: var(--brand); box-shadow: 0 0 0 3px var(--brand-soft), var(--glow); outline: none; }
        .form-control::placeholder { color: var(--text-dim); }
        .form-control:disabled, .form-select:disabled, .form-control[readonly] { background-color: var(--surface-3); opacity: .7; }
        .form-select {
            appearance: none; -webkit-appearance: none; -moz-appearance: none; padding-right: 2.25rem;
            background-repeat: no-repeat; background-position: right .8rem center; background-size: 14px 14px;
            background-image: url("data:image/svg+xml,%3csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 16' fill='%238795a9'%3e%3cpath d='M8 11 3 6h10z'/%3e%3c/svg%3e");
        }
        .form-select option { background: var(--surface-2); color: var(--text); }
        .input-group-text { color: var(--text-muted); background: var(--surface-3); border: 1px solid var(--border); border-radius: 10px; }
        .input-group > .form-control:not(:last-child), .input-group > .form-select:not(:last-child) { border-top-right-radius: 0; border-bottom-right-radius: 0; }
        .input-group > .input-group-text:not(:last-child) { border-top-right-radius: 0; border-bottom-right-radius: 0; }
        .input-group > .form-control:not(:first-child) { border-top-left-radius: 0; border-bottom-left-radius: 0; }
        .form-check-input { background-color: var(--surface-3); border-color: var(--border); cursor: pointer; transition: background-color var(--t-fast), border-color var(--t-fast), box-shadow var(--t-fast); }
        .form-check-input:checked { background-color: var(--brand); border-color: var(--brand); box-shadow: var(--glow); }
        .form-check-input:focus { box-shadow: 0 0 0 3px var(--brand-soft); border-color: var(--brand); }
        .form-check-label { color: var(--text); cursor: pointer; }
        .form-text { color: var(--text-dim); }
        input[type="range"] { accent-color: var(--brand); }
        input[type="date"]::-webkit-calendar-picker-indicator, input[type="datetime-local"]::-webkit-calendar-picker-indicator, input[type="time"]::-webkit-calendar-picker-indicator { cursor: pointer; opacity: .7; }
        .rule-form-card { padding: 24px; margin-bottom: 20px; border-radius: var(--radius); background: var(--surface); border: 1px solid var(--brand-line); box-shadow: var(--shadow); }
        .rule-form-card .form-label { color: var(--text-muted); }
        .rule-form-card .text-muted { color: var(--text-dim) !important; }

        /* ---------- 8. Buttons ---------- */
        .btn {
            --c: var(--brand-rgb); --on: var(--on-brand);
            display: inline-flex; align-items: center; justify-content: center; gap: 6px;
            padding: .5rem 1.05rem; font-size: .86rem; font-weight: 550; line-height: 1.35; white-space: nowrap;
            border: 1px solid transparent; border-radius: 10px; box-shadow: none;
            transition: background-color var(--t-fast), border-color var(--t-fast), color var(--t-fast), box-shadow var(--t) var(--ease), transform var(--t-fast);
        }
        .btn:active:not(:disabled) { transform: scale(.97); }
        .btn:disabled, .btn.disabled { opacity: .5; }
        .btn-sm { padding: .32rem .7rem; font-size: .78rem; border-radius: 8px; }
        .btn-lg { padding: .7rem 1.4rem; font-size: .96rem; border-radius: 12px; }
        .btn-primary   { --c: var(--brand-rgb); --on: var(--on-brand); }
        .btn-secondary { --c: var(--sev-info-rgb); --on: #fff; }
        .btn-success   { --c: var(--sev-low-rgb); --on: #04140c; }
        .btn-danger    { --c: var(--sev-critical-rgb); --on: #fff; }
        .btn-warning   { --c: var(--sev-high-rgb); --on: #1c0f00; }
        .btn-info      { --c: var(--info-rgb); --on: #03141a; }
        .btn-primary, .btn-secondary, .btn-success, .btn-danger, .btn-warning, .btn-info {
            color: var(--on); background: rgb(var(--c)); border-color: rgb(var(--c));
        }
        .btn-primary:hover, .btn-secondary:hover, .btn-success:hover, .btn-danger:hover, .btn-warning:hover, .btn-info:hover,
        .btn-primary:focus, .btn-success:focus, .btn-danger:focus, .btn-warning:focus, .btn-info:focus {
            color: var(--on); background: rgb(var(--c)); border-color: rgb(var(--c));
            filter: brightness(1.1); box-shadow: 0 6px 18px rgba(var(--c), .32);
        }
        html[data-theme="light"] .btn-secondary { --on: #fff; }
        .btn-outline-primary, .btn-outline-secondary, .btn-outline-success, .btn-outline-danger, .btn-outline-warning, .btn-outline-info, .btn-outline-light, .btn-outline-dark {
            color: rgb(var(--c)); background: transparent; border-color: rgba(var(--c), .45);
        }
        .btn-outline-primary   { --c: var(--brand-rgb); }
        .btn-outline-secondary, .btn-outline-light, .btn-outline-dark { --c: var(--sev-info-rgb); color: var(--text-muted); border-color: var(--border); }
        .btn-outline-success   { --c: var(--sev-low-rgb); }
        .btn-outline-danger    { --c: var(--sev-critical-rgb); }
        .btn-outline-warning   { --c: var(--sev-high-rgb); }
        .btn-outline-info      { --c: var(--info-rgb); }
        .btn-outline-primary:hover, .btn-outline-success:hover, .btn-outline-danger:hover, .btn-outline-warning:hover, .btn-outline-info:hover,
        .btn-outline-primary:focus, .btn-outline-success:focus, .btn-outline-danger:focus, .btn-outline-warning:focus, .btn-outline-info:focus,
        .btn-check:checked + .btn-outline-primary, .btn-outline-primary.active, .btn-outline-secondary.active {
            color: rgb(var(--c)); background: rgba(var(--c), .12); border-color: rgba(var(--c), .7);
        }
        .btn-outline-secondary:hover, .btn-outline-light:hover, .btn-outline-dark:hover { color: var(--text); background: var(--surface-3); border-color: var(--border); }
        .btn-light, .btn-dark { color: var(--text); background: var(--surface-3); border-color: var(--border); }
        .btn-light:hover, .btn-dark:hover { color: var(--text); background: var(--surface-2); border-color: var(--brand-line); }
        .btn-link { color: var(--brand); }
        .btn-close { filter: none; opacity: .6; background: transparent url("data:image/svg+xml,%3csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 16' fill='%238795a9'%3e%3cpath d='M.3.3a1 1 0 0 1 1.4 0L8 6.6 14.3.3a1 1 0 1 1 1.4 1.4L9.4 8l6.3 6.3a1 1 0 0 1-1.4 1.4L8 9.4l-6.3 6.3a1 1 0 0 1-1.4-1.4L6.6 8 .3 1.7a1 1 0 0 1 0-1.4z'/%3e%3c/svg%3e") center/.9em no-repeat; }
        .btn-close:hover { opacity: 1; }
        .btn-close-white { filter: none; }
        .btn-group > .btn { transform: none; }

        /* ---------- 9. Modals, dropdowns, tabs, lists, pagination ---------- */
        .modal-backdrop.show { opacity: 1; background: rgba(2,4,8,.62); -webkit-backdrop-filter: blur(4px); backdrop-filter: blur(4px); }
        .modal.fade .modal-dialog { transform: translateY(14px) scale(.97); opacity: 0; transition: transform var(--t) var(--ease), opacity var(--t) var(--ease); }
        .modal.show .modal-dialog { transform: none; opacity: 1; }
        .modal-content { color: var(--text); background: var(--surface); border: 1px solid var(--border); border-radius: var(--radius-lg); box-shadow: var(--shadow-lg); }
        .modal-header, .modal-footer { border-color: var(--border-soft); }
        .modal-title { font-weight: 600; }
        .dropdown-menu { margin-top: 6px !important; padding: 6px; color: var(--text); background: var(--surface); border: 1px solid var(--border); border-radius: var(--radius); box-shadow: var(--shadow-lg); animation: menuIn .14s var(--ease); }
        @keyframes menuIn { from { opacity: 0; transform: translateY(-4px) scale(.98); } to { opacity: 1; transform: none; } }
        .dropdown-item { color: var(--text); border-radius: 7px; padding: .45rem .75rem; font-size: .86rem; transition: background-color var(--t-fast); }
        .dropdown-item:hover, .dropdown-item:focus { color: var(--text); background: var(--surface-3); }
        .dropdown-item.active, .dropdown-item:active { color: var(--on-brand); background: var(--brand); }
        .dropdown-divider { border-color: var(--border-soft); }
        .dropdown-header { color: var(--text-dim); font-size: .72rem; }
        .dropdown-toggle::after { color: var(--text-muted); }
        .list-group-item { color: var(--text); background: var(--surface); border-color: var(--border-soft); transition: background-color var(--t-fast); }
        .list-group-item-action:hover { color: var(--text); background: var(--surface-2); }
        .list-group-item.active { color: var(--brand-strong); background: var(--brand-soft); border-color: var(--brand-line); }
        .nav-tabs { gap: 4px; border-bottom: 1px solid var(--border); }
        .nav-tabs .nav-link { margin-bottom: -1px; padding: .6rem 1rem; color: var(--text-muted); font-weight: 500; background: transparent; border: 0; border-bottom: 2px solid transparent; border-radius: 0; transition: color var(--t-fast), border-color var(--t) var(--ease), background-color var(--t-fast); }
        .nav-tabs .nav-link:hover { color: var(--text); background: var(--surface-2); border-color: transparent transparent var(--border); }
        .nav-tabs .nav-link.active { color: var(--brand-strong); background: transparent; border-color: transparent transparent var(--brand); }
        .nav-pills .nav-link { color: var(--text-muted); border-radius: 999px; transition: background-color var(--t-fast), color var(--t-fast); }
        .nav-pills .nav-link.active { color: var(--on-brand); background: var(--brand); }
        .tab-pane.fade { transform: translateY(6px); transition: opacity var(--t) var(--ease), transform var(--t) var(--ease); }
        .tab-pane.fade.show { transform: none; }
        .page-link { color: var(--text-muted); background: var(--surface); border-color: var(--border); transition: background-color var(--t-fast), color var(--t-fast); }
        .page-link:hover { color: var(--text); background: var(--surface-3); border-color: var(--border); }
        .page-item.active .page-link { color: var(--on-brand); background: var(--brand); border-color: var(--brand); box-shadow: var(--glow); }
        .page-item.disabled .page-link { color: var(--text-dim); background: var(--surface-2); border-color: var(--border); }
        .progress { background: var(--surface-3); border-radius: 999px; height: .6rem; }
        .progress-bar { background: var(--brand); box-shadow: var(--glow); }
        .accordion-item, .accordion-button { color: var(--text); background: var(--surface); border-color: var(--border); }
        .accordion-button:not(.collapsed) { color: var(--brand-strong); background: var(--brand-soft); box-shadow: none; }
        .breadcrumb-item, .breadcrumb-item a { color: var(--text-muted); }
        .breadcrumb-item.active { color: var(--text); }
        .spinner-border { color: var(--brand); }
        .tooltip-inner { background: var(--surface-3); color: var(--text); border: 1px solid var(--border); }

        /* ---------- 10. Alerts, flash messages, toasts ---------- */
        .alert, .alert-custom {
            --a: var(--brand-rgb);
            color: var(--text); background: rgba(var(--a), .09); border: 1px solid rgba(var(--a), .3);
            border-left: 3px solid rgb(var(--a)); border-radius: var(--radius-sm); box-shadow: none;
            animation: alertIn .28s var(--ease) both;
        }
        @keyframes alertIn { from { opacity: 0; transform: translateY(-8px); } to { opacity: 1; transform: none; } }
        .alert-success   { --a: var(--sev-low-rgb); }
        .alert-danger    { --a: var(--sev-critical-rgb); }
        .alert-warning   { --a: var(--sev-high-rgb); }
        .alert-info, .alert-primary { --a: var(--brand-rgb); }
        .alert-secondary, .alert-light, .alert-dark { --a: var(--sev-info-rgb); }
        .alert .alert-link { color: var(--brand); font-weight: 600; }
        .alert.fade:not(.show) { opacity: 0; transform: translateY(-6px); transition: opacity var(--t), transform var(--t); }
        .toast { color: #fff; border: 0; border-radius: var(--radius); box-shadow: var(--shadow-lg); animation: toastIn .3s var(--ease) both; }
        @keyframes toastIn { from { opacity: 0; transform: translateX(24px); } to { opacity: 1; transform: none; } }
        .toast.bg-success { background: rgb(var(--sev-low-rgb)) !important; color: #04140c !important; }
        .toast.bg-danger  { background: rgb(var(--sev-critical-rgb)) !important; color: #fff !important; }
        .toast.bg-warning { background: rgb(var(--sev-high-rgb)) !important; color: #1c0f00 !important; }
        .toast.bg-info, .toast.bg-primary { background: rgb(var(--brand-rgb)) !important; color: var(--on-brand) !important; }

        /* ---------- 11. Scrollbars ---------- */
        * { scrollbar-width: thin; scrollbar-color: var(--scroll-thumb) transparent; }
        ::-webkit-scrollbar { width: 10px; height: 10px; }
        ::-webkit-scrollbar-track { background: transparent; }
        ::-webkit-scrollbar-thumb { background: var(--scroll-thumb); border-radius: 8px; border: 2px solid transparent; background-clip: padding-box; }
        ::-webkit-scrollbar-thumb:hover { background: var(--scroll-hover); background-clip: padding-box; border: 2px solid transparent; }

        /* ---------- 12. bootstrap-select ---------- */
        .bootstrap-select { width: 100% !important; }
        .bootstrap-select > .dropdown-toggle, .bootstrap-select > .dropdown-toggle.btn-light, .bootstrap-select > .dropdown-toggle.bs-placeholder {
            color: var(--text) !important; background: var(--surface-2) !important; border: 1px solid var(--border) !important; border-radius: 10px; box-shadow: none !important; min-height: 38px;
        }
        .bootstrap-select > .dropdown-toggle:hover { border-color: var(--brand-line) !important; }
        .bootstrap-select .filter-option-inner-inner { color: var(--text); }
        .bootstrap-select .dropdown-menu li a { color: var(--text); }
        .bootstrap-select .dropdown-menu li a:hover, .bootstrap-select .dropdown-menu li.selected a { background: var(--surface-3); }
        .bootstrap-select .dropdown-menu .dropdown-item.active, .bootstrap-select .dropdown-menu .dropdown-item:active { background: var(--brand); color: var(--on-brand); }
        .bootstrap-select .bs-searchbox .form-control { background: var(--surface); }
        .bootstrap-select .dropdown-toggle::after { display: none; }

        /* ---------- 13. Page-specific components (tokenised) ---------- */
        .file-item { display: flex; justify-content: space-between; align-items: center; margin: 6px 0; padding: 10px 14px; background: var(--surface-2); border: 1px solid var(--border-soft); border-radius: var(--radius-sm); }
        .file-item.error   { background: rgba(var(--sev-critical-rgb), .09); border-left: 3px solid var(--critical); }
        .file-item.success { background: rgba(var(--sev-low-rgb), .09);      border-left: 3px solid var(--low); }
        .drag-over { background: var(--brand-soft) !important; border: 2px dashed var(--brand) !important; }
        .timeline-item { position: relative; padding-left: 22px; }
        .timeline-item::before { content: ''; position: absolute; left: 4px; top: 12px; width: 9px; height: 9px; border-radius: 50%; background: var(--brand); box-shadow: var(--glow); }
        .timeline-item.critical::before { background: var(--critical); }
        .timeline-item.high::before { background: var(--high); }
        .timeline-item.medium::before { background: var(--medium); }
        .timeline-item.low::before { background: var(--low); }
        .threat-card, .stat-card.threat { position: relative; overflow: hidden; padding: 18px 20px; border-radius: var(--radius); background: var(--surface); border: 1px solid var(--border); color: var(--text); box-shadow: var(--shadow-sm); }
        .threat-card h3, .threat-card h4 { color: var(--text); }

        /* ---------- 14. Live updates ---------- */
        .live-updated { animation: liveFlash 1s var(--ease); }
        @keyframes liveFlash { from { box-shadow: 0 0 0 2px var(--brand-line), var(--shadow-sm); } to { box-shadow: var(--shadow-sm); } }
        .skeleton { background: linear-gradient(90deg, var(--surface-2), var(--surface-3), var(--surface-2)); background-size: 200% 100%; animation: shimmer 1.4s linear infinite; border-radius: var(--radius-sm); }
        @keyframes shimmer { to { background-position: -200% 0; } }

        /* ---------- 15. Theme picker (settings + menu) ---------- */
        .theme-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(190px, 1fr)); gap: 14px; }
        .theme-card {
            position: relative; padding: 10px; text-align: left; cursor: pointer; font-family: inherit; color: var(--text);
            background: var(--surface); border: 1px solid var(--border); border-radius: var(--radius);
            transition: border-color var(--t-fast), transform var(--t) var(--ease), box-shadow var(--t) var(--ease);
        }
        .theme-card:hover { transform: translateY(-2px); border-color: var(--brand-line); }
        .theme-card.is-active { border-color: var(--brand); box-shadow: 0 0 0 3px var(--brand-soft), var(--glow); }
        .theme-card .name { display: flex; align-items: center; justify-content: space-between; margin-top: 10px; font-weight: 600; font-size: .88rem; }
        .theme-card .desc { margin-top: 2px; color: var(--text-muted); font-size: .76rem; }
        .theme-card .check { display: none; color: var(--brand); }
        .theme-card.is-active .check { display: inline; }
        .theme-preview { display: grid; grid-template-columns: 26% 1fr; height: 76px; overflow: hidden; border-radius: 8px; border: 1px solid rgba(128,128,128,.25); }
        .theme-preview .pv-side { padding: 6px 5px; display: flex; flex-direction: column; gap: 4px; }
        .theme-preview .pv-side i { display: block; height: 5px; border-radius: 3px; }
        .theme-preview .pv-main { padding: 7px 8px; display: flex; flex-direction: column; gap: 5px; }
        .theme-preview .pv-bar { height: 7px; border-radius: 4px; }
        .theme-preview .pv-row { display: flex; gap: 5px; flex: 1; }
        .theme-preview .pv-box { flex: 1; border-radius: 5px; }
        .swatch-row { display: flex; flex-wrap: wrap; gap: 12px; }
        .swatch {
            --sw: #888; position: relative; width: 38px; height: 38px; border-radius: 50%; padding: 0; cursor: pointer;
            background: var(--sw); border: 2px solid var(--surface); box-shadow: 0 0 0 1px var(--border);
            transition: transform var(--t) var(--ease), box-shadow var(--t) var(--ease);
        }
        .swatch:hover { transform: scale(1.12); }
        .swatch.is-active { box-shadow: 0 0 0 2px var(--sw), 0 0 16px var(--sw); }
        .swatch-label { display: block; margin-top: 6px; text-align: center; color: var(--text-muted); font-size: .72rem; }
        .theme-menu { min-width: 280px; padding: 14px; }
        .theme-menu .opt { display: flex; align-items: center; gap: 10px; width: 100%; padding: 8px 10px; border: 0; border-radius: 8px; background: transparent; color: var(--text); font-size: .86rem; text-align: left; cursor: pointer; transition: background-color var(--t-fast); }
        .theme-menu .opt:hover { background: var(--surface-3); }
        .theme-menu .opt.is-active { background: var(--brand-soft); color: var(--brand-strong); font-weight: 600; }
        .theme-menu .opt i { width: 16px; text-align: center; color: var(--text-dim); }
        .theme-menu .opt.is-active i { color: var(--brand); }
        .theme-menu .opt .check { display: none; font-size: .75rem; }
        .theme-menu .opt.is-active .check { display: inline; color: var(--brand); }
        .theme-menu .menu-label { margin: 10px 0 8px; font-size: .72rem; font-weight: 600; color: var(--text-dim); }
        .theme-menu .swatch { width: 26px; height: 26px; }

        /* ---------- 16. Responsive ---------- */
        @media (max-width: 1199px) { .content-body { padding: 20px 20px 40px; } }
        @media (max-width: 991px) {
            .sidebar { transform: translateX(-100%); width: min(86vw, 300px); }
            .sidebar.open { transform: none; box-shadow: var(--shadow-lg); }
            .main-content { margin-left: 0; width: 100%; }
            .topbar { padding: 0 14px; }
            .topbar .nav-toggle { display: inline-grid; }
            .topbar-clock, .chip .chip-text { display: none; }
        }
        @media (max-width: 767px) {
            .content-body { padding: 16px 14px 36px; }
            .table-container { padding: 16px; }
            .stat-card h3, .stat-card h2, .stat-value { font-size: 1.55rem; }
            h2 { font-size: 1.25rem; }
            .modal-dialog { margin: .75rem; }
            .log-details-modal .modal-dialog { max-width: calc(100% - 1.5rem); }
            .theme-grid { grid-template-columns: repeat(2, 1fr); }
            .d-flex.justify-content-between.align-items-center.mb-4 { flex-wrap: wrap; gap: 12px; }
        }
        @media (max-width: 479px) { .theme-grid { grid-template-columns: 1fr; } .btn { padding: .45rem .85rem; } }
        @media (prefers-reduced-motion: reduce) {
            html { scroll-behavior: auto; }
            *, *::before, *::after { animation-duration: .001ms !important; animation-iteration-count: 1 !important; transition-duration: .001ms !important; }
        }
        @media print { .sidebar, .topbar, .sidebar-overlay { display: none !important; } .main-content { margin: 0; width: 100%; } body::before { display: none; } }
    </style>
    <script src="https://code.jquery.com/jquery-3.6.0.min.js"></script>
    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/js/bootstrap.bundle.min.js"></script>
    <script src="https://cdn.plot.ly/plotly-2.35.2.min.js"></script>
    <script>
        // --- CSRF: attach the per-session token to every state-changing request ---
        (function() {
            var meta = document.querySelector('meta[name="csrf-token"]');
            var token = meta ? meta.getAttribute('content') : '';
            if (!token) return;
            var SAFE = /^(GET|HEAD|OPTIONS|TRACE)$/i;
            function addHiddenFields() {
                document.querySelectorAll('form').forEach(function(f) {
                    var m = (f.getAttribute('method') || 'get').toLowerCase();
                    if (m === 'post' && !f.querySelector('input[name="csrf_token"]')) {
                        var i = document.createElement('input');
                        i.type = 'hidden'; i.name = 'csrf_token'; i.value = token;
                        f.appendChild(i);
                    }
                });
            }
            if (document.readyState !== 'loading') addHiddenFields();
            else document.addEventListener('DOMContentLoaded', addHiddenFields);
            // Catch forms created/submitted later
            document.addEventListener('submit', function(e) {
                var f = e.target;
                if (f && f.tagName === 'FORM') {
                    var m = (f.getAttribute('method') || 'get').toLowerCase();
                    if (m === 'post' && !f.querySelector('input[name="csrf_token"]')) {
                        var i = document.createElement('input');
                        i.type = 'hidden'; i.name = 'csrf_token'; i.value = token;
                        f.appendChild(i);
                    }
                }
            }, true);
            // jQuery AJAX
            if (window.jQuery) {
                jQuery.ajaxSetup({ beforeSend: function(xhr, s) {
                    if (!SAFE.test(s.type || 'GET')) xhr.setRequestHeader('X-CSRFToken', token);
                }});
            }
            // fetch()
            var _fetch = window.fetch;
            if (_fetch) {
                window.fetch = function(input, init) {
                    init = init || {};
                    var method = (init.method || (input && input.method) || 'GET').toUpperCase();
                    if (!SAFE.test(method)) {
                        var h = new Headers(init.headers || (input && input.headers) || {});
                        if (!h.has('X-CSRFToken')) h.set('X-CSRFToken', token);
                        init.headers = h;
                    }
                    return _fetch(typeof input === 'string' ? input : input, init);
                };
            }
        })();

        // =====================================================================
        // Theme engine: persistence, picker UI, chart re-skinning
        // =====================================================================
        window.Theme = (function () {
            var THEMES = [
                { id: 'light', name: 'Light', icon: 'fa-sun', desc: 'Bright and crisp for daylight',
                  pv: { bg: '#f3f5f9', side: '#ffffff', line: '#dde3ed', box: '#ffffff', bar: '#c8d1df', brand: '#2563eb' } },
                { id: 'dark', name: 'Dark', icon: 'fa-moon', desc: 'Balanced graphite for long shifts',
                  pv: { bg: '#0e131b', side: '#141a24', line: '#283244', box: '#1a212d', bar: '#2d384b', brand: '#588eff' } },
                { id: 'night', name: 'Night', icon: 'fa-cloud-moon', desc: 'Softened contrast for dark rooms',
                  pv: { bg: '#05070b', side: '#0a0e15', line: '#1a2231', box: '#0f141d', bar: '#1d2636', brand: '#768af0' } },
                { id: 'neon', name: 'Neon Dark', icon: 'fa-bolt', desc: 'Black canvas, glowing accent',
                  pv: { bg: '#04050a', side: '#0a0c14', line: '#1d2a3a', box: '#10131e', bar: '#232a3d', brand: null } }
            ];
            var ACCENTS = [
                { id: 'red', name: 'Red', hex: '#ff2d55' },
                { id: 'blue', name: 'Blue', hex: '#00b0ff' },
                { id: 'green', name: 'Green', hex: '#19ff8c' },
                { id: 'purple', name: 'Purple', hex: '#b66dff' },
                { id: 'yellow', name: 'Yellow', hex: '#ffe433' }
            ];
            var root = document.documentElement;
            var listeners = [];
            var charts = [];

            function get() {
                return { theme: root.getAttribute('data-theme') || 'dark', accent: root.getAttribute('data-accent') || 'blue' };
            }
            function css(name) { return getComputedStyle(root).getPropertyValue(name).trim(); }
            function rgba(token, alpha) { return 'rgba(' + css('--' + token + '-rgb') + ',' + alpha + ')'; }

            function palette() {
                var colors = [];
                for (var i = 1; i <= 8; i++) colors.push(css('--c' + i));
                return {
                    text: css('--text'), muted: css('--text-muted'), dim: css('--text-dim'),
                    grid: css('--border-soft'), border: css('--border'),
                    surface: css('--surface'), surface3: css('--surface-3'),
                    brand: css('--brand'), brandRgb: css('--brand-rgb'),
                    font: css('--font-ui'), colors: colors,
                    sev: { CRITICAL: css('--critical'), HIGH: css('--high'), MEDIUM: css('--medium'), LOW: css('--low'), INFO: css('--sev-info') },
                    sevRgb: { CRITICAL: css('--sev-critical-rgb'), HIGH: css('--sev-high-rgb'), MEDIUM: css('--sev-medium-rgb'), LOW: css('--sev-low-rgb'), INFO: css('--sev-info-rgb') }
                };
            }
            function alpha(color, a) {
                // color: '#rrggbb' or 'rgb(r, g, b)' -> rgba(..., a)
                if (color.charAt(0) === '#' && color.length === 7) {
                    return 'rgba(' + parseInt(color.substr(1, 2), 16) + ',' + parseInt(color.substr(3, 2), 16) + ',' + parseInt(color.substr(5, 2), 16) + ',' + a + ')';
                }
                var m = color.match(/[0-9.]+/g);
                return m && m.length >= 3 ? 'rgba(' + m[0] + ',' + m[1] + ',' + m[2] + ',' + a + ')' : color;
            }

            function plotlyBase() {
                var p = palette();
                var axis = { gridcolor: p.grid, zerolinecolor: p.border, linecolor: p.border, tickfont: { color: p.muted }, title: { font: { color: p.muted } } };
                return {
                    paper_bgcolor: 'rgba(0,0,0,0)', plot_bgcolor: 'rgba(0,0,0,0)',
                    font: { color: p.muted, family: p.font, size: 12 },
                    colorway: p.colors, legend: { font: { color: p.muted } },
                    xaxis: axis, yaxis: JSON.parse(JSON.stringify(axis)),
                    hoverlabel: { bgcolor: p.surface3, bordercolor: p.border, font: { color: p.text } }
                };
            }

            function restylePlotly() {
                if (typeof Plotly === 'undefined') return;
                var b = plotlyBase();
                document.querySelectorAll('.js-plotly-plot').forEach(function (el) {
                    var upd = {
                        'paper_bgcolor': b.paper_bgcolor, 'plot_bgcolor': b.plot_bgcolor,
                        'font.color': b.font.color, 'legend.font.color': b.legend.font.color,
                        'hoverlabel.bgcolor': b.hoverlabel.bgcolor, 'hoverlabel.bordercolor': b.hoverlabel.bordercolor, 'hoverlabel.font.color': b.hoverlabel.font.color
                    };
                    ['xaxis', 'yaxis'].forEach(function (ax) {
                        if (el._fullLayout && el._fullLayout[ax]) {
                            upd[ax + '.gridcolor'] = b[ax].gridcolor; upd[ax + '.zerolinecolor'] = b[ax].zerolinecolor;
                            upd[ax + '.linecolor'] = b[ax].linecolor; upd[ax + '.tickfont.color'] = b[ax].tickfont.color;
                            upd[ax + '.title.font.color'] = b[ax].title.font.color;
                        }
                    });
                    try { Plotly.relayout(el, upd); } catch (e) {}
                });
            }

            function styleChartDefaults(C) {
                if (!C || !C.defaults) return;
                var p = palette();
                try {
                    C.defaults.color = p.muted;
                    C.defaults.borderColor = p.grid;
                    if (C.defaults.font) C.defaults.font.family = p.font;
                    var pl = C.defaults.plugins;
                    if (pl && pl.legend && pl.legend.labels) pl.legend.labels.color = p.muted;
                    if (pl && pl.tooltip) {
                        pl.tooltip.backgroundColor = p.surface3; pl.tooltip.titleColor = p.text;
                        pl.tooltip.bodyColor = p.muted; pl.tooltip.borderColor = p.border; pl.tooltip.borderWidth = 1;
                    }
                } catch (e) {}
            }

            // Chart.js: style defaults the moment the library registers itself.
            var _Chart = window.Chart;
            Object.defineProperty(window, 'Chart', {
                configurable: true,
                get: function () { return _Chart; },
                set: function (v) { _Chart = v; styleChartDefaults(v); }
            });
            if (_Chart) styleChartDefaults(_Chart);

            var COLOR_KEYS = ['backgroundColor', 'borderColor', 'pointBackgroundColor', 'pointBorderColor', 'hoverBackgroundColor', 'hoverBorderColor'];
            // Register a Chart.js chart whose config is rebuilt from the active palette.
            function chart(el, factory) {
                if (typeof el === 'string') el = document.getElementById(el);
                if (!el || !window.Chart) return null;
                var inst = new window.Chart(el, factory(palette()));
                charts.push({ inst: inst, factory: factory });
                return inst;
            }
            function restyleCharts() {
                styleChartDefaults(window.Chart);
                charts = charts.filter(function (h) { return h.inst && h.inst.canvas && document.body.contains(h.inst.canvas); });
                charts.forEach(function (h) {
                    try {
                        var cfg = h.factory(palette());
                        var ds = h.inst.data.datasets, nd = cfg.data.datasets;
                        for (var i = 0; i < ds.length && i < nd.length; i++) {
                            COLOR_KEYS.forEach(function (k) { if (nd[i][k] !== undefined) ds[i][k] = nd[i][k]; });
                        }
                        h.inst.options = cfg.options || {};
                        h.inst.update('none');
                    } catch (e) {}
                });
            }

            function pvHtml(t, accentHex) {
                var p = t.pv, brand = p.brand || accentHex;
                return '<div class="theme-preview" style="background:' + p.bg + ';border-color:' + p.line + '">' +
                    '<div class="pv-side" style="background:' + p.side + ';border-right:1px solid ' + p.line + '">' +
                    '<i style="background:' + brand + ';width:70%"></i><i style="background:' + p.bar + '"></i><i style="background:' + p.bar + ';width:80%"></i><i style="background:' + p.bar + ';width:60%"></i></div>' +
                    '<div class="pv-main"><div class="pv-bar" style="background:' + p.bar + ';width:45%"></div>' +
                    '<div class="pv-row"><div class="pv-box" style="background:' + p.box + ';border:1px solid ' + p.line + '"></div>' +
                    '<div class="pv-box" style="background:' + p.box + ';border:1px solid ' + p.line + '"></div>' +
                    '<div class="pv-box" style="background:' + brand + ';opacity:.85"></div></div></div></div>';
            }
            function accentHexOf(id) {
                for (var i = 0; i < ACCENTS.length; i++) if (ACCENTS[i].id === id) return ACCENTS[i].hex;
                return ACCENTS[1].hex;
            }
            function swatches(small) {
                return ACCENTS.map(function (a) {
                    return '<div><button type="button" class="swatch" data-accent-pick="' + a.id + '" style="--sw:' + a.hex + '" title="' + a.name + '" aria-label="' + a.name + ' accent"></button>' +
                        (small ? '' : '<span class="swatch-label">' + a.name + '</span>') + '</div>';
                }).join('');
            }
            function cardsHtml() {
                var ah = accentHexOf(get().accent);
                return '<div class="theme-grid">' + THEMES.map(function (t) {
                    return '<button type="button" class="theme-card" data-theme-pick="' + t.id + '" aria-label="' + t.name + ' theme">' + pvHtml(t, ah) +
                        '<div class="name"><span><i class="fas ' + t.icon + ' me-2"></i>' + t.name + '</span><i class="fas fa-check-circle check"></i></div>' +
                        '<div class="desc">' + t.desc + '</div></button>';
                }).join('') + '</div>' +
                    '<div data-accent-row class="mt-4"><div class="form-label mb-2">Neon accent</div><div class="swatch-row">' + swatches(false) + '</div>' +
                    '<div class="form-text mt-2">Accent colors recolor the glow, buttons, links and charts of Neon Dark.</div></div>';
            }
            function menuHtml() {
                return THEMES.map(function (t) {
                    return '<button type="button" class="opt" data-theme-pick="' + t.id + '"><i class="fas ' + t.icon + '"></i><span>' + t.name + '</span><i class="fas fa-check ms-auto check"></i></button>';
                }).join('') + '<div data-accent-row><div class="menu-label">Neon accent</div><div class="swatch-row">' + swatches(true) + '</div></div>';
            }
            function mount(selector, kind) {
                document.querySelectorAll(selector).forEach(function (box) {
                    box.innerHTML = kind === 'menu' ? menuHtml() : cardsHtml();
                });
                sync();
            }
            function sync() {
                var s = get();
                document.querySelectorAll('[data-theme-pick]').forEach(function (b) {
                    var on = b.getAttribute('data-theme-pick') === s.theme;
                    b.classList.toggle('is-active', on);
                    b.setAttribute('aria-pressed', on ? 'true' : 'false');
                });
                document.querySelectorAll('[data-accent-pick]').forEach(function (b) {
                    b.classList.toggle('is-active', b.getAttribute('data-accent-pick') === s.accent);
                });
                document.querySelectorAll('[data-accent-row]').forEach(function (r) {
                    r.style.opacity = s.theme === 'neon' ? '1' : '.45';
                });
                var ah = accentHexOf(s.accent);
                document.querySelectorAll('.theme-card[data-theme-pick="neon"] .theme-preview').forEach(function (el) {
                    var neon = THEMES[3]; el.outerHTML = pvHtml(neon, ah);
                });
                var label = document.getElementById('themeChipLabel');
                if (label) for (var i = 0; i < THEMES.length; i++) if (THEMES[i].id === s.theme) label.textContent = THEMES[i].name;
            }
            function set(theme, accent) {
                var s = get();
                theme = theme || s.theme; accent = accent || s.accent;
                if (!THEMES.some(function (t) { return t.id === theme; })) theme = 'dark';
                if (!ACCENTS.some(function (a) { return a.id === accent; })) accent = 'blue';
                root.setAttribute('data-theme', theme);
                root.setAttribute('data-accent', accent);
                try { localStorage.setItem('la-theme', theme); localStorage.setItem('la-accent', accent); } catch (e) {}
                sync();
                // Computed styles settle after the attribute change; re-skin charts next frame.
                requestAnimationFrame(function () {
                    restylePlotly(); restyleCharts();
                    listeners.forEach(function (fn) { try { fn(get()); } catch (e) {} });
                    window.dispatchEvent(new CustomEvent('themechange', { detail: get() }));
                });
            }
            document.addEventListener('click', function (e) {
                var t = e.target.closest ? e.target.closest('[data-theme-pick]') : null;
                if (t) { set(t.getAttribute('data-theme-pick'), null); return; }
                var a = e.target.closest ? e.target.closest('[data-accent-pick]') : null;
                if (a) {
                    // Picking an accent while on another theme switches to Neon Dark so the choice is visible.
                    set('neon', a.getAttribute('data-accent-pick'));
                }
            });
            // Keep tabs in sync.
            window.addEventListener('storage', function (e) {
                if (e.key === 'la-theme' || e.key === 'la-accent') {
                    root.setAttribute('data-theme', localStorage.getItem('la-theme') || 'dark');
                    root.setAttribute('data-accent', localStorage.getItem('la-accent') || 'blue');
                    sync(); restylePlotly(); restyleCharts();
                    window.dispatchEvent(new CustomEvent('themechange', { detail: get() }));
                }
            });
            return {
                themes: THEMES, accents: ACCENTS, get: get, set: set, css: css, rgba: rgba, alpha: alpha,
                palette: palette, plotlyBase: plotlyBase, chart: chart, mount: mount, sync: sync,
                onChange: function (fn) { listeners.push(fn); }
            };
        })();

        // Plotly: every new plot inherits the active theme.
        (function () {
            if (typeof Plotly === 'undefined') return;
            function merge(target, defaults) {
                target = target || {};
                Object.keys(defaults).forEach(function (k) {
                    var v = defaults[k];
                    if (v && typeof v === 'object' && !Array.isArray(v)) target[k] = merge(target[k], v);
                    else if (target[k] === undefined) target[k] = v;
                });
                return target;
            }
            ['newPlot', 'react'].forEach(function (fn) {
                var orig = Plotly[fn];
                Plotly[fn] = function (gd, data, layout, config) {
                    layout = merge(layout, Theme.plotlyBase());
                    config = merge(config, { displayModeBar: false, responsive: true });
                    return orig.call(Plotly, gd, data, layout, config);
                };
            });
        })();

    </script>
</head>
<body data-live="{{ {'dashboard': 20, 'index': 20, 'logs': 20, 'alerts': 15, 'incidents': 20, 'ioc_detection': 30, 'ttp_detection': 30}.get(request.endpoint, 0) }}">
    <div class="app-shell">
        <!-- Sidebar -->
        <aside class="sidebar" id="appSidebar" aria-label="Primary navigation">
            <div class="sidebar-brand">
                <div class="brand-mark"><i class="fas fa-shield-halved"></i></div>
                <div class="brand-text">
                    <div class="brand-name">Log Analyzer</div>
                    <div class="brand-sub">Security operations</div>
                </div>
            </div>

            <nav class="sidebar-nav">
                <div class="nav-group">Overview</div>
                <a class="nav-link {% if request.endpoint == 'dashboard' or request.endpoint == 'index' %}active{% endif %}" href="{{ url_for('dashboard') }}">
                    <i class="fas fa-gauge-high"></i> Dashboard
                </a>

                <div class="nav-group">Collect</div>
                <a class="nav-link {% if request.endpoint == 'upload' %}active{% endif %}" href="{{ url_for('upload') }}">
                    <i class="fas fa-cloud-arrow-up"></i> Upload Logs
                </a>
                <a class="nav-link {% if request.endpoint == 'logs' %}active{% endif %}" href="{{ url_for('logs') }}">
                    <i class="fas fa-list-ul"></i> View Logs
                </a>

                <div class="nav-group">Detect</div>
                <a class="nav-link {% if request.endpoint == 'threats' %}active{% endif %}" href="{{ url_for('threats') }}">
                    <i class="fas fa-triangle-exclamation"></i> Threats
                </a>
                <a class="nav-link {% if request.endpoint == 'alerts' %}active{% endif %}" href="{{ url_for('alerts') }}">
                    <i class="fas fa-bell"></i> Alerts
                    {% if alerts_count > 0 %}<span class="badge bg-danger">{{ alerts_count }}</span>{% endif %}
                </a>
                <a class="nav-link {% if request.endpoint in ['incidents', 'incident_detail'] %}active{% endif %}" href="{{ url_for('incidents') }}">
                    <i class="fas fa-sitemap"></i> Incidents
                    {% if incident_counts and incident_counts.open > 0 %}<span class="badge bg-danger">{{ incident_counts.open }}</span>{% endif %}
                </a>
                <a class="nav-link {% if request.endpoint == 'ioc_detection' %}active{% endif %}" href="{{ url_for('ioc_detection') }}">
                    <i class="fas fa-biohazard"></i> IOC Detection
                </a>
                <a class="nav-link {% if request.endpoint == 'ttp_detection' %}active{% endif %}" href="{{ url_for('ttp_detection') }}">
                    <i class="fas fa-crosshairs"></i> TTP Detection
                </a>

                <div class="nav-group">Analyze</div>
                <a class="nav-link {% if request.endpoint == 'analytics' %}active{% endif %}" href="{{ url_for('analytics') }}">
                    <i class="fas fa-chart-line"></i> Analytics
                </a>
                <a class="nav-link {% if request.endpoint == 'reports' %}active{% endif %}" href="{{ url_for('reports') }}">
                    <i class="fas fa-file-lines"></i> Reports
                </a>
                <a class="nav-link {% if request.endpoint == 'view_rules' %}active{% endif %}" href="{{ url_for('view_rules') }}">
                    <i class="fas fa-book"></i> View Rules
                </a>

                {% if user.role == 'admin' %}
                <div class="nav-group">Administration</div>
                <a class="nav-link {% if request.endpoint == 'settings' %}active{% endif %}" href="{{ url_for('settings') }}">
                    <i class="fas fa-gear"></i> Settings
                </a>
                {% endif %}
            </nav>

            <div class="sidebar-user">
                <div class="avatar">{{ (user.username or '?')[:1]|upper }}</div>
                <div class="who">
                    <strong>{{ user.username }}</strong>
                    <small>{{ user.role|title }}</small>
                </div>
                <a href="{{ url_for('logout') }}" class="icon-btn" title="Sign out" aria-label="Sign out"><i class="fas fa-right-from-bracket"></i></a>
            </div>
        </aside>

        <div class="sidebar-overlay" id="sidebarOverlay" onclick="toggleSidebar(false)"></div>

        <!-- Main -->
        <main class="main-content">
            <header class="topbar">
                <button class="icon-btn nav-toggle" type="button" aria-label="Toggle navigation" onclick="toggleSidebar()"><i class="fas fa-bars"></i></button>
                <div class="topbar-title">{% block title %}Dashboard{% endblock %}</div>
                <span class="topbar-spacer"></span>
                <button type="button" class="chip" id="liveChip" aria-pressed="true"><span class="dot"></span><span class="chip-text">Live</span></button>
                <span class="topbar-clock" id="topClock">--:--:--</span>
                <div class="dropdown">
                    <button type="button" class="chip" data-bs-toggle="dropdown" data-bs-auto-close="outside" aria-expanded="false" aria-label="Change theme">
                        <i class="fas fa-palette"></i><span class="chip-text" id="themeChipLabel">Theme</span>
                    </button>
                    <div class="dropdown-menu dropdown-menu-end theme-menu" data-theme-menu></div>
                </div>
            </header>

            <div class="content-body">
                <!-- Flash Messages -->
                {% with messages = get_flashed_messages(with_categories=true) %}
                    {% if messages %}
                        {% for category, message in messages %}
                            <div class="alert alert-{{ category }} alert-custom alert-dismissible fade show" role="alert">
                                {{ message }}
                                <button type="button" class="btn-close" data-bs-dismiss="alert" aria-label="Close"></button>
                            </div>
                        {% endfor %}
                    {% endif %}
                {% endwith %}

                {% if user.role == 'admin' and default_pw_warning %}
                <div class="alert alert-warning alert-custom d-flex align-items-center" role="alert">
                    <i class="fas fa-triangle-exclamation me-2"></i>
                    <div class="flex-grow-1"><strong>Security notice:</strong> the admin account is using the default password. Change it to secure this deployment.</div>
                    <a href="{{ url_for('change_password') }}" class="btn btn-sm btn-warning ms-3">Change password</a>
                </div>
                {% endif %}

                <!-- Page Content -->
                {% block content %}{% endblock %}
            </div>
        </main>
    </div>

    <script>
        // =====================================================================
        // Live updates: refresh stat cards and tables in place (no page reload)
        // =====================================================================
        window.Live = (function () {
            var secs = parseInt(document.body.getAttribute('data-live') || '0', 10);
            var timer = null, busy = false;
            var chip = document.getElementById('liveChip');
            var KEY = 'la-live';
            function enabled() { try { return localStorage.getItem(KEY) !== 'off'; } catch (e) { return true; } }
            function userBusy() {
                var a = document.activeElement;
                if (a && /^(INPUT|TEXTAREA|SELECT)$/.test(a.tagName) && a.type !== 'checkbox') return true;
                return !!document.querySelector('.modal.show, .dropdown-menu.show');
            }
            function paint() {
                if (!chip) return;
                var on = enabled() && secs > 0;
                chip.classList.toggle('is-paused', !on);
                chip.setAttribute('aria-pressed', on ? 'true' : 'false');
                var t = chip.querySelector('.chip-text');
                if (t) t.textContent = secs > 0 ? (on ? 'Live' : 'Paused') : 'Static';
                chip.title = secs > 0 ? (on ? 'Updating every ' + secs + 's. Click to pause.' : 'Paused. Click to resume.') : 'This page does not auto-update';
            }
            function skip(el, force) {
                var sel = 'form, select, textarea, canvas, .js-plotly-plot, input[type=text], input[type=date], [data-live-skip]';
                if (!force) sel += ', input[type=checkbox]:checked';
                return !!el.querySelector(sel);
            }
            function morph(doc, force) {
                var sel = '.stat-card, .table-container, .live-region';
                var cur = [].slice.call(document.querySelectorAll(sel));
                var nxt = [].slice.call(doc.querySelectorAll(sel));
                if (cur.length !== nxt.length) {
                    // Page structure changed (for example data arrived on an empty page).
                    if (!userBusy()) window.location.reload();
                    return;
                }
                var done = [];
                cur.forEach(function (el, i) {
                    if (done.some(function (d) { return d.contains(el); })) return;
                    if (skip(el, force) || el.hasAttribute('data-live-skip')) return;
                    if (el.innerHTML.trim() !== nxt[i].innerHTML.trim()) {
                        el.innerHTML = nxt[i].innerHTML;
                        if (el.matches('.stat-card, .table-container')) {
                            el.classList.remove('live-updated'); void el.offsetWidth; el.classList.add('live-updated');
                        }
                        done.push(el);
                    }
                });
                var nav = doc.querySelector('#appSidebar .sidebar-nav'), curNav = document.querySelector('#appSidebar .sidebar-nav');
                if (nav && curNav && nav.innerHTML !== curNav.innerHTML) curNav.innerHTML = nav.innerHTML;
                var ld = doc.getElementById('liveData');
                if (ld && typeof window.onLiveData === 'function') {
                    try { window.onLiveData(JSON.parse(ld.textContent)); } catch (e) {}
                }
            }
            function refresh(force) {
                force = force === true;
                if (busy || document.hidden || (!force && userBusy())) return Promise.resolve();
                busy = true; if (chip) chip.classList.add('is-busy');
                return fetch(window.location.href, { credentials: 'same-origin', cache: 'no-store', headers: { 'X-Requested-With': 'live' } })
                    .then(function (r) {
                        if (r.redirected && r.url.indexOf('/login') > -1) { window.location.href = r.url; return null; }
                        return r.ok ? r.text() : null;
                    })
                    .then(function (html) { if (html) morph(new DOMParser().parseFromString(html, 'text/html'), force); })
                    .catch(function () {})
                    .then(function () { busy = false; if (chip) chip.classList.remove('is-busy'); });
            }
            function schedule() {
                clearInterval(timer);
                if (secs > 0 && enabled()) timer = setInterval(tick, secs * 1000);
            }
            function toggle() {
                if (secs <= 0) return;
                try { localStorage.setItem(KEY, enabled() ? 'off' : 'on'); } catch (e) {}
                paint(); schedule(); if (enabled()) refresh();
            }
            function tick() { refresh(false); }
            if (chip) chip.addEventListener('click', toggle);
            document.addEventListener('visibilitychange', function () { if (!document.hidden && secs > 0 && enabled()) refresh(); });
            paint(); schedule();
            return { refresh: refresh, toggle: toggle, seconds: secs };
        })();

        // =====================================================================
        // Shell behaviour
        // =====================================================================
        // After an action (resolve, tag, delete) update the page in place instead of reloading it.
        window.softReload = function () {
            if (Live.seconds > 0) return Live.refresh(true);
            window.location.reload();
        };
        function toggleSidebar(force) {
            var sb = document.getElementById('appSidebar'), ov = document.getElementById('sidebarOverlay');
            if (!sb) return;
            var open = (typeof force === 'boolean') ? force : !sb.classList.contains('open');
            sb.classList.toggle('open', open);
            if (ov) ov.classList.toggle('show', open);
        }
        document.addEventListener('click', function (e) {
            var l = e.target.closest ? e.target.closest('#appSidebar .nav-link') : null;
            if (l && window.innerWidth <= 991) toggleSidebar(false);
        });
        document.addEventListener('keydown', function (e) { if (e.key === 'Escape') toggleSidebar(false); });
        (function () {
            var el = document.getElementById('topClock');
            if (!el) return;
            function tick() { el.textContent = new Date().toTimeString().slice(0, 8); }
            tick(); setInterval(tick, 1000);
        })();
        // Flash messages fade out after a few seconds (alerts a user opened on purpose are left alone).
        setTimeout(function () {
            document.querySelectorAll('.alert-dismissible').forEach(function (a) {
                if (a.closest('.modal')) return;
                try { bootstrap.Alert.getOrCreateInstance(a).close(); } catch (e) {}
            });
        }, 6000);
        Theme.mount('[data-theme-menu]', 'menu');
        Theme.mount('[data-theme-cards]', 'cards');
        Theme.sync();
    </script>

    <script src="https://cdn.jsdelivr.net/npm/bootstrap-select@1.14.0-beta3/dist/js/bootstrap-select.min.js"></script>
    <script src="https://cdn.jsdelivr.net/npm/bootstrap-select@1.14.0-beta3/dist/js/i18n/defaults-*.min.js"></script>
    
    {% block scripts %}{% endblock %}
</body>
</html>
'''

INDEX_TEMPLATE = '''
{% extends "base.html" %}
{% block title %}Home{% endblock %}
{% block content %}
<div class="text-center py-5">
    <h1 class="display-4 mb-4">Welcome to Log Analyzer</h1>
    <p class="lead mb-4">Portable Security Log Analysis Tool for Isolated Networks</p>
    <div class="row mt-5">
        <div class="col-md-4 mb-4">
            <div class="stat-card">
                <i class="fas fa-upload fa-3x text-primary mb-3"></i>
                <h4>Upload Logs</h4>
                <p>Upload log files from various sources for analysis</p>
                <a href="{{ url_for('upload') }}" class="btn btn-primary">Upload Now</a>
            </div>
        </div>
        <div class="col-md-4 mb-4">
            <div class="stat-card">
                <i class="fas fa-chart-line fa-3x text-success mb-3"></i>
                <h4>View Dashboard</h4>
                <p>See statistics and analytics of your logs</p>
                <a href="{{ url_for('dashboard') }}" class="btn btn-success">Go to Dashboard</a>
            </div>
        </div>
        <div class="col-md-4 mb-4">
            <div class="stat-card">
                <i class="fas fa-exclamation-triangle fa-3x text-danger mb-3"></i>
                <h4>Threat Detection</h4>
                <p>View detected threats and security alerts</p>
                <a href="{{ url_for('threats') }}" class="btn btn-danger">View Threats</a>
            </div>
        </div>
    </div>
</div>
{% endblock %}
'''

_AUTH_CSS = '''
        body.auth { min-height: 100vh; display: grid; place-items: center; padding: 24px; }
        .auth-shell {
            position: relative; z-index: 1; width: 100%; max-width: 940px;
            display: grid; grid-template-columns: 1.05fr 1fr; overflow: hidden;
            background: var(--surface); border: 1px solid var(--border);
            border-radius: var(--radius-lg); box-shadow: var(--shadow-lg);
            animation: pageIn .4s var(--ease) both;
        }
        .auth-side {
            display: flex; flex-direction: column; justify-content: space-between; gap: 36px; padding: 40px;
            background: linear-gradient(155deg, rgba(var(--brand-rgb), .18), transparent 62%), var(--surface-2);
            border-right: 1px solid var(--border-soft);
        }
        .auth-side .brand-mark { width: 44px; height: 44px; border-radius: 13px; font-size: 1.2rem; }
        .auth-side h1 { margin: 22px 0 10px; font-size: 1.7rem; font-weight: 650; letter-spacing: -.025em; }
        .auth-side p { margin: 0; color: var(--text-muted); max-width: 34ch; }
        .auth-facts { list-style: none; margin: 0; padding: 0; display: grid; gap: 10px; color: var(--text-muted); font-size: .86rem; }
        .auth-facts li { display: flex; gap: 10px; align-items: baseline; }
        .auth-facts i { color: var(--brand); width: 16px; text-align: center; }
        .auth-main { padding: 40px 40px 34px; display: flex; flex-direction: column; justify-content: center; }
        .auth-main h2 { margin: 0 0 4px; font-size: 1.4rem; }
        .auth-main .sub { margin: 0 0 22px; color: var(--text-muted); }
        .auth-main .form-control { padding: .7rem .9rem; }
        .auth-main .input-group .form-control { border-left: 0; }
        .auth-main .input-group-text { border-right: 0; background: var(--surface-2); }
        .auth-main .btn-block { width: 100%; padding: .72rem 1rem; }
        .auth-foot { margin-top: 18px; text-align: center; color: var(--text-muted); font-size: .86rem; }
        .theme-fab { position: fixed; top: 16px; right: 16px; z-index: 5; }
        @media (max-width: 820px) {
            .auth-shell { grid-template-columns: 1fr; max-width: 460px; }
            .auth-side { padding: 26px 28px; gap: 18px; border-right: 0; border-bottom: 1px solid var(--border-soft); }
            .auth-side h1 { font-size: 1.35rem; margin-top: 14px; }
            .auth-facts { display: none; }
            .auth-main { padding: 28px; }
        }
'''

_AUTH_JS = '''
    <button type="button" class="chip theme-fab" id="themeFab" aria-label="Change theme"><i class="fas fa-palette"></i><span class="chip-text" id="themeFabLabel">Theme</span></button>
    <script>
        (function () {
            var order = ['light', 'dark', 'night', 'neon'], names = { light: 'Light', dark: 'Dark', night: 'Night', neon: 'Neon Dark' };
            var root = document.documentElement, btn = document.getElementById('themeFab'), lab = document.getElementById('themeFabLabel');
            function paint() { lab.textContent = names[root.getAttribute('data-theme')] || 'Theme'; }
            btn.addEventListener('click', function () {
                var next = order[(order.indexOf(root.getAttribute('data-theme')) + 1) % order.length];
                root.setAttribute('data-theme', next);
                try { localStorage.setItem('la-theme', next); } catch (e) {}
                paint();
            });
            paint();
        })();
    </script>
'''

LOGIN_TEMPLATE = '''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <meta name="color-scheme" content="light dark">
    <title>Sign in - Log Analyzer</title>
    /*__THEME_HEAD__*/
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/css/bootstrap.min.css" rel="stylesheet">
    <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.5.2/css/all.min.css" rel="stylesheet">
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500;600;700&family=IBM+Plex+Mono:wght@400;500&display=swap" rel="stylesheet">
    <style>
/*__THEME_CSS__*/
/*__AUTH_CSS__*/
    </style>
</head>
<body class="auth">
    <div class="auth-shell">
        <aside class="auth-side">
            <div>
                <div class="brand-mark"><i class="fas fa-shield-halved"></i></div>
                <h1>Log Analyzer</h1>
                <p>Turn raw security telemetry into an incident you can act on.</p>
            </div>
            <ul class="auth-facts">
                <li><i class="fas fa-crosshairs"></i> All 14 MITRE ATT&amp;CK tactics and 7 kill chain stages</li>
                <li><i class="fas fa-plug"></i> Wazuh, QRadar, Elastic and Sentinel ingest</li>
                <li><i class="fas fa-bolt"></i> Live detections with no dropped alerts</li>
            </ul>
        </aside>

        <section class="auth-main">
            <h2>Sign in</h2>
            <p class="sub">Use your analyst account to continue.</p>

            {% with messages = get_flashed_messages(with_categories=true) %}
                {% if messages %}
                    {% for category, message in messages %}
                        <div class="alert alert-{{ category }} alert-dismissible fade show" role="alert">
                            {{ message }}
                            <button type="button" class="btn-close" data-bs-dismiss="alert" aria-label="Close"></button>
                        </div>
                    {% endfor %}
                {% endif %}
            {% endwith %}

            <form method="POST" action="{{ url_for('login') }}">
                <input type="hidden" name="csrf_token" value="{{ csrf_token }}">
                <div class="mb-3">
                    <label class="form-label" for="username">Username</label>
                    <div class="input-group">
                        <span class="input-group-text"><i class="fas fa-user"></i></span>
                        <input type="text" class="form-control" id="username" name="username" autocomplete="username" required autofocus>
                    </div>
                </div>
                <div class="mb-4">
                    <label class="form-label" for="password">Password</label>
                    <div class="input-group">
                        <span class="input-group-text"><i class="fas fa-lock"></i></span>
                        <input type="password" class="form-control" id="password" name="password" autocomplete="current-password" required>
                    </div>
                </div>
                <button type="submit" class="btn btn-primary btn-block"><i class="fas fa-right-to-bracket"></i> Sign in</button>
            </form>
            <p class="auth-foot">New here? <a href="{{ url_for('register') }}">Create an account</a></p>
        </section>
    </div>
/*__AUTH_JS__*/
    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/js/bootstrap.bundle.min.js"></script>
</body>
</html>
'''

REGISTER_TEMPLATE = '''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <meta name="color-scheme" content="light dark">
    <title>Create account - Log Analyzer</title>
    /*__THEME_HEAD__*/
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/css/bootstrap.min.css" rel="stylesheet">
    <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.5.2/css/all.min.css" rel="stylesheet">
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500;600;700&family=IBM+Plex+Mono:wght@400;500&display=swap" rel="stylesheet">
    <style>
/*__THEME_CSS__*/
/*__AUTH_CSS__*/
    </style>
</head>
<body class="auth">
    <div class="auth-shell">
        <aside class="auth-side">
            <div>
                <div class="brand-mark"><i class="fas fa-user-plus"></i></div>
                <h1>Create your account</h1>
                <p>Join the workspace to upload logs, review detections and work incidents.</p>
            </div>
            <ul class="auth-facts">
                <li><i class="fas fa-lock"></i> Passwords are hashed and sessions are CSRF protected</li>
                <li><i class="fas fa-users"></i> Accounts start with analyst access</li>
            </ul>
        </aside>

        <section class="auth-main">
            <h2>Register</h2>
            <p class="sub">It takes less than a minute.</p>

            {% with messages = get_flashed_messages(with_categories=true) %}
                {% if messages %}
                    {% for category, message in messages %}
                        <div class="alert alert-{{ category }} alert-dismissible fade show" role="alert">
                            {{ message }}
                            <button type="button" class="btn-close" data-bs-dismiss="alert" aria-label="Close"></button>
                        </div>
                    {% endfor %}
                {% endif %}
            {% endwith %}

            <form method="POST" action="{{ url_for('register') }}">
                <input type="hidden" name="csrf_token" value="{{ csrf_token }}">
                <div class="row g-3 mb-3">
                    <div class="col-sm-6">
                        <label class="form-label" for="username">Username</label>
                        <input type="text" class="form-control" id="username" name="username" autocomplete="username" required>
                    </div>
                    <div class="col-sm-6">
                        <label class="form-label" for="email">Email</label>
                        <input type="email" class="form-control" id="email" name="email" autocomplete="email" required>
                    </div>
                </div>
                <div class="mb-3">
                    <label class="form-label" for="full_name">Full name</label>
                    <input type="text" class="form-control" id="full_name" name="full_name" autocomplete="name" required>
                </div>
                <div class="row g-3 mb-4">
                    <div class="col-sm-6">
                        <label class="form-label" for="password">Password</label>
                        <input type="password" class="form-control" id="password" name="password" autocomplete="new-password" required>
                    </div>
                    <div class="col-sm-6">
                        <label class="form-label" for="confirm_password">Confirm password</label>
                        <input type="password" class="form-control" id="confirm_password" name="confirm_password" autocomplete="new-password" required>
                    </div>
                </div>
                <button type="submit" class="btn btn-primary btn-block"><i class="fas fa-user-plus"></i> Create account</button>
            </form>
            <p class="auth-foot">Already registered? <a href="{{ url_for('login') }}">Sign in</a></p>
        </section>
    </div>
/*__AUTH_JS__*/
    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/js/bootstrap.bundle.min.js"></script>
</body>
</html>
'''

CHANGE_PASSWORD_TEMPLATE = '''
{% extends "base.html" %}
{% block title %}Change Password{% endblock %}
{% block content %}
<div class="d-flex align-items-center mb-4">
    <h2><i class="fas fa-key me-2"></i>Change Password</h2>
</div>
<div class="row">
  <div class="col-lg-6 col-xl-5">
    <div class="table-container">
      <form method="POST" action="{{ url_for('change_password') }}">
        <div class="mb-3">
          <label class="form-label">Current password</label>
          <input type="password" class="form-control" name="current_password" required autofocus>
        </div>
        <div class="mb-3">
          <label class="form-label">New password</label>
          <input type="password" class="form-control" name="new_password" minlength="8" required>
          <small class="text-muted">At least 8 characters.</small>
        </div>
        <div class="mb-3">
          <label class="form-label">Confirm new password</label>
          <input type="password" class="form-control" name="confirm_password" minlength="8" required>
        </div>
        <button type="submit" class="btn btn-primary"><i class="fas fa-check me-2"></i>Update password</button>
      </form>
    </div>
  </div>
</div>
{% endblock %}
'''

DASHBOARD_TEMPLATE = '''
{% extends "base.html" %}
{% block title %}Dashboard{% endblock %}
{% block content %}
<div class="dashboard-header d-flex justify-content-between align-items-end flex-wrap gap-2 mb-4">
    <div>
        <h2><i class="fas fa-gauge-high me-2"></i>Security overview</h2>
        <p>Everything the analyzer has collected, scored and mapped to MITRE ATT&amp;CK.</p>
    </div>
    <div class="live-region"><small class="text-muted"><i class="far fa-clock me-1"></i>Updated {{ now.strftime('%H:%M:%S') }}</small></div>
</div>
<script type="application/json" id="liveData">{"severity_labels": {{ severity_labels|safe }}, "severity_values": {{ severity_values|safe }}, "hourly_labels": {{ hourly_labels|safe }}, "hourly_values": {{ hourly_values|safe }}}</script>

{% if not has_data %}
<div class="alert alert-info alert-dismissible fade show" role="alert">
    <i class="fas fa-info-circle me-2"></i>
    <strong>No logs yet.</strong> Upload log files to start analyzing and monitoring threats.
    <a href="{{ url_for('upload') }}" class="btn btn-sm btn-info ms-3">Upload Logs Now</a>
    <button type="button" class="btn-close" data-bs-dismiss="alert" aria-label="Close"></button>
</div>
{% endif %}

<!-- Statistics Cards -->
<div class="row">
    <div class="col-xl-3 col-md-6 mb-4">
        <div class="stat-card">
            <div class="d-flex justify-content-between align-items-center">
                <div>
                    <h6 class="text-muted mb-1">Total Logs</h6>
                    <h2 class="stat-value text-primary">{{ stats.total_logs|default(0) }}</h2>
                </div>
                <i class="fas fa-file-alt fa-3x text-primary"></i>
            </div>
            <small class="text-muted">All collected log entries</small>
        </div>
    </div>
    
    <div class="col-xl-3 col-md-6 mb-4">
        <div class="stat-card success">
            <div class="d-flex justify-content-between align-items-center">
                <div>
                    <h6 class="text-muted mb-1">TTP Matches</h6>
                    <h2 class="stat-value text-success">{{ stats.ttp_matches|default(0) }}</h2>
                </div>
                <i class="fas fa-crosshairs fa-3x text-success"></i>
            </div>
            <small class="text-muted">MITRE ATT&CK detections</small>
        </div>
    </div>
    
    <div class="col-xl-3 col-md-6 mb-4">
        <div class="stat-card critical">
            <div class="d-flex justify-content-between align-items-center">
                <div>
                    <h6 class="text-muted mb-1">Critical</h6>
                    <h2 class="stat-value text-danger">{{ stats.severity_dist.CRITICAL|default(0) }}</h2>
                </div>
                <i class="fas fa-fire fa-3x text-danger"></i>
            </div>
            <small class="text-muted">Critical severity events</small>
        </div>
    </div>
    
    <div class="col-xl-3 col-md-6 mb-4">
        <div class="stat-card high">
            <div class="d-flex justify-content-between align-items-center">
                <div>
                    <h6 class="text-muted mb-1">High Severity</h6>
                    <h2 class="stat-value text-warning">{{ stats.severity_dist.HIGH|default(0) }}</h2>
                </div>
                <i class="fas fa-exclamation-triangle fa-3x text-warning"></i>
            </div>
            <small class="text-muted">High severity events</small>
        </div>
    </div>
</div>

<!-- Charts Row -->
<div class="row mb-4">
    <div class="col-lg-6 mb-4">
        <div class="table-container">
            <h5><i class="fas fa-chart-pie me-2"></i>Severity Distribution</h5>
            {% if has_data %}
            <div id="severityChart" style="height: 300px;"></div>
            {% else %}
            <div class="alert alert-secondary p-4 text-center" style="height: 300px; display: flex; align-items: center; justify-content: center;">
                <div>
                    <i class="fas fa-chart-pie fa-3x text-muted mb-2"></i>
                    <p class="text-muted mb-0">No severity data yet</p>
                    <small class="text-muted">Upload logs to see distribution</small>
                </div>
            </div>
            {% endif %}
        </div>
    </div>
    
    <div class="col-lg-6 mb-4">
        <div class="table-container">
            <h5><i class="fas fa-chart-line me-2"></i>Hourly Activity</h5>
            {% if has_data %}
            <div id="hourlyChart" style="height: 300px;"></div>
            {% else %}
            <div class="alert alert-secondary p-4 text-center" style="height: 300px; display: flex; align-items: center; justify-content: center;">
                <div>
                    <i class="fas fa-chart-line fa-3x text-muted mb-2"></i>
                    <p class="text-muted mb-0">No activity data yet</p>
                    <small class="text-muted">Upload logs to see hourly patterns</small>
                </div>
            </div>
            {% endif %}
        </div>
    </div>
</div>

<!-- Recent Logs and Threats -->
<div class="row">
    <div class="col-lg-6 mb-4">
        <div class="table-container">
            <h5><i class="fas fa-history me-2"></i>Recent Logs</h5>
            {% if recent_logs %}
            <div class="table-responsive">
                <table class="table table-hover">
                    <thead>
                        <tr>
                            <th>Time</th>
                            <th>Source</th>
                            <th>Severity</th>
                            <th>Message</th>
                        </tr>
                    </thead>
                    <tbody>
                        {% for log in recent_logs %}
                        <tr>
                            <td><small>{{ log.timestamp }}</small></td>
                            <td><small>{{ log.source_name }}</small></td>
                            <td>
                                <span class="severity-badge severity-{{ log.severity|lower }}">
                                    {{ log.severity }}
                                </span>
                            </td>
                            <td><small>{{ log.message|safetruncate(50) }}</small></td>
                        </tr>
                        {% endfor %}
                    </tbody>
                </table>
            </div>
            <a href="{{ url_for('logs') }}" class="btn btn-sm btn-outline-primary">View All Logs</a>
            {% else %}
            <div class="alert alert-info p-4 text-center">
                <i class="fas fa-inbox fa-2x text-muted mb-2"></i>
                <p class="text-muted mb-0">No recent logs</p>
            </div>
            {% endif %}
        </div>
    </div>
    
    <div class="col-lg-6 mb-4">
        <div class="table-container">
            <h5><i class="fas fa-exclamation-triangle me-2"></i>Recent Threats</h5>
            {% if stats.recent_threats %}
            <div class="table-responsive">
                <table class="table table-hover">
                    <thead>
                        <tr>
                            <th>Time</th>
                            <th>Source</th>
                            <th>Severity</th>
                            <th>TTP</th>
                        </tr>
                    </thead>
                    <tbody>
                        {% for threat in stats.recent_threats %}
                        <tr>
                            <td><small>{{ threat[0] }}</small></td>
                            <td><small>{{ threat[1] }}</small></td>
                            <td>
                                <span class="severity-badge severity-{{ threat[2]|lower }}">
                                    {{ threat[2] }}
                                </span>
                            </td>
                            <td><small>{{ threat[4]|default('Unknown')|safetruncate(30) }}</small></td>
                        </tr>
                        {% endfor %}
                    </tbody>
                </table>
            </div>
            <a href="{{ url_for('threats') }}" class="btn btn-sm btn-outline-danger">View All Threats</a>
            {% else %}
            <div class="alert alert-warning p-4 text-center">
                <i class="fas fa-shield-alt fa-2x text-muted mb-2"></i>
                <p class="text-muted mb-0">No threats detected yet</p>
            </div>
            {% endif %}
        </div>
    </div>
</div>

<!-- Top Sources Section -->
{% if has_data and top_sources %}
<div class="row mb-4">
    <div class="col-12">
        <div class="table-container">
            <h5><i class="fas fa-network-wired me-2"></i>Top Sources by Threats</h5>
            <div class="table-responsive">
                <table class="table table-hover">
                    <thead>
                        <tr>
                            <th>Source</th>
                            <th class="text-danger">Critical</th>
                            <th class="text-warning">High</th>
                            <th>Total Events</th>
                        </tr>
                    </thead>
                    <tbody>
                        {% for source in top_sources %}
                        <tr>
                            <td><strong>{{ source.source_name }}</strong></td>
                            <td class="text-danger">{{ source.critical_count|default(0) }}</td>
                            <td class="text-warning">{{ source.high_count|default(0) }}</td>
                            <td>{{ source.count }}</td>
                        </tr>
                        {% endfor %}
                    </tbody>
                </table>
            </div>
        </div>
    </div>
</div>
{% endif %}

<!-- Quick Actions -->
<div class="row">
    <div class="col-12">
        <div class="table-container">
            <h5><i class="fas fa-bolt me-2"></i>Quick Actions</h5>
            <div class="row text-center">
                <div class="col-md-3 mb-3">
                    <a href="{{ url_for('upload') }}" class="btn btn-primary w-100 py-3">
                        <i class="fas fa-upload fa-2x mb-2"></i><br>
                        Upload Logs
                    </a>
                </div>
                <div class="col-md-3 mb-3">
                    <a href="{{ url_for('reports') }}" class="btn btn-success w-100 py-3">
                        <i class="fas fa-chart-bar fa-2x mb-2"></i><br>
                        Generate Report
                    </a>
                </div>
                <div class="col-md-3 mb-3">
                    <a href="{{ url_for('alerts') }}" class="btn btn-warning w-100 py-3">
                        <i class="fas fa-bell fa-2x mb-2"></i><br>
                        View Alerts
                    </a>
                </div>
                <div class="col-md-3 mb-3">
                    <a href="{{ url_for('threats') }}" class="btn btn-danger w-100 py-3">
                        <i class="fas fa-exclamation-triangle fa-2x mb-2"></i><br>
                        View Threats
                    </a>
                </div>
            </div>
        </div>
    </div>
</div>
{% endblock %}

{% block scripts %}
<script>
var dashData = {
    severity_labels: {{ severity_labels|safe }},
    severity_values: {{ severity_values|safe }},
    hourly_labels: {{ hourly_labels|safe }},
    hourly_values: {{ hourly_values|safe }}
};

function renderDashboardCharts(d) {
    var p = Theme.palette();
    var sevEl = document.getElementById('severityChart');
    var hourEl = document.getElementById('hourlyChart');
    var total = d.severity_values.reduce(function (a, b) { return a + b; }, 0);

    if (sevEl && total > 0) {
        Plotly.react(sevEl, [{
            type: 'pie', hole: 0.64, sort: false,
            values: d.severity_values, labels: d.severity_labels,
            marker: {
                colors: d.severity_labels.map(function (l) { return p.sev[String(l).toUpperCase()] || p.sev.INFO; }),
                line: { color: p.surface, width: 2 }
            },
            textinfo: 'none', hovertemplate: '%{label}: %{value} (%{percent})<extra></extra>'
        }], {
            height: 300, showlegend: true,
            legend: { orientation: 'h', y: -0.08, x: 0.5, xanchor: 'center' },
            margin: { t: 6, b: 10, l: 0, r: 0 },
            annotations: [{ text: '<b>' + total.toLocaleString() + '</b><br>events', showarrow: false, font: { size: 18, color: p.text } }]
        });
    }

    if (hourEl && d.hourly_values.some(function (v) { return v > 0; })) {
        Plotly.react(hourEl, [{
            type: 'bar', x: d.hourly_labels, y: d.hourly_values,
            marker: { color: p.brand, line: { width: 0 } },
            hovertemplate: '%{x}: %{y} events<extra></extra>'
        }], {
            height: 300, bargap: 0.28,
            xaxis: { tickmode: 'auto', automargin: true },
            yaxis: { title: { text: 'Events' }, automargin: true },
            margin: { t: 10, b: 36, l: 48, r: 12 }
        });
    }
}

renderDashboardCharts(dashData);

// Re-skin when the theme changes, and update in place when fresh data arrives.
window.addEventListener('themechange', function () { renderDashboardCharts(dashData); });
window.onLiveData = function (d) { dashData = d; renderDashboardCharts(dashData); };

// While there is no data yet, check frequently so the first events appear as soon as they land.
(function () {
    var total = parseInt('{{ stats.total_logs|default(0) }}', 10);
    if (!isNaN(total) && total === 0) {
        var attempts = 0;
        var timer = setInterval(function () {
            Live.refresh(true);
            if (++attempts >= 30) clearInterval(timer);
        }, 3000);
    }
})();
</script>
{% endblock %}
'''

UPLOAD_TEMPLATE = '''
{% extends "base.html" %}
{% block title %}Upload Logs{% endblock %}
{% block content %}
<style>
</style>

<div class="dashboard-header mb-4">
    <h2><i class="fas fa-cloud-upload-alt me-2"></i>Batch Upload Log Files</h2>
</div>
<p class="text-muted mb-4">Upload multiple log files at once. System will automatically detect formats and perform batch analysis across all files.</p>

<div class="row g-4">
    <div class="col-lg-8">
        <div class="table-container">
            <h5><i class="fas fa-file-upload me-2"></i>Batch Upload</h5>
            <hr class="my-3">
            
            <form method="POST" enctype="multipart/form-data" id="uploadForm">
                <!-- Log Format Selection -->
                <div class="mb-4">
                    <label class="form-label"><i class="fas fa-list me-2"></i>Log Format (Applied to All Files)</label>
                    <select class="form-select" name="log_format" id="logFormat" required>
                        <option value="auto">🔍 Auto Detect (Recommended)</option>
                        <option value="syslog">📋 Syslog</option>
                        <option value="windows">🪟 Windows Event Log</option>
                        <option value="apache">🌐 Apache/Nginx</option>
                        <option value="ocfs">🗂️ OCFS Cluster</option>
                        <option value="ocsf">🔐 OCSF (Security Schema)</option>
                        <option value="json">{ } JSON Format</option>
                        <option value="csv">📊 CSV Format</option>
                        <option value="generic">📝 Generic/Text</option>
                    </select>
                    <div class="form-text">Select format or use Auto Detection for all files</div>
                </div>
                
                <!-- Drag & Drop Zone -->
                <div class="mb-4">
                    <label class="form-label"><i class="fas fa-folder-open me-2"></i>Log Files</label>
                    <div id="dropZone" class="border border-dashed border-2 border-info p-5 text-center rounded" style="cursor: pointer; transition: all 0.3s;">
                        <i class="fas fa-cloud-upload-alt fa-3x text-info mb-3"></i>
                        <p class="mb-2"><strong>Drag & drop files here</strong></p>
                        <p class="text-muted mb-3">or click to select files</p>
                        <button type="button" class="btn btn-outline-info btn-sm" onclick="document.getElementById('logFiles').click()">
                            <i class="fas fa-search me-2"></i>Browse Files
                        </button>
                    </div>
                    <input type="file" id="logFiles" name="log_files" multiple accept=".log,.txt,.json,.csv,.evtx,.conf" style="display: none;">
                    <div class="form-text mt-2">
                        Supported: .log, .txt, .json, .csv, .evtx, .conf | Max 100MB per file | Multiple files supported
                    </div>
                </div>
                
                <!-- Selected Files List -->
                <div id="filesList" class="mb-4" style="display: none;">
                    <h6><i class="fas fa-list-check me-2"></i>Selected Files (<span id="fileCount">0</span>)</h6>
                    <div id="selectedFilesList" class="mt-3"></div>
                </div>
                
                <div class="alert alert-info mb-4">
                    <i class="fas fa-lightbulb me-2"></i>
                    <strong>Smart Analysis:</strong> Each file will be automatically analyzed for threats, TTPs, and security insights.
                </div>
                
                <div class="d-grid gap-2 gap-md-3">
                    <button type="submit" class="btn btn-primary btn-lg" id="uploadBtn" disabled>
                        <i class="fas fa-cloud-upload-alt me-2"></i>Upload & Analyze
                    </button>
                </div>
            </form>
        </div>
    </div>
    
    <div class="col-lg-4">
        <!-- Batch Upload Benefits -->
        <div class="table-container mb-4 bg-light p-3 rounded">
            <h5><i class="fas fa-rocket me-2"></i>Batch Upload Benefits</h5>
            <ul class="small mb-0">
                <li><i class="fas fa-check text-success me-2"></i>Upload 10+ files simultaneously</li>
                <li><i class="fas fa-check text-success me-2"></i>Unified threat analysis</li>
                <li><i class="fas fa-check text-success me-2"></i>Consolidated reporting</li>
                <li><i class="fas fa-check text-success me-2"></i>Cross-file correlation</li>
                <li><i class="fas fa-check text-success me-2"></i>Automatic format detection</li>
                <li><i class="fas fa-check text-success me-2"></i>Progress tracking per file</li>
            </ul>
        </div>
        
        <!-- Supported Formats -->
        <div class="table-container mb-4">
            <h5><i class="fas fa-check-circle me-2"></i>Supported Formats</h5>
            <div class="list-group list-group-flush">
                <div class="list-group-item d-flex justify-content-between align-items-center py-2">
                    <span><i class="fas fa-circle text-warning me-2"></i>Syslog</span>
                    <span class="badge bg-warning">Enabled</span>
                </div>
                <div class="list-group-item d-flex justify-content-between align-items-center py-2">
                    <span><i class="fas fa-circle text-info me-2"></i>Windows Event</span>
                    <span class="badge bg-info">Enabled</span>
                </div>
                <div class="list-group-item d-flex justify-content-between align-items-center py-2">
                    <span><i class="fas fa-circle text-primary me-2"></i>Apache/Nginx</span>
                    <span class="badge bg-primary">Enabled</span>
                </div>
                <div class="list-group-item d-flex justify-content-between align-items-center py-2">
                    <span><i class="fas fa-circle text-muted me-2"></i>OCFS Cluster</span>
                    <span class="badge bg-muted">Enabled</span>
                </div>
                <div class="list-group-item d-flex justify-content-between align-items-center py-2">
                    <span><i class="fas fa-circle text-success me-2"></i>JSON Logs</span>
                    <span class="badge bg-success">Enabled</span>
                </div>
                <div class="list-group-item d-flex justify-content-between align-items-center py-2">
                    <span><i class="fas fa-circle text-danger me-2"></i>CSV Format</span>
                    <span class="badge bg-danger">Enabled</span>
                </div>
            </div>
        </div>
        
        <!-- Quick Actions -->
        <div class="table-container">
            <h5><i class="fas fa-bolt me-2"></i>Quick Actions</h5>
            <hr class="my-3">
            
            <!-- Analysis Summary -->
            <div class="alert alert-light border mt-3">
                <strong><i class="fas fa-chart-line me-2"></i>Analysis Includes:</strong>
                <ul class="small mb-0 mt-2">
                    <li><i class="fas fa-check text-success me-2"></i>Threat Detection</li>
                    <li><i class="fas fa-check text-success me-2"></i>MITRE ATT&CK TTP Matching</li>
                    <li><i class="fas fa-check text-success me-2"></i>Severity Classification</li>
                    <li><i class="fas fa-check text-success me-2"></i>Anomaly Detection</li>
                    <li><i class="fas fa-check text-success me-2"></i>Source IP Analysis</li>
                    <li><i class="fas fa-check text-success me-2"></i>Cross-File Correlation</li>
                </ul>
            </div>
        </div>
    </div>
</div>

<script>
// Prevent double form submission
let isSubmitting = false;

// File selection from input
document.getElementById('logFiles').addEventListener('change', function(e) {
    updateFilesList(e.target.files);
});

// Drag and drop
const dropZone = document.getElementById('dropZone');

dropZone.addEventListener('dragover', function(e) {
    e.preventDefault();
    dropZone.classList.add('drag-over');
});

dropZone.addEventListener('dragleave', function() {
    dropZone.classList.remove('drag-over');
});

dropZone.addEventListener('drop', function(e) {
    e.preventDefault();
    dropZone.classList.remove('drag-over');
    
    const files = e.dataTransfer.files;
    
    // Use DataTransfer API to properly set files
    const dataTransfer = new DataTransfer();
    for (let i = 0; i < files.length; i++) {
        dataTransfer.items.add(files[i]);
    }
    
    document.getElementById('logFiles').files = dataTransfer.files;
    updateFilesList(document.getElementById('logFiles').files);
});

// Click to select files
dropZone.addEventListener('click', function() {
    document.getElementById('logFiles').click();
});

function updateFilesList(files) {
    const filesList = document.getElementById('filesList');
    const selectedFilesList = document.getElementById('selectedFilesList');
    const fileCount = document.getElementById('fileCount');
    const uploadBtn = document.getElementById('uploadBtn');
    
    fileCount.textContent = files.length;
    selectedFilesList.innerHTML = '';
    
    if (files.length > 0) {
        filesList.style.display = 'block';
        uploadBtn.disabled = false;
        
        for (let i = 0; i < files.length; i++) {
            const file = files[i];
            const size = formatFileSize(file.size);
            const item = document.createElement('div');
            item.className = 'file-item';
            item.innerHTML = `
                <span><i class="fas fa-file me-2"></i>${file.name}</span>
                <span class="badge bg-primary">${size}</span>
            `;
            selectedFilesList.appendChild(item);
        }
    } else {
        filesList.style.display = 'none';
        uploadBtn.disabled = true;
    }
}

// Handle form submission
document.getElementById('uploadForm').addEventListener('submit', function(e) {
    // Check if files are selected
    const logFiles = document.getElementById('logFiles');
    if (!logFiles.files || logFiles.files.length === 0) {
        e.preventDefault();
        alert('Please select at least one file to upload.');
        return false;
    }
    
    // Prevent double submission
    if (isSubmitting) {
        e.preventDefault();
        return false;
    }
    
    isSubmitting = true;
    const uploadBtn = document.getElementById('uploadBtn');
    uploadBtn.disabled = true;
    uploadBtn.innerHTML = '<i class="fas fa-spinner fa-spin me-2"></i>Uploading...';
});

function formatFileSize(bytes) {
    if (bytes === 0) return '0 B';
    const k = 1024;
    const sizes = ['B', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return Math.round((bytes / Math.pow(k, i)) * 100) / 100 + ' ' + sizes[i];
}

</script>
{% endblock %}
'''

LOGS_TEMPLATE = '''
{% extends "base.html" %}
{% block title %}Log Entries{% endblock %}
{% block content %}
<style>
.log-details-modal .modal-dialog { max-width: 90%; }
.bulk-select-column { width: 40px; }
.export-dropdown { min-width: 200px; }
.logs-toolbar { display: flex; flex-wrap: wrap; gap: 12px; }
.logs-toolbar .btn-group, .logs-toolbar .dropdown { flex-shrink: 0; }
.logs-toolbar .form-check { margin-bottom: 0; }
</style>

<div class="d-flex justify-content-between align-items-center mb-4">
    <h2><i class="fas fa-list me-2"></i>Log Entries</h2>
    <div>
        <span class="badge bg-primary me-2">Total: {{ total|default(0) }}</span>
        <a href="{{ url_for('upload') }}" class="btn btn-primary">
            <i class="fas fa-plus me-2"></i>Add Logs
        </a>
    </div>
</div>

<!-- Search & Filter Card -->
<div class="table-container mb-4">
    <h5><i class="fas fa-search me-2"></i>Advanced Search & Filter</h5>
    <form method="GET" action="{{ url_for('logs') }}" id="searchForm">
        <div class="row g-3">
            <!-- Quick Search -->
            <div class="col-md-6">
                <label class="form-label">Quick Search</label>
                <div class="input-group">
                    <span class="input-group-text"><i class="fas fa-search"></i></span>
                    <input type="text" class="form-control" name="search" value="{{ search_params.search_query }}" 
                           placeholder="Search in message, raw log, or source...">
                </div>
            </div>
            
            <!-- Severity Filter -->
            <div class="col-md-3">
                <label class="form-label">Severity</label>
                <select class="form-select" name="severity">
                    <option value="all">All Severities</option>
                    {% for severity in severity_levels %}
                    <option value="{{ severity.lower() }}" {% if search_params.severity == severity.lower() %}selected{% endif %}>
                        {{ severity }}
                    </option>
                    {% endfor %}
                </select>
            </div>
            
            <!-- Source Filter -->
            <div class="col-md-3">
                <label class="form-label">Source</label>
                <select class="form-select" name="source" data-live-search="true">
                    <option value="">All Sources</option>
                    {% for source in unique_sources %}
                    <option value="{{ source }}" {% if search_params.source == source %}selected{% endif %}>
                        {{ source|safetruncate(30) }}
                    </option>
                    {% endfor %}
                </select>
            </div>
            
            <!-- Source IP Filter -->
            <div class="col-md-4">
                <label class="form-label">Source IP</label>
                <select class="form-select" name="source_ip" data-live-search="true">
                    <option value="">All IPs</option>
                    {% for ip in unique_source_ips %}
                    <option value="{{ ip }}" {% if search_params.source_ip == ip %}selected{% endif %}>
                        {{ ip }}
                    </option>
                    {% endfor %}
                </select>
            </div>
            
            <!-- User Filter -->
            <div class="col-md-4">
                <label class="form-label">User</label>
                <select class="form-select" name="user" data-live-search="true">
                    <option value="">All Users</option>
                    {% for user in unique_users %}
                    <option value="{{ user }}" {% if search_params.user == user %}selected{% endif %}>
                        {{ user }}
                    </option>
                    {% endfor %}
                </select>
            </div>
            
            <!-- Event Type Filter -->
            <div class="col-md-4">
                <label class="form-label">Event Type</label>
                <select class="form-select" name="event_type" data-live-search="true">
                    <option value="">All Event Types</option>
                    {% for event_type in unique_event_types %}
                    <option value="{{ event_type }}" {% if search_params.event_type == event_type %}selected{% endif %}>
                        {{ event_type }}
                    </option>
                    {% endfor %}
                </select>
            </div>
            
            <!-- Date Range -->
            <div class="col-md-6">
                <label class="form-label">Date Range</label>
                <div class="row g-2">
                    <div class="col">
                        <input type="date" class="form-control" name="date_from" value="{{ search_params.date_from }}" placeholder="From">
                    </div>
                    <div class="col">
                        <input type="date" class="form-control" name="date_to" value="{{ search_params.date_to }}" placeholder="To">
                    </div>
                </div>
            </div>
            
            <!-- Items Per Page -->
            <div class="col-md-3">
                <label class="form-label">Items Per Page</label>
                <select class="form-select" name="per_page" onchange="this.form.submit()">
                    {% for option in per_page_options %}
                    <option value="{{ option }}" {% if search_params.per_page == option %}selected{% endif %}>
                        {{ option }} per page
                    </option>
                    {% endfor %}
                </select>
            </div>
            
            <!-- Action Buttons -->
            <div class="col-md-3 d-flex align-items-end flex-wrap gap-2">
                <button type="submit" class="btn btn-primary flex-grow-1">
                    <i class="fas fa-search me-2"></i>Search
                </button>
                <a href="{{ url_for('logs') }}" class="btn btn-outline-secondary flex-grow-1">
                    <i class="fas fa-times me-2"></i>Clear
                </a>
            </div>
        </div>
        
        <!-- Active Filters Display -->
        {% if search_params.search_query or search_params.severity != 'all' or search_params.source or search_params.source_ip or search_params.user or search_params.event_type or search_params.date_from or search_params.date_to %}
        <div class="mt-3 pt-3 border-top">
            <small class="text-muted me-2">Active Filters:</small>
            {% if search_params.search_query %}
            <span class="filter-tag">Search: "{{ search_params.search_query }}"</span>
            {% endif %}
            {% if search_params.severity != 'all' %}
            <span class="filter-tag">Severity: {{ search_params.severity|upper }}</span>
            {% endif %}
            {% if search_params.source %}
            <span class="filter-tag">Source: {{ search_params.source }}</span>
            {% endif %}
            {% if search_params.source_ip %}
            <span class="filter-tag">IP: {{ search_params.source_ip }}</span>
            {% endif %}
            {% if search_params.user %}
            <span class="filter-tag">User: {{ search_params.user }}</span>
            {% endif %}
            {% if search_params.event_type %}
            <span class="filter-tag">Event: {{ search_params.event_type }}</span>
            {% endif %}
            {% if search_params.date_from %}
            <span class="filter-tag">From: {{ search_params.date_from }}</span>
            {% endif %}
            {% if search_params.date_to %}
            <span class="filter-tag">To: {{ search_params.date_to }}</span>
            {% endif %}
        </div>
        {% endif %}
    </form>
</div>

<!-- Bulk Actions & Export -->
<div class="table-container mb-3">
    <div class="logs-toolbar justify-content-between align-items-center">
        <div>
            <div class="form-check">
                <input class="form-check-input" type="checkbox" id="selectAllCheckbox" onclick="toggleSelectAll(this)">
                <label class="form-check-label" for="selectAllCheckbox">
                    Select All (Page)
                </label>
            </div>
        </div>
        <div class="btn-group">
            <button class="btn btn-outline-secondary btn-sm dropdown-toggle" type="button" data-bs-toggle="dropdown">
                <i class="fas fa-tags me-1"></i>Bulk Tag
            </button>
            <ul class="dropdown-menu">
                <li><a class="dropdown-item" href="#" onclick="bulkAddTag('suspicious')">Tag as Suspicious</a></li>
                <li><a class="dropdown-item" href="#" onclick="bulkAddTag('reviewed')">Tag as Reviewed</a></li>
                <li><a class="dropdown-item" href="#" onclick="bulkAddTag('false_positive')">Tag as False Positive</a></li>
                <li><hr class="dropdown-divider"></li>
                <li><input class="form-control form-control-sm m-2" type="text" id="customTagInput" placeholder="Custom tag..."></li>
                <li><button class="btn btn-sm btn-primary m-2" onclick="bulkAddCustomTag()">Apply Custom Tag</button></li>
            </ul>
            
            <div class="dropdown ms-2">
                <button class="btn btn-outline-primary btn-sm dropdown-toggle" type="button" data-bs-toggle="dropdown">
                    <i class="fas fa-download me-1"></i>Export
                </button>
                <ul class="dropdown-menu export-dropdown">
                    <li><a class="dropdown-item" href="#" onclick="exportLogs('csv')"><i class="fas fa-file-csv me-2"></i>Export as CSV</a></li>
                    <li><a class="dropdown-item" href="#" onclick="exportLogs('json')"><i class="fas fa-file-code me-2"></i>Export as JSON</a></li>
                    <li><a class="dropdown-item" href="#" onclick="exportLogs('pdf')"><i class="fas fa-file-pdf me-2"></i>Export as PDF</a></li>
                    <li><hr class="dropdown-divider"></li>
                    <li><a class="dropdown-item" href="#" onclick="exportSelectedLogs('csv')"><i class="fas fa-filter me-2"></i>Export Selected Only (CSV)</a></li>
                </ul>
            </div>
            
            <button class="btn btn-outline-danger btn-sm ms-2" onclick="deleteSelectedLogs()">
                <i class="fas fa-trash me-1"></i>Delete Selected
            </button>
        </div>
    </div>
</div>

<!-- Logs Table -->
<div class="table-container table-fixed-header">
    <div class="table-responsive" style="max-height: 600px;">
        <table class="table table-hover">
            <thead>
                <tr>
                    <th class="bulk-select-column">
                        <input type="checkbox" class="form-check-input" id="tableSelectAll" onclick="toggleTableSelectAll(this)">
                    </th>
                    <th>Time</th>
                    <th>Source</th>
                    <th>Severity</th>
                    <th>Message</th>
                    <th>IP Address</th>
                    <th>User</th>
                    <th>TTP</th>
                    <th>Tags</th>
                    <th>Actions</th>
                </tr>
            </thead>
            <tbody>
                {% for log in logs %}
                <tr class="log-row {% if log.severity == 'CRITICAL' %}table-danger{% elif log.severity == 'HIGH' %}table-warning{% endif %}" 
                    data-log-id="{{ log.id }}">
                    <td>
                        <input type="checkbox" class="form-check-input log-checkbox" value="{{ log.id }}">
                    </td>
                    <td>
                        <small class="text-muted">{{ log.display_time|default(log.timestamp) }}</small>
                    </td>
                    <td>
                        <small>{{ log.source_name }}</small>
                    </td>
                    <td>
                        <span class="severity-badge severity-{{ log.severity|lower }}">
                            {{ log.severity }}
                        </span>
                    </td>
                    <td>
                        <div class="log-message" style="max-width: 300px;" 
                             title="{{ log.message|escape if log.message else '' }}">
                            <small>{{ log.short_message|default(log.message) }}</small>
                        </div>
                    </td>
                    <td>
                        {% if log.source_ip %}
                        <code class="small">{{ log.source_ip }}</code>
                        {% if log.dest_ip %}
                        <br><small class="text-muted">→ {{ log.dest_ip }}</small>
                        {% endif %}
                        {% else %}
                        <span class="text-muted">N/A</span>
                        {% endif %}
                    </td>
                    <td>
                        <small>{{ log.user or 'N/A' }}</small>
                    </td>
                    <td>
                        {% if log.ttp_match %}
                        <span class="badge bg-danger" title="{{ log.ttp_match }}">
                            {{ log.ttp_match|safetruncate(20) }}
                        </span>
                        {% else %}
                        <span class="text-muted">-</span>
                        {% endif %}
                        {% if log.tactic %}
                        <div class="mt-1" style="line-height:1.2">
                            {% if log.technique_id %}<code class="small">{{ log.technique_id }}</code><br>{% endif %}
                            <span class="badge bg-dark" style="font-size:0.7rem;" title="MITRE ATT&amp;CK tactic">{{ log.tactic }}</span>
                            {% if log.kill_chain %}<br><small class="text-muted" title="Cyber Kill Chain stage">{{ log.kill_chain }}</small>{% endif %}
                        </div>
                        {% endif %}
                    </td>
                    <td>
                        {% if log.tags_list %}
                        <div class="d-flex flex-wrap gap-1">
                            {% for tag in log.tags_list[:3] %}
                            <span class="badge bg-info" style="font-size: 0.7rem;">{{ tag }}</span>
                            {% endfor %}
                            {% if log.tags_list|length > 3 %}
                            <span class="badge bg-secondary" style="font-size: 0.7rem;">+{{ log.tags_list|length - 3 }}</span>
                            {% endif %}
                        </div>
                        {% else %}
                        <span class="text-muted">-</span>
                        {% endif %}
                    </td>
                    <td>
                        <div class="btn-group btn-group-sm" role="group">
                            <button type="button" class="btn btn-outline-info" onclick="viewLogDetails({{ log.id }}, event)" 
                                    title="View Details">
                                <i class="fas fa-eye"></i>
                            </button>
                            <button type="button" class="btn btn-outline-secondary" onclick="copyLogToClipboard({{ log.id }})" 
                                    title="Copy to Clipboard">
                                <i class="fas fa-copy"></i>
                            </button>
                            <button type="button" class="btn btn-outline-danger" onclick="deleteLog({{ log.id }})" 
                                    title="Delete Log">
                                <i class="fas fa-trash"></i>
                            </button>
                        </div>
                    </td>
                </tr>
                {% else %}
                <tr>
                    <td colspan="10" class="text-center py-5">
                        <div class="text-muted">
                            <i class="fas fa-inbox fa-3x mb-3 d-block text-secondary"></i>
                            <strong>No logs found</strong>
                            {% if search_params.search_query or search_params.severity != 'all' or search_params.source or search_params.source_ip %}
                            <p class="mt-2">Try adjusting your search filters</p>
                            {% else %}
                            <p class="mt-2">Upload some logs to get started</p>
                            <a href="{{ url_for('upload') }}" class="btn btn-sm btn-primary mt-2">
                                <i class="fas fa-upload me-1"></i>Upload Logs
                            </a>
                            {% endif %}
                        </div>
                    </td>
                </tr>
                {% endfor %}
            </tbody>
        </table>
    </div>
</div>

<!-- Pagination -->
{% if total_pages > 1 %}
<nav aria-label="Page navigation" class="mt-4">
    <ul class="pagination justify-content-center">
        <li class="page-item {% if current_page == 1 %}disabled{% endif %}">
            <a class="page-link" href="{{ url_for('logs', page=current_page-1, **request.args) if current_page > 1 else '#' }}">
                <i class="fas fa-chevron-left"></i>
            </a>
        </li>
        
        {% for page_num in range(1, total_pages+1) %}
            {% if page_num >= current_page-2 and page_num <= current_page+2 %}
            <li class="page-item {% if page_num == current_page %}active{% endif %}">
                <a class="page-link" href="{{ url_for('logs', page=page_num, **request.args) }}">
                    {{ page_num }}
                </a>
            </li>
            {% elif page_num == 1 or page_num == total_pages %}
            <li class="page-item {% if page_num == current_page %}active{% endif %}">
                <a class="page-link" href="{{ url_for('logs', page=page_num, **request.args) }}">
                    {{ page_num }}
                </a>
            </li>
            {% elif page_num == current_page-3 or page_num == current_page+3 %}
            <li class="page-item disabled">
                <span class="page-link">...</span>
            </li>
            {% endif %}
        {% endfor %}
        
        <li class="page-item {% if current_page == total_pages %}disabled{% endif %}">
            <a class="page-link" href="{{ url_for('logs', page=current_page+1, **request.args) if current_page < total_pages else '#' }}">
                <i class="fas fa-chevron-right"></i>
            </a>
        </li>
    </ul>
    <div class="text-center text-muted mt-2">
        <small>Page {{ current_page }} of {{ total_pages }} • {{ total }} total records</small>
    </div>
</nav>
{% endif %}

<!-- Log Details Modal -->
<div class="modal fade" id="logDetailsModal" tabindex="-1" aria-hidden="true">
    <div class="modal-dialog modal-xl">
        <div class="modal-content">
            <div class="modal-header">
                <h5 class="modal-title">Log Entry Details</h5>
                <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
            </div>
            <div class="modal-body" id="logDetailsContent">
                <!-- Content will be loaded dynamically -->
                <div class="text-center py-4">
                    <div class="spinner-border" role="status">
                        <span class="visually-hidden">Loading...</span>
                    </div>
                </div>
            </div>
            <div class="modal-footer">
                <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">Close</button>
                <button type="button" class="btn btn-primary" onclick="copyModalContent()">
                    <i class="fas fa-copy me-1"></i>Copy to Clipboard
                </button>
            </div>
        </div>
    </div>
</div>

<script>
// Bulk selection functions
function toggleSelectAll(checkbox) {
    const checkboxes = document.querySelectorAll('.log-checkbox');
    checkboxes.forEach(cb => cb.checked = checkbox.checked);
}

function toggleTableSelectAll(checkbox) {
    const checkboxes = document.querySelectorAll('.log-checkbox');
    checkboxes.forEach(cb => cb.checked = checkbox.checked);
}

function getSelectedLogIds() {
    const checkboxes = document.querySelectorAll('.log-checkbox:checked');
    return Array.from(checkboxes).map(cb => cb.value);
}

// Log details viewing
function viewLogDetails(logId, event) {
    if (event) event.stopPropagation();
    
    const modal = new bootstrap.Modal(document.getElementById('logDetailsModal'));
    const contentDiv = document.getElementById('logDetailsContent');
    
    // Show loading
    contentDiv.innerHTML = `
        <div class="text-center py-4">
            <div class="spinner-border" role="status">
                <span class="visually-hidden">Loading...</span>
            </div>
        </div>
    `;
    
    modal.show();
    
    // Fetch log details
    fetch(`/api/logs/${logId}`)
        .then(response => response.json())
        .then(data => {
            if (data.error) {
                contentDiv.innerHTML = `
                    <div class="alert alert-danger">
                        <i class="fas fa-exclamation-triangle me-2"></i>
                        ${data.error}
                    </div>
                `;
                return;
            }
            
            // Format the log details
            let detailsHtml = `
                <div class="row">
                    <div class="col-md-6">
                        <table class="table table-sm">
                            <tr><th>ID</th><td>${data.id}</td></tr>
                            <tr><th>Timestamp</th><td>${data.timestamp}</td></tr>
                            <tr><th>Source</th><td>${escapeHtml(data.source_name || '')}</td></tr>
                            <tr><th>Severity</th><td><span class="severity-badge severity-${escapeHtml(String(data.severity).toLowerCase())}">${escapeHtml(data.severity)}</span></td></tr>
                            <tr><th>Event Type</th><td>${escapeHtml(data.event_type || 'N/A')}</td></tr>
                            <tr><th>Host</th><td>${escapeHtml(data.host || 'N/A')}</td></tr>
                        </table>
                    </div>
                    <div class="col-md-6">
                        <table class="table table-sm">
                            <tr><th>Source IP</th><td>${escapeHtml(data.source_ip || 'N/A')}</td></tr>
                            <tr><th>Destination IP</th><td>${escapeHtml(data.dest_ip || 'N/A')}</td></tr>
                            <tr><th>User</th><td>${escapeHtml(data.user || 'N/A')}</td></tr>
                            <tr><th>Port</th><td>${escapeHtml(data.port || 'N/A')}</td></tr>
                            <tr><th>Protocol</th><td>${escapeHtml(data.protocol || 'N/A')}</td></tr>
                        </table>
                    </div>
                </div>
                
                <div class="mt-3">
                    <h6>Message</h6>
                    <div class="card card-body bg-light">
                        <pre style="white-space: pre-wrap; word-break: break-word;">${escapeHtml(data.message || '')}</pre>
                    </div>
                </div>
                
                <div class="row mt-3">
                    <div class="col-md-6">
                        <h6>Tags</h6>
                        <div class="d-flex flex-wrap gap-1">
                            ${data.tags_list && data.tags_list.length > 0 
                                ? data.tags_list.map(tag => `<span class="badge bg-info">${escapeHtml(tag)}</span>`).join('')
                                : '<span class="text-muted">No tags</span>'}
                        </div>
                    </div>
                    <div class="col-md-6">
                        <h6>TTP Match</h6>
                        ${data.ttp_match 
                            ? `<span class="badge bg-danger">${escapeHtml(data.ttp_match)}</span>`
                            : '<span class="text-muted">No TTP match</span>'}
                        ${data.tactic
                            ? `<div class="mt-2"><div><small class="text-muted">Technique</small> <code>${escapeHtml(data.technique_id || '-')}</code></div>
                               <div><small class="text-muted">ATT&amp;CK tactic</small> <span class="badge bg-dark">${escapeHtml(data.tactic)}</span></div>
                               <div><small class="text-muted">Kill chain</small> ${escapeHtml(data.kill_chain || '-')}</div></div>`
                            : ''}
                    </div>
                </div>

                <div class="mt-3">
                    <h6>Raw Log</h6>
                    <div class="card card-body bg-dark text-light">
                        <pre style="white-space: pre-wrap; word-break: break-word; font-size: 0.8rem;">${escapeHtml(data.raw_log || '')}</pre>
                    </div>
                </div>
            `;
            
            // Add related logs section if available
            if (data.related_logs && data.related_logs.length > 0) {
                detailsHtml += `
                    <div class="mt-4">
                        <h6>Related Logs (Same IP, ±1 hour)</h6>
                        <div class="table-responsive">
                            <table class="table table-sm">
                                <thead>
                                    <tr>
                                        <th>Time</th>
                                        <th>Severity</th>
                                        <th>Message</th>
                                        <th>TTP</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    ${data.related_logs.map(log => `
                                        <tr>
                                            <td><small>${log.timestamp}</small></td>
                                            <td><span class="severity-badge severity-${log.severity.toLowerCase()}">${log.severity}</span></td>
                                            <td><small>${escapeHtml(log.message?.substring(0, 100) || '')}${log.message?.length > 100 ? '...' : ''}</small></td>
                                            <td>${log.ttp_match ? `<span class="badge bg-danger">${escapeHtml(log.ttp_match.substring(0, 20))}</span>` : '-'}</td>
                                        </tr>
                                    `).join('')}
                                </tbody>
                            </table>
                        </div>
                    </div>
                `;
            }
            
            contentDiv.innerHTML = detailsHtml;
        })
        .catch(error => {
            contentDiv.innerHTML = `
                <div class="alert alert-danger">
                    <i class="fas fa-exclamation-triangle me-2"></i>
                    Error loading log details: ${error.message}
                </div>
            `;
        });
}

// Copy functions
function copyLogToClipboard(logId) {
    fetch(`/api/logs/${logId}`)
        .then(response => response.json())
        .then(data => {
            if (data.error) {
                alert('Error: ' + data.error);
                return;
            }
            
            const text = `Log ID: ${data.id}
Timestamp: ${data.timestamp}
Source: ${data.source_name}
Severity: ${data.severity}
Message: ${data.message}
Source IP: ${data.source_ip || 'N/A'}
Destination IP: ${data.dest_ip || 'N/A'}
User: ${data.user || 'N/A'}
TTP Match: ${data.ttp_match || 'N/A'}
Technique: ${data.technique_id || 'N/A'}
Tactic: ${data.tactic || 'N/A'}
Kill chain: ${data.kill_chain || 'N/A'}
Tags: ${data.tags_list ? data.tags_list.join(', ') : 'None'}`;
            
            navigator.clipboard.writeText(text).then(() => {
                showToast('✅ Log copied to clipboard!', 'success');
            });
        })
        .catch(error => {
            alert('Error: ' + error.message);
        });
}

function copyModalContent() {
    const content = document.getElementById('logDetailsContent').innerText;
    navigator.clipboard.writeText(content).then(() => {
        showToast('✅ Details copied to clipboard!', 'success');
    });
}

// Export functions
function exportLogs(format, selectedOnly = false) {
    const searchParams = {
        search_query: '{{ search_params.search_query }}',
        severity: '{{ search_params.severity }}',
        source: '{{ search_params.source }}',
        source_ip: '{{ search_params.source_ip }}',
        user: '{{ search_params.user }}',
        event_type: '{{ search_params.event_type }}',
        date_from: '{{ search_params.date_from }}',
        date_to: '{{ search_params.date_to }}'
    };

    const payload = {
        format: format,
        search_params: searchParams
    };

    if (selectedOnly) {
        const selectedIds = getSelectedLogIds();
        if (selectedIds.length === 0) {
            showToast('Please select logs to export', 'warning');
            return;
        }
        payload.log_ids = selectedIds;
    }
    
    fetch('/api/logs/export', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify(payload)
    })
    .then(async response => {
        if (!response.ok) {
            const err = await response.json().catch(() => ({}));
            throw new Error(err.error || 'Export failed');
        }
        return response.blob();
    })
    .then(blob => {
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `logs_export_${new Date().toISOString().split('T')[0]}.${format}`;
        document.body.appendChild(a);
        a.click();
        window.URL.revokeObjectURL(url);
        document.body.removeChild(a);
        showToast(`✅ Exported ${format.toUpperCase()} file`, 'success');
    })
    .catch(error => {
        showToast('❌ Export failed: ' + error.message, 'danger');
    });
}

function exportSelectedLogs(format = 'csv') {
    exportLogs(format, true);
}

// Bulk actions
function bulkAddTag(tag) {
    const selectedIds = getSelectedLogIds();
    if (selectedIds.length === 0) {
        showToast('Please select logs to tag', 'warning');
        return;
    }
    
    if (confirm(`Add "${tag}" tag to ${selectedIds.length} selected logs?`)) {
        fetch('/api/logs/bulk-actions', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                action: 'add_tags',
                log_ids: selectedIds,
                tags: tag
            })
        })
        .then(response => response.json())
        .then(data => {
            if (data.status === 'success' || data.success) {
                showToast(`✅ ${data.message || 'Tags updated'}`, 'success');
                setTimeout(() => softReload(), 1200);
            } else {
                showToast(`❌ ${data.error || 'Tagging failed'}`, 'danger');
            }
        })
        .catch(error => {
            showToast('❌ Error: ' + error.message, 'danger');
        });
    }
}

function bulkAddCustomTag() {
    const tag = document.getElementById('customTagInput').value.trim();
    if (!tag) {
        showToast('Please enter a tag', 'warning');
        return;
    }
    bulkAddTag(tag);
}

function deleteSelectedLogs() {
    const selectedIds = getSelectedLogIds();
    if (selectedIds.length === 0) {
        showToast('Please select logs to delete', 'warning');
        return;
    }
    
    if (confirm(`Permanently delete ${selectedIds.length} selected logs? This cannot be undone.`)) {
        fetch('/api/logs/bulk-actions', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                action: 'delete',
                log_ids: selectedIds
            })
        })
        .then(response => response.json())
        .then(data => {
            if (data.status === 'success' || data.success) {
                showToast(`✅ ${data.message || 'Logs deleted'}`, 'success');
                setTimeout(() => softReload(), 1200);
            } else {
                showToast(`❌ ${data.error || 'Delete failed'}`, 'danger');
            }
        })
        .catch(error => {
            showToast('❌ Error: ' + error.message, 'danger');
        });
    }
}

function deleteLog(logId) {
    if (confirm('Delete this log entry?')) {
        fetch('/api/logs/bulk-actions', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                action: 'delete',
                log_ids: [logId]
            })
        })
        .then(response => response.json())
        .then(data => {
            if (data.status === 'success' || data.success) {
                showToast('✅ Log deleted', 'success');
                setTimeout(() => softReload(), 1200);
            } else {
                showToast(`❌ ${data.error || 'Delete failed'}`, 'danger');
            }
        })
        .catch(error => {
            showToast('❌ Error: ' + error.message, 'danger');
        });
    }
}

// Utility functions
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

function showToast(message, type = 'info') {
    // Remove existing toasts
    document.querySelectorAll('.toast').forEach(toast => toast.remove());
    
    const toastHtml = `
        <div class="toast align-items-center text-white bg-${type} border-0" role="alert" aria-live="assertive" aria-atomic="true" style="position: fixed; top: 20px; right: 20px; z-index: 1050;">
            <div class="d-flex">
                <div class="toast-body">
                    ${message}
                </div>
                <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button>
            </div>
        </div>
    `;
    
    const toastContainer = document.createElement('div');
    toastContainer.innerHTML = toastHtml;
    document.body.appendChild(toastContainer.firstElementChild);
    
    const toast = new bootstrap.Toast(toastContainer.firstElementChild);
    toast.show();
    
    // Auto remove after 3 seconds
    setTimeout(() => {
        if (toastContainer.firstElementChild) {
            toastContainer.firstElementChild.remove();
        }
    }, 3000);
}

// Add row click functionality
document.addEventListener('DOMContentLoaded', function() {
    // Make rows clickable to view details
    document.addEventListener('click', function(e) {
        const row = e.target.closest ? e.target.closest('.log-row') : null;
        if (!row) return;
        // Don't trigger if clicking on checkbox, links or action buttons
        if (e.target.type === 'checkbox' || e.target.closest('button') || e.target.closest('a') || e.target.closest('.btn-group')) {
            return;
        }
        viewLogDetails(row.dataset.logId, e);
    });
    
    // Initialize Bootstrap select for better dropdowns
    if (typeof $ !== 'undefined') {
        $('select[data-live-search="true"]').selectpicker({
            liveSearch: true,
            size: 5
        });
    }
});
</script>
{% endblock %}

'''

PLAYBOOKS_TEMPLATE = '''
{% extends "base.html" %}
{% block title %}Playbooks{% endblock %}
{% block content %}
<div class="d-flex justify-content-between align-items-center mb-4">
    <h2><i class="fas fa-book me-2"></i>Investigation Playbooks</h2>
    <div>
        <a href="{{ url_for('dashboard') }}" class="btn btn-outline-secondary">Back</a>
    </div>
    </div>
    <div class="table-container">
        <div class="table-responsive">
            <table class="table table-hover">
                <thead>
                    <tr>
                        <th>ID</th>
                        <th>Name</th>
                        <th>Category</th>
                        <th>Severity</th>
                        <th>MITRE</th>
                        <th>Actions</th>
                    </tr>
                </thead>
                <tbody>
                    {% for pb in playbooks %}
                    <tr>
                        <td><span class="badge bg-primary">{{ pb.id }}</span></td>
                        <td><strong>{{ pb.name }}</strong><br><small class="text-muted">{{ pb.description|safetruncate(80) }}</small></td>
                        <td>{{ pb.category }}</td>
                        <td><span class="severity-badge severity-{{ pb.severity|lower }}">{{ pb.severity }}</span></td>
                        <td><small>{{ pb.mitre|join(', ') }}</small></td>
                        <td>
                            <a href="{{ url_for('runbook', pb_id=pb.id) }}" class="btn btn-sm btn-outline-primary">
                                <i class="fas fa-clipboard-list me-1"></i>View Runbook
                            </a>
                        </td>
                    </tr>
                    {% endfor %}
                </tbody>
            </table>
        </div>
    </div>
{% endblock %}
'''

RUNBOOK_TEMPLATE = '''
{% extends "base.html" %}
{% block title %}Runbook {{ playbook.id }}{% endblock %}
{% block content %}
<div class="d-flex justify-content-between align-items-center mb-4">
    <h2><i class="fas fa-clipboard-list me-2"></i>{{ playbook.name }}</h2>
    <div>
        <a href="{{ url_for('playbooks') }}" class="btn btn-outline-secondary">Back to Playbooks</a>
    </div>
</div>

<div class="row g-4">
    <div class="col-lg-8">
        <div class="table-container">
            <h5><i class="fas fa-list-ol me-2"></i>Runbook Steps</h5>
            <ol class="mt-3">
                {% for step in runbook.steps %}
                <li class="mb-2">{{ step }}</li>
                {% endfor %}
            </ol>
        </div>
    </div>
    <div class="col-lg-4">
        <div class="table-container">
            <h5><i class="fas fa-info-circle me-2"></i>Playbook Details</h5>
            <ul class="list-group list-group-flush">
                <li class="list-group-item"><strong>ID:</strong> {{ playbook.id }}</li>
                <li class="list-group-item"><strong>Category:</strong> {{ playbook.category }}</li>
                <li class="list-group-item"><strong>Severity:</strong> {{ playbook.severity }}</li>
                <li class="list-group-item"><strong>MITRE:</strong> {{ playbook.mitre|join(', ') }}</li>
                <li class="list-group-item"><strong>Event Types:</strong> {{ playbook.event_types|join(', ') }}</li>
                <li class="list-group-item"><strong>Description:</strong> {{ playbook.description }}</li>
            </ul>
        </div>
    </div>
</div>
{% endblock %}
'''

ALERTS_TEMPLATE = '''
{% extends "base.html" %}
{% block title %}Security Alerts{% endblock %}
{% block content %}
<div class="d-flex justify-content-between align-items-center mb-4">
    <h2><i class="fas fa-bell me-2"></i>Security Alerts</h2>
    <div>
        <button class="btn btn-danger" onclick="markAllAsRead()">
            <i class="fas fa-check-double me-2"></i>Mark All as Read
        </button>
    </div>
</div>

<!-- Alerts Summary -->
<div class="row mb-4">
    <div class="col-md-3 mb-3">
        <div class="stat-card">
            <div class="d-flex justify-content-between align-items-center">
                <div>
                    <h6 class="text-muted mb-1">Total Alerts</h6>
                    <h2 class="stat-value text-primary">{{ alerts|length }}</h2>
                </div>
                <i class="fas fa-bell fa-3x text-primary"></i>
            </div>
            <small class="text-muted">All security alerts</small>
        </div>
    </div>
    
    <div class="col-md-3 mb-3">
        <div class="stat-card critical">
            <div class="d-flex justify-content-between align-items-center">
                <div>
                    <h6 class="text-muted mb-1">New Alerts</h6>
                    <h2 class="stat-value text-danger">{{ alerts|selectattr('status', 'equalto', 'new')|list|length }}</h2>
                </div>
                <i class="fas fa-exclamation-circle fa-3x text-danger"></i>
            </div>
            <small class="text-muted">Unresolved alerts</small>
        </div>
    </div>
    
    <div class="col-md-3 mb-3">
        <div class="stat-card high">
            <div class="d-flex justify-content-between align-items-center">
                <div>
                    <h6 class="text-muted mb-1">High Severity</h6>
                    <h2 class="stat-value text-warning">{{ alerts|selectattr('severity', 'equalto', 'HIGH')|list|length }}</h2>
                </div>
                <i class="fas fa-exclamation-triangle fa-3x text-warning"></i>
            </div>
            <small class="text-muted">High severity alerts</small>
        </div>
    </div>
    
    <div class="col-md-3 mb-3">
        <div class="stat-card success">
            <div class="d-flex justify-content-between align-items-center">
                <div>
                    <h6 class="text-muted mb-1">Resolved</h6>
                    <h2 class="stat-value text-success">{{ alerts|selectattr('status', 'equalto', 'resolved')|list|length }}</h2>
                </div>
                <i class="fas fa-check-circle fa-3x text-success"></i>
            </div>
            <small class="text-muted">Resolved alerts</small>
        </div>
    </div>
</div>

<!-- Alerts Table -->
<div class="table-container">
    <div class="table-responsive">
        <table class="table table-hover">
            <thead>
                <tr>
                    <th>Title</th>
                    <th>Severity</th>
                    <th>Status</th>
                    <th>Threat Type</th>
                    <th>TTP</th>
                    <th>Created</th>
                    <th>Actions</th>
                </tr>
            </thead>
            <tbody>
                {% for alert in alerts %}
                <tr class="{% if alert.status == 'new' %}table-warning{% endif %}">
                    <td>
                        <strong>{{ alert.title }}</strong><br>
                        <small class="text-muted">{{ alert.description|safetruncate(50) }}</small>
                    </td>
                    <td>
                        <span class="severity-badge severity-{{ alert.severity|lower }}">
                            {{ alert.severity }}
                        </span>
                    </td>
                    <td>
                        <span class="badge bg-{{ 'success' if alert.status == 'resolved' else 'warning' }}">
                            {{ alert.status|title }}
                        </span>
                    </td>
                    <td>
                        <small>{{ alert.threat_type or 'Unknown' }}</small>
                    </td>
                    <td>
                        {% if alert.ttp_match %}
                        <small class="text-danger">{{ alert.ttp_match|safetruncate(30) }}</small>
                        {% else %}
                        <span class="text-muted">-</span>
                        {% endif %}
                        {% if alert.tactic %}
                        <div class="mt-1" style="line-height:1.2">
                            {% if alert.technique_id %}<code class="small">{{ alert.technique_id }}</code><br>{% endif %}
                            <span class="badge bg-dark" style="font-size:0.7rem;" title="MITRE ATT&amp;CK tactic">{{ alert.tactic }}</span>
                            {% if alert.kill_chain %}<br><small class="text-muted" title="Cyber Kill Chain stage">{{ alert.kill_chain }}</small>{% endif %}
                        </div>
                        {% endif %}
                    </td>
                    <td>
                        <small>{{ alert.created_at }}</small>
                    </td>
                    <td>
                        <div class="btn-group btn-group-sm" role="group">
                            <button type="button" class="btn btn-sm btn-outline-info" onclick="viewAlert({{ alert.id }})" title="View Alert">
                                <i class="fas fa-eye"></i>
                            </button>
                            {% if alert.status != 'resolved' %}
                            <button type="button" class="btn btn-sm btn-outline-success" onclick="resolveAlert({{ alert.id }})" title="Mark as Resolved">
                                <i class="fas fa-check"></i>
                            </button>
                            {% endif %}
                            <button type="button" class="btn btn-sm btn-outline-danger" onclick="deleteAlert({{ alert.id }})" title="Delete Alert">
                                <i class="fas fa-trash"></i>
                            </button>
                        </div>
                    </td>
                </tr>
                {% else %}
                <tr>
                    <td colspan="7" class="text-center text-muted">
                        No alerts found
                    </td>
                </tr>
                {% endfor %}
            </tbody>
        </table>
    </div>
</div>

<!-- Alert Actions -->
<div class="row mt-4">
    <div class="col-12">
        <div class="table-container">
            <h5><i class="fas fa-cog me-2"></i>Alert Management</h5>
            <div class="row text-center">
                <div class="col-md-4 mb-3">
                    <button class="btn btn-outline-primary w-100" onclick="exportAlerts()">
                        <i class="fas fa-file-export fa-2x mb-2"></i><br>
                        Export Alerts
                    </button>
                </div>
                <div class="col-md-4 mb-3">
                    <button class="btn btn-outline-success w-100" onclick="refreshAlerts()">
                        <i class="fas fa-sync fa-2x mb-2"></i><br>
                        Refresh
                    </button>
                </div>
                <div class="col-md-4 mb-3">
                    <button class="btn btn-outline-danger w-100" onclick="clearResolvedAlerts()">
                        <i class="fas fa-trash-alt fa-2x mb-2"></i><br>
                        Clear Resolved
                    </button>
                </div>
            </div>
        </div>
    </div>
</div>

<script>
function viewAlert(alertId) {
    if (!alertId) {
        alert('❌ Error: Alert ID is missing');
        return;
    }
    fetch(`/api/alerts/${alertId}`)
        .then(response => {
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            return response.json();
        })
        .then(data => {
            if (data.error) {
                alert('❌ ' + data.error);
                return;
            }
            let alertDetails = `Alert Details\n\n` +
                `Title: ${data.title}\n` +
                `Severity: ${data.severity}\n` +
                `Status: ${data.status}\n` +
                `Type: ${data.threat_type || 'Unknown'}\n` +
                `TTP: ${data.ttp_match || 'Not specified'}\n` +
                `Technique: ${data.technique_id || 'Not specified'}\n` +
                `Tactic: ${data.tactic || 'Not specified'}\n` +
                `Kill chain: ${data.kill_chain || 'Not specified'}\n` +
                `Events: ${data.event_count || 'n/a'}\n` +
                `Created: ${data.created_at}\n\n` +
                `Description:\n${data.description}`;
            alert(alertDetails);
        })
        .catch(error => {
            alert('❌ Error loading alert details: ' + error.message);
        });
}

function resolveAlert(alertId) {
    if (!alertId) {
        alert('❌ Error: Alert ID is missing');
        return;
    }
    if (confirm('Mark this alert as resolved?')) {
        fetch(`/api/alerts/resolve/${alertId}`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            }
        })
        .then(response => {
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            return response.json();
        })
        .then(data => {
            if (data.success) {
                alert('✅ Alert marked as resolved successfully!');
                setTimeout(() => softReload(), 500);
            } else {
                alert('❌ Error: ' + (data.error || 'Unknown error'));
            }
        })
        .catch(error => {
            alert('❌ Error resolving alert: ' + error.message);
        });
    }
}

function deleteAlert(alertId) {
    if (!alertId) {
        alert('❌ Error: Alert ID is missing');
        return;
    }
    if (confirm('Are you sure you want to delete this alert? This action cannot be undone.')) {
        fetch(`/api/alerts/delete/${alertId}`, {
            method: 'DELETE',
            headers: {
                'Content-Type': 'application/json',
            }
        })
        .then(response => {
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            return response.json();
        })
        .then(data => {
            if (data.success) {
                alert('✅ Alert deleted successfully!');
                setTimeout(() => softReload(), 500);
            } else {
                alert('❌ Error: ' + (data.error || 'Unknown error'));
            }
        })
        .catch(error => {
            alert('❌ Error deleting alert: ' + error.message);
        });
    }
}

function markAllAsRead() {
    if (confirm('Mark all new alerts as read?')) {
        fetch('/api/alerts/mark-all-read', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            }
        })
        .then(response => {
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            return response.json();
        })
        .then(data => {
            if (data.success) {
                alert('✅ ' + data.message);
                setTimeout(() => softReload(), 500);
            } else {
                alert('❌ Error: ' + (data.error || 'Unknown error'));
            }
        })
        .catch(error => {
            alert('❌ Error: ' + error.message);
        });
    }
}

function exportAlerts() {
    const table = document.querySelector('table');
    if (!table) {
        alert('No alerts to export');
        return;
    }
    
    let csv = 'Title,Severity,Status,Threat Type,TTP,Created At\\n';
    
    document.querySelectorAll('table tbody tr').forEach(row => {
        const cells = row.querySelectorAll('td');
        if (cells.length >= 6) {
            const title = cells[0].textContent.split('\\n')[0].trim();
            const severity = cells[1].textContent.trim();
            const status = cells[2].textContent.trim();
            const threatType = cells[3].textContent.trim();
            const ttp = cells[4].textContent.trim();
            const created = cells[5].textContent.trim();
            
            csv += `"${title}","${severity}","${status}","${threatType}","${ttp}","${created}"\\n`;
        }
    });
    
    const blob = new Blob([csv], { type: 'text/csv' });
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `alerts_${new Date().toISOString().split('T')[0]}.csv`;
    document.body.appendChild(a);
    a.click();
    window.URL.revokeObjectURL(url);
    document.body.removeChild(a);
    
    alert('✅ Alerts exported successfully!');
}

function refreshAlerts() {
    window.location.reload();
}

function clearResolvedAlerts() {
    if (confirm('Delete all resolved alerts? This action cannot be undone.')) {
        let deleteCount = 0;
        const resolvedButtons = document.querySelectorAll('[onclick*="deleteAlert"]');
        const resolvedAlerts = [];
        
        // Find all resolved alerts
        document.querySelectorAll('table tbody tr').forEach(row => {
            const statusCell = row.querySelector('td:nth-child(3)');
            if (statusCell && statusCell.textContent.includes('Resolved')) {
                const firstCell = row.querySelector('td:first-child');
                const actionButtons = row.querySelectorAll('button');
                if (actionButtons.length > 0) {
                    const deleteBtn = Array.from(actionButtons).find(btn => btn.textContent.includes('fa-trash'));
                    if (deleteBtn) {
                        resolvedAlerts.push(deleteBtn);
                    }
                }
            }
        });
        
        if (resolvedAlerts.length === 0) {
            alert('No resolved alerts to delete');
            return;
        }
        
        // Delete all resolved alerts
        let completed = 0;
        resolvedAlerts.forEach(btn => {
            const alertId = btn.getAttribute('onclick').match(/\\d+/)[0];
            fetch(`/api/alerts/delete/${alertId}`, {
                method: 'DELETE',
                headers: {
                    'Content-Type': 'application/json',
                }
            })
            .then(response => response.json())
            .then(data => {
                completed++;
                if (completed === resolvedAlerts.length) {
                    alert(`✅ Deleted ${completed} resolved alerts`);
                    setTimeout(() => softReload(), 500);
                }
            })
            .catch(error => console.error('Error:', error));
        });
    }
}
</script>
{% endblock %}
'''

REPORTS_TEMPLATE = '''
{% extends "base.html" %}
{% block title %}Reports{% endblock %}
{% block content %}
<style>
    .rp { --gap: 16px; }
    .rp-head { display: flex; flex-wrap: wrap; align-items: flex-end; justify-content: space-between; gap: 14px; margin-bottom: 18px; }
    .rp-head h2 { margin: 0; }
    .rp-head p { margin: 4px 0 0; color: var(--text-muted); font-size: .92rem; }
    .rp-controls { display: flex; flex-wrap: wrap; gap: 10px; align-items: center; }
    .rp-seg { display: inline-flex; padding: 3px; gap: 2px; background: var(--surface-2); border: 1px solid var(--border); border-radius: 12px; }
    .rp-seg button { border: 0; background: transparent; color: var(--text-muted); font-weight: 600; font-size: .82rem; padding: 6px 13px; border-radius: 9px; transition: background var(--t), color var(--t); }
    .rp-seg button:hover { color: var(--text); }
    .rp-seg button.on { background: var(--brand-soft); color: var(--brand-strong); box-shadow: inset 0 0 0 1px var(--brand-line); }
    .rp-grid { display: grid; gap: var(--gap); margin-bottom: var(--gap); }
    .rp-kpis { grid-template-columns: repeat(3, minmax(0, 1fr)); }
    @media (min-width: 1400px) { .rp-kpis { grid-template-columns: repeat(6, minmax(0, 1fr)); } }
    @media (max-width: 767px) { .rp-kpis { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
    @media (max-width: 420px) { .rp-kpis { grid-template-columns: minmax(0, 1fr); } }
    .rp-split { grid-template-columns: minmax(0, 1.65fr) minmax(0, 1fr); }
    .rp-even { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    .rp-exec { grid-template-columns: 190px minmax(0, 1.4fr) minmax(0, 1fr); align-items: center; }
    @media (max-width: 1100px) { .rp-split, .rp-even { grid-template-columns: minmax(0, 1fr); } .rp-exec { grid-template-columns: 170px minmax(0, 1fr); } .rp-exec .rp-facts { grid-column: 1 / -1; } }
    @media (max-width: 575px) { .rp-exec { grid-template-columns: minmax(0, 1fr); justify-items: center; text-align: center; } .rp-seg button { padding: 6px 9px; } }
    .rp-card { background: var(--surface); border: 1px solid var(--border); border-radius: var(--radius); box-shadow: var(--shadow-sm); padding: 18px 20px; min-width: 0; }
    .rp-card h5 { display: flex; align-items: center; gap: 8px; margin: 0 0 4px; font-size: .98rem; font-weight: 650; }
    .rp-card h5 i { color: var(--text-dim); font-size: .85em; }
    .rp-sub { color: var(--text-muted); font-size: .8rem; margin: 0 0 12px; }
    .rp-kpi { position: relative; overflow: hidden; --a: var(--brand); }
    .rp-kpi::before { content: ''; position: absolute; left: 0; top: 14px; bottom: 14px; width: 3px; border-radius: 0 3px 3px 0; background: var(--a); }
    .rp-kpi.critical { --a: var(--critical); } .rp-kpi.high { --a: var(--high); } .rp-kpi.ok { --a: var(--low); } .rp-kpi.info { --a: var(--info); }
    .rp-kpi .lbl { color: var(--text-muted); font-size: .8rem; font-weight: 600; letter-spacing: .01em; }
    .rp-kpi .val { font-size: 2rem; font-weight: 700; letter-spacing: -.03em; line-height: 1.15; font-variant-numeric: tabular-nums; margin: 4px 0 6px; }
    .rp-kpi .val small { font-size: .9rem; color: var(--text-muted); font-weight: 600; letter-spacing: 0; margin-left: 3px; }
    .rp-kpi .foot { color: var(--text-muted); font-size: .78rem; min-height: 1.3em; }
    .rp-delta { display: inline-flex; align-items: center; gap: 4px; font-weight: 600; font-size: .76rem; padding: 1px 8px; border-radius: 999px; background: var(--surface-3); color: var(--text-muted); }
    .rp-delta.bad { background: rgba(var(--sev-critical-rgb), .13); color: var(--critical); }
    .rp-delta.good { background: rgba(var(--sev-low-rgb), .13); color: var(--low); }
    .rp-ring { position: relative; width: 168px; height: 168px; margin: 0 auto; }
    .rp-ring svg { width: 100%; height: 100%; transform: rotate(-90deg); }
    .rp-ring .bg { fill: none; stroke: var(--surface-3); stroke-width: 12; }
    .rp-ring .fg { fill: none; stroke: var(--rc, var(--brand)); stroke-width: 12; stroke-linecap: round; transition: stroke-dashoffset .9s var(--ease), stroke var(--t); }
    .rp-ring .mid { position: absolute; inset: 0; display: grid; place-content: center; text-align: center; }
    .rp-ring .score { font-size: 2.6rem; font-weight: 700; line-height: 1; letter-spacing: -.04em; font-variant-numeric: tabular-nums; }
    .rp-ring .band { margin-top: 4px; font-size: .78rem; font-weight: 700; text-transform: uppercase; letter-spacing: .08em; color: var(--rc, var(--text-muted)); }
    .rp-bullets { margin: 0; padding: 0; list-style: none; display: grid; gap: 9px; }
    .rp-bullets li { display: flex; gap: 10px; align-items: flex-start; font-size: .92rem; }
    .rp-bullets li i { margin-top: 4px; color: var(--brand); font-size: .7rem; }
    .rp-facts { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; }
    .rp-facts div { background: var(--surface-2); border: 1px solid var(--border-soft); border-radius: var(--radius-sm); padding: 10px 12px; }
    .rp-facts b { display: block; font-size: 1.2rem; font-variant-numeric: tabular-nums; }
    .rp-facts span { color: var(--text-muted); font-size: .75rem; }
    .rp-bars { display: grid; gap: 9px; }
    .rp-bar { display: grid; grid-template-columns: 74px minmax(0, 1fr) 64px; gap: 10px; align-items: center; font-size: .82rem; }
    .rp-bar .track { height: 8px; border-radius: 99px; background: var(--surface-3); overflow: hidden; }
    .rp-bar .fill { height: 100%; border-radius: 99px; background: var(--bc, var(--brand)); transition: width .8s var(--ease); }
    .rp-bar .n { text-align: right; font-variant-numeric: tabular-nums; color: var(--text-muted); }
    .rp-chain { display: flex; flex-wrap: wrap; gap: 6px; margin: 4px 0 2px; }
    .rp-step { flex: 1 1 105px; min-width: 0; padding: 8px 10px; border-radius: var(--radius-sm); border: 1px solid var(--border-soft); background: var(--surface-2); opacity: .65; }
    .rp-step.hit { opacity: 1; border-color: rgba(var(--sev-high-rgb), .45); background: rgba(var(--sev-high-rgb), .08); }
    .rp-step b { display: block; font-size: 1rem; font-variant-numeric: tabular-nums; }
    .rp-step span { font-size: .7rem; color: var(--text-muted); line-height: 1.2; display: block; }
    .rp-tbl { width: 100%; font-size: .86rem; }
    .rp-tbl th { color: var(--text-muted); font-weight: 600; font-size: .74rem; text-transform: none; padding: 6px 8px; border-bottom: 1px solid var(--border); white-space: nowrap; }
    .rp-tbl td { padding: 8px; border-bottom: 1px solid var(--border-soft); vertical-align: middle; }
    .rp-tbl tr:last-child td { border-bottom: 0; }
    .rp-tbl .num { text-align: right; font-variant-numeric: tabular-nums; }
    .rp-tbl .mono { font-family: var(--font-mono); font-size: .8rem; }
    .rp-tbl a { color: var(--brand-strong); text-decoration: none; }
    .rp-tbl a:hover { text-decoration: underline; }
    .rp-scroll { overflow-x: auto; }
    .rp-empty { color: var(--text-muted); text-align: center; padding: 22px 8px; font-size: .88rem; }
    .rp-recs { list-style: none; margin: 0; padding: 0; display: grid; gap: 8px; }
    .rp-recs li { display: grid; grid-template-columns: 34px minmax(0, 1fr) auto; gap: 10px; align-items: center; padding: 10px 12px; border: 1px solid var(--border-soft); border-radius: var(--radius-sm); background: var(--surface-2); font-size: .88rem; }
    .rp-pri { font-weight: 700; font-size: .72rem; text-align: center; padding: 3px 0; border-radius: 6px; }
    .rp-pri.P1 { background: rgba(var(--sev-critical-rgb), .16); color: var(--critical); }
    .rp-pri.P2 { background: rgba(var(--sev-high-rgb), .16); color: var(--high); }
    .rp-pri.P3 { background: rgba(var(--info-rgb), .16); color: var(--info); }
    .rp-exports { display: grid; grid-template-columns: repeat(auto-fit, minmax(230px, 1fr)); gap: 10px; }
    .rp-exp { display: flex; gap: 12px; align-items: flex-start; padding: 12px 14px; border: 1px solid var(--border); border-radius: var(--radius-sm); background: var(--surface-2); color: var(--text); text-decoration: none; text-align: left; width: 100%; transition: border-color var(--t), transform var(--t), background var(--t); }
    .rp-exp:hover { border-color: var(--brand-line); background: var(--brand-soft); transform: translateY(-1px); color: var(--text); }
    .rp-exp i { margin-top: 2px; color: var(--brand); width: 18px; text-align: center; }
    .rp-exp b { display: block; font-size: .88rem; }
    .rp-exp span { font-size: .76rem; color: var(--text-muted); }
    .rp-assure { display: flex; flex-wrap: wrap; gap: 8px 22px; font-size: .84rem; color: var(--text-muted); }
    .rp-assure b { color: var(--text); }
    .rp-ok { color: var(--low); } .rp-warn { color: var(--critical); }
    .rp-skel { height: 118px; border-radius: var(--radius); background: linear-gradient(90deg, var(--surface-2), var(--surface-3), var(--surface-2)); background-size: 200% 100%; animation: shimmer 1.4s linear infinite; }
    .rp-plot { width: 100%; height: 290px; }
    .rp-plot.tall { height: 380px; }
    @media print {
        .rp-controls, .rp-noprint { display: none !important; }
        .rp-card { break-inside: avoid; box-shadow: none; }
        .rp-ring .fg { transition: none; }
    }
</style>

<div class="rp" id="rp" data-range="{{ default_range }}">
    <div class="rp-head">
        <div>
            <h2><i class="fas fa-file-shield me-2"></i>Security reports</h2>
            <p id="rpWindow">Building report...</p>
        </div>
        <div class="rp-controls">
            <div class="rp-seg" id="rpRange" role="group" aria-label="Reporting window">
                {% for r in ranges %}<button type="button" data-range="{{ r }}">{{ {'24h': '24 hours', '7d': '7 days', '30d': '30 days', '90d': '90 days', 'all': 'All data'}[r] }}</button>{% endfor %}
            </div>
            <button type="button" class="btn btn-outline-secondary btn-sm" id="rpRefresh" title="Rebuild the report"><i class="fas fa-rotate"></i></button>
            <button type="button" class="btn btn-primary btn-sm" onclick="window.print()"><i class="fas fa-print me-2"></i>Print / save PDF</button>
        </div>
    </div>

    <div id="rpBody"><div class="rp-skel mb-3"></div><div class="rp-skel mb-3"></div><div class="rp-skel"></div></div>
</div>

<script>
(function () {
    var root = document.getElementById('rp');
    var body = document.getElementById('rpBody');
    var KEY = 'la-report-range';
    var VALID = ['24h', '7d', '30d', '90d', 'all'];
    var range = root.getAttribute('data-range');
    try { range = localStorage.getItem(KEY) || range; } catch (e) {}
    if (VALID.indexOf(range) < 0) range = '7d';
    var last = null, lastJson = '', busy = false;

    function esc(s) {
        return String(s === null || s === undefined ? '' : s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
    }
    function num(x) { return Number(x || 0).toLocaleString(); }
    function when(s) { return s ? esc(String(s).replace('T', ' ').slice(0, 16)) : '-'; }
    function sev(s) { s = String(s || 'info').toLowerCase(); return '<span class="badge severity-' + esc(s) + '">' + esc(s.toUpperCase()) + '</span>'; }
    function delta(v, badWhenUp) {
        if (v === null || v === undefined) return '<span class="rp-delta">no prior period</span>';
        var cls = v === 0 || badWhenUp === null ? '' : ((v > 0) === badWhenUp ? 'bad' : 'good');
        var icon = v === 0 ? 'minus' : (v > 0 ? 'arrow-up' : 'arrow-down');
        return '<span class="rp-delta ' + cls + '"><i class="fas fa-' + icon + '"></i> ' + Math.abs(v) + '% vs previous</span>';
    }
    function kpi(cls, icon, label, value, unit, foot) {
        return '<div class="rp-card rp-kpi ' + cls + '"><div class="lbl"><i class="fas fa-' + icon + ' me-2"></i>' + label + '</div>' +
            '<div class="val">' + value + (unit ? '<small>' + unit + '</small>' : '') + '</div><div class="foot">' + foot + '</div></div>';
    }
    function bar(label, n, max, color) {
        var pct = max > 0 ? Math.max(n > 0 ? 2 : 0, Math.round(n * 100 / max)) : 0;
        return '<div class="rp-bar"><span>' + esc(label) + '</span><div class="track"><div class="fill" style="width:' + pct + '%;--bc:' + color + '"></div></div><span class="n">' + num(n) + '</span></div>';
    }
    function table(head, rows, empty) {
        if (!rows.length) return '<div class="rp-empty">' + empty + '</div>';
        return '<div class="rp-scroll"><table class="rp-tbl"><thead><tr>' + head.map(function (h) { return '<th class="' + (h[1] || '') + '">' + h[0] + '</th>'; }).join('') +
            '</tr></thead><tbody>' + rows.join('') + '</tbody></table></div>';
    }

    function render(d) {
        var win = document.getElementById('rpWindow');
        if (d.empty) {
            win.textContent = 'No data yet';
            body.innerHTML = '<div class="rp-card rp-empty"><i class="fas fa-inbox fa-2x mb-3 d-block"></i>No events are stored yet. <a href="/upload">Upload logs</a> or point the watcher at a folder, then come back.</div>';
            return;
        }
        var k = d.kpis, p = Theme.palette();
        win.innerHTML = esc(d.window.start) + ' to ' + esc(d.window.end) + ' &middot; window ends at the newest stored event &middot; built ' + esc(d.generated_at);
        var rc = { Low: 'var(--low)', Guarded: 'var(--medium)', Elevated: 'var(--high)', Severe: 'var(--critical)' }[d.risk.band];
        var C = 2 * Math.PI * 70, off = C * (1 - d.risk.score / 100);
        var maxSev = Math.max.apply(null, Object.keys(d.severity).map(function (s) { return d.severity[s]; }).concat([1]));
        var sevColor = { CRITICAL: 'var(--critical)', HIGH: 'var(--high)', MEDIUM: 'var(--medium)', LOW: 'var(--low)', INFO: 'var(--sev-info)' };
        var h = '';

        // ---- executive summary ----
        h += '<div class="rp-grid rp-exec rp-card" style="--rc:' + rc + '">' +
            '<div class="rp-ring"><svg viewBox="0 0 168 168"><circle class="bg" cx="84" cy="84" r="70"/><circle class="fg" cx="84" cy="84" r="70" stroke-dasharray="' + C.toFixed(1) + '" stroke-dashoffset="' + C.toFixed(1) + '" data-off="' + off.toFixed(1) + '"/></svg>' +
            '<div class="mid"><div class="score">' + d.risk.score + '</div><div class="band">' + esc(d.risk.band) + '</div></div></div>' +
            '<div><h5><i class="fas fa-clipboard-check"></i>Executive summary</h5><p class="rp-sub">Posture for the selected window, derived only from stored events, alerts and incidents.</p>' +
            '<ul class="rp-bullets">' + d.headline.map(function (t) { return '<li><i class="fas fa-circle"></i><span>' + esc(t) + '</span></li>'; }).join('') + '</ul></div>' +
            '<div class="rp-facts rp-noprint-fix">' +
            '<div><b>' + num(k.sources) + '</b><span>Log sources</span></div>' +
            '<div><b>' + num(k.unique_ips) + '</b><span>Distinct source IPs</span></div>' +
            '<div><b>' + k.tactics_observed + ' / ' + k.tactics_total + '</b><span>ATT&amp;CK tactics seen</span></div>' +
            '<div><b>' + (k.resolution_rate === null ? '-' : k.resolution_rate + '%') + '</b><span>Alerts resolved</span></div></div></div>';

        // ---- KPIs ----
        h += '<div class="rp-grid rp-kpis">' +
            kpi('', 'database', 'Events analysed', num(k.events), '', delta(k.events_delta, null)) +
            kpi('info', 'crosshairs', 'ATT&amp;CK detections', num(k.detections), '', delta(k.detections_delta, null)) +
            kpi('critical', 'fire', 'High + critical', num(k.high_critical), '', delta(k.high_critical_delta, true) + ' <span class="ms-1">' + num(k.critical) + ' critical</span>') +
            kpi('high', 'bell', 'Open alerts', num(k.alerts_open), '/ ' + num(k.alerts_total), k.alerts_resolved + ' resolved') +
            kpi('high', 'diagram-project', 'Open incidents', num(k.incidents_open), '/ ' + num(k.incidents_total), 'Correlated, multi-stage') +
            kpi('ok', 'stopwatch', 'Mean time to resolve', k.mttr_hours === null ? '-' : k.mttr_hours, k.mttr_hours === null ? '' : 'h', k.mttr_hours === null ? 'No resolved alerts yet' : 'Alert created to resolved') +
            '</div>';

        // ---- trend + severity ----
        h += '<div class="rp-grid rp-split">' +
            '<div class="rp-card"><h5><i class="fas fa-chart-column"></i>Event volume by ' + esc(d.trend.unit) + '</h5><p class="rp-sub">Stacked by severity. Critical and high are the work queue.</p><div id="rpTrend" class="rp-plot"></div></div>' +
            '<div class="rp-card"><h5><i class="fas fa-layer-group"></i>Severity mix</h5><p class="rp-sub">Share of events by severity.</p><div class="rp-bars">' +
            ['CRITICAL', 'HIGH', 'MEDIUM', 'LOW', 'INFO'].map(function (s) { return bar(s, d.severity[s], maxSev, sevColor[s]); }).join('') + '</div>' +
            '<h5 class="mt-4"><i class="fas fa-bell"></i>Alerts by severity</h5><p class="rp-sub">Still open / total created in the window.</p><div class="rp-bars">' +
            ['CRITICAL', 'HIGH', 'MEDIUM', 'LOW'].map(function (s) {
                var a = d.alert_severity[s], t = a.open + a.resolved;
                return '<div class="rp-bar"><span>' + s + '</span><div class="track"><div class="fill" style="width:' + (t ? Math.round(a.open * 100 / t) : 0) + '%;--bc:' + sevColor[s] + '"></div></div><span class="n">' + a.open + ' / ' + t + '</span></div>';
            }).join('') + '</div></div></div>';

        // ---- ATT&CK coverage ----
        h += '<div class="rp-grid rp-split">' +
            '<div class="rp-card"><h5><i class="fas fa-crosshairs"></i>MITRE ATT&amp;CK tactic activity</h5><p class="rp-sub">Events per tactic, in kill-chain order. A tactic with no bar has no observed events.</p><div id="rpTactics" class="rp-plot tall"></div></div>' +
            '<div class="rp-card"><h5><i class="fas fa-link"></i>Cyber kill chain</h5><p class="rp-sub">Stages with observed events are highlighted.</p><div class="rp-chain">' +
            d.kill_chain.map(function (s) { return '<div class="rp-step ' + (s.count ? 'hit' : '') + '"><b>' + num(s.count) + '</b><span>' + esc(s.name) + '</span></div>'; }).join('') + '</div>' +
            '<h5 class="mt-4"><i class="fas fa-bullseye"></i>Top techniques</h5>' +
            table([['Technique'], ['Tactic'], ['Events', 'num']], d.top_techniques.slice(0, 6).map(function (t) {
                return '<tr><td><a href="https://attack.mitre.org/techniques/' + esc(t.id) + '/" target="_blank" rel="noopener noreferrer" class="mono">' + esc(t.id) + '</a> ' + esc(t.name) + '</td><td>' + esc(t.tactics.join(', ')) + '</td><td class="num">' + num(t.count) + '</td></tr>';
            }), 'No ATT&amp;CK-mapped events in this window.') + '</div></div>';

        // ---- work queue ----
        h += '<div class="rp-grid rp-even">' +
            '<div class="rp-card"><h5><i class="fas fa-list-check"></i>Recommended actions</h5><p class="rp-sub">Generated from the numbers above, highest priority first.</p><ul class="rp-recs">' +
            d.recommendations.map(function (r) { return '<li><span class="rp-pri ' + esc(r.p) + '">' + esc(r.p) + '</span><span>' + esc(r.text) + '</span><a class="btn btn-sm btn-outline-secondary" href="' + esc(r.href) + '">Open</a></li>'; }).join('') + '</ul></div>' +
            '<div class="rp-card"><h5><i class="fas fa-diagram-project"></i>Open incidents</h5><p class="rp-sub">Correlated multi-stage activity that is not yet resolved.</p>' +
            table([['Incident'], ['Severity'], ['Entity'], ['Events', 'num']], d.open_incidents.map(function (i) {
                return '<tr><td><a href="/incidents/' + Number(i.id) + '">' + esc(i.name) + '</a></td><td>' + sev(i.severity) + '</td><td class="mono">' + esc(i.entity) + '</td><td class="num">' + num(i.events) + '</td></tr>';
            }), 'No open incidents. Run correlation from the Incidents page if you expect some.') + '</div></div>';

        h += '<div class="rp-grid rp-even">' +
            '<div class="rp-card"><h5><i class="fas fa-bell"></i>Open alerts, most urgent first</h5><p class="rp-sub">Critical and high first, then oldest.</p>' +
            table([['Alert'], ['Severity'], ['Technique'], ['Created']], d.open_alerts.map(function (a) {
                return '<tr><td>' + esc(a.title) + '</td><td>' + sev(a.severity) + '</td><td class="mono">' + esc(a.technique || '-') + '</td><td>' + when(a.created_at) + '</td></tr>';
            }), 'No open alerts in this window.') + '</div>' +
            '<div class="rp-card"><h5><i class="fas fa-network-wired"></i>Top source IPs</h5><p class="rp-sub">Ranked by high and critical events.</p>' +
            table([['Source IP'], ['Events', 'num'], ['High+crit', 'num'], ['Last seen']], d.top_ips.map(function (r) {
                return '<tr><td class="mono">' + esc(r.ip) + '</td><td class="num">' + num(r.events) + '</td><td class="num">' + num(r.high_critical) + '</td><td>' + when(r.last_seen) + '</td></tr>';
            }), 'No source IPs recorded.') + '</div></div>';

        h += '<div class="rp-grid rp-even">' +
            '<div class="rp-card"><h5><i class="fas fa-server"></i>Most affected hosts</h5><p class="rp-sub">From the host or destination IP field.</p>' +
            table([['Host'], ['Events', 'num'], ['High+crit', 'num']], d.top_hosts.map(function (r) {
                return '<tr><td class="mono">' + esc(r.host) + '</td><td class="num">' + num(r.events) + '</td><td class="num">' + num(r.high_critical) + '</td></tr>';
            }), 'No host data in this window.') + '</div>' +
            '<div class="rp-card"><h5><i class="fas fa-plug"></i>Log sources</h5><p class="rp-sub">Where the evidence came from.</p>' +
            table([['Source'], ['Events', 'num'], ['High+crit', 'num']], d.top_sources.map(function (r) {
                return '<tr><td class="mono">' + esc(r.source) + '</td><td class="num">' + num(r.events) + '</td><td class="num">' + num(r.high_critical) + '</td></tr>';
            }), 'No sources.') + '</div></div>';

        // ---- exports + assurance ----
        var ig = d.integrity;
        h += '<div class="rp-card rp-grid rp-noprint" style="display:block"><h5><i class="fas fa-download"></i>Export</h5><p class="rp-sub">PDF and CSV exports cover all stored data. The JSON summary follows the selected window.</p><div class="rp-exports">' +
            '<a class="rp-exp" href="/reports?type=pdf"><i class="fas fa-file-pdf"></i><div><b>Detailed PDF report</b><span>Executive summary, severity and threat analysis. All data.</span></div></a>' +
            '<a class="rp-exp" href="/reports?type=csv"><i class="fas fa-file-csv"></i><div><b>All events (CSV)</b><span>Every stored event with IPs, user and TTP match.</span></div></a>' +
            '<a class="rp-exp" href="/api/export/full-report"><i class="fas fa-file-lines"></i><div><b>Full report (CSV)</b><span>Summary block plus the latest 1,000 events.</span></div></a>' +
            '<a class="rp-exp" href="/api/reports/summary?range=' + esc(d.range) + '&download=1"><i class="fas fa-code"></i><div><b>Window summary (JSON)</b><span>Everything on this page, machine-readable.</span></div></a>' +
            '</div></div>';

        h += '<div class="rp-card"><h5><i class="fas fa-shield-halved"></i>Data assurance</h5><div class="rp-assure">' +
            '<span>Stored events <b>' + num(ig.log_entries) + '</b></span>' +
            '<span>High/critical events <b>' + num(ig.high_critical_entries) + '</b></span>' +
            '<span>Without a linked alert <b class="' + (ig.alert_integrity_ok ? 'rp-ok' : 'rp-warn') + '">' + num(ig.high_critical_without_alert) + '</b></span>' +
            '<span>Alert integrity <b class="' + (ig.alert_integrity_ok ? 'rp-ok' : 'rp-warn') + '">' + (ig.alert_integrity_ok ? 'OK' : 'GAP') + '</b></span>' +
            '<span>Data range <b>' + when(d.data_first) + ' to ' + when(d.data_last) + '</b></span></div>' +
            '<details class="mt-3"><summary class="text-muted" style="cursor:pointer">How these numbers are calculated</summary><div class="mt-2 rp-sub">' +
            '<p>The window ends at the newest stored event and reaches back the chosen number of days. Change versus previous compares with the equal-length period before it.</p>' +
            '<p>Risk score is the sum of the points below, capped at 100. Bands: 0-24 Low, 25-49 Guarded, 50-74 Elevated, 75-100 Severe. Current points: <b>' + d.risk.points + '</b>.</p>' +
            '<div class="rp-scroll"><table class="rp-tbl"><tbody>' + d.risk_formula.map(function (f) { return '<tr><td>' + esc(f.label) + '</td><td class="num">+' + f.points + ' each</td></tr>'; }).join('') + '</tbody></table></div>' +
            '<p class="mt-2">Mean time to resolve averages (resolved time - created time) over alerts created in the window that are resolved. Alerts and incidents are counted by created or last-seen time.</p></div></details></div>';

        body.innerHTML = h;
        requestAnimationFrame(function () {
            var fg = body.querySelector('.rp-ring .fg');
            if (fg) fg.style.strokeDashoffset = fg.getAttribute('data-off');
        });
        drawCharts(d);
    }

    function drawCharts(d) {
        if (!d || d.empty || typeof Plotly === 'undefined') return;
        var p = Theme.palette();
        var tEl = document.getElementById('rpTrend'), aEl = document.getElementById('rpTactics');
        if (tEl) {
            var xs = d.trend.points.map(function (r) { return r.t; });
            Plotly.react(tEl, [
                { type: 'bar', name: 'Critical', x: xs, y: d.trend.points.map(function (r) { return r.critical; }), marker: { color: p.sev.CRITICAL } },
                { type: 'bar', name: 'High', x: xs, y: d.trend.points.map(function (r) { return r.high; }), marker: { color: p.sev.HIGH } },
                { type: 'bar', name: 'Other', x: xs, y: d.trend.points.map(function (r) { return r.other; }), marker: { color: Theme.alpha(p.brand, 0.55) } }
            ], {
                barmode: 'stack', height: 290, margin: { l: 46, r: 8, t: 8, b: 44 },
                xaxis: { type: 'category', tickangle: -30, automargin: true },
                yaxis: { title: { text: 'Events' }, automargin: true },
                legend: { orientation: 'h', y: 1.12, x: 0, traceorder: 'normal' }, bargap: 0.25
            });
        }
        if (aEl) {
            var tac = d.tactics;
            Plotly.react(aEl, [{
                type: 'bar', orientation: 'h',
                y: tac.map(function (t) { return t.name; }), x: tac.map(function (t) { return t.count; }),
                marker: { color: tac.map(function (t) { return t.count ? Theme.alpha(p.brand, 0.85) : p.border; }) },
                text: tac.map(function (t) { return t.count ? t.count.toLocaleString() : ''; }), textposition: 'outside', cliponaxis: false,
                hovertemplate: '%{y}: %{x:,} events<extra></extra>'
            }], {
                height: 380, margin: { l: 150, r: 40, t: 6, b: 30 }, bargap: 0.28,
                yaxis: { autorange: 'reversed', automargin: true }, xaxis: { rangemode: 'tozero' }
            });
        }
    }

    function load(force) {
        if (busy) return;
        busy = true;
        fetch('/api/reports/summary?range=' + encodeURIComponent(range), { credentials: 'same-origin', cache: 'no-store' })
            .then(function (r) { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); })
            .then(function (d) {
                var j = JSON.stringify(d, function (k, v) { return k === 'generated_at' ? undefined : v; });
                if (!force && j === lastJson) return;
                lastJson = j; last = d; render(d);
            })
            .catch(function () {
                if (!last) body.innerHTML = '<div class="rp-card rp-empty"><i class="fas fa-triangle-exclamation fa-2x mb-3 d-block"></i>The report could not be built. Check the server log, then press refresh.</div>';
            })
            .then(function () { busy = false; });
    }
    function paintRange() {
        document.querySelectorAll('#rpRange button').forEach(function (b) { b.classList.toggle('on', b.getAttribute('data-range') === range); });
    }
    document.getElementById('rpRange').addEventListener('click', function (e) {
        var b = e.target.closest('button[data-range]');
        if (!b) return;
        range = b.getAttribute('data-range');
        try { localStorage.setItem(KEY, range); } catch (err) {}
        paintRange(); load(true);
    });
    document.getElementById('rpRefresh').addEventListener('click', function () { load(true); });
    window.addEventListener('themechange', function () { if (last) drawCharts(last); });
    window.addEventListener('beforeprint', function () { if (last) drawCharts(last); });
    setInterval(function () { if (!document.hidden) load(false); }, 60000);
    paintRange(); load(true);
})();
</script>
{% endblock %}
'''

RULES_TEMPLATE = '''
{% extends "base.html" %}
{% block title %}Custom Rules{% endblock %}
{% block content %}
<div class="d-flex justify-content-between align-items-center mb-4 flex-wrap gap-2">
    <div>
        <h2 class="mb-1"><i class="fas fa-user-shield me-2"></i>Custom Detection Rules</h2>
        <small class="text-muted">Define your own signature, behavior, heuristic, and anomaly detection rules</small>
    </div>
    <span class="badge bg-primary fs-6"><i class="fas fa-shield-alt me-1"></i>{{ rules|length }} Rules</span>
</div>

<div class="row g-4">
    <div class="col-lg-5">
        <div class="rule-form-card h-100">
            <h5 class="mb-4"><i class="fas fa-plus-circle me-2"></i>Create New Rule</h5>
            <form method="POST" class="mt-3">
                <div class="mb-3">
                    <label class="form-label"><i class="fas fa-code me-1"></i>JSON Rule Definition</label>
                    <textarea name="json_rule" class="form-control font-monospace" rows="18" placeholder='Enter JSON rule definition...
Example:
{
  "name": "Suspicious PowerShell Execution",
  "description": "Detects PowerShell encoded commands",
  "rule_type": "signature",
  "field": "message",
  "pattern": "powershell.*(-enc|-encodedcommand)",
  "severity": "HIGH",
  "tags": ["powershell", "execution"],
  "enabled": true
}' required style="font-size: 0.9rem;"></textarea>
                    <small class="text-muted d-block mt-2">
                        <i class="fas fa-info-circle me-1"></i>
                        <strong>Required fields:</strong> name, pattern<br>
                        <strong>Optional fields:</strong> description, rule_type (signature|behavior|heuristic|anomaly), 
                        field (message|raw_log|source_ip|dest_ip|user|tags), 
                        severity (CRITICAL|HIGH|MEDIUM|LOW|INFO), 
                        tags (array or comma-separated string), enabled (boolean)
                    </small>
                </div>
                <button class="btn btn-light w-100 py-2" type="submit">
                    <i class="fas fa-save me-2"></i>Add Detection Rule
                </button>
            </form>
            <hr class="my-4">
            <div class="p-3 bg-light rounded">
                <h6 class="mb-2"><i class="fas fa-lightbulb me-1"></i>Quick Start Templates</h6>
                <div class="d-grid gap-2">
                    <button class="btn btn-sm btn-outline-secondary text-start" onclick="fillTemplate('powershell')">
                        <i class="fas fa-terminal me-1"></i>PowerShell Detection
                    </button>
                    <button class="btn btn-sm btn-outline-secondary text-start" onclick="fillTemplate('sql')">
                        <i class="fas fa-database me-1"></i>SQL Injection
                    </button>
                    <button class="btn btn-sm btn-outline-secondary text-start" onclick="fillTemplate('bruteforce')">
                        <i class="fas fa-user-lock me-1"></i>Brute Force Attack
                    </button>
                </div>
            </div>
        </div>
    </div>
    <div class="col-lg-7">
        <div class="table-container h-100">
            <h5 class="d-flex justify-content-between align-items-center mb-3">
                <span><i class="fas fa-list-ul me-2"></i>Active Detection Rules</span>
                <span class="badge bg-info">{{ rules|selectattr('enabled', 'equalto', True)|list|length }} Enabled</span>
            </h5>
            <div class="rules-table-wrapper">
                <div class="table-responsive">
                    <table class="table table-hover align-middle">
                        <thead class="table-light">
                            <tr>
                                <th style="width: 25%;">Name</th>
                                <th style="width: 10%;">Type</th>
                                <th style="width: 10%;">Field</th>
                                <th style="width: 10%;">Severity</th>
                                <th style="width: 25%;">Pattern</th>
                                <th style="width: 10%;">Tags</th>
                                <th style="width: 10%;">Status</th>
                            </tr>
                        </thead>
                        <tbody>
                            {% if rules %}
                                {% for rule in rules %}
                                <tr class="{% if not rule.enabled %}table-secondary{% endif %}">
                                    <td>
                                        <strong class="d-block">{{ rule.name }}</strong>
                                        {% if rule.description %}
                                        <small class="text-muted">{{ rule.description|safetruncate(50) }}</small>
                                        {% endif %}
                                    </td>
                                    <td>
                                        <span class="badge bg-secondary text-uppercase" style="font-size: 0.7rem;">
                                            {{ rule.rule_type[:4] }}
                                        </span>
                                    </td>
                                    <td><small>{{ rule.field }}</small></td>
                                    <td>
                                        <span class="badge {% if rule.severity in ['CRITICAL','HIGH'] %}bg-danger{% elif rule.severity=='MEDIUM' %}bg-warning{% else %}bg-info{% endif %}">
                                            {{ rule.severity }}
                                        </span>
                                    </td>
                                    <td>
                                        <code class="small" style="font-size: 0.75rem; word-break: break-all;">
                                            {{ rule.pattern|safetruncate(35) }}
                                        </code>
                                    </td>
                                    <td>
                                        {% if rule.tags %}
                                            <small class="text-muted">{{ rule.tags|join(', ')|safetruncate(15) }}</small>
                                        {% else %}
                                            <small class="text-muted">-</small>
                                        {% endif %}
                                    </td>
                                    <td>
                                        {% if rule.enabled %}
                                            <span class="badge bg-success"><i class="fas fa-check-circle me-1"></i>Active</span>
                                        {% else %}
                                            <span class="badge bg-secondary"><i class="fas fa-pause-circle me-1"></i>Disabled</span>
                                        {% endif %}
                                    </td>
                                </tr>
                                {% endfor %}
                            {% else %}
                                <tr>
                                    <td colspan="7" class="text-center text-muted py-5">
                                        <i class="fas fa-inbox fa-3x mb-3 d-block text-secondary"></i>
                                        <strong>No custom rules defined yet</strong><br>
                                        <small>Create your first rule to start detecting custom threat patterns</small>
                                    </td>
                                </tr>
                            {% endif %}
                        </tbody>
                    </table>
                </div>
            </div>
            {% if rules %}
            <div class="mt-3 p-3 bg-light rounded">
                <div class="row text-center">
                    <div class="col-md-4">
                        <strong class="text-primary d-block">{{ rules|selectattr('rule_type', 'equalto', 'signature')|list|length }}</strong>
                        <small class="text-muted">Signature Rules</small>
                    </div>
                    <div class="col-md-4">
                        <strong class="text-success d-block">{{ rules|selectattr('rule_type', 'equalto', 'heuristic')|list|length }}</strong>
                        <small class="text-muted">Heuristic Rules</small>
                    </div>
                    <div class="col-md-4">
                        <strong class="text-warning d-block">{{ rules|selectattr('rule_type', 'equalto', 'anomaly')|list|length }}</strong>
                        <small class="text-muted">Anomaly Rules</small>
                    </div>
                </div>
            </div>
            {% endif %}
        </div>
    </div>
</div>

<!-- Help Section -->
<div class="row mt-4">
    <div class="col-12">
        <div class="table-container">
            <h5><i class="fas fa-question-circle me-2"></i>Rule Types Guide</h5>
            <div class="row">
                <div class="col-md-3">
                    <div class="p-3 bg-light rounded">
                        <h6 class="text-primary"><i class="fas fa-signature me-1"></i>Signature</h6>
                        <small class="text-muted">Matches known attack patterns using regex</small>
                    </div>
                </div>
                <div class="col-md-3">
                    <div class="p-3 bg-light rounded">
                        <h6 class="text-success"><i class="fas fa-brain me-1"></i>Behavior</h6>
                        <small class="text-muted">Detects suspicious behavioral patterns</small>
                    </div>
                </div>
                <div class="col-md-3">
                    <div class="p-3 bg-light rounded">
                        <h6 class="text-info"><i class="fas fa-search me-1"></i>Heuristic</h6>
                        <small class="text-muted">Identifies potential threats through analysis</small>
                    </div>
                </div>
                <div class="col-md-3">
                    <div class="p-3 bg-light rounded">
                        <h6 class="text-warning"><i class="fas fa-chart-line me-1"></i>Anomaly</h6>
                        <small class="text-muted">Flags unusual or abnormal activities</small>
                    </div>
                </div>
            </div>
        </div>
    </div>
</div>

<script>
function fillTemplate(type) {
    const textarea = document.querySelector('textarea[name="json_rule"]');
    const templates = {
        powershell: `{
  "name": "Suspicious PowerShell Execution",
  "description": "Detects PowerShell encoded commands",
  "rule_type": "signature",
  "field": "message",
  "pattern": "powershell.*(-enc|-encodedcommand)",
  "severity": "HIGH",
  "tags": ["powershell", "execution"],
  "enabled": true
}`,
        sql: `{
  "name": "SQL Injection Attempt",
  "description": "Detects common SQL injection patterns",
  "rule_type": "signature",
  "field": "message",
  "pattern": "(union.*select|select.*from|insert.*into|drop.*table)",
  "severity": "CRITICAL",
  "tags": ["sql", "injection", "web"],
  "enabled": true
}`,
        bruteforce: `{
  "name": "Brute Force Authentication",
  "description": "Detects multiple failed login attempts",
  "rule_type": "behavior",
  "field": "message",
  "pattern": "(failed.*login|authentication.*failed|invalid.*password)",
  "severity": "HIGH",
  "tags": ["authentication", "bruteforce"],
  "enabled": true
}`
    };
    
    if (templates[type]) {
        textarea.value = templates[type];
        textarea.focus();
    }
}
</script>
{% endblock %}
'''

# Append a scripts block to Rules template to support rule testing UI
# Test rule scripts removed

VIEW_RULES_TEMPLATE = '''
{% extends "base.html" %}
{% block title %}Loaded Playbook Rules{% endblock %}
{% block content %}
<div class="d-flex justify-content-between align-items-center mb-4 flex-wrap gap-2">
    <div>
        <h2 class="mb-1"><i class="fas fa-shield-alt me-2"></i>Detection Rules Dashboard</h2>
        <small class="text-muted">All loaded playbook rules for threat detection</small>
    </div>
    <div>
        <span class="badge bg-success fs-6 px-3 py-2">
            <i class="fas fa-check-circle me-1"></i>{{ total_playbooks }} Playbooks Loaded
        </span>
        <span class="badge bg-primary fs-6 px-3 py-2 ms-2">
            <i class="fas fa-book me-1"></i>{{ total_rules }} Total Rules
        </span>
    </div>
</div>

<!-- Summary Cards -->
<div class="row mb-4">
    <div class="col-md-3">
        <div class="card border-primary shadow-sm">
            <div class="card-body text-center">
                <i class="fas fa-book fa-2x text-primary mb-2"></i>
                <h3 class="mb-0">{{ total_playbooks }}</h3>
                <small class="text-muted">Playbooks</small>
            </div>
        </div>
    </div>
    <div class="col-md-3">
        <div class="card border-success shadow-sm">
            <div class="card-body text-center">
                <i class="fas fa-clipboard-list fa-2x text-success mb-2"></i>
                <h3 class="mb-0">{{ total_rules }}</h3>
                <small class="text-muted">Total Rules</small>
            </div>
        </div>
    </div>
    <div class="col-md-3">
        <div class="card border-danger shadow-sm">
            <div class="card-body text-center">
                <i class="fas fa-exclamation-triangle fa-2x text-danger mb-2"></i>
                <h3 class="mb-0">{{ playbook_stats|selectattr('severity_breakdown.Critical')|list|length }}</h3>
                <small class="text-muted">Playbooks with Critical Rules</small>
            </div>
        </div>
    </div>
    <div class="col-md-3">
        <div class="card border-info shadow-sm">
            <div class="card-body text-center">
                <i class="fas fa-toggle-on fa-2x text-info mb-2"></i>
                <h3 class="mb-0">{{ playbook_stats|sum(attribute='enabled_count') }}</h3>
                <small class="text-muted">Enabled Rules</small>
            </div>
        </div>
    </div>
</div>

<!-- Playbooks Table -->
<div class="card shadow-sm">
    <div class="card-header bg-dark text-white">
        <i class="fas fa-table me-2"></i>Playbook Details
    </div>
    <div class="card-body p-0">
        <div class="table-responsive">
            <table class="table table-hover mb-0">
                <thead class="table-light">
                    <tr>
                        <th><i class="fas fa-tag me-1"></i>Type</th>
                        <th><i class="fas fa-info-circle me-1"></i>Name</th>
                        <th><i class="fas fa-file-alt me-1"></i>Log Type</th>
                        <th class="text-center"><i class="fas fa-list-ol me-1"></i>Rules</th>
                        <th class="text-center"><i class="fas fa-exclamation-circle me-1"></i>Critical</th>
                        <th class="text-center"><i class="fas fa-exclamation me-1"></i>High</th>
                        <th class="text-center"><i class="fas fa-minus-circle me-1"></i>Medium</th>
                        <th class="text-center"><i class="fas fa-info-circle me-1"></i>Low</th>
                        <th class="text-center"><i class="fas fa-toggle-on me-1"></i>Enabled</th>
                    </tr>
                </thead>
                <tbody>
                    {% for stat in playbook_stats %}
                    <tr style="cursor: pointer;" onclick="window.location.href='{{ url_for('view_rules') }}?playbook={{ stat.type }}';" class="playbook-row">
                        <td>
                            <span class="badge bg-secondary">{{ stat.type }}</span>
                        </td>
                        <td>
                            <strong>{{ stat.name }}</strong>
                            <br><small class="text-muted">{{ stat.description[:80] }}...</small>
                        </td>
                        <td>
                            <span class="badge bg-info">{{ stat.log_type }}</span>
                        </td>
                        <td class="text-center">
                            <span class="badge bg-primary">{{ stat.rule_count }}</span>
                        </td>
                        <td class="text-center">
                            {% if stat.severity_breakdown.Critical > 0 %}
                            <span class="badge bg-danger">{{ stat.severity_breakdown.Critical }}</span>
                            {% else %}
                            <span class="text-muted">0</span>
                            {% endif %}
                        </td>
                        <td class="text-center">
                            {% if stat.severity_breakdown.High > 0 %}
                            <span class="badge bg-warning">{{ stat.severity_breakdown.High }}</span>
                            {% else %}
                            <span class="text-muted">0</span>
                            {% endif %}
                        </td>
                        <td class="text-center">
                            {% if stat.severity_breakdown.Medium > 0 %}
                            <span class="badge bg-secondary">{{ stat.severity_breakdown.Medium }}</span>
                            {% else %}
                            <span class="text-muted">0</span>
                            {% endif %}
                        </td>
                        <td class="text-center">
                            {% if stat.severity_breakdown.Low > 0 %}
                            <span class="badge bg-light text-dark">{{ stat.severity_breakdown.Low }}</span>
                            {% else %}
                            <span class="text-muted">0</span>
                            {% endif %}
                        </td>
                        <td class="text-center">
                            <span class="badge bg-success">{{ stat.enabled_count }}</span>
                        </td>
                    </tr>
                    {% endfor %}
                </tbody>
            </table>
        </div>
    </div>
</div>

<!-- Rule Distribution Chart -->
<div class="row mt-4">
    <div class="col-md-6">
        <div class="card shadow-sm">
            <div class="card-header bg-dark text-white">
                <i class="fas fa-chart-pie me-2"></i>Rules by Playbook Type
            </div>
            <div class="card-body">
                <canvas id="playbookChart"></canvas>
            </div>
        </div>
    </div>
    <div class="col-md-6">
        <div class="card shadow-sm">
            <div class="card-header bg-dark text-white">
                <i class="fas fa-chart-bar me-2"></i>Severity Distribution
            </div>
            <div class="card-body">
                <canvas id="severityChart"></canvas>
            </div>
        </div>
    </div>
</div>

<script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
<script>
// Playbook Distribution Chart
const playbookData = {
    labels: [
        {% for stat in playbook_stats %}
        '{{ stat.type }}',
        {% endfor %}
    ],
    datasets: [{
        label: 'Rules Count',
        data: [
            {% for stat in playbook_stats %}
            {{ stat.rule_count }},
            {% endfor %}
        ],
    }]
};

const playbookChart = Theme.chart('playbookChart', function (p) {
    return {
        type: 'doughnut',
        data: {
            labels: playbookData.labels,
            datasets: [{
                label: 'Rules Count',
                data: playbookData.datasets[0].data,
                backgroundColor: playbookData.labels.map(function (_, i) { return p.colors[i % p.colors.length]; }),
                borderColor: p.surface, borderWidth: 2
            }]
        },
        options: { responsive: true, cutout: '60%', plugins: { legend: { position: 'bottom' } } }
    };
});

// Severity Distribution Chart
const severityData = {
    labels: ['Critical', 'High', 'Medium', 'Low'],
    datasets: [{
        label: 'Rules by Severity',
        data: [
            {{ playbook_stats|sum(attribute='severity_breakdown.Critical') }},
            {{ playbook_stats|sum(attribute='severity_breakdown.High') }},
            {{ playbook_stats|sum(attribute='severity_breakdown.Medium') }},
            {{ playbook_stats|sum(attribute='severity_breakdown.Low') }}
        ],
    }]
};

const severityChart = Theme.chart('severityChart', function (p) {
    return {
        type: 'bar',
        data: {
            labels: severityData.labels,
            datasets: [{
                label: 'Rules by Severity',
                data: severityData.datasets[0].data,
                backgroundColor: [p.sev.CRITICAL, p.sev.HIGH, p.sev.MEDIUM, p.sev.LOW].map(function (c) { return Theme.alpha(c, 0.75); }),
                borderColor: [p.sev.CRITICAL, p.sev.HIGH, p.sev.MEDIUM, p.sev.LOW],
                borderWidth: 1, borderRadius: 6
            }]
        },
        options: { responsive: true, plugins: { legend: { display: false } }, scales: { y: { beginAtZero: true } } }
    };
});
</script>

<style>
.card {
    transition: transform 0.2s;
}
.card:hover {
    transform: translateY(-2px);
}
.table th {
    font-weight: 600;
    font-size: 0.85rem;
}
.badge {
    font-size: 0.85rem;
}
.playbook-row:hover {
    background-color: var(--surface-2) !important;
}
.playbook-row {
    transition: background-color 0.2s;
}
</style>

{% endblock %}
'''

EDIT_PLAYBOOK_TEMPLATE = '''
{% extends "base.html" %}
{% block title %}Edit {{ playbook.name }} Playbook{% endblock %}
{% block content %}
<div class="d-flex justify-content-between align-items-center mb-4 flex-wrap gap-2">
    <div>
        <a href="{{ url_for('view_rules') }}" class="btn btn-sm btn-outline-secondary mb-2">
            <i class="fas fa-arrow-left me-1"></i>Back to All Playbooks
        </a>
        <h2 class="mb-1"><i class="fas fa-edit me-2"></i>{{ playbook.name }}</h2>
        <small class="text-muted">{{ playbook.description }}</small>
    </div>
    <div>
        <button class="btn btn-success me-2" id="saveBtn" onclick="savePlaybook()">
            <i class="fas fa-save me-1"></i>Save Changes
        </button>
        <button class="btn btn-info" onclick="formatJSON()">
            <i class="fas fa-magic me-1"></i>Format
        </button>
    </div>
</div>

<!-- Playbook Info -->
<div class="row mb-3">
    <div class="col-md-3">
        <div class="card border-primary">
            <div class="card-body text-center">
                <i class="fas fa-tag fa-2x text-primary mb-2"></i>
                <h5>{{ playbook_type }}</h5>
                <small class="text-muted">Type</small>
            </div>
        </div>
    </div>
    <div class="col-md-3">
        <div class="card border-success">
            <div class="card-body text-center">
                <i class="fas fa-list fa-2x text-success mb-2"></i>
                <h5>{{ playbook.rule_count }}</h5>
                <small class="text-muted">Rules</small>
            </div>
        </div>
    </div>
    <div class="col-md-3">
        <div class="card border-info">
            <div class="card-body text-center">
                <i class="fas fa-file-alt fa-2x text-info mb-2"></i>
                <h5>{{ playbook.log_type }}</h5>
                <small class="text-muted">Log Type</small>
            </div>
        </div>
    </div>
    <div class="col-md-3">
        <div class="card border-warning">
            <div class="card-body text-center">
                <i class="fas fa-shield-alt fa-2x text-warning mb-2"></i>
                <h5>{{ playbook.version }}</h5>
                <small class="text-muted">Version</small>
            </div>
        </div>
    </div>
</div>

<!-- JSON Editor -->
<div class="card shadow-sm">
    <div class="card-header bg-dark text-white d-flex justify-content-between align-items-center">
        <div>
            <i class="fas fa-code me-2"></i>playbooks_{{ playbook_type }}.json
        </div>
        <small id="statusMsg" class="text-light"></small>
    </div>
    <div class="card-body p-0">
        <textarea id="jsonEditor" style="width: 100%; height: 65vh; padding: 1.5rem; background: var(--surface-2); color: var(--text); border: none; font-family: 'Consolas', 'Monaco', 'Courier New', monospace; font-size: 0.9rem; line-height: 1.5; resize: vertical;">{{ playbook_json }}</textarea>
    </div>
</div>

<!-- Validation Messages -->
<div id="validationAlert" class="alert alert-dismissible fade show mt-3 d-none" role="alert">
    <i class="fas fa-exclamation-triangle me-2"></i>
    <span id="validationMessage"></span>
    <button type="button" class="btn-close" onclick="hideValidation()"></button>
</div>

<script>
const playbookType = '{{ playbook_type }}';
let unsavedChanges = false;

// Track changes
document.getElementById('jsonEditor').addEventListener('input', function() {
    unsavedChanges = true;
    document.getElementById('saveBtn').classList.add('btn-warning');
    document.getElementById('saveBtn').classList.remove('btn-success');
});

// Warn before leaving with unsaved changes
window.addEventListener('beforeunload', function(e) {
    if (unsavedChanges) {
        e.preventDefault();
        e.returnValue = '';
    }
});

function formatJSON() {
    const editor = document.getElementById('jsonEditor');
    try {
        const parsed = JSON.parse(editor.value);
        editor.value = JSON.stringify(parsed, null, 2);
        showStatus('JSON formatted successfully', 'success');
    } catch (e) {
        showStatus('Invalid JSON: ' + e.message, 'danger');
    }
}

function savePlaybook() {
    const editor = document.getElementById('jsonEditor');
    const content = editor.value;
    
    // Validate JSON
    try {
        const parsed = JSON.parse(content);
        
        // Validate required fields
        if (!parsed.name || !parsed.rules || !Array.isArray(parsed.rules)) {
            showStatus('Playbook must have "name" and "rules" array', 'danger');
            return;
        }
    } catch (e) {
        showStatus('Invalid JSON format: ' + e.message, 'danger');
        showValidation('Invalid JSON format: ' + e.message);
        return;
    }
    
    // Show loading
    const saveBtn = document.getElementById('saveBtn');
    const originalHTML = saveBtn.innerHTML;
    saveBtn.innerHTML = '<i class="fas fa-spinner fa-spin me-1"></i>Saving...';
    saveBtn.disabled = true;
    
    // Send to server
    fetch('/api/playbook/save', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({
            playbook_type: playbookType,
            content: content
        })
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            showStatus('Successfully saved! Total rules loaded: ' + data.total_rules, 'success');
            unsavedChanges = false;
            saveBtn.classList.remove('btn-warning');
            saveBtn.classList.add('btn-success');
        } else {
            showStatus('Error: ' + data.error, 'danger');
            showValidation(data.error);
        }
    })
    .catch(error => {
        showStatus('Error: ' + error.message, 'danger');
        showValidation('Network error: ' + error.message);
    })
    .finally(() => {
        saveBtn.innerHTML = originalHTML;
        saveBtn.disabled = false;
    });
}

function showStatus(message, type) {
    const statusMsg = document.getElementById('statusMsg');
    statusMsg.textContent = message;
    statusMsg.className = 'text-' + (type === 'success' ? 'success' : type === 'danger' ? 'danger' : 'light');
    
    if (message && type !== 'danger') {
        setTimeout(() => {
            statusMsg.textContent = '';
        }, 5000);
    }
}

function showValidation(message) {
    const alert = document.getElementById('validationAlert');
    const msgSpan = document.getElementById('validationMessage');
    msgSpan.textContent = message;
    alert.classList.remove('d-none', 'alert-success', 'alert-danger');
    alert.classList.add('alert-danger');
}

function hideValidation() {
    document.getElementById('validationAlert').classList.add('d-none');
}
</script>

<style>
#jsonEditor {
    outline: none;
}
#jsonEditor:focus {
    box-shadow: 0 0 0 3px var(--brand-soft);
}
</style>

{% endblock %}
'''

ANALYTICS_TEMPLATE = '''
{% extends "base.html" %}
{% block title %}Analytics{% endblock %}
{% block content %}
<style>
.stat-card .value { font-size: 1.9rem; font-weight: 650; margin: 6px 0; letter-spacing: -.03em; font-variant-numeric: tabular-nums; color: var(--text); }
</style>

<div class="d-flex justify-content-between align-items-center mb-4">
    <h2><i class="fas fa-chart-line me-2"></i>Advanced Analytics Dashboard</h2>
    <div>
        <button class="btn btn-primary btn-sm" onclick="refreshAnalytics()">
            <i class="fas fa-sync me-1"></i>Refresh
        </button>
        <button class="btn btn-success btn-sm" onclick="exportAnalytics()">
            <i class="fas fa-download me-1"></i>Export
        </button>
    </div>
</div>

<!-- OVERVIEW STATS -->
<div class="row mb-4">
    <div class="col-md-3">
        <div class="stat-card">
            <h6><i class="fas fa-list"></i> Total Events (7 days)</h6>
            <div class="value">{{ overall_stats.total_events or 0 }}</div>
        </div>
    </div>
    <div class="col-md-3">
        <div class="stat-card critical">
            <h6><i class="fas fa-exclamation-circle"></i> Critical Events</h6>
            <div class="value">{{ overall_stats.critical_events or 0 }}</div>
        </div>
    </div>
    <div class="col-md-3">
        <div class="stat-card warning">
            <h6><i class="fas fa-alert"></i> High Events</h6>
            <div class="value">{{ overall_stats.high_events or 0 }}</div>
        </div>
    </div>
    <div class="col-md-3">
        <div class="stat-card info">
            <h6><i class="fas fa-globe"></i> Unique Sources</h6>
            <div class="value">{{ overall_stats.unique_sources or 0 }}</div>
        </div>
    </div>
</div>

<!-- 1. EVENT TRENDS (24 HOURS) -->
<div class="row mb-4">
    <div class="col-lg-12">
        <div class="table-container">
            <h5><i class="fas fa-history me-2"></i>Event Trends (24 Hours)</h5>
            <div style="height: 350px; position: relative;">
                <canvas id="trendsChart"></canvas>
            </div>
        </div>
    </div>
</div>

<!-- 2. SEVERITY PIE + 3. HOURLY DISTRIBUTION -->
<div class="row mb-4">
    <div class="col-lg-4">
        <div class="table-container">
            <h5><i class="fas fa-pie-chart me-2"></i>Severity Distribution (7 Days)</h5>
            <div style="height: 350px;">
                <canvas id="severityChart"></canvas>
            </div>
        </div>
    </div>
    
    <div class="col-lg-8">
        <div class="table-container">
            <h5><i class="fas fa-clock me-2"></i>Events by Hour of Day</h5>
            <div style="height: 350px;">
                <canvas id="hourlyChart"></canvas>
            </div>
        </div>
    </div>
</div>

<!-- 4. TOP THREATS + 5. MITRE ATTACK MAPPING -->
<div class="row mb-4">
    <div class="col-lg-6">
        <div class="table-container">
            <h5><i class="fas fa-bomb me-2"></i>Top Threats (By Frequency)</h5>
            <div class="table-responsive" style="max-height: 400px; overflow-y: auto;">
                <table class="table table-hover table-sm">
                    <thead>
                        <tr>
                            <th>Threat</th>
                            <th>Freq</th>
                            <th>Critical</th>
                        </tr>
                    </thead>
                    <tbody>
                        {% for threat in top_threats %}
                        <tr>
                            <td><small>{{ threat.threat[:40] if threat.threat else 'Unknown' }}</small></td>
                            <td><span class="badge bg-primary">{{ threat.frequency }}</span></td>
                            <td>
                                {% if threat.critical_count and threat.critical_count > 0 %}
                                <span class="badge bg-danger">{{ threat.critical_count }}</span>
                                {% else %}<span class="text-muted">0</span>{% endif %}
                            </td>
                        </tr>
                        {% else %}
                        <tr><td colspan="3" class="text-center text-muted">No data</td></tr>
                        {% endfor %}
                    </tbody>
                </table>
            </div>
        </div>
    </div>
    
    <div class="col-lg-6">
        <div class="table-container">
            <h5><i class="fas fa-crosshairs me-2"></i>MITRE ATT&CK TTP Mapping</h5>
            <div class="table-responsive" style="max-height: 400px; overflow-y: auto;">
                <table class="table table-hover table-sm">
                    <thead>
                        <tr>
                            <th>TTP</th>
                            <th>Count</th>
                            <th>Critical</th>
                        </tr>
                    </thead>
                    <tbody>
                        {% for ttp in ttp_mapping %}
                        <tr>
                            <td><code style="font-size: 10px;">{{ ttp.ttp_match[:25] if ttp.ttp_match else 'N/A' }}</code></td>
                            <td><span class="badge bg-info">{{ ttp.count }}</span></td>
                            <td>
                                {% if ttp.critical and ttp.critical > 0 %}
                                <span class="badge bg-danger">{{ ttp.critical }}</span>
                                {% else %}<span class="text-muted">0</span>{% endif %}
                            </td>
                        </tr>
                        {% else %}
                        <tr><td colspan="3" class="text-center text-muted">No data</td></tr>
                        {% endfor %}
                    </tbody>
                </table>
            </div>
        </div>
    </div>
</div>

<!-- 6. TOP SOURCE IPS (THREAT SCORES) -->
<div class="row mb-4">
    <div class="col-lg-12">
        <div class="table-container">
            <h5><i class="fas fa-globe me-2"></i>Top Threat Sources (With Threat Scores)</h5>
            <div class="table-responsive" style="max-height: 400px; overflow-y: auto;">
                <table class="table table-hover table-sm">
                    <thead>
                        <tr>
                            <th>Source IP</th>
                            <th>Total Events</th>
                            <th>Threat Score</th>
                            <th>Critical</th>
                            <th>High</th>
                            <th>Last Seen</th>
                        </tr>
                    </thead>
                    <tbody>
                        {% for source in source_dist %}
                        <tr>
                            <td><code>{{ source.source_ip }}</code></td>
                            <td><span class="badge bg-primary">{{ source.total_events }}</span></td>
                            <td>
                                {% set score = source.threat_score or 0 %}
                                {% if score > 50 %}
                                <span class="badge bg-danger">{{ score }}</span>
                                {% elif score > 20 %}
                                <span class="badge bg-warning">{{ score }}</span>
                                {% else %}
                                <span class="badge bg-success">{{ score }}</span>
                                {% endif %}
                            </td>
                            <td><span class="badge bg-danger">{{ source.critical_count or 0 }}</span></td>
                            <td><span class="badge bg-warning">{{ source.high_count or 0 }}</span></td>
                            <td><small>{{ source.last_seen[:10] if source.last_seen else 'N/A' }}</small></td>
                        </tr>
                        {% else %}
                        <tr><td colspan="6" class="text-center text-muted">No source data</td></tr>
                        {% endfor %}
                    </tbody>
                </table>
            </div>
        </div>
    </div>
</div>

<!-- 7. USER ACTIVITY ANALYSIS -->
<div class="row mb-4">
    <div class="col-lg-12">
        <div class="table-container">
            <h5><i class="fas fa-users me-2"></i>User Activity Analysis (7 Days)</h5>
            <div class="table-responsive" style="max-height: 350px; overflow-y: auto;">
                <table class="table table-hover table-sm">
                    <thead>
                        <tr>
                            <th>User</th>
                            <th>Total Events</th>
                            <th>Threats</th>
                            <th>Risk Level</th>
                            <th>Source IPs</th>
                            <th>Event Types</th>
                            <th>Last Activity</th>
                        </tr>
                    </thead>
                    <tbody>
                        {% for user in user_activity %}
                        <tr>
                            <td><strong>{{ user.user }}</strong></td>
                            <td><span class="badge bg-primary">{{ user.count }}</span></td>
                            <td><span class="badge bg-danger">{{ user.threat_count or 0 }}</span></td>
                            <td>
                                {% if user.threat_count and user.threat_count > 10 %}
                                <span class="badge bg-danger">CRITICAL</span>
                                {% elif user.threat_count and user.threat_count > 5 %}
                                <span class="badge bg-warning">HIGH</span>
                                {% elif user.threat_count and user.threat_count > 0 %}
                                <span class="badge bg-info">MEDIUM</span>
                                {% else %}
                                <span class="badge bg-success">LOW</span>
                                {% endif %}
                            </td>
                            <td><span class="text-muted">{{ user.source_ips or 0 }}</span></td>
                            <td><span class="text-muted">{{ user.event_types or 0 }}</span></td>
                            <td><small>{{ user.last_activity[:10] if user.last_activity else 'N/A' }}</small></td>
                        </tr>
                        {% else %}
                        <tr><td colspan="7" class="text-center text-muted">No user data</td></tr>
                        {% endfor %}
                    </tbody>
                </table>
            </div>
        </div>
    </div>
</div>

<!-- 8. EVENT TYPE DISTRIBUTION -->
<div class="row mb-4">
    <div class="col-lg-12">
        <div class="table-container">
            <h5><i class="fas fa-sitemap me-2"></i>Event Type Distribution (7 Days)</h5>
            <div style="height: 350px;">
                <canvas id="eventTypeChart"></canvas>
            </div>
        </div>
    </div>
</div>

<!-- 9. SOURCE vs DESTINATION ANALYSIS -->
<div class="row mb-4">
    <div class="col-lg-12">
        <div class="table-container">
            <h5><i class="fas fa-exchange-alt me-2"></i>Source vs Destination Analysis</h5>
            <div class="table-responsive" style="max-height: 350px; overflow-y: auto;">
                <table class="table table-hover table-sm">
                    <thead>
                        <tr>
                            <th>Source IP</th>
                            <th>Destination</th>
                            <th>Event Count</th>
                            <th>Event Variety</th>
                            <th>Avg Severity</th>
                        </tr>
                    </thead>
                    <tbody>
                        {% for item in source_dest %}
                        <tr>
                            <td><code>{{ item.source_ip }}</code></td>
                            <td><small>{{ item.source_name[:30] if item.source_name else 'Unknown' }}</small></td>
                            <td><span class="badge bg-primary">{{ item.count }}</span></td>
                            <td><span class="text-muted">{{ item.event_variety or 0 }}</span></td>
                            <td>
                                {% set avg_sev = item.avg_severity or 0 %}
                                {% if avg_sev > 0.7 %}
                                <span class="badge bg-danger">Critical</span>
                                {% elif avg_sev > 0.4 %}
                                <span class="badge bg-warning">High</span>
                                {% else %}
                                <span class="badge bg-info">Low</span>
                                {% endif %}
                            </td>
                        </tr>
                        {% else %}
                        <tr><td colspan="5" class="text-center text-muted">No data</td></tr>
                        {% endfor %}
                    </tbody>
                </table>
            </div>
        </div>
    </div>
</div>

<!-- 10. DAILY STATISTICS TREND -->
<div class="row mb-4">
    <div class="col-lg-12">
        <div class="table-container">
            <h5><i class="fas fa-calendar me-2"></i>Daily Statistics (Last 30 Days)</h5>
            <div class="table-responsive" style="max-height: 300px; overflow-y: auto;">
                <table class="table table-hover table-sm">
                    <thead>
                        <tr>
                            <th>Date</th>
                            <th>Events</th>
                            <th>Unique Sources</th>
                            <th>Unique Users</th>
                            <th>Critical</th>
                        </tr>
                    </thead>
                    <tbody>
                        {% for day in daily_stats %}
                        <tr>
                            <td><strong>{{ day.day }}</strong></td>
                            <td><span class="badge bg-primary">{{ day.event_count }}</span></td>
                            <td><span class="text-muted">{{ day.unique_sources }}</span></td>
                            <td><span class="text-muted">{{ day.unique_users }}</span></td>
                            <td>
                                {% if day.critical_count > 0 %}
                                <span class="badge bg-danger">{{ day.critical_count }}</span>
                                {% else %}<span class="text-muted">0</span>{% endif %}
                            </td>
                        </tr>
                        {% else %}
                        <tr><td colspan="5" class="text-center text-muted">No data</td></tr>
                        {% endfor %}
                    </tbody>
                </table>
            </div>
        </div>
    </div>
</div>

<!-- 11. ALERT STATUS SUMMARY -->
<div class="row mb-4">
    <div class="col-lg-12">
        <div class="table-container">
            <h5><i class="fas fa-bell me-2"></i>Alert Status Summary (7 Days)</h5>
            <div class="row">
                {% for alert in alert_status %}
                <div class="col-md-3">
                    <div class="alert alert-info mb-0">
                        <strong>{{ alert.status|upper }}</strong>
                        <div style="font-size: 24px; font-weight: bold;">{{ alert.count }}</div>
                        <small>Critical: {{ alert.critical or 0 }}</small>
                    </div>
                </div>
                {% else %}
                <div class="col-md-12"><p class="text-muted">No alert data</p></div>
                {% endfor %}
            </div>
        </div>
    </div>
</div>

<script src="https://cdn.jsdelivr.net/npm/chart.js@3.7.0/dist/chart.min.js"></script>
<script>
const trends = {{ trends|safe }};
const severityData = {{ severity_dist|tojson }};
const hourlyData = {{ hourly_dist|tojson }};
const eventTypeData = {{ event_dist|tojson }};
const alertTimeline = {{ alert_timeline|safe }};

// Charts are built from the active theme and re-skin themselves when it changes.
Theme.chart('trendsChart', function (p) {
    var c = p.colors[0];
    return {
        type: 'line',
        data: {
            labels: trends.map(t => new Date(t.hour).toLocaleTimeString()),
            datasets: [
                { label: 'Total Events', data: trends.map(t => t.count), borderColor: c, backgroundColor: Theme.alpha(c, 0.14),
                  borderWidth: 2.5, tension: 0.35, fill: true, pointRadius: 3, pointBackgroundColor: c },
                { label: 'Critical', data: trends.map(t => t.critical || 0), borderColor: p.sev.CRITICAL, backgroundColor: Theme.alpha(p.sev.CRITICAL, 0.1),
                  borderWidth: 2, borderDash: [5, 5], pointRadius: 2 },
                { label: 'High', data: trends.map(t => t.high || 0), borderColor: p.sev.HIGH, backgroundColor: Theme.alpha(p.sev.HIGH, 0.08),
                  borderWidth: 2, pointRadius: 2 }
            ]
        },
        options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { position: 'top' } }, scales: { y: { beginAtZero: true, stacked: false } } }
    };
});

Theme.chart('severityChart', function (p) {
    var order = severityData.map(s => String(s.severity).toUpperCase());
    var cols = order.map(k => p.sev[k] || p.sev.INFO);
    return {
        type: 'doughnut',
        data: {
            labels: severityData.map(s => s.severity),
            datasets: [{ data: severityData.map(s => s.count), backgroundColor: cols.map(c => Theme.alpha(c, 0.8)), borderColor: p.surface, borderWidth: 2 }]
        },
        options: { responsive: true, maintainAspectRatio: false, cutout: '62%', plugins: { legend: { position: 'bottom' } } }
    };
});

Theme.chart('hourlyChart', function (p) {
    return {
        type: 'bar',
        data: {
            labels: hourlyData.map(h => h.hour_of_day + ':00'),
            datasets: [{ label: 'Events', data: hourlyData.map(h => h.count), backgroundColor: Theme.alpha(p.colors[5], 0.7), borderColor: p.colors[5], borderWidth: 1, borderRadius: 4 }]
        },
        options: { responsive: true, maintainAspectRatio: false, scales: { y: { beginAtZero: true } } }
    };
});

Theme.chart('eventTypeChart', function (p) {
    return {
        type: 'bar',
        data: {
            labels: eventTypeData.map(e => e.event_type),
            datasets: [
                { label: 'Total Events', data: eventTypeData.map(e => e.count), backgroundColor: Theme.alpha(p.colors[6], 0.7), borderColor: p.colors[6], borderWidth: 1, borderRadius: 4 },
                { label: 'Critical', data: eventTypeData.map(e => e.critical_count || 0), backgroundColor: Theme.alpha(p.sev.CRITICAL, 0.7), borderColor: p.sev.CRITICAL, borderWidth: 1, borderRadius: 4 }
            ]
        },
        options: { responsive: true, maintainAspectRatio: false, indexAxis: 'y', scales: { x: { beginAtZero: true } } }
    };
});

function refreshAnalytics() {
    softReload();
}

function exportAnalytics() {
    window.location.href = '/api/export/full-report';
}
</script>
{% endblock %}
'''

SETTINGS_TEMPLATE = '''
{% extends "base.html" %}
{% block title %}Settings{% endblock %}
{% block content %}
<div class="d-flex justify-content-between align-items-center mb-4">
    <h2><i class="fas fa-cog me-2"></i>Settings</h2>
    <div>
        <button class="btn btn-success" onclick="saveSettings()">
            <i class="fas fa-save me-2"></i>Save Settings
        </button>
    </div>
</div>

<!-- Appearance -->
<div class="table-container mb-4">
    <h5><i class="fas fa-palette me-2"></i>Appearance</h5>
    <p class="text-muted mb-3">Pick a theme for this browser. It applies instantly to every page, chart, table and alert, and it is remembered the next time you visit.</p>
    <div data-theme-cards></div>
</div>

<!-- Application Settings -->
<div class="table-container mb-4">
    <h5><i class="fas fa-sliders-h me-2"></i>Application Settings</h5>
    <form id="settingsForm">
        <div class="row">
            <div class="col-md-6 mb-3">
                <label class="form-label">Application Name</label>
                <input type="text" class="form-control" name="app_name" value="{{ settings.app_name }}">
            </div>
            <div class="col-md-6 mb-3">
                <label class="form-label">Log Retention (days)</label>
                <input type="number" class="form-control" name="retention_days" value="{{ settings.retention_days }}" min="1" max="365">
            </div>
            <div class="col-md-6 mb-3">
                <label class="form-label">Max Upload Size (MB)</label>
                <input type="number" class="form-control" name="max_upload_size" value="{{ settings.max_upload_size }}" min="1" max="1024">
            </div>
            <div class="col-md-6 mb-3">
                <label class="form-label">Auto Monitoring</label>
                <select class="form-select" name="auto_monitor">
                    <option value="1" {% if settings.auto_monitor == '1' %}selected{% endif %}>Enabled</option>
                    <option value="0" {% if settings.auto_monitor == '0' %}selected{% endif %}>Disabled</option>
                </select>
            </div>
            <div class="col-md-6 mb-3">
                <label class="form-label">Active Playbook Scope</label>
                <select class="form-select" name="active_playbook_type" id="activePlaybookType">
                    {% for ptype in available_playbook_types %}
                        <option value="{{ ptype }}" {% if active_playbook_type == ptype %}selected{% endif %}>{{ ptype|capitalize }}</option>
                    {% endfor %}
                </select>
                <div class="form-text">Real-time monitoring and packaging will only use this playbook set.</div>
            </div>
            <div class="col-md-6 mb-3 d-flex align-items-end">
                <button class="btn btn-primary me-2" type="button" onclick="applyPlaybookSelection()">
                    <i class="fas fa-bolt me-2"></i>Apply Selection
                </button>
                <button class="btn btn-outline-secondary me-2" type="button" data-bs-toggle="modal" data-bs-target="#playbookSelectorModal">
                    <i class="fas fa-box-open me-2"></i>Custom Package
                </button>
                <button class="btn btn-outline-secondary me-2" type="button" onclick="downloadPlaybookPackage()">
                    <i class="fas fa-box-open me-2"></i>Download Plug-and-Play Package
                </button>
                <button class="btn btn-outline-dark" type="button" onclick="downloadScopedLogs()">
                    <i class="fas fa-file-csv me-2"></i>Download Logs (CSV)
                </button>
            </div>
        </div>
    </form>
</div>

<!-- Threat Detection Settings -->
<div class="table-container mb-4">
    <h5><i class="fas fa-shield-alt me-2"></i>Threat Detection Settings</h5>
    <div class="row">
        <div class="col-md-6 mb-3">
            <div class="form-check form-switch">
                <input class="form-check-input" type="checkbox" id="threatDetection" checked>
                <label class="form-check-label" for="threatDetection">Enable Threat Detection</label>
            </div>
        </div>
        <div class="col-md-6 mb-3">
            <div class="form-check form-switch">
                <input class="form-check-input" type="checkbox" id="anomalyDetection" checked>
                <label class="form-check-label" for="anomalyDetection">Enable Anomaly Detection</label>
            </div>
        </div>
        <div class="col-md-6 mb-3">
            <div class="form-check form-switch">
                <input class="form-check-input" type="checkbox" id="realTimeMonitoring" checked>
                <label class="form-check-label" for="realTimeMonitoring">Enable Real-time Monitoring</label>
            </div>
        </div>
        <div class="col-md-6 mb-3">
            <div class="form-check form-switch">
                <input class="form-check-input" type="checkbox" id="autoAlerting">
                <label class="form-check-label" for="autoAlerting">Enable Auto Alerting</label>
            </div>
        </div>
    </div>
</div>

<!-- Database Management -->
<div class="table-container mb-4">
    <h5><i class="fas fa-database me-2"></i>Database Management & Statistics</h5>
    <div id="dbStats">
        <div class="spinner-border" role="status"><span class="visually-hidden">Loading...</span></div>
    </div>
    
    <div class="row mt-4">
        <div class="col-md-4 mb-3">
            <button class="btn btn-outline-primary w-100" onclick="backupDatabase()">
                <i class="fas fa-download me-2"></i>Backup Database
            </button>
        </div>
        <div class="col-md-4 mb-3">
            <button class="btn btn-outline-warning w-100" onclick="optimizeDatabase()">
                <i class="fas fa-tools me-2"></i>Optimize Database
            </button>
        </div>
        <div class="col-md-4 mb-3">
            <button class="btn btn-outline-danger w-100" onclick="clearOldLogs()">
                <i class="fas fa-trash me-2"></i>Clear Old Logs
            </button>
        </div>
    </div>
    
    <div class="alert alert-info mt-3">
        <i class="fas fa-info-circle me-2"></i>
        Use the buttons above to manage your database. Backups are stored in the backups/ directory.
    </div>
</div>

<!-- User Management (Admin Only) -->
{% if user.role == 'admin' %}
<div class="table-container">
    <h5><i class="fas fa-users me-2"></i>User Management</h5>
    <table class="table table-hover" id="usersTable">
        <thead>
            <tr>
                <th>Username</th>
                <th>Email</th>
                <th>Role</th>
                <th>Last Login</th>
                <th>Status</th>
                <th>Actions</th>
            </tr>
        </thead>
        <tbody>
            <tr>
                <td colspan="6" class="text-center text-muted">
                    <div class="spinner-border spinner-border-sm" role="status"><span class="visually-hidden">Loading...</span></div>
                    Loading user data...
                </td>
            </tr>
        </tbody>
    </table>
    
    <button class="btn btn-outline-primary" onclick="addNewUser()">
        <i class="fas fa-user-plus me-2"></i>Add New User
    </button>
</div>
{% endif %}

<!-- Playbook Selector Modal -->
<div id="playbookSelectorModal" class="modal fade" tabindex="-1" role="dialog">
    <div class="modal-dialog modal-lg">
        <div class="modal-content">
            <div class="modal-header">
                <h5 class="modal-title">Select Playbooks for Custom Package</h5>
                <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
            </div>
            <div class="modal-body">
                <p><strong>Choose which playbooks to include in your portable package:</strong></p>
                <p class="text-muted">This allows you to deploy only the specific playbooks you need to your network.</p>
                <div id="playbookCheckboxes" class="row g-3">
                    <!-- Checkboxes populated by JavaScript -->
                </div>
            </div>
            <div class="modal-footer">
                <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">Cancel</button>
                <button type="button" class="btn btn-primary" onclick="generateSelectedPackage()">
                    <i class="fas fa-download me-2"></i>Generate Custom Package
                </button>
            </div>
        </div>
    </div>
</div>

<script>
// Load available playbooks for the selector
async function loadPlaybookSelector() {
    try {
        const response = await fetch('/api/playbooks/active');
        const data = await response.json();
        
        const container = document.getElementById('playbookCheckboxes');
        if (!container) return;
        
        container.innerHTML = '';
        
        // Add "All" option
        container.innerHTML += `
            <div class="col-md-6">
                <div class="form-check">
                    <input class="form-check-input playbook-checkbox" type="checkbox" 
                           id="playbook_all" value="all" onchange="toggleAllPlaybooks(this)">
                    <label class="form-check-label" for="playbook_all">
                        <strong>All Playbooks</strong> (Select/Deselect all)
                    </label>
                </div>
            </div>
        `;
        
        // Add individual playbook options
        data.available_types.forEach(ptype => {
            if (ptype === 'all') return;
            
            const typeLabel = ptype.charAt(0).toUpperCase() + ptype.slice(1);
            const icon = getPlaybookIcon(ptype);
            
            container.innerHTML += `
                <div class="col-md-6">
                    <div class="form-check">
                        <input class="form-check-input playbook-checkbox" type="checkbox" 
                               id="playbook_${ptype}" value="${ptype}">
                        <label class="form-check-label" for="playbook_${ptype}">
                            ${icon} ${typeLabel}
                        </label>
                    </div>
                </div>
            `;
        });
    } catch (error) {
        console.error('Error loading playbooks:', error);
    }
}

function getPlaybookIcon(ptype) {
    const icons = {
        'windows': '🪟',
        'linux': '🐧',
        'mac': '🍎',
        'apache': '🔶',
        'nginx': '⚙️',
        'iis': '🪟',
        'dns': '🔍',
        'proxy': '🛡️',
        'fortinet': '🔒',
        'syslog': '📋',
        'osfc': '🔧'
    };
    return icons[ptype] || '📦';
}

function toggleAllPlaybooks(checkbox) {
    const checkboxes = document.querySelectorAll('.playbook-checkbox');
    checkboxes.forEach(cb => {
        if (cb.id !== 'playbook_all') {
            cb.checked = checkbox.checked;
        }
    });
}

async function generateSelectedPackage() {
    const checkboxes = document.querySelectorAll('.playbook-checkbox:checked');
    const selected = Array.from(checkboxes)
        .map(cb => cb.value)
        .filter(v => v !== 'all');
    
    if (selected.length === 0) {
        alert('Please select at least one playbook');
        return;
    }
    
    try {
        const response = await fetch('/api/playbooks/package', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({ selected_types: selected })
        });
        
        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.error || 'Failed to generate package');
        }
        
        // Download the file
        const blob = await response.blob();
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `plug_and_play_${selected.join('_')}.zip`;
        document.body.appendChild(a);
        a.click();
        a.remove();
        window.URL.revokeObjectURL(url);
        
        // Close modal
        const modal = bootstrap.Modal.getInstance(document.getElementById('playbookSelectorModal'));
        if (modal) modal.hide();
        
        alert(`✅ Package created with ${selected.join(', ').toUpperCase()} playbooks!`);
    } catch (error) {
        alert('❌ Error: ' + error.message);
    }
}

// Initialize selector when page loads
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', loadPlaybookSelector);
} else {
    loadPlaybookSelector();
}
</script>
    
    fetch('/api/admin/settings', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify(data)
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            alert('✅ Settings saved successfully!');
        } else {
            alert('❌ Error: ' + data.error);
        }
    })
    .catch(error => {
        alert('❌ Error saving settings: ' + error.message);
    });
}

function applyPlaybookSelection() {
    const type = document.getElementById('activePlaybookType').value;
    fetch('/api/playbooks/active', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ playbook_type: type })
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            alert(`✅ Active playbook set to ${data.active_playbook_type} with ${data.rule_count} rules`);
        } else {
            alert('❌ Error: ' + (data.error || 'Failed to apply selection'));
        }
    })
    .catch(error => {
        alert('❌ Error applying playbook: ' + error.message);
    });
}

function downloadPlaybookPackage() {
    const type = document.getElementById('activePlaybookType').value;
    fetch(`/api/playbooks/package?type=${encodeURIComponent(type)}`)
        .then(response => {
            if (!response.ok) throw new Error('Failed to generate package');
            return response.blob();
        })
        .then(blob => {
            const url = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = `plug_and_play_${type}.zip`;
            document.body.appendChild(a);
            a.click();
            a.remove();
            window.URL.revokeObjectURL(url);
        })
        .catch(error => alert('❌ Error downloading package: ' + error.message));
}

function downloadScopedLogs() {
    const type = document.getElementById('activePlaybookType').value;
    fetch(`/api/playbooks/logs?type=${encodeURIComponent(type)}`)
        .then(response => {
            if (!response.ok) throw new Error('Failed to export logs');
            return response.blob();
        })
        .then(blob => {
            const url = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = `logs_${type}.csv`;
            document.body.appendChild(a);
            a.click();
            a.remove();
            window.URL.revokeObjectURL(url);
        })
        .catch(error => alert('❌ Error downloading logs: ' + error.message));
}

function backupDatabase() {
    if (confirm('Create a backup of the database? This may take a moment.')) {
        fetch('/api/admin/database', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({ action: 'backup' })
        })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                alert('✅ Database backup created: ' + data.backup_file);
            } else {
                alert('❌ Error: ' + data.error);
            }
        })
        .catch(error => {
            alert('❌ Error creating backup: ' + error.message);
        });
    }
}

function optimizeDatabase() {
    if (confirm('Optimize database for better performance? This may take a moment.')) {
        fetch('/api/admin/database', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({ action: 'optimize' })
        })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                alert('✅ Database optimized successfully!');
            } else {
                alert('❌ Error: ' + data.error);
            }
        })
        .catch(error => {
            alert('❌ Error optimizing database: ' + error.message);
        });
    }
}

function clearOldLogs() {
    const days = prompt('Delete logs older than how many days?', '30');
    if (days !== null && !isNaN(days) && days > 0) {
        if (confirm('This will permanently delete ' + days + ' days worth of logs. Are you sure?')) {
            fetch('/api/admin/database', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({ action: 'clear_old_logs', days: parseInt(days) })
            })
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    alert('✅ Successfully deleted ' + data.deleted + ' old log entries!');
                } else {
                    alert('❌ Error: ' + data.error);
                }
            })
            .catch(error => {
                alert('❌ Error clearing logs: ' + error.message);
            });
        }
    }
}

function loadDatabaseStats() {
    fetch('/api/admin/database', {
        method: 'GET',
        headers: {'Content-Type': 'application/json'}
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            const stats = data.stats;
            document.getElementById('dbStats').innerHTML = `
                <div class="row">
                    <div class="col-md-3">
                        <div class="stat-card">
                            <h6>Log Entries</h6>
                            <h3>${stats.log_entries.toLocaleString()}</h3>
                        </div>
                    </div>
                    <div class="col-md-3">
                        <div class="stat-card">
                            <h6>Alerts</h6>
                            <h3>${stats.alerts.toLocaleString()}</h3>
                        </div>
                    </div>
                    <div class="col-md-3">
                        <div class="stat-card">
                            <h6>Users</h6>
                            <h3>${stats.users.toLocaleString()}</h3>
                        </div>
                    </div>
                    <div class="col-md-3">
                        <div class="stat-card">
                            <h6>Database Size</h6>
                            <h3>${stats.database_size_mb.toFixed(2)} MB</h3>
                        </div>
                    </div>
                </div>
            `;
        }
    });
}

function loadUserManagement() {
    fetch('/api/admin/users', {
        method: 'GET',
        headers: {'Content-Type': 'application/json'}
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            const tbody = document.querySelector('#usersTable tbody');
            tbody.innerHTML = '';
            
            data.users.forEach(user => {
                const row = document.createElement('tr');
                row.innerHTML = `
                    <td>${user.username}</td>
                    <td>${user.email}</td>
                    <td>
                        <select class="form-select form-select-sm" onchange="updateUserRole(${user.id}, this.value)">
                            <option value="admin" ${user.role === 'admin' ? 'selected' : ''}>Admin</option>
                            <option value="analyst" ${user.role === 'analyst' ? 'selected' : ''}>Analyst</option>
                            <option value="viewer" ${user.role === 'viewer' ? 'selected' : ''}>Viewer</option>
                        </select>
                    </td>
                    <td>${user.last_login || 'Never'}</td>
                    <td><span class="badge bg-success">Active</span></td>
                    <td>
                        <button class="btn btn-sm btn-outline-danger" onclick="deleteUser(${user.id}, '${user.username}')">
                            <i class="fas fa-trash"></i>
                        </button>
                    </td>
                `;
                tbody.appendChild(row);
            });
        }
    });
}

function updateUserRole(userId, newRole) {
    fetch('/api/admin/users', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ action: 'update_role', user_id: userId, role: newRole })
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            alert('✅ User role updated!');
        } else {
            alert('❌ Error: ' + data.error);
        }
    });
}

function deleteUser(userId, username) {
    if (confirm('Delete user ' + username + '? This action cannot be undone.')) {
        fetch('/api/admin/users', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({ action: 'delete', user_id: userId })
        })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                alert('✅ User deleted!');
                loadUserManagement();
            } else {
                alert('❌ Error: ' + data.error);
            }
        });
    }
}

function addNewUser() {
    const username = prompt('Enter username:');
    if (!username) return;
    const email = prompt('Enter email:');
    if (!email) return;
    const password = prompt('Enter password:');
    if (!password) return;
    
    fetch('/api/admin/users', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({
            action: 'create',
            username: username,
            email: email,
            password: password,
            role: 'analyst'
        })
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            alert('✅ User created successfully!');
            loadUserManagement();
        } else {
            alert('❌ Error: ' + data.error);
        }
    });
}

// Load data on page load
document.addEventListener('DOMContentLoaded', function() {
    loadDatabaseStats();
    loadUserManagement();
    setInterval(loadDatabaseStats, 30000); // Refresh every 30 seconds
});
</script>
{% endblock %}
'''

IOC_DETECTION_TEMPLATE = '''
{% extends "base.html" %}
{% block title %}IOC Detection{% endblock %}
{% block content %}
{% macro attack(row) %}
{% if row.tactics %}
<div style="line-height:1.25">
  {% for t in row.techniques %}<code class="small">{{ t }}</code> {% endfor %}
  <br>{% for t in row.tactics %}<span class="badge bg-dark" style="font-size:0.7rem;">{{ t }}</span> {% endfor %}
  {% if row.kill_chains %}<br><small class="text-muted">{{ row.kill_chains|join(' / ') }}</small>{% endif %}
</div>
{% else %}<span class="text-muted">-</span>{% endif %}
{% endmacro %}
<div class="dashboard-header mb-4">
    <h2><i class="fas fa-biohazard me-2"></i>IOC Detection - Indicators of Compromise</h2>
    <p class="text-muted">Real-time monitoring and detection of malicious indicators across your infrastructure</p>
</div>

<!-- IOC Statistics Cards -->
<div class="row mb-4">
    <div class="col-md-3 mb-3">
        <div class="stat-card critical">
            <h6 class="text-muted mb-2">Malicious IPs</h6>
            <h3>{{ ioc_stats.unique_malicious_ips or 0 }}</h3>
            <small><i class="fas fa-network-wired me-1"></i>Unique Sources</small>
        </div>
    </div>
    <div class="col-md-3 mb-3">
        <div class="stat-card warning">
            <h6 class="text-muted mb-2">Suspicious URLs</h6>
            <h3>{{ ioc_stats.suspicious_url_count or 0 }}</h3>
            <small><i class="fas fa-link me-1"></i>Potential C2/Phishing</small>
        </div>
    </div>
    <div class="col-md-3 mb-3">
        <div class="stat-card high">
            <h6 class="text-muted mb-2">Failed Logins</h6>
            <h3>{{ ioc_stats.failed_login_attempts or 0 }}</h3>
            <small><i class="fas fa-user-lock me-1"></i>Brute Force Attempts</small>
        </div>
    </div>
    <div class="col-md-3 mb-3">
        <div class="stat-card danger">
            <h6 class="text-muted mb-2">Malware Detections</h6>
            <h3>{{ ioc_stats.malware_detections or 0 }}</h3>
            <small><i class="fas fa-virus me-1"></i>Malicious Signatures</small>
        </div>
    </div>
</div>

<!-- Malicious IP Addresses -->
<div class="table-container mb-4">
    <h5><i class="fas fa-network-wired me-2"></i>Malicious IP Addresses</h5>
    <div class="table-responsive">
        <table class="table table-hover">
            <thead>
                <tr>
                    <th>IP Address</th>
                    <th>Occurrences</th>
                    <th>Severities</th>
                    <th>Event Types</th>
                    <th>First Seen</th>
                    <th>Last Seen</th>
                    <th>Critical</th>
                    <th>ATT&amp;CK (tactic / technique / kill chain)</th>
                </tr>
            </thead>
            <tbody>
                {% for ip in malicious_ips[:20] %}
                <tr>
                    <td><span class="badge bg-danger">{{ ip.source_ip }}</span></td>
                    <td>{{ ip.occurrences }}</td>
                    <td><small>{{ ip.severities }}</small></td>
                    <td><small>{{ ip.event_types[:50] }}...</small></td>
                    <td><small>{{ ip.first_seen }}</small></td>
                    <td><small>{{ ip.last_seen }}</small></td>
                    <td><span class="badge bg-dark">{{ ip.critical_count }}</span></td>
                    <td>{{ attack(ip) }}</td>
                </tr>
                {% else %}
                <tr><td colspan="8" class="text-center text-muted">No malicious IPs detected</td></tr>
                {% endfor %}
            </tbody>
        </table>
    </div>
</div>

<!-- Port Scanning Detection -->
<div class="table-container mb-4">
    <h5><i class="fas fa-radar me-2"></i>Port Scanning Activity</h5>
    <div class="table-responsive">
        <table class="table table-hover">
            <thead>
                <tr>
                    <th>Source IP</th>
                    <th>Destination IP</th>
                    <th>Unique Ports</th>
                    <th>Total Attempts</th>
                    <th>First Seen</th>
                    <th>Last Seen</th>
                    <th>ATT&amp;CK (tactic / technique / kill chain)</th>
                </tr>
            </thead>
            <tbody>
                {% for scan in port_scans[:15] %}
                <tr>
                    <td><span class="badge bg-warning text-dark">{{ scan.source_ip }}</span></td>
                    <td>{{ scan.dest_ip or 'N/A' }}</td>
                    <td><span class="badge bg-primary">{{ scan.unique_ports }}</span></td>
                    <td>{{ scan.total_attempts }}</td>
                    <td><small>{{ scan.first_seen }}</small></td>
                    <td><small>{{ scan.last_seen }}</small></td>
                    <td>{{ attack(scan) }}</td>
                </tr>
                {% else %}
                <tr><td colspan="7" class="text-center text-muted">No port scanning detected</td></tr>
                {% endfor %}
            </tbody>
        </table>
    </div>
</div>

<!-- Brute Force Indicators -->
<div class="table-container mb-4">
    <h5><i class="fas fa-user-shield me-2"></i>Brute Force Attack Indicators</h5>
    <div class="table-responsive">
        <table class="table table-hover">
            <thead>
                <tr>
                    <th>Source IP</th>
                    <th>Target User</th>
                    <th>Failed Attempts</th>
                    <th>First Attempt</th>
                    <th>Last Attempt</th>
                    <th>Threat Level</th>
                    <th>ATT&amp;CK (tactic / technique / kill chain)</th>
                </tr>
            </thead>
            <tbody>
                {% for bf in brute_force[:15] %}
                <tr>
                    <td><span class="badge bg-danger">{{ bf.source_ip }}</span></td>
                    <td>{{ bf.user or 'Unknown' }}</td>
                    <td><strong>{{ bf.attempts }}</strong></td>
                    <td><small>{{ bf.first_attempt }}</small></td>
                    <td><small>{{ bf.last_attempt }}</small></td>
                    <td>
                        {% if bf.attempts > 20 %}
                        <span class="badge bg-danger">CRITICAL</span>
                        {% elif bf.attempts > 10 %}
                        <span class="badge bg-warning text-dark">HIGH</span>
                        {% else %}
                        <span class="badge bg-info">MEDIUM</span>
                        {% endif %}
                    </td>
                    <td>{{ attack(bf) }}</td>
                </tr>
                {% else %}
                <tr><td colspan="7" class="text-center text-muted">No brute force indicators detected</td></tr>
                {% endfor %}
            </tbody>
        </table>
    </div>
</div>

<!-- Malware Signatures -->
<div class="table-container mb-4">
    <h5><i class="fas fa-virus me-2"></i>Malware & Ransomware Signatures</h5>
    <div class="table-responsive">
        <table class="table table-hover">
            <thead>
                <tr>
                    <th>Timestamp</th>
                    <th>Source</th>
                    <th>Source IP</th>
                    <th>Severity</th>
                    <th>Message</th>
                    <th>ATT&amp;CK (tactic / technique / kill chain)</th>
                </tr>
            </thead>
            <tbody>
                {% for malware in malware_signatures[:15] %}
                <tr>
                    <td><small>{{ malware.timestamp }}</small></td>
                    <td>{{ malware.source_name }}</td>
                    <td>{{ malware.source_ip or 'N/A' }}</td>
                    <td>
                        <span class="badge bg-{{ 'danger' if malware.severity == 'CRITICAL' else 'warning' }}">
                            {{ malware.severity }}
                        </span>
                    </td>
                    <td><small>{{ malware.message[:100] }}...</small></td>
                    <td>{{ attack(malware) }}</td>
                </tr>
                {% else %}
                <tr><td colspan="6" class="text-center text-muted">No malware signatures detected</td></tr>
                {% endfor %}
            </tbody>
        </table>
    </div>
</div>

<!-- Suspicious URLs -->
<div class="table-container mb-4">
    <h5><i class="fas fa-link me-2"></i>Suspicious URLs & Domains</h5>
    <div class="table-responsive">
        <table class="table table-hover">
            <thead>
                <tr>
                    <th>Timestamp</th>
                    <th>Source</th>
                    <th>Severity</th>
                    <th>URL/Domain</th>
                    <th>ATT&amp;CK (tactic / technique / kill chain)</th>
                </tr>
            </thead>
            <tbody>
                {% for url in suspicious_urls[:15] %}
                <tr>
                    <td><small>{{ url.timestamp }}</small></td>
                    <td>{{ url.source_name }}</td>
                    <td><span class="badge bg-warning text-dark">{{ url.severity }}</span></td>
                    <td><code>{{ url.message[:150] }}...</code></td>
                    <td>{{ attack(url) }}</td>
                </tr>
                {% else %}
                <tr><td colspan="5" class="text-center text-muted">No suspicious URLs detected</td></tr>
                {% endfor %}
            </tbody>
        </table>
    </div>
</div>

<!-- Data Exfiltration Indicators -->
<div class="table-container mb-4">
    <h5><i class="fas fa-upload me-2"></i>Data Exfiltration Indicators</h5>
    <div class="table-responsive">
        <table class="table table-hover">
            <thead>
                <tr>
                    <th>Source IP</th>
                    <th>Destination IP</th>
                    <th>Transfer Count</th>
                    <th>Last Transfer</th>
                    <th>ATT&amp;CK (tactic / technique / kill chain)</th>
                </tr>
            </thead>
            <tbody>
                {% for exfil in exfiltration[:10] %}
                <tr>
                    <td><span class="badge bg-danger">{{ exfil.source_ip }}</span></td>
                    <td>{{ exfil.dest_ip or 'N/A' }}</td>
                    <td><strong>{{ exfil.transfer_count }}</strong></td>
                    <td><small>{{ exfil.last_transfer }}</small></td>
                    <td>{{ attack(exfil) }}</td>
                </tr>
                {% else %}
                <tr><td colspan="5" class="text-center text-muted">No exfiltration indicators detected</td></tr>
                {% endfor %}
            </tbody>
        </table>
    </div>
</div>

{% endblock %}
'''

THREATS_TEMPLATE = '''
{% extends "base.html" %}
{% block title %}Threat Detection{% endblock %}
{% block content %}
<style>
    .threat-card { --accent: var(--brand); margin-bottom: 15px; }
    .threat-card::before { content: ''; position: absolute; left: 0; top: 16px; bottom: 16px; width: 3px; border-radius: 0 3px 3px 0; background: var(--accent); }
    .threat-card:hover { transform: translateY(-2px); border-color: var(--brand-line); }
    .threat-card.critical { --accent: var(--critical); }
    .threat-card.high { --accent: var(--high); }
    .threat-card.medium { --accent: var(--medium); }
    .threat-card.low { --accent: var(--low); }
    .threat-card .text-white, .threat-card h3, .threat-card h4, .threat-card h5 { color: var(--text) !important; }
    .attack-timeline { position: relative; padding-left: 30px; }
    .attack-timeline:before { content: ''; position: absolute; left: 15px; top: 0; bottom: 0; width: 2px; background: var(--border); }
    .attack-timeline .timeline-item { position: relative; margin-bottom: 15px; padding-left: 0; }
    .attack-timeline .timeline-item::before { left: -22px; top: 6px; }
</style>

<div class="d-flex justify-content-between align-items-center mb-4">
    <h2><i class="fas fa-exclamation-triangle me-2"></i>Threat Detection Dashboard</h2>
    <div class="btn-group">
        <button class="btn btn-primary" onclick="refreshThreats()">
            <i class="fas fa-sync me-2"></i>Refresh
        </button>
        <button class="btn btn-success" onclick="exportThreatReport()">
            <i class="fas fa-download me-2"></i>Export
        </button>
        <button class="btn btn-danger" onclick="runThreatHunt()">
            <i class="fas fa-search me-2"></i>Threat Hunt
        </button>
    </div>
</div>

<!-- Threat Summary Cards -->
<div class="row mb-4">
    <div class="col-md-3">
        <div class="threat-card critical">
            <div class="d-flex justify-content-between align-items-center">
                <div>
                    <h6 class="mb-1">Active Threats</h6>
                    <h3 id="activeThreats">0</h3>
                </div>
                <i class="fas fa-fire fa-2x"></i>
            </div>
            <small>Threats detected in last 24h</small>
        </div>
    </div>
    
    <div class="col-md-3">
        <div class="threat-card high">
            <div class="d-flex justify-content-between align-items-center">
                <div>
                    <h6 class="mb-1">Critical Events</h6>
                    <h3 id="criticalEvents">0</h3>
                </div>
                <i class="fas fa-exclamation-circle fa-2x"></i>
            </div>
            <small>CRITICAL severity events</small>
        </div>
    </div>
    
    <div class="col-md-3">
        <div class="threat-card medium">
            <div class="d-flex justify-content-between align-items-center">
                <div>
                    <h6 class="mb-1">Unique TTPs</h6>
                    <h3 id="uniqueTTPs">0</h3>
                </div>
                <i class="fas fa-crosshairs fa-2x"></i>
            </div>
            <small>MITRE ATT&CK techniques</small>
        </div>
    </div>
    
    <div class="col-md-3">
        <div class="threat-card">
            <div class="d-flex justify-content-between align-items-center">
                <div>
                    <h6 class="mb-1">Top Source IP</h6>
                    <h5 id="topSourceIP">-</h5>
                </div>
                <i class="fas fa-network-wired fa-2x"></i>
            </div>
            <small>Most active threat source</small>
        </div>
    </div>
</div>

<div class="row">
    <!-- Left Column: Detected Threats -->
    <div class="col-lg-8">
        <!-- Real-time Threat Feed -->
        <div class="table-container mb-4">
            <div class="d-flex justify-content-between align-items-center mb-3">
                <h5><i class="fas fa-rss me-2"></i>Real-time Threat Feed</h5>
                <div class="form-check form-switch">
                    <input class="form-check-input" type="checkbox" id="autoRefresh" checked>
                    <label class="form-check-label" for="autoRefresh">Auto-refresh (30s)</label>
                </div>
            </div>
            <div id="threatFeed" class="attack-timeline" style="max-height: 400px; overflow-y: auto;">
                <div class="text-center py-4">
                    <div class="spinner-border" role="status">
                        <span class="visually-hidden">Loading threats...</span>
                    </div>
                </div>
            </div>
        </div>
        
        <!-- Threat Analysis -->
        <div class="table-container mb-4">
            <h5><i class="fas fa-chart-pie me-2"></i>Threat Analysis</h5>
            <div class="row">
                <div class="col-md-6">
                    <canvas id="severityChart" height="200"></canvas>
                </div>
                <div class="col-md-6">
                    <canvas id="ttpChart" height="200"></canvas>
                </div>
            </div>
        </div>
    </div>
    
    <!-- Right Column: Threat Intelligence & Actions -->
    <div class="col-lg-4">
        <!-- Threat Intelligence Panel -->
        <div class="table-container mb-4">
            <h5><i class="fas fa-brain me-2"></i>Threat Intelligence</h5>
            <div id="threatIntelligence">
                <div class="alert alert-info">
                    <i class="fas fa-info-circle me-2"></i>
                    Loading threat intelligence data...
                </div>
            </div>
        </div>
        
        <!-- Quick Actions -->
        <div class="table-container mb-4">
            <h5><i class="fas fa-bolt me-2"></i>Quick Actions</h5>
            <div class="d-grid gap-2">
                <button class="btn btn-outline-primary" onclick="runCustomSearch()">
                    <i class="fas fa-search me-2"></i>Custom Threat Search
                </button>
                <button class="btn btn-outline-success" onclick="generateThreatReport()">
                    <i class="fas fa-file-export me-2"></i>Generate Report
                </button>
                <button class="btn btn-outline-warning" onclick="isolateThreatSource()">
                    <i class="fas fa-shield-alt me-2"></i>Isolate Threat
                </button>
                <button class="btn btn-outline-danger" onclick="clearAllThreats()">
                    <i class="fas fa-trash me-2"></i>Clear All Threats
                </button>
            </div>
        </div>
        
        <!-- Threat Statistics -->
        <div class="table-container">
            <h5><i class="fas fa-chart-bar me-2"></i>Threat Statistics</h5>
            <div id="threatStats">
                <div class="spinner-border spinner-border-sm" role="status">
                    <span class="visually-hidden">Loading...</span>
                </div>
            </div>
        </div>
    </div>
</div>

<!-- Detected TTPs Table -->
<div class="table-container mb-4">
    <div class="d-flex justify-content-between align-items-center mb-3">
        <h5><i class="fas fa-list-alt me-2"></i>Detected MITRE ATT&CK TTPs</h5>
        <div class="btn-group">
            <button class="btn btn-sm btn-outline-secondary" onclick="filterTTPs('all')">All</button>
            <button class="btn btn-sm btn-outline-danger" onclick="filterTTPs('critical')">Critical</button>
            <button class="btn btn-sm btn-outline-warning" onclick="filterTTPs('high')">High</button>
            <button class="btn btn-sm btn-outline-info" onclick="filterTTPs('medium')">Medium</button>
        </div>
    </div>
    <div class="table-responsive">
        <table class="table table-hover" id="ttpTable">
            <thead>
                <tr>
                    <th>TTP ID</th>
                    <th>Technique</th>
                    <th>Count</th>
                    <th>Severity</th>
                    <th>First Seen</th>
                    <th>Last Seen</th>
                    <th>Source IPs</th>
                    <th>Actions</th>
                </tr>
            </thead>
            <tbody id="ttpTableBody">
                <tr><td colspan="8" class="text-center">Loading TTP data...</td></tr>
            </tbody>
        </table>
    </div>
</div>

<!-- Threat Timeline -->
<div class="table-container">
    <h5><i class="fas fa-timeline me-2"></i>Threat Timeline (Last 7 Days)</h5>
    <div style="height: 300px;">
        <canvas id="threatTimelineChart"></canvas>
    </div>
</div>

<script src="https://cdn.jsdelivr.net/npm/chart.js@3.7.0/dist/chart.min.js"></script>
<script>
let refreshInterval;
let threatData = {};
let charts = {};

// Initialize on page load
document.addEventListener('DOMContentLoaded', function() {
    loadThreatData();
    setupAutoRefresh();
    setupCharts();
});

// Load all threat data
function loadThreatData() {
    Promise.all([
        fetch('/api/threats/summary').then(r => r.json()),
        fetch('/api/threats/recent').then(r => r.json()),
        fetch('/api/threats/ttp-detections').then(r => r.json()),
        fetch('/api/threats/timeline').then(r => r.json()),
        fetch('/api/threats/intelligence').then(r => r.json())
    ]).then(([summary, recent, ttps, timeline, intelligence]) => {
        // Handle response format - some endpoints return objects, some return arrays
        threatData = { 
            summary: summary,
            recent: Array.isArray(recent) ? recent : (recent.threats || []),
            ttps: Array.isArray(ttps) ? ttps : (ttps.ttps || []),
            timeline: Array.isArray(timeline) ? timeline : (timeline.timeline || []),
            intelligence: Array.isArray(intelligence) ? intelligence : (intelligence.intelligence || [])
        };
        updateUI();
    }).catch(error => {
        console.error('Error loading threat data:', error);
        showToast('Failed to load threat data', 'danger');
    });
}

// Update UI with loaded data
function updateUI() {
    try {
        // Update summary cards
        if (threatData.summary) {
            document.getElementById('activeThreats').textContent = 
                threatData.summary.active_threats || 0;
            document.getElementById('criticalEvents').textContent = 
                threatData.summary.critical_events || 0;
            document.getElementById('uniqueTTPs').textContent = 
                threatData.summary.unique_ttps || 0;
            document.getElementById('topSourceIP').textContent = 
                threatData.summary.top_source_ip || '-';
        }
        
        // Update threat feed
        updateThreatFeed(threatData.recent || []);
        
        // Update TTP table
        updateTTPTable(threatData.ttps || []);
        
        // Update threat intelligence
        updateThreatIntelligence(threatData.intelligence || []);
        
        // Update threat stats
        updateThreatStats(threatData.summary || {});
        
        // Update charts
        updateCharts();
    } catch (error) {
        console.error('Error updating UI:', error);
        showToast('Error updating threat dashboard', 'danger');
    }
}

// Update threat feed
function updateThreatFeed(threats) {
    const feed = document.getElementById('threatFeed');
    if (!feed) return;
    
    if (!threats || !Array.isArray(threats) || threats.length === 0) {
        feed.innerHTML = '<div class="alert alert-info">No recent threats detected</div>';
        return;
    }
    
    let html = '';
    threats.slice(0, 20).forEach(threat => {
        const severityClass = (threat.severity || 'INFO').toLowerCase();
        const time = threat.timestamp ? new Date(threat.timestamp).toLocaleTimeString() : 'N/A';
        
        html += `
            <div class="timeline-item ${severityClass}">
                <div class="card mb-2">
                    <div class="card-body p-2">
                        <div class="d-flex justify-content-between">
                            <small class="text-${severityClass}">
                                <i class="fas fa-${severityClass === 'critical' ? 'fire' : severityClass === 'high' ? 'exclamation-triangle' : 'info-circle'}"></i>
                                <strong>${threat.severity || 'INFO'}</strong>
                            </small>
                            <small class="text-muted">${time}</small>
                        </div>
                        <small class="d-block">${esc(threat.message || 'No message')}</small>
                        <div class="mt-1">
                            <small><strong>Source:</strong> ${esc(threat.source_ip || 'Unknown')} | ${esc(threat.source_name || 'Unknown')}</small>
                        </div>
                        ${threat.ttp_match ? `<div class="mt-1"><span class="ttp-badge">${esc(threat.ttp_match)}</span></div>` : ''}
                        ${threat.tactic ? `<div class="mt-1"><small>
                            ${threat.technique_id ? `<code>${esc(threat.technique_id)}</code> ` : ''}
                            <span class="badge bg-dark">${esc(threat.tactic)}</span>
                            ${threat.kill_chain ? `<span class="text-muted">&middot; ${esc(threat.kill_chain)}</span>` : ''}
                        </small></div>` : ''}
                    </div>
                </div>
            </div>
        `;
    });
    
    feed.innerHTML = html;
}

// Escape untrusted (log-derived) text before it is placed into innerHTML.
function esc(v) {
    return String(v === null || v === undefined ? '' : v)
        .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;').replace(/'/g, '&#39;');
}

// Update TTP table
function updateTTPTable(ttps) {
    const tbody = document.getElementById('ttpTableBody');
    if (!ttps || ttps.length === 0) {
        tbody.innerHTML = '<tr><td colspan="8" class="text-center">No TTP detections</td></tr>';
        return;
    }
    
    let html = '';
    ttps.forEach(ttp => {
        const severity = ttp.severity || 'MEDIUM';
        const severityClass = severity.toLowerCase();
        const severityColors = {
            'critical': 'danger',
            'high': 'warning',
            'medium': 'info',
            'low': 'success'
        };
        
        html += `
            <tr>
                <td><span class="badge bg-dark">${esc(ttp.id || 'N/A')}</span></td>
                <td>
                    <strong>${esc(ttp.name || 'Unknown Technique')}</strong><br>
                    <small class="text-muted">${esc(ttp.description || '')}</small>
                    ${ttp.tactic ? `<br><span class="badge bg-dark">${esc(ttp.tactic)}</span>
                        ${ttp.kill_chain ? `<small class="text-muted">&middot; ${esc(ttp.kill_chain)}</small>` : ''}` : ''}
                </td>
                <td><span class="badge bg-primary">${ttp.count || 0}</span></td>
                <td>
                    <span class="badge bg-${severityColors[severityClass] || 'info'}">
                        ${severity}
                    </span>
                </td>
                <td><small>${esc(ttp.first_seen || 'N/A')}</small></td>
                <td><small>${esc(ttp.last_seen || 'N/A')}</small></td>
                <td>
                    <small>${ttp.source_ips ? esc(ttp.source_ips.split(',').slice(0, 3).join(', ')) : 'N/A'}</small>
                    ${ttp.source_ips && ttp.source_ips.split(',').length > 3 ? 
                      `<br><small class="text-muted">+${ttp.source_ips.split(',').length - 3} more</small>` : ''}
                </td>
                <td>
                    <button class="btn btn-sm btn-outline-info" onclick="investigateTTP(this.dataset.ttp)" data-ttp="${esc(ttp.id || '')}">
                        <i class="fas fa-search"></i>
                    </button>
                    <button class="btn btn-sm btn-outline-warning" onclick="createRuleFromTTP(this.dataset.ttp)" data-ttp="${esc(ttp.id || '')}">
                        <i class="fas fa-shield-alt"></i>
                    </button>
                </td>
            </tr>
        `;
    });
    
    tbody.innerHTML = html;
}

// Filter TTPs by severity
function filterTTPs(severity) {
    const rows = document.querySelectorAll('#ttpTableBody tr');
    rows.forEach(row => {
        if (severity === 'all') {
            row.style.display = '';
        } else {
            const severityText = row.querySelector('td:nth-child(4)').textContent.toLowerCase();
            row.style.display = severityText.includes(severity) ? '' : 'none';
        }
    });
}

// Setup charts (colors come from the active theme and follow theme changes)
function setupCharts() {
    charts.severity = Theme.chart('severityChart', function (p) {
        var cols = [p.sev.CRITICAL, p.sev.HIGH, p.sev.MEDIUM, p.sev.LOW, p.sev.INFO];
        return {
            type: 'doughnut',
            data: { labels: ['Critical', 'High', 'Medium', 'Low', 'Info'], datasets: [{ data: [0, 0, 0, 0, 0], backgroundColor: cols, borderColor: p.surface, borderWidth: 2 }] },
            options: { responsive: true, cutout: '62%', plugins: { legend: { position: 'bottom' } } }
        };
    });

    charts.ttp = Theme.chart('ttpChart', function (p) {
        return {
            type: 'bar',
            data: { labels: [], datasets: [{ label: 'TTP Detections', data: [], backgroundColor: Theme.alpha(p.brand, 0.75), borderColor: p.brand, borderWidth: 1, borderRadius: 4 }] },
            options: { responsive: true, scales: { y: { beginAtZero: true } } }
        };
    });

    charts.timeline = Theme.chart('threatTimelineChart', function (p) {
        return {
            type: 'line',
            data: { labels: [], datasets: [{ label: 'Threats', data: [], borderColor: p.sev.CRITICAL, backgroundColor: Theme.alpha(p.sev.CRITICAL, 0.12), fill: true, tension: 0.35, pointRadius: 2 }] },
            options: { responsive: true, scales: { y: { beginAtZero: true } } }
        };
    });
}

// Update charts with data
function updateCharts() {
    try {
        if (!threatData.summary) return;
        
        // Update severity chart
        if (charts.severity && threatData.summary.severity_distribution) {
            const dist = threatData.summary.severity_distribution;
            charts.severity.data.datasets[0].data = [
                dist.critical || 0,
                dist.high || 0,
                dist.medium || 0,
                dist.low || 0,
                dist.info || 0
            ];
            charts.severity.update();
        }
        
        // Update TTP chart (top 10)
        if (charts.ttp && threatData.ttps && Array.isArray(threatData.ttps)) {
            const topTTPs = threatData.ttps.slice(0, 10);
            charts.ttp.data.labels = topTTPs.map(t => t.name?.substring(0, 20) || 'Unknown');
            charts.ttp.data.datasets[0].data = topTTPs.map(t => t.count || 0);
            charts.ttp.update();
        }
        
        // Update timeline chart
        if (charts.timeline && threatData.timeline && Array.isArray(threatData.timeline)) {
            charts.timeline.data.labels = threatData.timeline.map(t => t.time || t.date);
            charts.timeline.data.datasets[0].data = threatData.timeline.map(t => t.count || 0);
            charts.timeline.update();
        }
    } catch (error) {
        console.error('Error updating charts:', error);
    }
}

// Update threat intelligence
function updateThreatIntelligence(intelligence) {
    const container = document.getElementById('threatIntelligence');
    if (!intelligence || !intelligence.length) {
        container.innerHTML = '<div class="alert alert-info">No threat intelligence available</div>';
        return;
    }
    
    let html = '<div class="list-group">';
    intelligence.slice(0, 5).forEach(item => {
        html += `
            <div class="list-group-item">
                <div class="d-flex w-100 justify-content-between">
                    <h6 class="mb-1">${esc(item.title || 'Threat Alert')}</h6>
                    <small class="text-muted">${esc(item.date || 'Recently')}</small>
                </div>
                <p class="mb-1">${esc(item.description || 'No description')}</p>
                <small><strong>Source:</strong> ${esc(item.source || 'Unknown')}</small>
            </div>
        `;
    });
    html += '</div>';
    container.innerHTML = html;
}

// Update threat statistics
function updateThreatStats(summary) {
    const container = document.getElementById('threatStats');
    if (!summary) return;
    
    const stats = `
        <div class="row text-center">
            <div class="col-6 mb-2">
                <div class="p-2 bg-light rounded">
                    <small class="text-muted d-block">Total Threats</small>
                    <strong>${summary.total_threats || 0}</strong>
                </div>
            </div>
            <div class="col-6 mb-2">
                <div class="p-2 bg-light rounded">
                    <small class="text-muted d-block">Attack Sources</small>
                    <strong>${summary.unique_sources || 0}</strong>
                </div>
            </div>
            <div class="col-6 mb-2">
                <div class="p-2 bg-light rounded">
                    <small class="text-muted d-block">Affected Users</small>
                    <strong>${summary.affected_users || 0}</strong>
                </div>
            </div>
            <div class="col-6 mb-2">
                <div class="p-2 bg-light rounded">
                    <small class="text-muted d-block">Avg Severity</small>
                    <strong>${summary.avg_severity || 'Low'}</strong>
                </div>
            </div>
        </div>
    `;
    container.innerHTML = stats;
}

// Setup auto-refresh
function setupAutoRefresh() {
    const autoRefresh = document.getElementById('autoRefresh');
    autoRefresh.addEventListener('change', function() {
        if (this.checked) {
            startAutoRefresh();
        } else {
            stopAutoRefresh();
        }
    });
    startAutoRefresh();
}

function startAutoRefresh() {
    if (refreshInterval) clearInterval(refreshInterval);
    refreshInterval = setInterval(loadThreatData, 30000);
}

function stopAutoRefresh() {
    if (refreshInterval) clearInterval(refreshInterval);
}

// Action functions
function refreshThreats() {
    loadThreatData();
    showToast('Threat data refreshed', 'success');
}

function exportThreatReport() {
    window.location.href = '/api/threats/export?format=pdf';
}

function runThreatHunt() {
    showToast('Starting threat hunt...', 'info');
    fetch('/api/threats/hunt', { method: 'POST' })
        .then(r => r.json())
        .then(data => {
            if (data.success) {
                showToast(`Threat hunt completed: ${data.found} threats found`, 'success');
                loadThreatData();
            } else {
                showToast('Threat hunt failed', 'danger');
            }
        })
        .catch(() => showToast('Error running threat hunt', 'danger'));
}

function runCustomSearch() {
    const query = prompt('Enter search query (IP, user, TTP, etc.):');
    if (query) {
        window.location.href = `/logs?search=${encodeURIComponent(query)}`;
    }
}

function generateThreatReport() {
    fetch('/api/threats/report', { method: 'POST' })
        .then(r => r.json())
        .then(data => {
            if (data.success) {
                showToast('Threat report generated successfully', 'success');
                window.open(`/api/threats/report/${data.report_id}`, '_blank');
            } else {
                showToast('Failed to generate report', 'danger');
            }
        });
}

function isolateThreatSource() {
    const source = prompt('Enter source IP to isolate:');
    if (source && confirm(`Isolate ${source}? This will block all traffic from this IP.`)) {
        fetch('/api/threats/isolate', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ source_ip: source })
        })
        .then(r => r.json())
        .then(data => {
            if (data.success) {
                showToast(`Successfully isolated ${source}`, 'success');
            } else {
                showToast(`Failed to isolate ${source}: ${data.error}`, 'danger');
            }
        });
    }
}

function clearAllThreats() {
    if (confirm('Clear all threat data? This will reset threat counters but keep log data.')) {
        fetch('/api/threats/clear', { method: 'POST' })
            .then(r => r.json())
            .then(data => {
                if (data.success) {
                    showToast('All threats cleared', 'success');
                    loadThreatData();
                } else {
                    showToast('Failed to clear threats', 'danger');
                }
            });
    }
}

function investigateTTP(ttpId) {
    window.location.href = `/logs?search=${encodeURIComponent(ttpId)}`;
}

function createRuleFromTTP(ttpId) {
    fetch(`/api/threats/ttp/${ttpId}/create-rule`, { method: 'POST' })
        .then(r => r.json())
        .then(data => {
            if (data.success) {
                showToast('Custom rule created from TTP', 'success');
            } else {
                showToast('Failed to create rule', 'danger');
            }
        });
}

// Utility functions
function showToast(message, type = 'info') {
    const toast = document.createElement('div');
    toast.className = `toast align-items-center text-white bg-${type} border-0`;
    toast.setAttribute('role', 'alert');
    toast.setAttribute('aria-live', 'assertive');
    toast.setAttribute('aria-atomic', 'true');
    toast.style.cssText = 'position: fixed; top: 20px; right: 20px; z-index: 1050;';
    
    toast.innerHTML = `
        <div class="d-flex">
            <div class="toast-body">
                ${message}
            </div>
            <button type="button" class="btn-close btn-close-white me-2 m-auto" onclick="this.parentElement.parentElement.remove()"></button>
        </div>
    `;
    
    document.body.appendChild(toast);
    
    // Auto remove after 3 seconds
    setTimeout(() => {
        if (toast.parentNode) {
            toast.remove();
        }
    }, 3000);
}

// Clean up on page unload
window.addEventListener('beforeunload', function() {
    stopAutoRefresh();
    Object.values(charts).forEach(chart => chart.destroy());
});
</script>
{% endblock %}
'''

TTP_DETECTION_TEMPLATE = '''
{% extends "base.html" %}
{% block title %}TTP Detection{% endblock %}
{% block content %}
<div class="dashboard-header mb-4">
    <h2><i class="fas fa-project-diagram me-2"></i>TTP Detection - MITRE ATT&CK Framework</h2>
    <p class="text-muted">Tactics, Techniques, and Procedures detection based on MITRE ATT&CK framework</p>
</div>

<!-- TTP Statistics Cards -->
<div class="row mb-4">
    <div class="col-md-3 mb-3">
        <div class="stat-card">
            <h6 class="text-muted mb-2">Unique TTPs</h6>
            <h3>{{ ttp_stats.unique_ttps or 0 }}</h3>
            <small><i class="fas fa-crosshairs me-1"></i>Detected Techniques</small>
        </div>
    </div>
    <div class="col-md-3 mb-3">
        <div class="stat-card warning">
            <h6 class="text-muted mb-2">Total Detections</h6>
            <h3>{{ ttp_stats.total_ttp_detections or 0 }}</h3>
            <small><i class="fas fa-shield-alt me-1"></i>Last 7 Days</small>
        </div>
    </div>
    <div class="col-md-3 mb-3">
        <div class="stat-card critical">
            <h6 class="text-muted mb-2">Attacking IPs</h6>
            <h3>{{ ttp_stats.attacking_ips or 0 }}</h3>
            <small><i class="fas fa-network-wired me-1"></i>Unique Sources</small>
        </div>
    </div>
    <div class="col-md-3 mb-3">
        <div class="stat-card danger">
            <h6 class="text-muted mb-2">Targeted Assets</h6>
            <h3>{{ ttp_stats.targeted_assets or 0 }}</h3>
            <small><i class="fas fa-server me-1"></i>Under Attack</small>
        </div>
    </div>
</div>

<!-- TTP Detections Table -->
<div class="table-container mb-4">
    <h5><i class="fas fa-shield-alt me-2"></i>MITRE ATT&CK TTP Detections</h5>
    <div class="table-responsive">
        <table class="table table-hover">
            <thead>
                <tr>
                    <th>TTP/Technique</th>
                    <th>Detection Count</th>
                    <th>Critical</th>
                    <th>Source IPs</th>
                    <th>First Detected</th>
                    <th>Last Detected</th>
                    <th>Related Playbooks</th>
                </tr>
            </thead>
            <tbody>
                {% for ttp in ttp_detections[:20] %}
                <tr>
                    <td><strong>{{ ttp.ttp_match }}</strong></td>
                    <td><span class="badge bg-primary">{{ ttp.detection_count }}</span></td>
                    <td><span class="badge bg-danger">{{ ttp.critical_detections }}</span></td>
                    <td><small>{{ ttp.source_ips[:100] }}...</small></td>
                    <td><small>{{ ttp.first_detected }}</small></td>
                    <td><small>{{ ttp.last_detected }}</small></td>
                    <td>
                        {% if ttp.playbooks %}
                        <span class="badge bg-info">{{ ttp.playbooks|length }}</span>
                        {% else %}
                        <span class="text-muted">-</span>
                        {% endif %}
                    </td>
                </tr>
                {% else %}
                <tr><td colspan="7" class="text-center text-muted">No TTP detections available</td></tr>
                {% endfor %}
            </tbody>
        </table>
    </div>
</div>

<!-- Attack Chains -->
<div class="table-container mb-4">
    <h5><i class="fas fa-link me-2"></i>Attack Chain Analysis</h5>
    <p class="text-muted small">Sequential TTP progressions indicating multi-stage attacks</p>
    <div class="table-responsive">
        <table class="table table-hover">
            <thead>
                <tr>
                    <th>Source IP</th>
                    <th>TTP Chain</th>
                    <th>TTP Count</th>
                    <th>Duration</th>
                </tr>
            </thead>
            <tbody>
                {% for chain in attack_chains[:15] %}
                <tr>
                    <td><span class="badge bg-danger">{{ chain.source_ip }}</span></td>
                    <td><code style="font-size: 0.85rem;">{{ chain.attack_chain[:200] }}...</code></td>
                    <td><span class="badge bg-warning text-dark">{{ chain.ttp_count }}</span></td>
                    <td><small>{{ chain.chain_start }} → {{ chain.chain_end }}</small></td>
                </tr>
                {% else %}
                <tr><td colspan="4" class="text-center text-muted">No attack chains detected</td></tr>
                {% endfor %}
            </tbody>
        </table>
    </div>
</div>

<!-- TTP Correlations -->
<div class="table-container mb-4">
    <h5><i class="fas fa-sitemap me-2"></i>TTP Correlation Matrix</h5>
    <p class="text-muted small">TTPs frequently appearing together indicate coordinated attack patterns</p>
    <div class="table-responsive">
        <table class="table table-hover">
            <thead>
                <tr>
                    <th>TTP 1</th>
                    <th>TTP 2</th>
                    <th>Correlation Count</th>
                </tr>
            </thead>
            <tbody>
                {% for corr in ttp_correlations[:20] %}
                <tr>
                    <td><code>{{ corr.ttp1 }}</code></td>
                    <td><code>{{ corr.ttp2 }}</code></td>
                    <td><span class="badge bg-warning text-dark">{{ corr.correlation_count }}</span></td>
                </tr>
                {% else %}
                <tr><td colspan="3" class="text-center text-muted">No correlations detected</td></tr>
                {% endfor %}
            </tbody>
        </table>
    </div>
</div>

<!-- Targeted Assets -->
<div class="table-container mb-4">
    <h5><i class="fas fa-bullseye me-2"></i>Most Targeted Assets</h5>
    <div class="table-responsive">
        <table class="table table-hover">
            <thead>
                <tr>
                    <th>Destination IP</th>
                    <th>Unique TTPs</th>
                    <th>Total Attacks</th>
                    <th>Attack Techniques</th>
                </tr>
            </thead>
            <tbody>
                {% for asset in targeted_assets[:15] %}
                <tr>
                    <td><span class="badge bg-info">{{ asset.dest_ip }}</span></td>
                    <td><span class="badge bg-danger">{{ asset.unique_ttps }}</span></td>
                    <td>{{ asset.total_attacks }}</td>
                    <td><small>{{ asset.attack_techniques[:100] }}...</small></td>
                </tr>
                {% else %}
                <tr><td colspan="4" class="text-center text-muted">No targeted assets identified</td></tr>
                {% endfor %}
            </tbody>
        </table>
    </div>
</div>

<!-- Recent TTP Activity -->
<div class="table-container mb-4">
    <h5><i class="fas fa-clock me-2"></i>Recent TTP Activity</h5>
    <div class="table-responsive">
        <table class="table table-hover">
            <thead>
                <tr>
                    <th>Timestamp</th>
                    <th>TTP</th>
                    <th>Source IP</th>
                    <th>Source</th>
                    <th>Severity</th>
                    <th>Message</th>
                </tr>
            </thead>
            <tbody>
                {% for ttp in recent_ttps[:20] %}
                <tr>
                    <td><small>{{ ttp.timestamp }}</small></td>
                    <td><strong>{{ ttp.ttp_match }}</strong></td>
                    <td>{{ ttp.source_ip or 'N/A' }}</td>
                    <td>{{ ttp.source_name }}</td>
                    <td>
                        <span class="badge bg-{{ 'danger' if ttp.severity == 'CRITICAL' else ('warning' if ttp.severity == 'HIGH' else 'info') }}">
                            {{ ttp.severity }}
                        </span>
                    </td>
                    <td><small>{{ ttp.message[:80] }}...</small></td>
                </tr>
                {% else %}
                <tr><td colspan="6" class="text-center text-muted">No recent TTP activity</td></tr>
                {% endfor %}
            </tbody>
        </table>
    </div>
</div>

{% endblock %}
'''


INCIDENTS_TEMPLATE = '''
{% extends "base.html" %}
{% block title %}Incident Correlation{% endblock %}
{% block content %}
<div class="d-flex justify-content-between align-items-center flex-wrap mb-3">
    <h2 class="mb-0"><i class="fas fa-sitemap me-2"></i>Incident Correlation</h2>
    <form method="POST" action="{{ url_for('incidents_run') }}" class="mb-0">
        <input type="hidden" name="csrf_token" value="{{ csrf_token }}">
        <button type="submit" class="btn btn-primary"><i class="fas fa-bolt me-1"></i> Run Correlation</button>
    </form>
</div>
<p class="text-muted">Individual detections correlated into multi-stage attack chains across the MITRE ATT&CK kill chain.</p>

<div class="row g-3 mb-4">
  <div class="col-6 col-lg-3"><div class="card h-100"><div class="card-body">
    <h6 class="text-muted mb-1">Total Incidents</h6><h3 class="mb-0">{{ incidents|length }}</h3></div></div></div>
  <div class="col-6 col-lg-3"><div class="card h-100"><div class="card-body">
    <h6 class="text-muted mb-1">Open</h6><h3 class="mb-0 text-danger">{{ incident_counts.open if incident_counts else 0 }}</h3></div></div></div>
  <div class="col-6 col-lg-3"><div class="card h-100"><div class="card-body">
    <h6 class="text-muted mb-1">Critical</h6><h3 class="mb-0 text-danger">{{ incident_counts.critical if incident_counts else 0 }}</h3></div></div></div>
  <div class="col-6 col-lg-3"><div class="card h-100"><div class="card-body">
    <h6 class="text-muted mb-1">IOC Feed</h6><h3 class="mb-0">{{ intel_summary.loaded if intel_summary else 0 }}</h3>
    <small class="text-muted">indicators loaded</small></div></div></div>
</div>

<div class="mb-3">
  {% for st in ['all','open','investigating','resolved','false_positive'] %}
  <a href="{{ url_for('incidents', status=st) }}" class="btn btn-sm {% if status_filter == st %}btn-primary{% else %}btn-outline-secondary{% endif %} me-1 mb-1">{{ st.replace('_',' ')|title }}</a>
  {% endfor %}
</div>

<div class="card">
  <div class="table-responsive">
    <table class="table table-hover mb-0 align-middle">
      <thead><tr><th>Severity</th><th>Incident</th><th>Entity</th><th>Tactics</th><th>Events</th><th>Last Seen</th><th>Status</th><th></th></tr></thead>
      <tbody>
      {% for inc in incidents %}
        <tr>
          <td><span class="badge bg-{{ 'danger' if inc.severity == 'CRITICAL' else ('warning' if inc.severity == 'HIGH' else ('info' if inc.severity == 'MEDIUM' else 'secondary')) }}">{{ inc.severity }}</span></td>
          <td><strong>{{ inc.name }}</strong><br><small class="text-muted">{{ inc.rule_id }}</small>
            {% if inc.intel %} <small class="text-warning"><i class="fas fa-triangle-exclamation"></i> intel</small>{% endif %}</td>
          <td><code>{{ inc.entity }}</code></td>
          <td>{% for t in inc.tactics %}<span class="badge bg-secondary me-1 mb-1">{{ t }}</span>{% endfor %}</td>
          <td>{{ inc.event_count }}</td>
          <td><small>{{ inc.last_seen }}</small></td>
          <td><span class="badge bg-{{ 'danger' if inc.status == 'open' else ('warning' if inc.status == 'investigating' else ('success' if inc.status == 'resolved' else 'secondary')) }}">{{ inc.status.replace('_',' ') }}</span></td>
          <td><a href="{{ url_for('incident_detail', incident_id=inc.id) }}" class="btn btn-sm btn-outline-primary">View</a></td>
        </tr>
      {% else %}
        <tr><td colspan="8" class="text-center text-muted py-4">No incidents yet. Click <strong>Run Correlation</strong> to analyze stored events for multi-stage attacks.</td></tr>
      {% endfor %}
      </tbody>
    </table>
  </div>
</div>
{% endblock %}
'''


INCIDENT_DETAIL_TEMPLATE = '''
{% extends "base.html" %}
{% block title %}Incident {{ incident.id }}{% endblock %}
{% block content %}
<div class="mb-3"><a href="{{ url_for('incidents') }}" class="btn btn-sm btn-outline-secondary"><i class="fas fa-arrow-left me-1"></i> Back to Incidents</a></div>

<div class="d-flex justify-content-between align-items-start flex-wrap mb-3">
  <div>
    <h2 class="mb-1">{{ incident.name }}</h2>
    <span class="badge bg-{{ 'danger' if incident.severity == 'CRITICAL' else ('warning' if incident.severity == 'HIGH' else ('info' if incident.severity == 'MEDIUM' else 'secondary')) }}">{{ incident.severity }}</span>
    <span class="badge bg-{{ 'danger' if incident.status == 'open' else ('warning' if incident.status == 'investigating' else ('success' if incident.status == 'resolved' else 'secondary')) }}">{{ incident.status.replace('_',' ') }}</span>
    <code class="ms-2">{{ incident.rule_id }}</code>
  </div>
  <form method="POST" action="{{ url_for('incident_status', incident_id=incident.id) }}" class="mb-0">
    <input type="hidden" name="csrf_token" value="{{ csrf_token }}">
    <div class="btn-group">
      <button name="status" value="investigating" class="btn btn-sm btn-outline-warning">Investigating</button>
      <button name="status" value="resolved" class="btn btn-sm btn-outline-success">Resolve</button>
      <button name="status" value="false_positive" class="btn btn-sm btn-outline-secondary">False Positive</button>
    </div>
  </form>
</div>

<p class="lead">{{ incident.description }}</p>

<div class="row g-3 mb-4">
  <div class="col-lg-8">
    <div class="card h-100"><div class="card-body">
      <h6 class="text-muted">Kill-chain tactics</h6>
      {% for t in incident.tactics %}<span class="badge bg-info me-1 mb-1">{{ t }}</span>{% else %}<span class="text-muted">—</span>{% endfor %}
      <h6 class="text-muted mt-3">MITRE techniques</h6>
      {% for t in incident.techniques %}<span class="badge bg-secondary me-1 mb-1">{{ t }}</span>{% else %}<span class="text-muted">—</span>{% endfor %}
    </div></div>
  </div>
  <div class="col-lg-4">
    <div class="card h-100"><div class="card-body">
      <h6 class="text-muted">Entity</h6><p><code>{{ incident.entity }}</code></p>
      <h6 class="text-muted">First seen</h6><p class="mb-2"><small>{{ incident.first_seen }}</small></p>
      <h6 class="text-muted">Last seen</h6><p class="mb-3"><small>{{ incident.last_seen }}</small></p>
      {% if incident.recommended_runbook %}
      <a href="{{ url_for('runbook', pb_id=incident.recommended_runbook) }}" class="btn btn-sm btn-primary w-100"><i class="fas fa-book-medical me-1"></i> Runbook {{ incident.recommended_runbook }}</a>
      {% endif %}
    </div></div>
  </div>
</div>

{% if incident.intel %}
<div class="alert alert-warning"><h6 class="mb-2"><i class="fas fa-triangle-exclamation me-1"></i> Threat Intelligence</h6>
  <ul class="mb-0">{% for n in incident.intel %}<li>{{ n }}</li>{% endfor %}</ul></div>
{% endif %}

<div class="card">
  <div class="card-header"><strong>Constituent events ({{ events|length }})</strong></div>
  <div class="table-responsive">
    <table class="table table-sm table-hover mb-0 align-middle">
      <thead><tr><th>Time</th><th>Severity</th><th>Source IP</th><th>User</th><th>Event</th><th>TTP</th><th>Message</th></tr></thead>
      <tbody>
      {% for e in events %}
        <tr>
          <td><small>{{ e['timestamp'] }}</small></td>
          <td><span class="badge bg-{{ 'danger' if e['severity'] == 'CRITICAL' else ('warning' if e['severity'] == 'HIGH' else ('info' if e['severity'] == 'MEDIUM' else 'secondary')) }}">{{ e['severity'] }}</span></td>
          <td>{{ e['source_ip'] or '—' }}</td>
          <td>{{ e['user'] or '—' }}</td>
          <td><small>{{ e['event_type'] or '—' }}</small></td>
          <td><small>{{ e['ttp_match'] or '—' }}</small></td>
          <td><small>{{ (e['message'] or '')[:100] }}</small></td>
        </tr>
      {% else %}
        <tr><td colspan="7" class="text-center text-muted">Constituent events are no longer available (logs may have been cleared).</td></tr>
      {% endfor %}
      </tbody>
    </table>
  </div>
</div>
{% endblock %}
'''


# ---------------------------------------------------------------------------
# Shared theme for the standalone auth pages (login / register).
# The tokens, themes and head script live in BASE_TEMPLATE; reuse them verbatim
# so every page stays on one design system.
# ---------------------------------------------------------------------------
def _theme_parts():
    head_start = BASE_TEMPLATE.index('    <script>\n        /* Apply the saved theme')
    head_end = BASE_TEMPLATE.index('</script>\n', head_start) + len('</script>\n')
    css_start = BASE_TEMPLATE.index('    <style>\n') + len('    <style>\n')
    css_end = BASE_TEMPLATE.index('    </style>', css_start)
    return BASE_TEMPLATE[head_start:head_end], BASE_TEMPLATE[css_start:css_end]


_THEME_HEAD, _THEME_CSS = _theme_parts()
LOGIN_TEMPLATE = (LOGIN_TEMPLATE.replace('/*__THEME_HEAD__*/', _THEME_HEAD)
                  .replace('/*__THEME_CSS__*/', _THEME_CSS)
                  .replace('/*__AUTH_CSS__*/', _AUTH_CSS)
                  .replace('/*__AUTH_JS__*/', _AUTH_JS))
REGISTER_TEMPLATE = (REGISTER_TEMPLATE.replace('/*__THEME_HEAD__*/', _THEME_HEAD)
                     .replace('/*__THEME_CSS__*/', _THEME_CSS)
                     .replace('/*__AUTH_CSS__*/', _AUTH_CSS)
                     .replace('/*__AUTH_JS__*/', _AUTH_JS))
