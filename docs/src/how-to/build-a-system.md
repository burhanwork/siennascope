```@meta
CurrentModule = SiennaScope
```

# How-To: Build a System from the CSV Dataset

This guide shows exactly how the canonical CSV dataset in `data/raw/` maps onto
[PowerSystems.jl](https://github.com/NREL-Sienna/PowerSystems.jl) components, so
you can edit the network or fleet with confidence. The same files drive the
Python pipeline, so any change you make is reflected in both engines.

```julia
using SiennaScope
sys = build_tri_regional_system()                      # default: data/raw
sys = build_tri_regional_system(; data_dir = "path/to/csvs")
sys = build_tri_regional_system(; with_time_series = false)   # skip forecasts
```

[`build_tri_regional_system`](@ref) reads five files and adds components in
dependency order: areas → buses → branches → loads → generators → storage →
time series.

## The five files

| File | Drives | PowerSystems component |
|------|--------|------------------------|
| `buses.csv` | zones, buses, loads | `Area`, `ACBus`, `PowerLoad` |
| `branches.csv` | lines and interties | `Line` (with `Arc`) |
| `generators.csv` | thermal/renewable/hydro fleet | `ThermalStandard`, `RenewableDispatch`, `HydroDispatch` |
| `storage.csv` | battery fleets | `EnergyReservoirStorage` |
| `candidates.csv` | expansion build options | *(read only by [`run_capacity_expansion`](@ref))* |

The system base power is **100 MVA** (`BASE_POWER_MVA`); the model is built in
`NATURAL_UNITS`.

## `buses.csv` → `Area`, `ACBus`, `PowerLoad`

```
bus_id,name,zone,base_kv,bustype,load_share,x,y
C1,Harbor,Coast,230,REF,0.32,15,26
```

- Each unique `zone` becomes an `Area` (Coast, Desert, Highlands).
- Each row becomes an `ACBus` with `base_voltage = base_kv`, assigned to its
  zone's `Area`. `bustype` maps `REF → ACBusTypes.REF`, `PV → ACBusTypes.PV`,
  anything else `→ ACBusTypes.PQ`. Voltage limits are set to `(0.95, 1.05)` pu.
- A `PowerLoad` is added at each bus with a peak of
  `load_share × ZONE_PEAK_MW[zone]`, where the zonal peaks are
  **Coast 3700 MW, Desert 1600 MW, Highlands 1200 MW**. The `load_share` values
  in a zone sum to 1.0, so they partition that zone's peak across its buses.
- `x`/`y` are studio layout coordinates and do not affect the physics.

!!! note "Bus numbers"
    Sienna requires integer bus numbers; the builder derives a stable 3-digit
    number from a hash of `bus_id`, while keeping `bus_id` as the component name.

## `branches.csv` → `Line`

```
branch_id,name,from_bus,to_bus,r_pu,x_pu,rating_mw,kind
L_C1_C2,Harbor-Marina,C1,C2,0.006,0.042,1400,line
TIE_C_D,Cape-Mesa Intertie,C4,D1,0.012,0.092,820,tie
```

Each row becomes a `Line` connecting an `Arc(from, to)` resolved through the bus
map, with series resistance `r = r_pu`, reactance `x = x_pu`, thermal `rating =
rating_mw / 100` (pu), and angle limits of ±60°. The `kind` column distinguishes
internal **lines** (14) from the three zonal **interties** (`TIE_*`), which carry
the lowest ratings and are the first to congest.

## `generators.csv` → thermal / renewable / hydro

```
gen_id,name,bus,zone,tech,fuel,prime_mover,capacity_mw,min_mw,heat_rate,fuel_price,vom,fom,co2_tons_per_mwh,capacity_credit,must_run
NUC1,Harbor Point Nuclear,C1,Coast,nuclear,uranium,ST,1250,900,10.40,0.72,2.30,118.0,0.000,0.95,1
```

The `tech` column routes each row to one of three component types:

| `tech` | Component | Notes |
|--------|-----------|-------|
| `nuclear`, `coal`, `gas_cc`, `gas_ct` | `ThermalStandard` | Full thermal model (see below). |
| `hydro` | `HydroDispatch` | Run-of-river, near-zero marginal cost. |
| `solar_pv`, `wind_onshore`, `wind_offshore` | `RenewableDispatch` | Zero-cost, time-series limited. |

For **thermal** units the builder constructs the operating cost from the dataset:

- A `FuelCurve` whose value curve is the linear `heat_rate` (MMBtu/MWh) priced at
  `fuel_price` ($/MMBtu) — i.e. variable cost is heat rate × fuel price (+ `vom`).
- `ThermalGenerationCost` with fixed O&M derived from `fom` ($/kW-yr → $/hr),
  start-up cost (\$2,000 for `gas_ct`, \$15,000 otherwise) and \$1,000 shut-down.
- `active_power_limits = (min = min_mw/capacity_mw, max = 1.0)` in per-unit of the
  unit's `base_power = capacity_mw`, plus ramp limits, 4-hour up/down times, and
  the `must_run` flag.
- `prime_mover_type` and `fuel` come from the `PRIME_MOVER`/`THERMAL_FUEL` maps
  (e.g. `gas_cc → CC/NATURAL_GAS`, `coal → ST/COAL`).

**Renewable** units are added as zero-cost `RenewableDispatch` (their energy is
capped by an availability time series), and **hydro** as `HydroDispatch` with a
nominal cost curve.

## `storage.csv` → `EnergyReservoirStorage`

```
stor_id,name,bus,zone,power_mw,energy_mwh,efficiency,capacity_credit
BAT_C1,Harbor Storage,C1,Coast,150,600,0.88,0.95
```

Each row becomes an `EnergyReservoirStorage` (`PrimeMovers.BA`,
`StorageTech.LIB`) with `storage_capacity = energy_mwh/100` (pu),
`rating`/charge/discharge limits from `power_mw/100`, state-of-charge limits
`(0.1, 1.0)` starting at 0.5, and a round-trip efficiency split symmetrically as
`√efficiency` on each of charge and discharge.

## Time series

When `with_time_series = true` (the default), the builder attaches an
**8,760-hour** `SingleTimeSeries` named `"max_active_power"` to every load and
renewable, then calls `transform_single_time_series!(sys, Hour(24), Hour(24))` to
produce the rolling 24-hour deterministic forecasts the UC stage consumes.

- **Demand** uses a deterministic double-peak daily shape with seasonal scaling
  (summer 1.0, winter 0.94, shoulder 0.88).
- **Solar** uses a midday bell; **wind** uses a smooth deterministic variation
  rescaled to a target capacity factor (Coast wind 0.43, inland 0.36, solar 0.24).

These profiles are deterministic by design so the Julia and Python engines
produce comparable results.

## Verify the build

```julia
using PowerSystems
sys = build_tri_regional_system()

length(get_components(ACBus, sys))        # 12
length(get_components(Line, sys))         # 17
length(get_components(Generator, sys))    # 27 (thermal + renewable + hydro)
length(get_components(EnergyReservoirStorage, sys))   # 3
get_base_power(sys)                        # 100.0
```

## Editing the dataset

To change the network or fleet, edit the CSVs in `data/raw/` and rebuild — no
code changes required:

- **Add a bus:** append a row to `buses.csv` (give it a `zone` and `load_share`).
- **Add a line/intertie:** append to `branches.csv` with valid `from_bus`/`to_bus`.
- **Add a generator:** append to `generators.csv` with a recognized `tech`.
- **Add storage:** append to `storage.csv`.
- **Add a build option:** append to `candidates.csv` for the expansion study.

After editing, regenerate the analytics as described in
[Regenerate Results](regenerate-results.md).
