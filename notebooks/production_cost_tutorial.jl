### A Pluto.jl notebook ###
# v0.19.46

using Markdown
using InteractiveUtils

# ╔═╡ a1b2c3d4-1111-4aaa-8001-000000000001
md"""
# Production-cost tutorial — Tri-Regional Interconnection

A guided, interactive walkthrough of **SiennaScope**: build the reference power
system, inspect its components, solve a 24-hour **economic dispatch**, plot the
dispatch stack, and finally run a short sequential **unit-commitment → economic
dispatch** simulation and read its analytics.

This notebook maps to **Module 3** of the
[training curriculum](https://github.com/burhanwork/siennascope/blob/main/training/curriculum.md)
and exercises the real package API in `src/operations/production_cost.jl`.
"""

# ╔═╡ a1b2c3d4-1111-4aaa-8001-000000000002
md"""
## Requirements

This notebook needs a **Julia environment with the SiennaScope project
instantiated**. The setup cell below bootstraps one for you: it creates a fresh,
notebook-local package environment, `develop`s SiennaScope **from this checkout**
(the notebook lives in `notebooks/`, one level under the repo root), and adds
`DataFrames` and `Plots` for the tables and figures.

> **First run is slow.** Resolving and precompiling the Sienna stack
> (PowerSystems, PowerSimulations, …) plus the first `build!`/`solve!` can take
> several minutes. Subsequent runs are fast.

If you prefer the repository's own project, launch Pluto from a Julia session
started with `--project=.` at the repo root and replace the setup cell with a
`Pkg.activate` pointing at that project (it already lists every Sienna
dependency). See `notebooks/README.md`.
"""

# ╔═╡ a1b2c3d4-1111-4aaa-8001-000000000003
begin
    import Pkg
    # A clean, notebook-local environment. We `develop` SiennaScope from this
    # checkout so `using SiennaScope` resolves to your working copy, then add the
    # two extra packages this notebook uses for tables and plots.
    Pkg.activate(mktempdir())
    Pkg.develop(path = joinpath(@__DIR__, ".."))
    Pkg.add(["DataFrames", "Plots"])
    Pkg.instantiate()
end

# ╔═╡ a1b2c3d4-1111-4aaa-8001-000000000004
begin
    using SiennaScope
    using PowerSystems
    using PowerSimulations
    using DataFrames
    using Dates
    using Plots
end

# ╔═╡ a1b2c3d4-1111-4aaa-8001-000000000005
md"""
## 1. Build the system

`build_tri_regional_system()` reads the canonical CSVs in `data/raw/`
(`buses.csv`, `branches.csv`, `generators.csv`, `storage.csv`), assembles a
`PowerSystems.System`, and attaches the hourly demand and renewable-availability
time series — then transforms them into the 24-hour `Deterministic` forecasts the
simulation consumes (`transform_single_time_series!(sys, Hour(24), Hour(24))`).
"""

# ╔═╡ a1b2c3d4-1111-4aaa-8001-000000000006
sys = build_tri_regional_system()

# ╔═╡ a1b2c3d4-1111-4aaa-8001-000000000007
md"""
## 2. Inspect the components

The system is a queryable container. `get_components(T, sys)` returns every
component of type `T`; `get_component(T, sys, name)` fetches one by name. The
counts below match the dataset: 12 buses, 17 lines, 27 generators
(14 thermal + 10 renewable + 3 hydro), 3 storage fleets, and 3 zones.
"""

# ╔═╡ a1b2c3d4-1111-4aaa-8001-000000000008
(
    buses      = length(get_components(ACBus, sys)),
    branches   = length(get_components(Line, sys)),
    generators = length(get_components(Generator, sys)),
    thermal    = length(get_components(ThermalStandard, sys)),
    renewable  = length(get_components(RenewableDispatch, sys)),
    hydro      = length(get_components(HydroDispatch, sys)),
    storage    = length(get_components(EnergyReservoirStorage, sys)),
    zones      = length(get_components(Area, sys)),
)

