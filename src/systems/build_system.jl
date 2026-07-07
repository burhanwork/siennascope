# Build a PowerSystems.jl `System` from the canonical CSV dataset in data/raw.
#
# The same files drive the Python pipeline, so the Julia system and the
# reproducible pipeline describe exactly the same network and fleet.

const BASE_POWER_MVA = 100.0
const ZONE_PEAK_MW = Dict("Coast" => 3700.0, "Desert" => 1600.0, "Highlands" => 1200.0)
const HORIZON_HOURS = 8760
const SIM_START = DateTime(2026, 1, 1)

# Map the dataset's technology labels to Sienna prime movers / fuels.
const PRIME_MOVER = Dict(
    "nuclear" => PrimeMovers.ST,
    "coal" => PrimeMovers.ST,
    "gas_cc" => PrimeMovers.CC,
    "gas_ct" => PrimeMovers.GT,
    "hydro" => PrimeMovers.HY,
    "wind_onshore" => PrimeMovers.WT,
    "wind_offshore" => PrimeMovers.WT,
    "solar_pv" => PrimeMovers.PVe,
)
const THERMAL_FUEL = Dict(
    "nuclear" => ThermalFuels.NUCLEAR,
    "coal" => ThermalFuels.COAL,
    "gas_cc" => ThermalFuels.NATURAL_GAS,
    "gas_ct" => ThermalFuels.NATURAL_GAS,
)

_read_csv(dir, name) = DataFrames.DataFrame(CSV.File(joinpath(dir, name)))

"""
    build_tri_regional_system(; data_dir=DATA_DIR, with_time_series=true)

Construct the Tri-Regional Interconnection `System`: areas, buses, branches,
loads, the thermal/renewable/hydro/storage fleet, and (optionally) the hourly
demand and variable-resource time series.
"""
function build_tri_regional_system(; data_dir::AbstractString = DATA_DIR, with_time_series::Bool = true)
    buses_df = _read_csv(data_dir, "buses.csv")
    branches_df = _read_csv(data_dir, "branches.csv")
    gens_df = _read_csv(data_dir, "generators.csv")
    storage_df = _read_csv(data_dir, "storage.csv")

    sys = System(BASE_POWER_MVA)
    set_units_base_system!(sys, "NATURAL_UNITS")

    _add_areas!(sys, buses_df)
    bus_map = _add_buses!(sys, buses_df)
    _add_branches!(sys, branches_df, bus_map)
    loads = _add_loads!(sys, buses_df, bus_map)
    renewables = _add_generators!(sys, gens_df, bus_map)
    _add_storage!(sys, storage_df, bus_map)

    if with_time_series
        _attach_time_series!(sys, loads, renewables, gens_df)
    end
    @info "Built system with $(length(get_components(ACBus, sys))) buses and " *
          "$(length(get_components(Generator, sys))) generators"
    return sys
end

function _add_areas!(sys, buses_df)
    for zone in unique(buses_df.zone)
        add_component!(sys, Area(; name = zone))
    end
end

function _add_buses!(sys, buses_df)
    bus_map = Dict{String,ACBus}()
    for row in eachrow(buses_df)
        bustype = row.bustype == "REF" ? ACBusTypes.REF :
                  row.bustype == "PV" ? ACBusTypes.PV : ACBusTypes.PQ
        bus = ACBus(;
            number = parse(Int, lpad(string(hash(row.bus_id) % 1000), 3, "0")),
            name = row.bus_id,
            available = true,
            bustype = bustype,
            angle = 0.0,
            magnitude = 1.0,
            voltage_limits = (min = 0.95, max = 1.05),
            base_voltage = Float64(row.base_kv),
            area = get_component(Area, sys, row.zone),
        )
        add_component!(sys, bus)
        bus_map[row.bus_id] = bus
    end
    return bus_map
end

function _add_branches!(sys, branches_df, bus_map)
    for row in eachrow(branches_df)
        from = bus_map[row.from_bus]
        to = bus_map[row.to_bus]
        line = Line(;
            name = row.branch_id,
            available = true,
            active_power_flow = 0.0,
            reactive_power_flow = 0.0,
            arc = Arc(; from = from, to = to),
            r = Float64(row.r_pu),
            x = Float64(row.x_pu),
            b = (from = 0.0, to = 0.0),
            rating = Float64(row.rating_mw) / BASE_POWER_MVA,
            angle_limits = (min = -1.0472, max = 1.0472),  # ±60°
        )
        add_component!(sys, line)
    end
