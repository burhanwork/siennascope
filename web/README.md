# SiennaScope Results Studio

The interactive front-end for SiennaScope — a single-page dashboard that visualizes the
production-cost, capacity-expansion, and power-flow results produced by the Julia/Sienna package and
the Python pipeline.

Built with **Vite + React 18 + TypeScript + Tailwind CSS**, charts with **Recharts**, a custom
animated SVG network map, and motion via **Framer Motion**.

## Develop

```bash
npm install
npm run dev          # start the dev server
npm run build        # type-check (tsc) + production build to dist/
npm run preview      # serve the production build locally
```

Requires Node 18+.

## How it gets its data

The studio imports the JSON artifacts in [`src/data/`](src/data) — `system.json`, `operations.json`,
`powerflow.json`, `expansion.json`, and `meta.json`. These are **generated**, not hand-authored: run
the Python pipeline (`../pipeline/run_pipeline.py`) or the Julia study
(`SiennaScope.run_study()`), both of which write into `src/data/` and the repo-level `results/`.
Because the data is bundled at build time, the dashboard runs fully offline with no backend.

## Structure

```
web/src/
├── App.tsx              # page composition
├── components/          # Nav, Hero, Section, Footer, UI primitives
├── charts/              # DispatchStack, DurationCurve, GenerationMix,
│                        #   CapacityBuildout, EmissionsGlide, NetworkMap
├── sections/            # Overview, System, Operations, PowerFlow, Expansion, Capabilities
├── lib/                 # typed data accessors, formatters, theme
└── data/                # generated JSON (source of truth: pipeline / Julia)
```

## Deployment

The build is fully static (`base: "./"`), so `dist/` can be served from any host or a GitHub Pages
project site. A deploy workflow is provided in `.github/workflows/`.
