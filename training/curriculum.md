# SiennaScope Onboarding Curriculum

A structured, hands-on path for engineers and analysts joining the SiennaScope
team. The curriculum teaches the Sienna modeling stack
(PowerSystems.jl, PowerSimulations.jl, PowerFlows.jl, PowerAnalytics.jl,
PowerNetworkMatrices.jl) **through the SiennaScope codebase itself** — every
module ends with an exercise you run against this repository's
`Tri-Regional Interconnection` system.

By the end you will be able to build a power system from data, run a
production-cost simulation, solve network power flow, formulate a capacity
expansion plan, and export analytics that drive the results studio — and you
will know which file in `src/` to open to extend any of it.

---

## Who this is for

- **Power-systems engineers** learning the Sienna stack on a real, end-to-end
  workflow rather than disconnected snippets.
- **Software engineers** maintaining or extending SiennaScope (the Julia
  package, the Python pipeline, or the React studio).
- **Analysts** who need to interpret and reproduce SiennaScope results.

## Learning objectives

After completing the curriculum a learner can:

1. Explain the role of each Sienna package and how SiennaScope composes them
   (`src/SiennaScope.jl`).
2. Construct a `PowerSystems.System` from tabular data, including the fleet,
   the network, and hourly time series (`src/systems/build_system.jl`).
3. Configure and run a sequential unit-commitment → economic-dispatch
   simulation with feedforwards (`src/operations/production_cost.jl`).
4. Compute PTDF, DC, and AC power flow and screen for congestion
   (`src/powerflow/power_flow.jl`).
5. Read and modify a multi-period capacity-expansion model in JuMP
   (`src/expansion/capacity_expansion.jl`).
6. Extract analytics and export the JSON artifacts the studio consumes
   (`src/analytics/results.jl`), and reproduce them from the Python pipeline.

## Prerequisites