end

function _add_loads!(sys, buses_df, bus_map)
    loads = PowerLoad[]
    for row in eachrow(buses_df)
        peak_mw = row.load_share * ZONE_PEAK_MW[row.zone]
        peak_mw <= 0 && continue
        load = PowerLoad(;
            name = "load_$(row.bus_id)",
            available = true,
            bus = bus_map[row.bus_id],
            active_power = 0.0,
            reactive_power = 0.0,
            base_power = BASE_POWER_MVA,
            max_active_power = peak_mw / BASE_POWER_MVA,
            max_reactive_power = 0.0,
        )
        add_component!(sys, load)
        push!(loads, load)
    end
    return loads
end

function _add_generators!(sys, gens_df, bus_map)
    renewables = RenewableDispatch[]
    for row in eachrow(gens_df)
        tech = row.tech
        if tech in ("nuclear", "coal", "gas_cc", "gas_ct")
            _add_thermal!(sys, row, bus_map)
        elseif tech == "hydro"
            _add_hydro!(sys, row, bus_map)
        else
            push!(renewables, _add_renewable!(sys, row, bus_map))
        end
    end
    return renewables
end

function _add_thermal!(sys, row, bus_map)
    cap = Float64(row.capacity_mw)
    # Variable cost is the fuel curve: heat rate (MMBtu/MWh) × fuel price ($/MMBtu).
    fuel_curve = FuelCurve(;
        value_curve = LinearCurve(Float64(row.heat_rate)),
        fuel_cost = Float64(row.fuel_price),
    )
    op_cost = ThermalGenerationCost(;
        variable = fuel_curve,
        fixed = Float64(row.fom) * cap * 1000 / 8760,   # $/hr from $/kW-yr
        start_up = row.tech == "gas_ct" ? 2_000.0 : 15_000.0,
        shut_down = 1_000.0,
    )
    gen = ThermalStandard(;
        name = row.gen_id,
        available = true,
        status = row.must_run == 1,
        bus = bus_map[row.bus],
        active_power = row.must_run == 1 ? Float64(row.min_mw) / cap : 0.0,
        reactive_power = 0.0,
        rating = 1.05,
        active_power_limits = (min = Float64(row.min_mw) / cap, max = 1.0),
        reactive_power_limits = (min = -0.3, max = 0.3),
        ramp_limits = (up = 0.4, down = 0.4),
        operation_cost = op_cost,
        base_power = cap,
        time_limits = (up = 4.0, down = 4.0),
        must_run = row.must_run == 1,
        prime_mover_type = PRIME_MOVER[row.tech],
        fuel = THERMAL_FUEL[row.tech],
    )
    add_component!(sys, gen)
end

function _add_hydro!(sys, row, bus_map)
    cap = Float64(row.capacity_mw)
    gen = HydroDispatch(;
        name = row.gen_id,
        available = true,
        bus = bus_map[row.bus],
        active_power = 0.0,
        reactive_power = 0.0,
        rating = 1.0,
        prime_mover_type = PrimeMovers.HY,
        active_power_limits = (min = 0.0, max = 1.0),
        reactive_power_limits = (min = -0.3, max = 0.3),
        ramp_limits = (up = 1.0, down = 1.0),
        time_limits = (up = 0.0, down = 0.0),
        base_power = cap,
        operation_cost = HydroGenerationCost(CostCurve(LinearCurve(1.0)), 0.0),
    )
    add_component!(sys, gen)
end

function _add_renewable!(sys, row, bus_map)
    cap = Float64(row.capacity_mw)
    gen = RenewableDispatch(;
        name = row.gen_id,
        available = true,
        bus = bus_map[row.bus],
        active_power = 0.0,
        reactive_power = 0.0,
        rating = 1.0,
        prime_mover_type = PRIME_MOVER[row.tech],
        reactive_power_limits = (min = 0.0, max = 0.0),
        power_factor = 1.0,
        operation_cost = RenewableGenerationCost(CostCurve(LinearCurve(0.0))),
        base_power = cap,
    )
    add_component!(sys, gen)
    return gen
