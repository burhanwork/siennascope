```@meta
CurrentModule = SiennaScope
```

# Tutorial: Production-Cost Operations

In this tutorial you build the Tri-Regional system and run the **sequential
production-cost model** — a day-ahead **unit commitment** (UC) that feeds its
commitment decisions forward to an hourly **economic dispatch** (ED). This is the
operational backbone behind the studio's dispatch, price and emissions views, and
it is implemented end to end with [PowerSimulations.jl](https://github.com/NREL-Sienna/PowerSimulations.jl).

By the end you will understand how `ProblemTemplate`s, `DecisionModel`s, a
`SimulationSequence` and a `SemiContinuousFeedforward` fit together.

## 1. Build the system

```julia
using SiennaScope

sys = build_tri_regional_system()
```

[`build_tri_regional_system`](@ref) reads `data/raw/*.csv` and assembles a
`PowerSystems.System`: areas, buses, branches, loads, the
thermal/renewable/hydro/storage fleet, and the hourly demand and
variable-resource time series. The time series are transformed into 24-hour
deterministic forecasts (`transform_single_time_series!(sys, Hour(24), Hour(24))`)
so the UC stage has a daily look-ahead window.

## 2. The two problem templates

A `ProblemTemplate` maps each device type to a *formulation*. SiennaScope defines
one template per stage.

### Unit commitment

```julia
uc = SiennaScope.template_unit_commitment()
```

[`template_unit_commitment`](@ref) attaches:

| Device | Formulation |
|--------|-------------|
| `ThermalStandard` | `ThermalStandardUnitCommitment` (binary on/off, start-up/shut-down) |
| `RenewableDispatch` | `RenewableFullDispatch` |
| `HydroDispatch` | `HydroDispatchRunOfRiver` |
| `EnergyReservoirStorage` | `StorageDispatchWithReserves` |
| `PowerLoad` | `StaticPowerLoad` |
| `Line` | `StaticBranch` |

The network defaults to `CopperPlatePowerModel` — a single-node energy balance.
(Transmission limits are studied separately in the
[Power Flow tutorial](power_flow.md).)

### Economic dispatch

```julia
ed = SiennaScope.template_economic_dispatch()
```

[`template_economic_dispatch`](@ref) is identical **except** that thermal units
use `ThermalStandardDispatch` — a *continuous* dispatch with no commitment
binaries. The on/off status that bounds each unit is supplied from the UC stage
via a feedforward (next section).

## 3. The sequential simulation

[`run_production_cost`](@ref) wires the two stages into a `Simulation`:

```julia
results = run_production_cost(sys; horizon_hours = 24, steps = 7)
```

Internally it constructs:

```julia
models = SimulationModels(
    decision_models = [
        DecisionModel(uc, sys; name = "UC", optimizer = solver,    horizon = Hour(24)),
        DecisionModel(ed, sys; name = "ED", optimizer = ed_solver, horizon = Hour(1)),
    ],
)

sequence = SimulationSequence(
    models = models,
    feedforwards = Dict(
        "ED" => [
            SemiContinuousFeedforward(;
                component_type = ThermalStandard,
                source = OnVariable,
                affected_values = [ActivePowerVariable],
            ),
        ],
    ),
    ini_cond_chronology = InterProblemChronology(),
)

sim = Simulation(;
    name = "siennascope_pcm",
    steps = steps,           # 7 daily steps → one operating week
    models = models,
    sequence = sequence,
    simulation_folder = mktempdir(),
)

build!(sim)
execute!(sim; enable_progress_bar = false)
SimulationResults(sim)
```

### How the feedforward couples the stages

The `SemiContinuousFeedforward` is the heart of the production-cost coupling.
After the UC stage solves, the binary `OnVariable` for each `ThermalStandard`
becomes a *parameter* in the ED stage. It rewrites the dispatch bounds as

```math
\text{On}_{g,t} \cdot P^{\min}_g \;\le\; p_{g,t} \;\le\; \text{On}_{g,t} \cdot P^{\max}_g,
```

so a unit committed off (`On = 0`) is forced to zero output, while a committed
unit dispatches between its min and max. The `InterProblemChronology` carries
initial conditions (e.g. storage state) from one day to the next.

## 4. Reading the results

`run_production_cost` returns a `PowerSimulations.SimulationResults`. Pull the
realized ED variables and aggregate them with
[`SiennaScope.production_cost_metrics`](@ref):

```julia
metrics = SiennaScope.production_cost_metrics(results)

metrics.gen_by_tech    # Dict tech => MWh over the horizon
metrics.emissions_mt   # total CO₂ in MtCO₂
```

Under the hood this reads the ED problem and its realized variables directly:

```julia
ed = get_decision_problem_results(results, "ED")
realized = read_realized_variables(ed)
realized["ActivePowerVariable__ThermalStandard"]    # DataFrame: timestamp × unit
```

Emissions are attributed per unit from realized thermal energy using the
fuel intensities in `FUEL_CO2` (coal 0.95, natural gas 0.40, nuclear 0.0
tCO₂/MWh).

## 5. A quick single-stage check

For a fast LP sanity check (and to compare against the Python pipeline's
LP relaxation), solve a *single* economic-dispatch `DecisionModel` with no
commitment binaries:

```julia
ed_results = SiennaScope.run_economic_dispatch(sys; horizon_hours = 24)
```

[`SiennaScope.run_economic_dispatch`](@ref) swaps thermal units to
`ThermalBasicDispatch` so they self-dispatch against their own bounds, and
returns an `OptimizationProblemResults`.

## What you learned

- How a `ProblemTemplate` binds device types to formulations.
- Why the UC and ED templates differ only in their thermal formulation.
- How a `SemiContinuousFeedforward` passes commitment status from UC to ED.
- How to read realized dispatch and attribute emissions.

Next, study what to *build* over twenty years in the
[Capacity Expansion tutorial](capacity_expansion.md), or impose the transmission
network in the [Power Flow tutorial](power_flow.md).
