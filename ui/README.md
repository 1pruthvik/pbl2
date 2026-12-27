# ModelGuard UI

A responsive React + Vite interface for the Iris model-extraction research
project. The dashboard is served by `src/dashboard_server.py` after a production
build.

## Views

- **Overview:** KPI cards, fidelity chart, extraction pipeline, query telemetry,
  protection status, and a compact model-comparison table.
- **Attack lab:** output-mode and query-strategy controls, quick/full experiment
  selection, live job progress, and a four-feature prediction playground.
- **Comparison:** agreement/accuracy toggle, detailed metrics table, interpretation
  guidance, and JSON export.
- **Query defense:** per-client behaviour table, alert feed, detection signals,
  and a re-runnable HTTP 429 demonstration.
- **Architecture:** owner/API/attacker trust boundaries and white-box vs.
  black-box access comparison.
- **Research notes:** paper links, methodology, setup command, and expandable
  research gaps.

## Commands

```bash
npm install
npm run dev       # Vite development server with /api proxy to port 8100
npm run build     # production files in ui/dist
```

From the repository root:

```bash
python src/dashboard_server.py
```

The production server listens on `0.0.0.0:8100` by default. Set
`DASHBOARD_PORT` to use another port. The UI uses saved files in `results/` and
never reads the teacher's training split or serialized parameters for display.

## Design reference

The neutral, compact visual direction is inspired by the MIT-licensed
[Shadcn Dashboard](https://github.com/shadcndashboard/shadcndashboard)
layout. This is an original ModelGuard skin; see `THIRD_PARTY_NOTICES.md` for
the reference and Geist font notices.

## UX details

- Responsive sidebar navigation with a mobile drawer.
- Light and dark themes, persisted in local storage.
- Keyboard-focus styles, semantic buttons, labels, and reduced-motion support.
- Loading, error, empty, running, completed, and failed states.
- Accessible SVG charts with text equivalents and responsive tables.
