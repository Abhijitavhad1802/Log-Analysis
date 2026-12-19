# UI design system

The web UI is server-rendered Jinja kept as Python strings in `web/templates.py`.
There is no build step. Bootstrap 5, Font Awesome, jQuery, Plotly and Chart.js
come from CDNs. All custom styling lives in the base template's `<style>` block.

## Themes

Four themes, set on `<html data-theme="...">` and stored in `localStorage`
(`la-theme`, `la-accent`). A tiny script in `<head>` applies them before first
paint, so there is no flash.

| Theme | Character |
| --- | --- |
| `light` | Bright, crisp, for daylight |
| `dark` (default) | Balanced graphite |
| `night` | Softer contrast for dark rooms |
| `neon` | Black canvas with a glowing accent |

Neon accepts five accents through `data-accent`: red, blue, green, purple and
yellow. Pick them in **Settings → Appearance** or from the palette button in
the top bar.

## Tokens

Every colour comes from a CSS custom property: surfaces (`--bg`, `--surface`,
`--surface-2/3`), text (`--text`, `--text-muted`, `--text-dim`), the brand
(`--brand-rgb`), severity (`--sev-*-rgb`) and chart colours (`--c1`..`--c8`).
Pages must not hard-code colours; use the tokens or the helper classes
(`severity-*`, `.badge.bg-*`, `.btn-*`), which already map onto them.

## JavaScript runtime

* `Theme` – `set`, `get`, `palette`, `alpha`, `chart(el, factory)`, `onChange`.
  Plotly plots inherit the theme automatically. Chart.js charts created through
  `Theme.chart` are re-coloured in place when the theme changes. A `themechange`
  event is also fired.
* `Live` – refreshes stat cards, tables and `.live-region` blocks in place on a
  per-page interval (`data-live` on `<body>`). It never replaces a region that
  holds a form, chart, open modal or focused input. The top-bar chip pauses it.
* `softReload()` – use it after an action instead of `location.reload()`.

Live updates are periodic in-place HTML swaps, not websockets.

## Loading order

jQuery, Bootstrap, Plotly, the CSRF helper and the `Theme` engine load in
`<head>`. Page scripts sit inside the content block, so they run before the
end of `<body>` and need these libraries to exist already.

## Adding a page

Extend the base with `{% block title %}`, `{% block content %}` and, if needed,
`{% block scripts %}`. Wrap content in `.table-container` or `.stat-card`, add a
`data-live` entry for the endpoint in the base `<body>` tag if the page should
auto-refresh, and create charts with `Theme.chart` or `Plotly.react`.