end

function _add_storage!(sys, storage_df, bus_map)
    for row in eachrow(storage_df)
        power = Float64(row.power_mw)
        energy = Float64(row.energy_mwh)
        storage = EnergyReservoirStorage(;
            name = row.stor_id,
            available = true,
            bus = bus_map[row.bus],
            prime_mover_type = PrimeMovers.BA,
            storage_technology_type = StorageTech.LIB,
            storage_capacity = energy / BASE_POWER_MVA,
            storage_level_limits = (min = 0.1, max = 1.0),
            initial_storage_capacity_level = 0.5,
            rating = power / BASE_POWER_MVA,
            active_power = 0.0,
            input_active_power_limits = (min = 0.0, max = power / BASE_POWER_MVA),
            output_active_power_limits = (min = 0.0, max = power / BASE_POWER_MVA),
            efficiency = (in = sqrt(Float64(row.efficiency)), out = sqrt(Float64(row.efficiency))),
            reactive_power = 0.0,
            reactive_power_limits = (min = -0.3, max = 0.3),
            base_power = BASE_POWER_MVA,
        )
        add_component!(sys, storage)
    end
end

# --------------------------------------------------------------------------- #
# Time series
# --------------------------------------------------------------------------- #
function _attach_time_series!(sys, loads, renewables, gens_df)
    timestamps = range(SIM_START; step = Hour(1), length = HORIZON_HOURS)
    load_shape = _load_profile()
    for load in loads
        ts = TimeSeries.TimeArray(collect(timestamps), load_shape)
        add_time_series!(sys, load,
            SingleTimeSeries(; name = "max_active_power", data = ts,
                scaling_factor_multiplier = get_max_active_power))
    end
    for gen in renewables
        zone = get_name(get_area(get_bus(gen)))
        profile = _renewable_profile(get_prime_mover_type(gen), zone)
        ts = TimeSeries.TimeArray(collect(timestamps), profile)
        add_time_series!(sys, gen,
            SingleTimeSeries(; name = "max_active_power", data = ts,
                scaling_factor_multiplier = get_max_active_power))
    end
    transform_single_time_series!(sys, Hour(24), Hour(24))
    return sys
end

"Deterministic double-peak daily demand shape, scaled to [0, 1] of peak."
function _load_profile()
    daily = [0.58, 0.54, 0.52, 0.51, 0.53, 0.60, 0.70, 0.82, 0.88, 0.86, 0.84, 0.85,
             0.86, 0.85, 0.84, 0.85, 0.89, 0.96, 1.00, 0.99, 0.93, 0.84, 0.73, 0.64]
    out = Vector{Float64}(undef, HORIZON_HOURS)
    for h in 0:(HORIZON_HOURS - 1)
        month = _month_of_hour(h)
        seasonal = month in (6, 7, 8) ? 1.0 : month in (12, 1, 2) ? 0.94 : 0.88
        out[h + 1] = daily[(h % 24) + 1] * seasonal
    end
    return out
end

"Deterministic availability profile in [0, 1] for a renewable prime mover."
function _renewable_profile(pm, zone)
    out = Vector{Float64}(undef, HORIZON_HOURS)
    cf = pm == PrimeMovers.PVe ? 0.24 : (zone == "Coast" ? 0.43 : 0.36)
    for h in 0:(HORIZON_HOURS - 1)
        hod = h % 24
        if pm == PrimeMovers.PVe
            bell = max(0.0, 1.0 - ((hod - 12.5) / 6.0)^2)
            out[h + 1] = clamp(bell, 0.0, 1.0)
        else  # wind — smooth deterministic variation around the capacity factor
            base = 0.5 + 0.35 * sin(2π * h / 73 + 1.3) + 0.15 * sin(2π * h / 311)
            out[h + 1] = clamp(base, 0.02, 1.0)
        end
    end
    # rescale to hit the target capacity factor
    out .*= cf / (sum(out) / length(out))
    return clamp.(out, 0.0, 1.0)
end

_month_of_hour(h) = begin
    lengths = (31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)
    day = (h ÷ 24) % 365
    acc = 0
    m = 1
    for (i, len) in enumerate(lengths)
        acc += len
        if day < acc
            m = i
            break
        end
    end
    m
end
