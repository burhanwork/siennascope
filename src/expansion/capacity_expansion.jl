# Multi-period capacity expansion as a JuMP model built on the Sienna system.
#
# This is the investment-planning analogue of the operations simulation: it
# co-optimizes new generation and storage with representative-day operations
# under a declining CO2 cap and a firm-capacity reserve constraint. It reads the
# same candidate-technology dataset as the Python pipeline.

struct ExpansionResults
    periods::Vector{Int}
    capacity_mw::Dict{String,Vector{Float64}}
    new_builds_mw::Dict{String,Vector{Float64}}
    emissions_mt::Vector{Float64}
    emissions_cap_mt::Vector{Float64}
    investment_busd::Vector{Float64}
    objective_busd::Float64
end

# Planning assumptions (kept in sync with pipeline config.py).
const EXP_PERIODS = [2026, 2030, 2034, 2038, 2042, 2046]
const EXP_GROWTH = 0.018
const EXP_DISCOUNT = 0.06
const EXP_RESERVE = 0.15
const EXP_CO2_CAP_FRAC = [1.00, 0.72, 0.50, 0.30, 0.12, 0.0]
const COAL_RETIRE_YEAR = 2034
const REP_DAY_WEIGHTS = [110.0, 80.0, 95.0, 80.0]

_crf(rate, life) = rate * (1 + rate)^life / ((1 + rate)^life - 1)

