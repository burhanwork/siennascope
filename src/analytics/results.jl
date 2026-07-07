# Result analytics and JSON export.
#
# Extracts production-cost analytics from a `SimulationResults` and writes the
# same JSON artifacts the Python pipeline produces, so the SiennaScope results
# studio can be driven from either implementation.

import PowerAnalytics

# Emissions intensity by thermal fuel (tCO2 / MWh), used to attribute emissions
# to realized thermal generation.
const FUEL_CO2 = Dict(
    "COAL" => 0.95,
    "NATURAL_GAS" => 0.40,
    "NUCLEAR" => 0.0,
)

"Classify a `ThermalStandard` into a dataset technology label."
function _tech_of(g::ThermalStandard)
    pm = get_prime_mover_type(g)
    fuel = string(get_fuel(g))
    pm == PrimeMovers.CC && return "gas_cc"
    pm == PrimeMovers.GT && return "gas_ct"
    fuel == "COAL" && return "coal"
    return "nuclear"
end
_tech_of(g::RenewableDispatch) =
    get_prime_mover_type(g) == PrimeMovers.PVe ? "solar_pv" : "wind_onshore"
_tech_of(::HydroGen) = "hydro"

"""
    production_cost_metrics(results::SimulationResults)

Read realized economic-dispatch variables and aggregate annualized generation
(GWh) and emissions (MtCO2) by technology.
"""
function production_cost_metrics(results::SimulationResults)
    ed = get_decision_problem_results(results, "ED")
    realized = read_realized_variables(ed)

    gen_by_tech = Dict{String,Float64}()
    emissions = 0.0
    thermal = realized["ActivePowerVariable__ThermalStandard"]
    for name in names(thermal)
        name == "DateTime" && continue
        g = get_component(ThermalStandard, get_system(ed), name)
        tech = _tech_of(g)
        energy = sum(skipmissing(thermal[!, name]))     # MWh over the horizon
        gen_by_tech[tech] = get(gen_by_tech, tech, 0.0) + energy
        emissions += energy * get(FUEL_CO2, string(get_fuel(g)), 0.0)
    end
    for (key, ctype) in (
        ("ActivePowerVariable__RenewableDispatch", RenewableDispatch),
        ("ActivePowerVariable__HydroDispatch", HydroDispatch),
    )
        haskey(realized, key) || continue
        df = realized[key]
        for name in names(df)
            name == "DateTime" && continue
            g = get_component(ctype, get_system(ed), name)
            gen_by_tech[_tech_of(g)] =
                get(gen_by_tech, _tech_of(g), 0.0) + sum(skipmissing(df[!, name]))
        end
    end
    return (; gen_by_tech = gen_by_tech, emissions_mt = emissions / 1e6)
end

# --------------------------------------------------------------------------- #
# JSON export — mirrors pipeline/siennascope_pipeline/exporter.py
# --------------------------------------------------------------------------- #
"""
    export_all(sys, ops, expansion, pf; results_dir=RESULTS_DIR)

Write `system.json`, `operations.json`, `powerflow.json`, `expansion.json` and
`meta.json` to `results_dir`, matching the schema consumed by the results studio.
"""
function export_all(sys::System, ops, expansion::ExpansionResults, pf::PowerFlowResults;
                    results_dir::AbstractString = RESULTS_DIR)
    mkpath(results_dir)
    _export_system(sys, results_dir)
    _export_operations(ops, results_dir)
    _export_expansion(expansion, results_dir)
    _export_powerflow(pf, results_dir)
    _export_meta(results_dir)
    @info "Wrote analytics JSON to $(results_dir)"
end

function _export_system(sys, dir)
    fleet = Dict{String,Float64}()
    for g in get_components(Generator, sys)
        tech = _tech_of(g)
        fleet[tech] = get(fleet, tech, 0.0) + get_base_power(g)
    end
    payload = Dict(
        "name" => "Tri-Regional Interconnection",
        "base_power_mva" => get_base_power(sys),
        "n_bus" => length(get_components(ACBus, sys)),
        "n_branch" => length(get_components(Branch, sys)),
        "n_generators" => length(get_components(Generator, sys)),
        "fleet_mw" => fleet,
    )
    JSON3.write(joinpath(dir, "system.julia.json"), payload)
end

function _export_operations(ops, dir)
    payload = Dict(
        "kpis" => Dict(
            "generation_gwh" => Dict(t => v / 1000 for (t, v) in ops.gen_by_tech),
            "emissions_mt" => ops.emissions_mt,
        ),
    )
    JSON3.write(joinpath(dir, "operations.julia.json"), payload)
end

function _export_expansion(e::ExpansionResults, dir)
    payload = Dict(
        "periods" => e.periods,
        "capacity_mw" => e.capacity_mw,
        "new_builds_mw" => e.new_builds_mw,
        "emissions_mt" => e.emissions_mt,
        "emissions_cap_mt" => e.emissions_cap_mt,
        "investment_busd" => e.investment_busd,
        "objective_busd" => e.objective_busd,
    )
    JSON3.write(joinpath(dir, "expansion.julia.json"), payload)
end

function _export_powerflow(pf::PowerFlowResults, dir)
    payload = Dict(
        "flows" => pf.branch_flow_mw,
        "loading" => pf.branch_loading_pct,
        "bus_voltage_pu" => pf.bus_voltage_pu,
        "congested" => pf.congested,
    )
    JSON3.write(joinpath(dir, "powerflow.julia.json"), payload)
end

function _export_meta(dir)
    payload = Dict(
        "generated_at" => string(now()),
        "engine" => "SiennaScope.jl",
        "study" => "Tri-Regional Interconnection",
        "studies" => ["operations", "capacity_expansion", "power_flow"],
    )
    JSON3.write(joinpath(dir, "meta.julia.json"), payload)
end
