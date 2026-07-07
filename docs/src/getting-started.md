```@meta
CurrentModule = SiennaScope
```

# Getting Started

This page takes you from a fresh clone to a full set of regenerated analytics.

## Prerequisites

- **Julia 1.9, 1.10 or 1.11** (the package is tested on all three).
- A C/C++ toolchain is *not* required — the only solver dependency,
  [HiGHS](https://highs.dev/), ships as a precompiled artifact.

## 1. Install the Julia dependencies

From the repository root, develop the package into a local environment and
instantiate it:

```julia
using Pkg
Pkg.develop(path = ".")   # registers SiennaScope from this checkout
Pkg.instantiate()         # resolves PowerSystems.jl, PowerSimulations.jl, …
```

The dependency set is declared in the top-level `Project.toml`: PowerSystems.jl,
PowerSimulations.jl, PowerFlows.jl, PowerAnalytics.jl, PowerNetworkMatrices.jl,
JuMP, HiGHS, CSV, DataFrames, JSON3 and TimeSeries.

!!! tip "First-time precompilation"
    The Sienna stack is sizeable; the first `using SiennaScope` will spend a few
    minutes precompiling. Subsequent loads are fast and cached.

## 2. Run the full study

[`run_study`](@ref) builds the canonical system and runs all three studies in
sequence, then exports the analytics:

```julia
using SiennaScope

results = run_study()
```

`run_study` accepts keyword arguments to size the production-cost simulation and
point at alternate input/output directories:

```julia
results = run_study(;
    data_dir = SiennaScope.DATA_DIR,        # canonical CSVs (data/raw)
    results_dir = SiennaScope.RESULTS_DIR,  # JSON output (results/)
    horizon_hours = 24,                      # UC look-ahead per step
    steps = 7,                               # number of daily steps (a week)
)
```

It returns a `NamedTuple` with the in-memory artifacts of each study:

```julia
results.system        # PowerSystems.System — the Tri-Regional Interconnection
results.operations    # SimulationResults  — the UC→ED production-cost run
results.expansion     # ExpansionResults   — the multi-period investment plan
results.powerflow     # PowerFlowResults   — DC/AC flows, loadings, PTDF
```

## 3. Run a single study

Each study is independently callable on a `System` you build once:

```julia
sys = build_tri_regional_system()                 # PowerSystems.System

ops = run_production_cost(sys; steps = 7)          # SimulationResults
exp = run_capacity_expansion(sys)                  # ExpansionResults
pf  = run_power_flow(sys)                           # PowerFlowResults
```

See the tutorials for an annotated walk-through of each:
[Production-Cost Operations](tutorials/production_cost.md),
[Capacity Expansion](tutorials/capacity_expansion.md), and
[Network Power Flow](tutorials/power_flow.md).

## Where the outputs land

[`run_study`](@ref) calls [`export_all`](@ref) (in `analytics/results.jl`), which
writes JSON to `results_dir` (default: `results/`):

| File | Contents |
|------|----------|
| `system.julia.json` | Network size and installed capacity (MW) by technology. |
| `operations.julia.json` | Production-cost KPIs: generation (GWh) and emissions (MtCO₂) by technology. |
| `powerflow.julia.json` | Branch flows (MW), loadings (%), bus voltages (pu), and the list of congested branches. |
| `expansion.julia.json` | Capacity, new builds, emissions vs. cap, investment by period, and the objective NPV. |
| `meta.julia.json` | Provenance: timestamp, engine name, and the list of studies. |

The `.julia.json` suffix keeps the Julia engine's output side by side with the
Python pipeline's `*.json` artifacts of the same schema, so the two engines never
clobber each other. To refresh the data the web studio reads, see
[Regenerate Results](how-to/regenerate-results.md).

!!! note "Solvers"
    Unit commitment uses [`SiennaScope.default_milp_solver`](@ref) (HiGHS with a
    1 % MIP gap); economic dispatch and capacity expansion use
    [`SiennaScope.default_lp_solver`](@ref). Pass your own `solver`/`ed_solver`
    keyword to swap in any `JuMP`-compatible optimizer.

## Next steps

- New to the model? Start with the [tutorials](tutorials/production_cost.md).
- Want to change the network or fleet? See
  [Build a System from CSV](how-to/build-a-system.md).
- Curious about the math? Read [Formulations](explanation/formulations.md).
- Looking for a function? Jump to the [API Reference](reference/api.md).