# ╔═╡ a1b2c3d4-1111-4aaa-8001-000000000009
let
    # The must-run nuclear unit anchors the stack: it is always committed and has
    # a positive minimum output.
    nuc = get_component(ThermalStandard, sys, "NUC1")
    (
        name         = get_name(nuc),
        must_run     = get_must_run(nuc),
        base_power   = get_base_power(nuc),
        power_limits = get_active_power_limits(nuc),
        fuel         = get_fuel(nuc),
        prime_mover  = get_prime_mover_type(nuc),
    )
end

# ╔═╡ a1b2c3d4-1111-4aaa-8001-000000000010
md"""
## 3. Solve a 24-hour economic dispatch

For a quick look we use `SiennaScope.run_economic_dispatch`, which builds a single
economic-dispatch `DecisionModel` (no commitment binaries — thermal units use
`ThermalBasicDispatch`) on a copper-plate network and solves it with HiGHS. It
returns a `PowerSimulations.OptimizationProblemResults`.

The full sequential UC→ED model — where day-ahead commitment is fed forward to
real-time dispatch via a `SemiContinuousFeedforward` — is `run_production_cost`,
which we run in section 6.
"""

# ╔═╡ a1b2c3d4-1111-4aaa-8001-000000000011
ed_results = SiennaScope.run_economic_dispatch(sys; horizon_hours = 24)

# ╔═╡ a1b2c3d4-1111-4aaa-8001-000000000012
list_variable_names(ed_results)

# ╔═╡ a1b2c3d4-1111-4aaa-8001-000000000013
md"""
## 4. Build a dispatch stack by technology

`read_variable(results, key)` returns a `DataFrame` (a `DateTime` column plus one
column per component) of realized dispatch in MW. We classify each generator into
a technology bucket using the public accessors `get_fuel` and
`get_prime_mover_type`, then sum the columns within each bucket.
"""

# ╔═╡ a1b2c3d4-1111-4aaa-8001-000000000014
begin
    # Realized dispatch (MW, NATURAL_UNITS) for the 24-hour economic dispatch.
    thermal_df = read_variable(ed_results, "ActivePowerVariable__ThermalStandard")
    renew_df   = read_variable(ed_results, "ActivePowerVariable__RenewableDispatch")
    hydro_df   = read_variable(ed_results, "ActivePowerVariable__HydroDispatch")

    # Classify each generator column into a technology bucket via public API.
    classify_thermal(name) =
        let f = string(get_fuel(get_component(ThermalStandard, sys, name)))
            f == "COAL" ? "Coal" : f == "NUCLEAR" ? "Nuclear" : "Gas"
        end
    classify_renewable(name) =
        get_prime_mover_type(get_component(RenewableDispatch, sys, name)) ==
        PrimeMovers.PVe ? "Solar" : "Wind"

    # Sum component columns into per-technology time series.
    stack = Dict{String,Vector{Float64}}()
    function add_cols!(df, classify)
        for col in names(df)
            col == "DateTime" && continue
            tech = classify(col)
            v = Float64.(coalesce.(df[!, col], 0.0))
            stack[tech] = haskey(stack, tech) ? stack[tech] .+ v : v
        end
    end
    add_cols!(thermal_df, classify_thermal)
    add_cols!(renew_df, classify_renewable)
    add_cols!(hydro_df, _ -> "Hydro")
    stack
end

# ╔═╡ a1b2c3d4-1111-4aaa-8001-000000000015
md"""
## 5. Plot the dispatch stack

A stacked area chart of dispatch by technology over the day, with served load
overlaid. Nuclear and hydro sit at the base of the stack, gas fills the residual,
and wind/solar displace thermal generation during their productive hours.
"""

# ╔═╡ a1b2c3d4-1111-4aaa-8001-000000000016
let
    order = ["Nuclear", "Coal", "Gas", "Hydro", "Wind", "Solar"]
    present = [t for t in order if haskey(stack, t)]
    Y = reduce(hcat, (stack[t] for t in present))
    T = size(Y, 1)
    served = vec(sum(Y; dims = 2))
    areaplot(1:T, Y;
        labels = permutedims(present),
        xlabel = "Hour of representative day",
        ylabel = "Dispatch (MW)",
        title = "Tri-Regional economic dispatch",
        legend = :outertopright,
        linewidth = 0,
        fillalpha = 0.85,
        size = (760, 420),
    )
    plot!(1:T, served; color = :black, linewidth = 2, label = "Served load")
