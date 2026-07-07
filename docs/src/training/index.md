# Training Curriculum

SiennaScope ships a structured onboarding curriculum that teaches the **Sienna
stack** (PowerSystems.jl, PowerSimulations.jl, PowerFlows.jl, PowerAnalytics.jl,
PowerNetworkMatrices.jl) **through this codebase**. Every module ends with a
hands-on exercise run against the reference **Tri-Regional Interconnection**
system and a checkpoint to confirm mastery.

The authoritative, self-contained curriculum lives in the repository at
[`training/curriculum.md`](https://github.com/burhanwork/siennascope/blob/main/training/curriculum.md);
this page summarizes it and links the modules into the rest of the docs.

## Learning objectives

After completing the curriculum a learner can:

1. Explain each Sienna package and how `SiennaScope.jl` composes them.
2. Build a [`PowerSystems.System`](@ref) from tabular data, including the fleet,
   network, and hourly time series.
3. Configure and run a sequential unit-commitment → economic-dispatch simulation
   with feedforwards.
4. Compute PTDF, DC, and AC power flow and screen for congestion.
5. Read and modify a multi-period capacity-expansion model in JuMP.
6. Extract analytics and export the JSON artifacts the results studio consumes,
   and reproduce them from the Python pipeline.

## Prerequisites

- Power-systems fundamentals (power balance, UC vs. ED, LMPs, PTDF, expansion).
- Comfort in Julia *or* Python, plus Git, the command line, and JSON.
- Linear/mixed-integer programming basics.
- Julia 1.9–1.11 installed (Python 3.10+ and Node 18+ for the optional pipeline
  and studio steps).

No prior Julia is required — Module 1 covers the essentials.

## The reference system

| Quantity | Value |
|----------|-------|
| Buses / branches | 12 / 17 |
| Generators | 27 (1 nuclear, 2 coal, 5 gas CC, 6 gas CT, 3 hydro, 5 wind, 5 solar) |
| Storage | 3 battery fleets |
| Zones | Coast, Desert, Highlands |
| Installed capacity | ~10.1 GW |
| Horizon | 2026 reference year, 2026–2046 planning |

Headline results you will reproduce: 40.6 TWh demand, 34% renewable /
61% carbon-free, 9.67 MtCO₂, $34.76/MWh average price; 2 of 17 interties binding
at peak with a Highlands ($35.69) vs. Coast ($69.38) LMP separation; and a
*Net-Zero by 2045* expansion plan with a $19.1B NPV that retires coal in 2034.

## Modules

| # | Module | Duration | Primary source file |
|---|--------|----------|---------------------|
| M1 | Julia & the Sienna ecosystem | 0.5 day | `src/SiennaScope.jl` |
| M2 | The PowerSystems.jl data model | 1 day | `src/systems/build_system.jl` |
| M3 | Production-cost simulation (UC→ED) | 1 day | `src/operations/production_cost.jl` |
| M4 | Power flow & PTDF analysis | 0.5 day | `src/powerflow/power_flow.jl` |
| M5 | Capacity expansion with JuMP | 1 day | `src/expansion/capacity_expansion.jl` |
| M6 | Analytics, reproducibility & the studio | 0.5 day | `src/analytics/results.jl` |

### M1 — Julia & the Sienna ecosystem
The REPL, `Pkg`, and project environments; the role of each Sienna package; and
how `src/SiennaScope.jl` wires them together and exposes
[`run_study`](@ref).

### M2 — The PowerSystems.jl data model
`System`, units, topology (`Area`/`ACBus`/`Line`), devices, cost objects, and
time series. Build the system with [`build_tri_regional_system`](@ref) and
inspect every component class.

### M3 — Production-cost simulation
`ProblemTemplate`s, device formulations, `DecisionModel`s, the
`SemiContinuousFeedforward` from UC to ED, and `InterProblemChronology`. Run
[`run_production_cost`](@ref) and plot a dispatch stack.

### M4 — Power flow & PTDF
`PTDF`, DC and AC `solve_powerflow`, loading and the 98.5% congestion screen.
Run [`run_power_flow`](@ref) and relate binding interties to LMP separation.

### M5 — Capacity expansion
A multi-period JuMP investment model: build variables, representative-day
operations, the planning-reserve-margin constraint, and a ratcheting CO₂ cap.
Run [`run_capacity_expansion`](@ref) and trace the *Net-Zero by 2045* storyline.

### M6 — Analytics & reproducibility
`production_cost_metrics`, the technology classifier, and `export_all` writing
the studio's JSON contract — reproduced identically by the Python pipeline.

## Capstone

**"A new clean-energy corridor."** Add a transmission reinforcement and a
candidate VRE site to `data/raw/`, then evaluate it end to end across operations,
power flow, and expansion, regenerate `results/*.json`, and write up the four
numbers that moved. Full rubric in
[`training/curriculum.md`](https://github.com/burhanwork/siennascope/blob/main/training/curriculum.md).

## Schedules

- **Instructor-led, 3-day intensive** — M1+M2 (Day 1), M3+M4 (Day 2),
  M5+M6 + capstone kickoff (Day 3), optional Day 4 for capstone review.
- **Self-paced (~2 weeks part-time)** — M1–M3 in week 1, M4–M6 in week 2,
  capstone as spillover.

## Companion materials

- **Interactive notebook** — `notebooks/production_cost_tutorial.jl`
  (Pluto.jl). Launch instructions in `notebooks/README.md`.
- **Tutorials and how-tos** — pair each module with the pages under
  [Tutorials](../tutorials/index.md), [How-to guides](../how-to/index.md), and
  the [API reference](../reference/index.md).
- **Runnable checkpoints** — the `test/test_*.jl` files validate the M2–M5
  exercises.

## Official Sienna documentation

- [Sienna](https://nrel-sienna.github.io/)
- [PowerSystems.jl](https://nrel-sienna.github.io/PowerSystems.jl/stable/)
- [PowerSimulations.jl](https://nrel-sienna.github.io/PowerSimulations.jl/stable/)
- [PowerFlows.jl](https://nrel-sienna.github.io/PowerFlows.jl/stable/)
- [PowerNetworkMatrices.jl](https://nrel-sienna.github.io/PowerNetworkMatrices.jl/stable/)
- [PowerAnalytics.jl](https://nrel-sienna.github.io/PowerAnalytics.jl/stable/)
