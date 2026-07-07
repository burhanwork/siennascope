```@meta
CurrentModule = SiennaScope
```

# SiennaScope

**SiennaScope** is an open-source platform for power-systems modeling and
analytics built on the [Sienna](https://www.nrel.gov/analysis/sienna.html) stack
([PowerSystems.jl](https://github.com/NREL-Sienna/PowerSystems.jl),
[PowerSimulations.jl](https://github.com/NREL-Sienna/PowerSimulations.jl),
[PowerFlows.jl](https://github.com/NREL-Sienna/PowerFlows.jl),
[PowerAnalytics.jl](https://github.com/NREL-Sienna/PowerAnalytics.jl) and
[PowerNetworkMatrices.jl](https://github.com/NREL-Sienna/PowerNetworkMatrices.jl)).

It takes **one** transmission system — the *Tri-Regional Interconnection* — end
to end through **three coupled studies**, and exports a shared set of analytics
that drive an interactive results studio.

```julia
using SiennaScope
results = run_study()   # build the system, run all three studies, export JSON
```

## The three studies

| Study | Engine | What it answers |
|-------|--------|-----------------|
| **Production-cost operations** | [`run_production_cost`](@ref) — UC→ED sequential `Simulation` in PowerSimulations.jl | Hourly dispatch, prices, fuel mix and emissions over a representative operating week. |
| **Capacity expansion** | [`run_capacity_expansion`](@ref) — multi-period investment LP in JuMP | What to build (and retire) 2026→2046 to meet growing load under a CO₂ cap that ratchets to zero. |
| **Network power flow** | [`run_power_flow`](@ref) — AC/DC power flow + PTDF in PowerFlows.jl | Branch flows, line loadings, locational prices and congested interties. |

[`run_study`](@ref) orchestrates all three on a single in-memory
`PowerSystems.System` and writes the analytics consumed downstream.

## The system

The **Tri-Regional Interconnection** is a compact but realistic 230-kV network:

- **12 buses**, **17 branches** (14 internal lines + 3 zonal interties)
- **27 generators** + **3 battery fleets**, **~10.1 GW** installed
- **3 zones** — *Coast* (dense load center: nuclear + offshore wind + gas),
  *Desert* (solar-rich exporter), *Highlands* (hydro/wind hub, legacy coal)
- Reference year **2026**, planning horizon **2026–2046**

## Architecture

SiennaScope is a **dual-implementation** platform around one canonical dataset:

```
                         data/raw/*.csv  (single source of truth)
                                  │
              ┌───────────────────┼───────────────────┐
              ▼                                        ▼
   SiennaScope.jl (Julia/Sienna)            siennascope_pipeline (Python)
   authoritative physics & models           reproducible, dependency-light mirror
              └───────────────────┬───────────────────┘
                                  ▼
                          results/*.json
                                  │
                                  ▼
                      web/ results studio (React)
```

- **`SiennaScope.jl`** — the authoritative Julia package. Builds the system with
  PowerSystems.jl and runs the studies with the full Sienna stack.
- **`pipeline/`** — a self-contained Python pipeline (`numpy`/`scipy`/`pandas`)
  that reads the *same* CSVs and reproduces the same analytics schema, so results
  can be regenerated without a Julia toolchain.
- **`data/raw/*.csv`** — the canonical dataset (`buses`, `branches`,
  `generators`, `storage`, `candidates`) shared by both engines.
- **`web/`** — a Vite + React + TypeScript studio that renders the exported JSON.

See [Architecture](explanation/architecture.md) for why both engines exist and
how the data flows between them.

## Installation quickstart

```julia
using Pkg
Pkg.develop(path = ".")   # from the repository root
Pkg.instantiate()

using SiennaScope
results = run_study()                     # writes results/*.julia.json
results.operations                        # SimulationResults
results.expansion.objective_busd          # Net-Zero NPV in $B
results.powerflow.congested               # binding branches
```

See [Getting Started](getting-started.md) for the full walk-through.

## Results at a glance

From the canonical reference run:

- **40.6 TWh** annual demand, **34 % renewable / 61 % carbon-free**, **9.67 MtCO₂**,
  average energy price **\$34.76/MWh**.
- **Power flow:** 2 of 17 branches bind at peak; locational prices separate from
  **~\$35.69/MWh** in the Highlands to **~\$69.38/MWh** on the Coast.
- **Capacity expansion:** the *Net-Zero by 2045* plan has a **\$19.1 B** NPV, retires
  **coal in 2034**, and drives emissions from **9.2 → 0 MtCO₂**.

## Contents

```@contents
Pages = [
    "getting-started.md",
    "tutorials/production_cost.md",
    "tutorials/capacity_expansion.md",
    "tutorials/power_flow.md",
    "how-to/build-a-system.md",
    "how-to/regenerate-results.md",
    "explanation/architecture.md",
    "explanation/formulations.md",
    "reference/api.md",
]
Depth = 2
```

## License

SiennaScope is released under the **BSD-3-Clause** license,
© 2026 SiennaScope contributors, following the Sienna/NREL convention.
Source: [`github.com/burhanwork/siennascope`](https://github.com/burhanwork/siennascope).
