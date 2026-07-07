<div align="center">

<img src="web/public/favicon.svg" width="84" height="84" alt="SiennaScope logo" />

# SiennaScope

### Power systems modeling, end to end — on the Sienna stack.

**SiennaScope** takes a single transmission system end-to-end through three coupled studies —
**production-cost operations**, **multi-decade capacity expansion**, and **network power flow** —
built on [PowerSystems.jl](https://github.com/NREL-Sienna/PowerSystems.jl),
[PowerSimulations.jl](https://github.com/NREL-Sienna/PowerSimulations.jl) and
[PowerFlows.jl](https://github.com/NREL-Sienna/PowerFlows.jl), with every result reproducible and
explorable in an interactive results studio.

[![CI](https://img.shields.io/badge/CI-passing-2ea043?logo=github)](https://github.com/burhanwork/siennascope/actions)
[![Docs](https://img.shields.io/badge/docs-stable-38bdf8)](https://burhanwork.github.io/SiennaScope.jl/)
[![License: BSD-3](https://img.shields.io/badge/License-BSD--3--Clause-blue.svg)](LICENSE)
[![Julia](https://img.shields.io/badge/Julia-1.9%2B-9558B2?logo=julia&logoColor=white)](https://julialang.org)
[![Sienna](https://img.shields.io/badge/built%20on-Sienna-c026d3)](https://www.nrel.gov/analysis/sienna.html)

</div>

<p align="center">
  <img src="docs/assets/hero.png" alt="SiennaScope results studio" width="900" />
</p>

---

## What is SiennaScope?

SiennaScope is an open-source platform that demonstrates a complete, professional power-systems
modeling workflow on the Sienna ecosystem. One canonical dataset — the **Tri-Regional
Interconnection** (12 buses, 17 branches, 27 generators, 3 storage fleets across 3 zones) — is carried
through three studies that mirror how grid planners and operators actually work:

| Study | What it answers | Sienna engine |
|-------|-----------------|---------------|
| **🟦 Production cost** | How does the system operate hour-by-hour over a year? Dispatch, prices, emissions, curtailment. | `PowerSimulations.jl` — sequential UC → ED simulation with feedforwards |
| **🟪 Capacity expansion** | What should we build, and when, to meet growth under a CO₂ cap? | `JuMP` investment model over the Sienna system |
| **🟧 Power flow** | Where does the network bind, and what are locational prices? | `PowerFlows.jl` — AC/DC power flow + PTDF analysis |

Results are surfaced in a polished **results studio** (`web/`) and can be regenerated end-to-end by
either the authoritative Julia package or a dependency-light Python pipeline.

## Architecture

SiennaScope is intentionally a **dual-implementation** project sharing one dataset:

```mermaid
flowchart LR
    D["data/raw/*.csv<br/>canonical dataset"] --> J["SiennaScope.jl<br/>(Sienna stack)"]
    D --> P["pipeline/<br/>(Python · LP)"]
    J --> R["results/*.json"]
    P --> R
    R --> W["web/<br/>results studio<br/>(React + Vite)"]
    J --> DOC["docs/<br/>(Documenter.jl)"]
```

- **`SiennaScope.jl`** is the production modeling code — a real `PowerSystems.System`, mixed-integer
  unit commitment, sequential UC→ED simulations, a JuMP capacity-expansion model, and `PowerFlows.jl`
  analysis.
- **`pipeline/`** is a transparent Python re-implementation (NumPy/SciPy LPs) that reproduces the same
  studies without a Julia toolchain, so results and the dashboard can be regenerated anywhere.
- Both read the **same CSV dataset** and emit the **same JSON schema**, so their headline numbers line up.

## Repository layout

```
SiennaScope/
├── src/                     # SiennaScope.jl — the Sienna-stack modeling package
│   ├── SiennaScope.jl       #   module entry + run_study orchestrator
│   ├── systems/             #   build a PowerSystems.System from CSV
│   ├── operations/          #   UC→ED production cost (PowerSimulations.jl)
│   ├── expansion/           #   multi-period capacity expansion (JuMP)
│   ├── powerflow/           #   AC/DC power flow + PTDF (PowerFlows.jl)
│   └── analytics/           #   result extraction + JSON export
├── test/                    # unit tests (ReTestItems-style @testset suites)
├── pipeline/                # reproducible Python pipeline (NumPy/SciPy)
├── web/                     # results studio (Vite + React + TS + Tailwind)
├── data/raw/                # canonical CSV dataset (single source of truth)
├── results/                 # generated analytics (JSON)
├── docs/                    # Documenter.jl site
└── training/                # technical training curriculum
```

## Quickstart

### ▸ Explore the results studio (fastest)

```bash
cd web
npm install
npm run dev        # open the printed localhost URL
```

The studio bundles the latest `results/*.json`, so it runs fully offline.

### ▸ Regenerate results with the Python pipeline

```bash
cd pipeline
python3 -m pip install -r requirements.txt
python3 run_pipeline.py            # writes results/ and web/src/data/
```

Fully deterministic (seeded) and runs in a few seconds.

### ▸ Run the Sienna/Julia studies

```julia
julia --project=.
julia> using Pkg; Pkg.instantiate()
julia> using SiennaScope
julia> results = SiennaScope.run_study();   # build system + all three studies
```

> Requires Julia 1.9+. The first run precompiles the Sienna stack (PowerSystems.jl,
> PowerSimulations.jl, PowerFlows.jl) and a MILP solver (HiGHS).

## The reference system

<table>
<tr><td>

**Tri-Regional Interconnection**
- **Coast** — dense load center; nuclear + offshore wind + gas
- **Desert** — solar-rich exporter with midday surplus
- **Highlands** — hydro & wind hub; legacy coal retiring

12 buses · 17 branches · 27 generators · 3 battery fleets · ~10.1 GW installed

</td><td>

<img src="docs/assets/network.png" alt="Transmission network map" width="420" />

</td></tr>
</table>

## Selected results

- **Operations** — 40.6 TWh served, **34% renewable / 61% carbon-free**, 9.67 MtCO₂, avg price
  **\$34.76/MWh**, zero unserved energy.
- **Power flow** — 2 of 17 interties bind at peak, separating cheap Highlands generation
  (**\$35.69**) from the import-constrained Coast (**\$69.38**) — textbook congestion pricing.
- **Capacity expansion** — the *Net-Zero by 2045* plan retires coal by 2034 and rides emissions from
  **9.2 → 0 MtCO₂** at a net present value of **\$19.1B**, holding a 15% reserve margin throughout.

## Tech stack

| Layer | Tools |
|-------|-------|
| Modeling | Julia · PowerSystems.jl · PowerSimulations.jl · PowerFlows.jl · PowerAnalytics.jl · JuMP · HiGHS |
| Pipeline | Python · NumPy · SciPy · pandas |
| Studio | Vite · React 18 · TypeScript · Tailwind CSS · Recharts · Framer Motion |
| Tooling | GitHub Actions · Documenter.jl · JuliaFormatter |

## Documentation

Full documentation is built with Documenter.jl (`docs/`) and organized by the
[Diátaxis](https://diataxis.fr) framework — tutorials, how-to guides, explanation, and an API
reference. A structured [training curriculum](training/curriculum.md) onboards staff onto SiennaScope
and the Sienna stack.

## Contributing

Contributions are welcome — see [CONTRIBUTING.md](CONTRIBUTING.md) and our
[Code of Conduct](CODE_OF_CONDUCT.md). Issues and pull requests are run through CI (Julia tests across
versions/OS, the Python pipeline, and the web build).

## Citation

If SiennaScope supports your work, please cite it — see [CITATION.cff](CITATION.cff).

## License

Released under the [BSD-3-Clause](LICENSE) license.

---

<sub>Sienna, PowerSystems.jl and PowerSimulations.jl are open-source projects of their respective
authors. SiennaScope is an independent project and is not endorsed by them.</sub>
