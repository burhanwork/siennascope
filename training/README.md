# SiennaScope Training

Staff onboarding for **SiennaScope** and the **Sienna** modeling stack
(PowerSystems.jl, PowerSimulations.jl, PowerFlows.jl, PowerAnalytics.jl,
PowerNetworkMatrices.jl).

The curriculum teaches the stack *through this repository* — you learn by
building, simulating, and analyzing the **Tri-Regional Interconnection** system
(12 buses, 17 branches, 27 generators, 3 battery fleets, ~10.1 GW across the
Coast, Desert, and Highlands zones).

## Start here

- **[`curriculum.md`](curriculum.md)** — the full curriculum: overview, learning
  objectives, prerequisites, six modules (each with a hands-on exercise and
  checkpoint), a capstone, and 3-day and self-paced schedules.

## The six modules at a glance

| # | Module | Duration | Code you will work in |
|---|--------|----------|-----------------------|
| M1 | Julia & the Sienna ecosystem | 0.5 day | `src/SiennaScope.jl` |
| M2 | The PowerSystems.jl data model | 1 day | `src/systems/build_system.jl` |
| M3 | Production-cost simulation (UC→ED) | 1 day | `src/operations/production_cost.jl` |
| M4 | Power flow & PTDF analysis | 0.5 day | `src/powerflow/power_flow.jl` |
| M5 | Capacity expansion with JuMP | 1 day | `src/expansion/capacity_expansion.jl` |
| M6 | Analytics, reproducibility & the studio | 0.5 day | `src/analytics/results.jl` |

## Quick setup

```bash
git clone https://github.com/burhanwork/siennascope
cd SiennaScope.jl
julia --project=. -e 'using Pkg; Pkg.instantiate()'
julia --project=. -e 'using SiennaScope; SiennaScope.run_study()'
```

## Companion materials

- **Interactive notebook:** [`../notebooks/production_cost_tutorial.jl`](../notebooks/production_cost_tutorial.jl)
  — a Pluto.jl walkthrough of building the system and running economic dispatch
  (see [`../notebooks/README.md`](../notebooks/README.md) to launch it).
- **Documentation site:** [`../docs/src/`](../docs/src/) — the rendered training
  page lives at [`../docs/src/training/index.md`](../docs/src/training/index.md);
  pair each module with the matching pages under `docs/src/tutorials/`,
  `docs/src/how-to/`, and `docs/src/reference/`.
- **Runnable checkpoints:** the `test/test_*.jl` files double as ground-truth
  checks for the M2–M5 exercises.

## Official Sienna docs

PowerSystems.jl, PowerSimulations.jl, PowerFlows.jl, PowerNetworkMatrices.jl, and
PowerAnalytics.jl are documented at <https://nrel-sienna.github.io/> (full links
in the References section of [`curriculum.md`](curriculum.md)).