end

# ╔═╡ a1b2c3d4-1111-4aaa-8001-000000000017
md"""
## 6. Run the sequential UC → ED simulation

`run_production_cost` builds two `DecisionModel`s — a daily **unit commitment**
(`ThermalStandardUnitCommitment`, `horizon = Hour(24)`) and an hourly **economic
dispatch** (`ThermalStandardDispatch`, `horizon = Hour(1)`) — chains them with a
`SemiContinuousFeedforward` (UC `OnVariable` → ED `ActivePowerVariable`) under
`InterProblemChronology`, then `build!`s and `execute!`s the `Simulation`.

We run just **2 steps** (two days) here to keep it quick; `run_study()` runs 7.
"""

# ╔═╡ a1b2c3d4-1111-4aaa-8001-000000000018
sim_results = run_production_cost(sys; steps = 2)

# ╔═╡ a1b2c3d4-1111-4aaa-8001-000000000019
let
    # `production_cost_metrics` reads the realized ED variables, aggregates
    # generation by technology, and attributes emissions with the fuel CO₂ factors.
    m = SiennaScope.production_cost_metrics(sim_results)
    (
        generation_gwh = Dict(t => round(v / 1000; digits = 1) for (t, v) in m.gen_by_tech),
        emissions_mt   = round(m.emissions_mt; digits = 3),
    )
end

# ╔═╡ a1b2c3d4-1111-4aaa-8001-000000000020
md"""
## Where to next

- **Analytics & export:** `SiennaScope.export_all(...)` (and the one-call
  `SiennaScope.run_study()`) write the studio's JSON contract to `results/`.
  See **Module 6** of the curriculum and `src/analytics/results.jl`.
- **Power flow:** `run_power_flow(sys)` computes PTDF, DC flows, loadings, and
  congestion — **Module 4**, `src/powerflow/power_flow.jl`.
- **Capacity expansion:** `run_capacity_expansion(sys)` solves the multi-period
  JuMP plan — **Module 5**, `src/expansion/capacity_expansion.jl`.

**References:**
[training curriculum](https://github.com/burhanwork/siennascope/blob/main/training/curriculum.md) ·
[PowerSimulations.jl docs](https://nrel-sienna.github.io/PowerSimulations.jl/stable/) ·
[PowerSystems.jl docs](https://nrel-sienna.github.io/PowerSystems.jl/stable/)
"""

# ╔═╡ Cell order:
# ╟─a1b2c3d4-1111-4aaa-8001-000000000001
# ╟─a1b2c3d4-1111-4aaa-8001-000000000002
# ╠═a1b2c3d4-1111-4aaa-8001-000000000003
# ╠═a1b2c3d4-1111-4aaa-8001-000000000004
# ╟─a1b2c3d4-1111-4aaa-8001-000000000005
# ╠═a1b2c3d4-1111-4aaa-8001-000000000006
# ╟─a1b2c3d4-1111-4aaa-8001-000000000007
# ╠═a1b2c3d4-1111-4aaa-8001-000000000008
# ╠═a1b2c3d4-1111-4aaa-8001-000000000009
# ╟─a1b2c3d4-1111-4aaa-8001-000000000010
# ╠═a1b2c3d4-1111-4aaa-8001-000000000011
# ╠═a1b2c3d4-1111-4aaa-8001-000000000012
# ╟─a1b2c3d4-1111-4aaa-8001-000000000013
# ╠═a1b2c3d4-1111-4aaa-8001-000000000014
# ╟─a1b2c3d4-1111-4aaa-8001-000000000015
# ╠═a1b2c3d4-1111-4aaa-8001-000000000016
# ╟─a1b2c3d4-1111-4aaa-8001-000000000017
# ╠═a1b2c3d4-1111-4aaa-8001-000000000018
# ╠═a1b2c3d4-1111-4aaa-8001-000000000019
# ╟─a1b2c3d4-1111-4aaa-8001-000000000020
