```@meta
CurrentModule = SiennaScope
```

# API Reference

Complete reference for the public `SiennaScope` API. Exported names are available
directly after `using SiennaScope`; the remaining functions are accessed as
`SiennaScope.<name>`.

```@index
Pages = ["api.md"]
```

## Module

```@docs
SiennaScope
```

## Orchestration

The top-level entry point that builds the system and runs all three studies.

```@docs
run_study
```

### Default solvers

```@docs
SiennaScope.default_milp_solver
SiennaScope.default_lp_solver
```

## Building the system

```@docs
build_tri_regional_system
```

## Production-cost operations

```@docs
run_production_cost
SiennaScope.template_unit_commitment
SiennaScope.template_economic_dispatch
SiennaScope.run_economic_dispatch
```

## Capacity expansion

```@docs
run_capacity_expansion
```

### `ExpansionResults`

`run_capacity_expansion` returns a `SiennaScope.ExpansionResults` with the
following fields:

| Field | Type | Description |
|-------|------|-------------|
| `periods` | `Vector{Int}` | Planning years `[2026, 2030, 2034, 2038, 2042, 2046]`. |
| `capacity_mw` | `Dict{String,Vector{Float64}}` | Installed capacity (MW) by technology, per period. |
| `new_builds_mw` | `Dict{String,Vector{Float64}}` | New capacity (MW) added per period, per candidate technology. |
| `emissions_mt` | `Vector{Float64}` | Realized CO₂ (MtCO₂) per period. |
| `emissions_cap_mt` | `Vector{Float64}` | CO₂ cap (MtCO₂) per period. |
| `investment_busd` | `Vector{Float64}` | Capital deployed ($B) per period. |
| `objective_busd` | `Float64` | Net present value of the full plan ($B). |

## Network power flow

```@docs
run_power_flow
SiennaScope.ptdf_branch_flows
SiennaScope.line_utilization
```

### `PowerFlowResults`

`run_power_flow` returns a `SiennaScope.PowerFlowResults` with the following
fields:

| Field | Type | Description |
|-------|------|-------------|
| `branch_flow_mw` | `Dict{String,Float64}` | Signed active-power flow per branch (MW). |
| `branch_loading_pct` | `Dict{String,Float64}` | Loading as a percent of branch rating. |
| `bus_voltage_pu` | `Dict{String,Float64}` | AC voltage magnitude per bus (pu). |
| `ptdf` | `PowerNetworkMatrices.PTDF` | The PTDF sensitivity matrix. |
| `congested` | `Vector{String}` | Names of branches loaded at ≥ 98.5 %. |

## Analytics and export

```@docs
SiennaScope.production_cost_metrics
SiennaScope.export_all
```

## Constants

| Name | Description |
|------|-------------|
| `SiennaScope.DATA_DIR` | Default location of the canonical CSV dataset (`../data/raw`). |
| `SiennaScope.RESULTS_DIR` | Default JSON output directory (`../results`). |
| `SiennaScope.BASE_POWER_MVA` | System base power, `100.0` MVA. |
| `SiennaScope.ZONE_PEAK_MW` | Zonal peak demand: Coast 3700, Desert 1600, Highlands 1200 MW. |
| `SiennaScope.EXP_PERIODS` | Capacity-expansion planning years. |
| `SiennaScope.EXP_CO2_CAP_FRAC` | CO₂ cap path as a fraction of the 2026 baseline. |
| `SiennaScope.FUEL_CO2` | Emission intensities (tCO₂/MWh) by thermal fuel. |