"""
    run_capacity_expansion(sys; data_dir=DATA_DIR, solver=default_lp_solver())

Solve the multi-period generation & storage expansion plan for the system and
return an [`ExpansionResults`]. New solar, wind, offshore wind, combined-cycle
gas and 4-/8-hour storage are sized to meet growing demand under a CO2 cap that
ratchets to zero, retiring coal on schedule.
"""
function run_capacity_expansion(
    sys::System;
    data_dir::AbstractString = DATA_DIR,
    solver = default_lp_solver(),
)
    gens = _read_csv(data_dir, "generators.csv")
    cands = _read_csv(data_dir, "candidates.csv")
    base_peak = sum(values(ZONE_PEAK_MW))

    # Aggregate existing fleet by technology from the dataset.
    existing = Dict{String,Float64}()
    for row in eachrow(gens)
        existing[row.tech] = get(existing, row.tech, 0.0) + row.capacity_mw
    end
    coal0 = get(existing, "coal", 0.0)

    # Representative-day profiles (load + best-resource availability).
    rep = _expansion_rep_days()
    np = length(EXP_PERIODS)
    nd = length(rep)
    T = 24

    cand_techs = String.(cands.tech)
    vre = [t for t in cand_techs if t in ("solar_pv", "wind_onshore", "wind_offshore")]
    gas = [t for t in cand_techs if t == "gas_cc"]
    bat = [t for t in cand_techs if startswith(t, "battery")]
    cmeta = Dict(String(r.tech) => r for r in eachrow(cands))

    # Baseline 2026 emissions (existing fossil meeting residual load) for the cap.
    baseline = _baseline_emissions(existing, gens, rep)

    m = JuMP.Model(solver)

    # Investment: capacity added per technology per period.
    JuMP.@variable(m, build[cand_techs, 1:np] >= 0)
    cum(t, p) = sum(build[t, q] for q in 1:p)

    # Operations: dispatch per (period, rep-day, hour). Existing dispatchable +
    # existing renewables + new candidates + storage + unserved slack.
    JuMP.@variable(m, th[1:np, 1:nd, 1:T] >= 0)          # existing dispatchable fossil/nuclear
    JuMP.@variable(m, newgas[1:np, 1:nd, 1:T] >= 0)      # new combined-cycle gas
    JuMP.@variable(m, vredisp[vre, 1:np, 1:nd, 1:T] >= 0)
    JuMP.@variable(m, exvre[1:np, 1:nd, 1:T] >= 0)       # existing renewables (aggregate)
    JuMP.@variable(m, charge[1:np, 1:nd, 1:T] >= 0)
    JuMP.@variable(m, discharge[1:np, 1:nd, 1:T] >= 0)
    JuMP.@variable(m, unserved[1:np, 1:nd, 1:T] >= 0)
    JuMP.@variable(m, emis_slack[1:np] >= 0)

    avg_thermal_cost = _avg_thermal_var_cost(gens)
    avg_thermal_co2 = _avg_thermal_co2(gens)
    firm_existing0 = _firm_existing(existing)
    existing_thermal0 = sum(get(existing, t, 0.0) for t in ("nuclear", "coal", "gas_cc", "gas_ct"))
    existing_vre0 = sum(get(existing, t, 0.0) for t in ("solar_pv", "wind_onshore", "wind_offshore", "hydro"))

    disc = [1 / (1 + EXP_DISCOUNT)^(EXP_PERIODS[p] - EXP_PERIODS[1]) for p in 1:np]
    dur = fill(4.0, np)

    for p in 1:np
        yr = EXP_PERIODS[p]
        growth = (1 + EXP_GROWTH)^(yr - EXP_PERIODS[1])
        coal_alive = yr < COAL_RETIRE_YEAR
        avail_thermal = existing_thermal0 - (coal_alive ? 0.0 : coal0)
        for d in 1:nd, t in 1:T
            load = rep[d].load[t] * growth
            # power balance
            JuMP.@constraint(m,
                th[p, d, t] + newgas[p, d, t] + exvre[p, d, t] +
                sum(vredisp[v, p, d, t] for v in vre) +
                discharge[p, d, t] - charge[p, d, t] + unserved[p, d, t] == load)
            # existing dispatchable capacity
            JuMP.@constraint(m, th[p, d, t] <= avail_thermal)
            # existing renewables availability (blended profile)
            JuMP.@constraint(m, exvre[p, d, t] <= existing_vre0 * rep[d].vre[t])
            # new gas dispatch <= cumulative built gas
            for g in gas
                JuMP.@constraint(m, newgas[p, d, t] <= cum(g, p))
            end
            # new VRE dispatch <= availability × cumulative built capacity
            for v in vre
                JuMP.@constraint(m, vredisp[v, p, d, t] <= rep[d].prof[v][t] * cum(v, p))
            end
            # storage power limited by cumulative built battery power
            JuMP.@constraint(m, charge[p, d, t] <= sum(cum(b, p) for b in bat) + existing["battery"])
            JuMP.@constraint(m, discharge[p, d, t] <= sum(cum(b, p) for b in bat) + existing["battery"])
        end
        # daily storage energy neutrality (representative-day cycling)
        for d in 1:nd
            JuMP.@constraint(m, sum(charge[p, d, t] for t in 1:T) ==
                                sum(discharge[p, d, t] for t in 1:T))
        end
        # planning reserve margin (firm capacity ≥ peak × (1+PRM))
        peak = base_peak * growth
        firm_new = sum(cmeta[t].capacity_credit * cum(t, p) for t in cand_techs)
        firm = firm_existing0 - (coal_alive ? 0.0 : coal0 * 0.9) + firm_new
        JuMP.@constraint(m, firm >= peak * (1 + EXP_RESERVE))
        # emissions cap (existing thermal + new gas), softened by a penalized slack
        cap = EXP_CO2_CAP_FRAC[p] * baseline
        emis = sum(REP_DAY_WEIGHTS[d] *
                   (th[p, d, t] * avg_thermal_co2 + newgas[p, d, t] * cmeta["gas_cc"].co2_tons_per_mwh)
                   for d in 1:nd, t in 1:T)
        JuMP.@constraint(m, emis - emis_slack[p] <= cap)
    end

    # Objective: NPV of annualized investment + fixed O&M + operating + penalties.
    fixed_cost = Dict(t => cmeta[t].capex_usd_per_kw * 1000 * _crf(EXP_DISCOUNT, Int(cmeta[t].lifetime_yr)) +
                           cmeta[t].fom_usd_per_kw_yr * 1000 for t in cand_techs)
    invest_terms = sum(disc[p] * dur[p] * fixed_cost[t] * cum(t, p) for t in cand_techs, p in 1:np)
    op_terms = sum(disc[p] * dur[p] * REP_DAY_WEIGHTS[d] *
                   (th[p, d, t] * avg_thermal_cost +
                    newgas[p, d, t] * (cmeta["gas_cc"].vom + cmeta["gas_cc"].heat_rate * cmeta["gas_cc"].fuel_price))
                   for p in 1:np, d in 1:nd, t in 1:T)
    penalty = sum(disc[p] * dur[p] * (6000.0 * emis_slack[p] +
                  9000.0 * sum(unserved[p, d, t] for d in 1:nd, t in 1:T)) for p in 1:np)
    JuMP.@objective(m, Min, invest_terms + op_terms + penalty)

    JuMP.optimize!(m)
    JuMP.termination_status(m) in (JuMP.OPTIMAL, JuMP.LOCALLY_SOLVED) ||
        @warn "Expansion model terminated with status $(JuMP.termination_status(m))"

    return _collect_expansion(m, build, th, newgas, EXP_PERIODS, existing, coal0,
        cand_techs, cmeta, avg_thermal_co2, rep, baseline)
end

# --- helpers --------------------------------------------------------------- #
struct _RepDay
    load::Vector{Float64}
    vre::Vector{Float64}                  # blended existing-renewable availability
    prof::Dict{String,Vector{Float64}}    # per-candidate availability
