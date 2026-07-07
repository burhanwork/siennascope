"""
    SiennaScope

An open-source platform for power-systems modeling and analytics on the Sienna
stack. SiennaScope takes a single transmission system through three coupled
studies — production-cost operations, multi-period capacity expansion, and
network power flow — and exports analytics that drive the SiennaScope results
studio.

The package is organized into focused includes:

| File | Responsibility |
|------|----------------|
| `systems/build_system.jl` | Build a `PowerSystems.System` from the canonical CSV dataset |
| `operations/production_cost.jl` | UC→ED sequential simulation with `PowerSimulations.jl` |
| `expansion/capacity_expansion.jl` | Multi-period investment model in `JuMP` over the Sienna system |
| `powerflow/power_flow.jl` | AC/DC power flow and PTDF analysis with `PowerFlows.jl` |
| `analytics/results.jl` | Result extraction and JSON export for the studio |

# Quick start

```julia
using SiennaScope
results = SiennaScope.run_study()          # build system + run all three studies
```
"""
module SiennaScope

using Dates
using Logging

import CSV
import DataFrames
import JSON3
import JuMP
import HiGHS

using PowerSystems
using PowerSimulations
using PowerFlows
import PowerNetworkMatrices
import InfrastructureSystems

const PSY = PowerSystems
const PSI = PowerSimulations
const PF = PowerFlows
const IS = InfrastructureSystems

# Default location of the shared CSV dataset (../data/raw relative to this file).
const DATA_DIR = normpath(joinpath(@__DIR__, "..", "data", "raw"))
const RESULTS_DIR = normpath(joinpath(@__DIR__, "..", "results"))

include("systems/build_system.jl")
include("operations/production_cost.jl")
include("expansion/capacity_expansion.jl")
include("powerflow/power_flow.jl")
include("analytics/results.jl")

export build_tri_regional_system
export run_production_cost
export run_capacity_expansion
export run_power_flow
export run_study

"""
    run_study(; data_dir=DATA_DIR, results_dir=RESULTS_DIR, horizon_hours=24, steps=7,
                solver=default_milp_solver())

Build the canonical Tri-Regional system and run all three studies end to end,
writing JSON analytics to `results_dir`. Returns a `NamedTuple` of the three
study results.
"""
function run_study(;
    data_dir::AbstractString = DATA_DIR,
    results_dir::AbstractString = RESULTS_DIR,
    horizon_hours::Int = 24,
    steps::Int = 7,
    solver = default_milp_solver(),
)
    @info "Building Tri-Regional system from $(data_dir)"
    sys = build_tri_regional_system(; data_dir = data_dir)

    @info "Running production-cost simulation ($(steps) × $(horizon_hours)h)"
    ops = run_production_cost(sys; horizon_hours = horizon_hours, steps = steps, solver = solver)

    @info "Running multi-period capacity-expansion plan"
    expansion = run_capacity_expansion(sys; solver = default_lp_solver())

    @info "Running network power-flow analysis"
    pf = run_power_flow(sys)

    @info "Exporting analytics to $(results_dir)"
    export_all(sys, ops, expansion, pf; results_dir = results_dir)

    return (; system = sys, operations = ops, expansion = expansion, powerflow = pf)
end

"Default MILP solver for unit commitment (HiGHS with a small relative gap)."
default_milp_solver() = JuMP.optimizer_with_attributes(
    HiGHS.Optimizer,
    "mip_rel_gap" => 0.01,
    "output_flag" => false,
)

"Default LP solver for economic dispatch and capacity expansion."
default_lp_solver() = JuMP.optimizer_with_attributes(
    HiGHS.Optimizer,
    "output_flag" => false,
)

end # module SiennaScope