| Area | What you should know going in |
|------|-------------------------------|
| Power systems | Power balance, unit commitment vs. economic dispatch, LMPs, PTDF/DC power flow, capacity expansion at a conceptual level. |
| Programming | Comfortable in *one* of Julia/Python; able to read the other. Git, the command line, and JSON. |
| Math/optimization | Linear and mixed-integer programming basics (variables, constraints, objective, duals). |
| Tooling | Julia 1.9–1.11 installed; Python 3.10+; Node 18+ (only for Module 6's studio build). |

> **No prior Julia required.** Module 1 brings you up to speed. If you already
> know Julia and Sienna, skim M1–M2 and start at M3.

## How to set up

```bash
git clone https://github.com/burhanwork/siennascope
cd SiennaScope.jl
# Julia package + all studies
julia --project=. -e 'using Pkg; Pkg.instantiate()'
julia --project=. -e 'using SiennaScope; SiennaScope.run_study()'
```

The same dataset drives the Python pipeline and (optionally) the web studio:

```bash
cd pipeline && pip install -r requirements.txt && python3 run_pipeline.py
cd web && npm install && npm run build      # output in web/dist
```

The canonical data lives in `data/raw/*.csv`; generated analytics land in
`results/*.json` and are mirrored into `web/src/data/`.

---

## The system you will work with

Every exercise targets the **Tri-Regional Interconnection**, SiennaScope's
reference system (defined in `data/raw/` and built by
`build_tri_regional_system`):

| Quantity | Value |
|----------|-------|
| Buses / branches | 12 buses, 17 branches |
| Generators | 27 (1 nuclear, 2 coal, 5 gas CC, 6 gas CT, 3 hydro, 5 wind, 5 solar) |
| Storage | 3 battery fleets (`EnergyReservoirStorage`) |
| Zones (`Area`) | Coast, Desert, Highlands |
| Installed capacity | ~10.1 GW |
| Reference year | 2026; planning horizon 2026–2046 |

Headline results you should be able to reproduce and explain:

- **Operations:** 40.6 TWh annual demand, 34% renewable / 61% carbon-free,
  9.67 MtCO₂, average price **$34.76/MWh**.
- **Power flow:** 2 of 17 interties bind at peak; Highlands LMP ≈ **$35.69**
  vs. Coast ≈ **$69.38**, a clear congestion-driven price separation.
- **Expansion:** the *Net-Zero by 2045* plan has a **$19.1B NPV**, retires coal
  in **2034**, and drives emissions from **9.2 → 0 Mt**.

---

# Modules

Each module lists a **duration**, **objectives**, **topics**, a repo-specific
**hands-on exercise**, and a **checkpoint** you must pass before moving on.

## M1 — Julia & the Sienna ecosystem

**Duration:** 0.5 day (≈ 3–4 h)

**Objectives**
- Be productive in the Julia REPL, Pkg, and project environments.
- Map the Sienna stack to SiennaScope's module layout.

**Topics**
- Julia essentials: types, multiple dispatch, packages, `Project.toml` /
  `Manifest.toml`, the `--project` flag, `Pkg.instantiate()`.
- The Sienna packages and what each contributes:
  - **PowerSystems.jl** — the data model (`System`, components, time series).
  - **PowerSimulations.jl** — operations models and simulations.
  - **PowerFlows.jl** — AC/DC power flow.
  - **PowerNetworkMatrices.jl** — PTDF, LODF, Ybus, and friends.
  - **PowerAnalytics.jl** — results extraction.
  - **InfrastructureSystems.jl** — the shared component/time-series substrate.
- How `src/SiennaScope.jl` wires it together: the `using`/`import` block, the
  module aliases (`PSY`, `PSI`, `PF`, `IS`), the five `include`s, and the five
  exports (`build_tri_regional_system`, `run_production_cost`,
  `run_capacity_expansion`, `run_power_flow`, `run_study`).
- The default solvers: `default_milp_solver()` (HiGHS, 1% MIP gap) and
  `default_lp_solver()`.

**Hands-on exercise**
1. Instantiate the project and start a REPL with `julia --project=.`.
2. `using SiennaScope` and read the module docstring
   (`?SiennaScope` at the REPL).
3. Open `src/SiennaScope.jl` and answer, in a scratch file: which `include`
   defines each exported function? Which packages are `using`-ed vs. `import`-ed,
   and why does the code refer to `JuMP.optimizer_with_attributes` but plain
   `System`?
4. Call `SiennaScope.default_milp_solver()` and inspect the attributes.

**Checkpoint**
- You can start a project REPL, load the package, and name the file that
  implements each of the five exports.
- You can explain the difference between `using PowerSystems` and
  `import JuMP` as used in this codebase.

---

## M2 — The PowerSystems.jl data model

**Duration:** 1 day

**Objectives**
- Understand the PowerSystems component hierarchy and unit conventions.
- Build the Tri-Regional system from CSV and inspect every component class.

**Topics**
- `System(base_power)`, `set_units_base_system!`, and why SiennaScope uses
  `"NATURAL_UNITS"` (MW) — base power is 100 MVA.
- Topology: `Area`, `ACBus` (`ACBusTypes.REF/PV/PQ`), `Arc`, `Line`.
- Devices: `ThermalStandard`, `RenewableDispatch`, `HydroDispatch`,
  `EnergyReservoirStorage`, `PowerLoad`.
- Cost objects: `ThermalGenerationCost`, `FuelCurve`, `LinearCurve`,
  `RenewableGenerationCost`, `HydroGenerationCost` — and how heat rate ×
  fuel price becomes a variable cost.
- Per-unit vs. device base power: e.g. `active_power_limits = (min, max)`
  expressed as fractions of a generator's `base_power`.
- Time series: `SingleTimeSeries` with `scaling_factor_multiplier`,
  `add_time_series!`, and `transform_single_time_series!(sys, Hour(24), Hour(24))`
  to produce the 24-hour `Deterministic` forecasts the simulation needs.
- The canonical dataset: `buses.csv`, `branches.csv`, `generators.csv`,
  `storage.csv`, `candidates.csv`, and how `data/raw` feeds **both** the Julia
  system and the Python pipeline.

**Hands-on exercise**
Work entirely in `src/systems/build_system.jl` and the REPL:
1. `sys = build_tri_regional_system(; with_time_series = false)`.
2. Verify the fleet:
   ```julia
   length(get_components(ACBus, sys))            # 12
   length(get_components(Line, sys))             # 17
   length(get_components(ThermalStandard, sys))  # 14
   length(get_components(RenewableDispatch, sys))# 10
   length(get_components(HydroDispatch, sys))    # 3
   ```
3. Inspect the must-run nuclear unit:
   `nuc = get_component(ThermalStandard, sys, "NUC1")`; read
   `get_active_power_limits(nuc)`, `get_must_run(nuc)`, `get_operation_cost(nuc)`.
4. Rebuild with `with_time_series = true` and confirm
   `has_time_series(first(get_components(PowerLoad, sys)))`.
5. **Extend the data:** add one onshore-wind row to `data/raw/generators.csv`
   (give it a unique `gen_id`, an existing `bus`, `tech = wind_onshore`), rebuild,
   and confirm the renewable count increases by one and that the new unit gets a
   `max_active_power` time series via `_attach_time_series!`.

**Checkpoint**
- You can build the system, enumerate each component type with the correct
  counts, and read a generator's cost and limits.
- You can explain how `_add_thermal!` turns `heat_rate`, `fuel_price`, and `fom`
  into a `ThermalGenerationCost`, and why limits are normalized by `cap`.
- Your added generator appears in the rebuilt system.

---

## M3 — Production-cost simulation with PowerSimulations.jl

**Duration:** 1 day

**Objectives**
- Build operations `ProblemTemplate`s and run a sequential UC→ED `Simulation`.
- Understand feedforwards and inter-problem chronology.

**Topics**
- `ProblemTemplate`, `NetworkModel`, `set_network_model!`,
  `set_device_model!`, and device formulations:
  `ThermalStandardUnitCommitment` vs. `ThermalStandardDispatch` vs.
  `ThermalBasicDispatch`; `RenewableFullDispatch`; `HydroDispatchRunOfRiver`;
  `StorageDispatchWithReserves`; `StaticPowerLoad`; `StaticBranch`.
- Network models: `CopperPlatePowerModel` (the SiennaScope default) and where a
  transport/DC model would change the answer.
- `DecisionModel`, `horizon = Hour(24)` (UC) and `Hour(1)` (ED).
- `SimulationModels`, `SimulationSequence`, and the
  **`SemiContinuousFeedforward`** that passes the UC `OnVariable` for
  `ThermalStandard` forward to bound the ED `ActivePowerVariable`.
- `InterProblemChronology`, `build!`, `execute!`, and the
  `SimulationBuildStatus.BUILT` check.
- The lightweight path: `run_economic_dispatch` solving a single
  `DecisionModel` and returning `OptimizationProblemResults`.

**Hands-on exercise**
Use `src/operations/production_cost.jl` and the Pluto notebook
`notebooks/production_cost_tutorial.jl`:
1. Inspect the templates:
   ```julia
   uc = SiennaScope.template_unit_commitment();
   ed = SiennaScope.template_economic_dispatch();
   PowerSimulations.get_device_formulation(uc.devices[:ThermalStandard])  # ...UnitCommitment
   PowerSimulations.get_device_formulation(ed.devices[:ThermalStandard])  # ...Dispatch
   ```
2. Run a short simulation: `sys = build_tri_regional_system();
   results = run_production_cost(sys; steps = 2)`.
3. From `results`, pull the ED problem and read realized thermal dispatch
   (`get_decision_problem_results(results, "ED")` then
   `read_realized_variables(...)`), and plot a dispatch stack (the notebook does
   this for you).
4. **Modify the model:** change the ED network from `CopperPlatePowerModel` and
   re-run `run_production_cost(sys; steps = 2, network = ...)`; explain how the
   feedforward keeps the ED commitment fixed regardless of network model.

**Checkpoint**
- You can name the two device formulations used for `ThermalStandard` in UC vs.
  ED and state why ED has no binary commitment.
- You can describe, in one sentence each, what `SemiContinuousFeedforward` and
  `InterProblemChronology` do in `run_production_cost`.
- You produced a dispatch plot for at least one simulated day.

---

## M4 — Power flow & PTDF analysis with PowerFlows.jl

**Duration:** 0.5 day (≈ 4 h)

**Objectives**
- Compute PTDF, DC, and AC power flow and screen for congestion.
- Relate binding interties to LMP separation.

**Topics**
- `PowerNetworkMatrices.PTDF(sys)`: shape, bounded sensitivities (|entry| ≤ 1),
  and the linear flow map `flow = PTDFᵀ · injection`.
- DC power flow: `solve_powerflow(DCPowerFlow(), sys)`, the `"flow_results"`
  DataFrame, converting per-unit `P_from_to` to MW with `get_base_power(sys)`,
  and per-branch loading vs. `get_rating`.
- AC power flow: `solve_powerflow(ACPowerFlow(), sys)`, reading `bus_results`
  voltage magnitudes (`Vm`).
- SiennaScope's `PowerFlowResults` struct and its congestion rule
  (loading ≥ 98.5% ⇒ flagged), plus the helpers `ptdf_branch_flows` and
  `line_utilization`.
- Interpreting results: which 2 of 17 interties bind at peak and why the
  Highlands ($35.69) vs. Coast ($69.38) LMP gap follows from congestion.

**Hands-on exercise**
Work in `src/powerflow/power_flow.jl`:
1. `sys = build_tri_regional_system(; with_time_series = false)` and
   `ptdf = PowerNetworkMatrices.PTDF(sys)`; confirm `all(abs.(ptdf.data) .<= 1+1e-6)`.
2. `pf = run_power_flow(sys)`; inspect `pf.branch_flow_mw`,
   `pf.branch_loading_pct`, `pf.congested`, and `pf.bus_voltage_pu`.
3. Call `SiennaScope.line_utilization(pf; threshold = 80.0)` and identify the
   most-loaded corridors.
4. Construct a net-injection vector (generation − load per bus) and call
   `SiennaScope.ptdf_branch_flows(sys, injections)`; compare to the DC flows.
5. **What-if:** lower the `rating_mw` of the most-loaded branch in
   `data/raw/branches.csv`, rebuild, re-run, and observe additional binding
   interties.

**Checkpoint**
- You can compute PTDF and DC flows and explain the loading/congestion screen.
- You can articulate why a binding intertie produces an LMP separation between
  the two zones it connects.

---

## M5 — Capacity expansion with JuMP

**Duration:** 1 day

**Objectives**
- Read and modify a multi-period investment model expressed directly in JuMP.
- Connect planning assumptions to the *Net-Zero by 2045* result.

**Topics**
- Why expansion is a JuMP model layered on the Sienna `System` rather than a
  PowerSimulations problem: bespoke investment variables, representative days,
  and a CO₂ cap.
- Planning assumptions in `capacity_expansion.jl`:
  `EXP_PERIODS = [2026, 2030, 2034, 2038, 2042, 2046]`, `EXP_GROWTH = 0.018`,
  `EXP_DISCOUNT = 0.06`, `EXP_RESERVE = 0.15`,
  `EXP_CO2_CAP_FRAC = [1.0, 0.72, 0.50, 0.30, 0.12, 0.0]`,
  `COAL_RETIRE_YEAR = 2034`, `REP_DAY_WEIGHTS`.
- Candidate technologies from `data/raw/candidates.csv` (solar PV, onshore /
  offshore wind, combined-cycle gas, 4-h / 8-h battery): capex, FOM, VOM,
  heat rate, CO₂, lifetime, capacity credit.
- Decision variables: `build[tech, period]`, the `cum(t, p)` cumulative-build
  helper, and operations variables (`th`, `newgas`, `vredisp`, `exvre`,
  `charge`, `discharge`, `unserved`, `emis_slack`).
- Constraints: hourly power balance, capacity limits, daily storage energy
  neutrality, the planning-reserve-margin constraint
  (firm capacity ≥ peak × (1+PRM)), and the ratcheting CO₂ cap with a penalized
  slack.
- Objective: NPV of annualized capex (capital recovery factor `_crf`) + fixed
  O&M + representative-day operating cost + unserved-energy / emissions
  penalties, discounted by period.
- Result extraction: `ExpansionResults` (`capacity_mw`, `new_builds_mw`,
  `emissions_mt`, `emissions_cap_mt`, `investment_busd`, `objective_busd`) via
  `_collect_expansion`.

**Hands-on exercise**
In `src/expansion/capacity_expansion.jl`:
1. `result = run_capacity_expansion(build_tri_regional_system(; with_time_series=false))`.
2. Verify the storyline:
   ```julia
   result.capacity_mw["coal"][end] == 0           # coal retired by 2034
   result.emissions_mt[1] > result.emissions_mt[end]
   result.emissions_mt[end] <= 0.05               # ~net zero
   sum(result.new_builds_mw["solar_pv"]) > 0
   result.objective_busd                          # NPV (~19.1 B$ scale)
   ```
3. Trace one constraint: find the `@constraint` enforcing the planning reserve
   margin and explain each term (`firm_existing0`, coal availability,
   `cmeta[t].capacity_credit`, `peak * (1 + EXP_RESERVE)`).
4. **Policy experiment:** tighten the cap by setting
   `EXP_CO2_CAP_FRAC = [1.0, 0.60, 0.35, 0.15, 0.05, 0.0]`, re-run, and report how
   the build mix and NPV change.

**Checkpoint**
- You can point to the variable, the reserve constraint, the CO₂-cap constraint,
  and the objective term that each implement a stated assumption.
- You can run a policy experiment and quantitatively describe its effect on the
  plan.

---

## M6 — Analytics, reproducibility & the results studio

**Duration:** 0.5 day (≈ 4 h)

**Objectives**
- Extract production-cost analytics and export the studio's JSON contract.
- Reproduce the same artifacts from the Python pipeline and view them in the
  web studio.

**Topics**
- `production_cost_metrics(results::SimulationResults)`: reading realized ED
  variables (`read_realized_variables`), aggregating generation by technology
  (GWh) and attributing emissions with `FUEL_CO2` (COAL 0.95, NATURAL_GAS 0.40,
  NUCLEAR 0.0).
- The technology classifier `_tech_of` for `ThermalStandard` /
  `RenewableDispatch` / `HydroGen`.
- `export_all(sys, ops, expansion, pf)` and the JSON it writes —
  `system.julia.json`, `operations.julia.json`, `powerflow.julia.json`,
  `expansion.julia.json`, `meta.julia.json` — and how this mirrors
  `pipeline/siennascope_pipeline/exporter.py`.
- Two engines, one contract: the Julia package and the Python pipeline produce
  matching `results/*.json`; the React studio (`web/`) reads `web/src/data/`.
- Reproducibility: `run_study()` as the single end-to-end entry point; the
  Python pipeline (`cd pipeline && python3 run_pipeline.py`); building the studio
  (`cd web && npm install && npm run build`).

**Hands-on exercise**
1. `out = SiennaScope.run_study()` and confirm `results/*.julia.json` are written.
2. Run `SiennaScope.production_cost_metrics(out.operations ...)` (or on a fresh
   `run_production_cost`) and reconcile `emissions_mt` against the 9.67 MtCO₂
   headline.
3. Run the Python pipeline and diff a metric (e.g. renewable share or average
   price) against the Julia output — explain any small differences (LP relaxation
   vs. MILP, rounding).
4. **Studio:** `cd web && npm install && npm run build`, then preview; locate
   where `web/src/data/operations.json` surfaces in the UI.

**Checkpoint**
- You can name the five JSON files `export_all` writes and what each contains.
- You can reproduce at least one headline metric from **both** engines and
  explain the comparison.

---

# Assessment & capstone

## Knowledge checks (per module)

Pass each module's checkpoint. A short written/oral check (15 min) covers:
- M1: stack roles and the export-to-file map.
- M2: component model and unit conventions.
- M3: UC vs. ED and feedforwards.
- M4: PTDF/DC flow and congestion → LMP.
- M5: investment variables, reserve and CO₂ constraints, objective.
- M6: the JSON contract and dual-engine reproducibility.

## Capstone project (1 day)

**"A new clean-energy corridor."** Propose and evaluate a transmission +
generation change to the Tri-Regional system, end to end:

1. **Data** — In `data/raw/`, add a new branch reinforcing the most-congested
   corridor you found in M4, and add one large candidate VRE site (e.g. a Desert
   solar or Coast offshore expansion). Keep the CSV schema intact.
2. **Operations** — Run `run_production_cost` before and after; report the change
   in renewable share, emissions, and (qualitatively) congestion.
3. **Power flow** — Run `run_power_flow`; show that your reinforcement relieves
   the binding intertie and narrows the Coast↔Highlands LMP gap.
4. **Expansion** — Run `run_capacity_expansion`; report how the new candidate and
   the tighter network change the build schedule and NPV.
5. **Analytics** — Use `export_all`/`run_study` to regenerate `results/*.json`;
   optionally rebuild the studio and screenshot the affected views.
6. **Write-up** — One page: hypothesis, what you changed (file + diff), the four
   numbers that moved, and whether the corridor "pays for itself."

**Deliverable & rubric (100 pts):** correctness of the model changes (30),
soundness of the operations/power-flow/expansion analysis (40), reproducibility
of the JSON/studio artifacts (15), clarity of the write-up (15).

---

# Schedules

## Instructor-led, 3-day intensive

| Day | Morning | Afternoon |
|-----|---------|-----------|
| **Day 1** | M1 — Julia & the Sienna ecosystem | M2 — PowerSystems.jl data model |
| **Day 2** | M3 — Production-cost simulation | M4 — Power flow & PTDF |
| **Day 3** | M5 — Capacity expansion | M6 — Analytics + start capstone |
| **+ Day 4 (optional)** | Capstone work | Capstone review & presentations |

Each half-day = ~45 min concept walkthrough, ~90 min guided exercise, ~30 min
checkpoint/Q&A. Pre-compile the Sienna stack the evening before Day 1 (the first
`build!`/`execute!` triggers significant precompilation).

## Self-paced track (~2 weeks part-time)

| Week | Focus | Target effort |
|------|-------|---------------|
| Week 1 | M1, M2, M3 + their exercises | ~2.5 days |
| Week 2 | M4, M5, M6 + their exercises | ~2.0 days |
| Spillover | Capstone | ~1.0 day |

Self-paced learners should pair each module with the Pluto notebook and the
corresponding `docs/src/tutorials/` page, and run the relevant
`test/test_*.jl` file as a sanity check before the exercise.

---

# References

## SiennaScope (this repository)

- Package entry & exports — `src/SiennaScope.jl`
- System builder — `src/systems/build_system.jl`
- Production cost — `src/operations/production_cost.jl`
- Power flow — `src/powerflow/power_flow.jl`
- Capacity expansion — `src/expansion/capacity_expansion.jl`
- Analytics & export — `src/analytics/results.jl`
- Tests (runnable checkpoints) — `test/test_system.jl`, `test/test_operations.jl`,
  `test/test_powerflow.jl`, `test/test_expansion.jl`
- Tutorial notebook — `notebooks/production_cost_tutorial.jl`
- Documentation site — `docs/src/` (`tutorials/`, `how-to/`, `reference/`,
  `explanation/`, `training/`)
- Python pipeline — `pipeline/run_pipeline.py`, `pipeline/siennascope_pipeline/`
- Results studio — `web/` (build to `web/dist`)

## Official Sienna documentation

- Sienna overview — https://www.nrel.gov/analysis/sienna.html and
  https://nrel-sienna.github.io/
- PowerSystems.jl — https://nrel-sienna.github.io/PowerSystems.jl/stable/
- PowerSimulations.jl — https://nrel-sienna.github.io/PowerSimulations.jl/stable/
- PowerFlows.jl — https://nrel-sienna.github.io/PowerFlows.jl/stable/
- PowerNetworkMatrices.jl — https://nrel-sienna.github.io/PowerNetworkMatrices.jl/stable/
- PowerAnalytics.jl — https://nrel-sienna.github.io/PowerAnalytics.jl/stable/
- InfrastructureSystems.jl — https://nrel-sienna.github.io/InfrastructureSystems.jl/stable/

## Supporting tools

- Julia — https://docs.julialang.org/
- JuMP — https://jump.dev/JuMP.jl/stable/
- HiGHS — https://highs.dev/
- Pluto.jl — https://plutojl.org/