end

function _expansion_rep_days()
    daily = [0.58, 0.54, 0.52, 0.51, 0.53, 0.60, 0.70, 0.82, 0.88, 0.86, 0.84, 0.85,
             0.86, 0.85, 0.84, 0.85, 0.89, 0.96, 1.00, 0.99, 0.93, 0.84, 0.73, 0.64]
    solar = [max(0.0, 1.0 - ((h - 12.5) / 6.0)^2) for h in 0:23]
    wind = [clamp(0.45 + 0.3 * sin(2π * h / 11 + 1.0), 0.05, 1.0) for h in 0:23]
    base_peak = sum(values(ZONE_PEAK_MW))
    seasons = (1.0, 0.94, 0.7, 0.85)   # summer, winter, spring-low, fall-mid
    rep = _RepDay[]
    for s in seasons
        load = daily .* (s * base_peak)
        prof = Dict("solar_pv" => solar .* 1.05, "wind_onshore" => wind,
                    "wind_offshore" => clamp.(wind .* 1.2, 0.0, 1.0))
        blended = 0.5 .* solar .+ 0.5 .* wind
        push!(rep, _RepDay(load, blended, prof))
    end
    return rep
end

_avg_thermal_var_cost(gens) = begin
    sub = filter(r -> r.tech in ("nuclear", "coal", "gas_cc", "gas_ct"), eachrow(gens))
    w = sum(r.capacity_mw for r in sub)
    sum((r.vom + r.heat_rate * r.fuel_price) * r.capacity_mw for r in sub) / w
end

_avg_thermal_co2(gens) = begin
    sub = filter(r -> r.tech in ("coal", "gas_cc", "gas_ct"), eachrow(gens))
    w = sum(r.capacity_mw for r in sub)
    sum(r.co2_tons_per_mwh * r.capacity_mw for r in sub) / w
end

function _firm_existing(existing)
    credit = Dict("nuclear" => 0.95, "coal" => 0.9, "gas_cc" => 0.92, "gas_ct" => 0.9,
                  "hydro" => 0.5, "wind_onshore" => 0.18, "wind_offshore" => 0.25,
                  "solar_pv" => 0.10, "battery" => 0.95)
    sum(get(credit, t, 0.5) * cap for (t, cap) in existing)
end

function _baseline_emissions(existing, gens, rep)
    co2 = _avg_thermal_co2(gens)
    total = 0.0
    for (d, w) in zip(rep, REP_DAY_WEIGHTS)
        vre = get(existing, "hydro", 0.0) * 0.5 .+
              get(existing, "solar_pv", 0.0) .* d.prof["solar_pv"] .+
              get(existing, "wind_onshore", 0.0) .* d.prof["wind_onshore"]
        net = max.(d.load .- vre, 0.0)
        total += w * sum(net) * co2 * 0.6
    end
    return max(total, 1.0)
end

function _collect_expansion(m, build, th, newgas, periods, existing, coal0,
                            cand_techs, cmeta, avg_co2, rep, baseline)
    np = length(periods)
    techs_all = ["nuclear", "coal", "gas_cc", "gas_ct", "hydro",
                 "wind_onshore", "wind_offshore", "solar_pv", "battery"]
    capacity = Dict(t => zeros(np) for t in techs_all)
    new_builds = Dict(t => zeros(np) for t in cand_techs)
    for p in 1:np
        yr = periods[p]
        for t in techs_all
            base = get(existing, t, 0.0)
            (t == "coal" && yr >= COAL_RETIRE_YEAR) && (base = 0.0)
            capacity[t][p] = base
        end
        for t in cand_techs
            added = JuMP.value(build[t, p])
            new_builds[t][p] = added
            cumv = sum(JuMP.value(build[t, q]) for q in 1:p)
            target = startswith(t, "battery") ? "battery" : t
            capacity[target][p] += cumv
        end
    end
    emissions = zeros(np)
    for p in 1:np
        e = sum(REP_DAY_WEIGHTS[d] * (JuMP.value(th[p, d, t]) * avg_co2 +
                JuMP.value(newgas[p, d, t]) * cmeta["gas_cc"].co2_tons_per_mwh)
                for d in 1:length(rep), t in 1:24)
        emissions[p] = e / 1e6
    end
    caps = [EXP_CO2_CAP_FRAC[p] * baseline / 1e6 for p in 1:np]
    invest = [sum(JuMP.value(build[t, p]) * 1000 * cmeta[t].capex_usd_per_kw
                  for t in cand_techs) / 1e9 for p in 1:np]
    return ExpansionResults(periods, capacity, new_builds, emissions, caps, invest,
        JuMP.objective_value(m) / 1e9)
end
