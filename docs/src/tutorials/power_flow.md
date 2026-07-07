```@meta
CurrentModule = SiennaScope
```

# Tutorial: Network Power Flow

The first two studies treat the grid as a copper plate. This study puts the
**transmission network back in**. Using
[PowerFlows.jl](https://github.com/NREL-Sienna/PowerFlows.jl) and
[PowerNetworkMatrices.jl](https://github.com/NREL-Sienna/PowerNetworkMatrices.jl),
it solves the DC and AC power flow for an operating snapshot, computes the
**PTDF** matrix, and reports branch flows, line loadings, bus voltages and the
**congested interties** that drive locational price separation.

## 1. Run it

```julia
using SiennaScope

sys = build_tri_regional_system()
pf = run_power_flow(sys)
```

[`run_power_flow`](@ref) returns a `PowerFlowResults`. It runs both the DC and AC
solutions by default; pass `dc = false` or `ac = false` to skip either.

## 2. What it computes

```julia
function run_power_flow(sys::System; dc = true, ac = true)
    ptdf = PowerNetworkMatrices.PTDF(sys)            # sensitivity matrix

    if dc
        dc_result = solve_powerflow(DCPowerFlow(), sys)
        # → P_from_to per line, converted to MW and to % of rating
    end
    if ac
        ac_result = solve_powerflow(ACPowerFlow(), sys)
        # → bus voltage magnitudes (pu)
    end
    # …
end
```

- **PTDF** — the *Power Transfer Distribution Factor* matrix is the linear
  sensitivity of each branch's flow to an injection at each bus. It is the same
  object the locational pricing in [Formulations](../explanation/formulations.md)
  decomposes against.
- **DC flows** — `solve_powerflow(DCPowerFlow(), sys)` returns a `flow_results`
  table; each line's `P_from_to` is scaled by the system base power to MW, and
  divided by the branch `rating` to a loading percentage. Any branch at **≥ 98.5 %**
  loading is recorded as **congested**.
- **AC voltages** — `solve_powerflow(ACPowerFlow(), sys)` returns `bus_results`
  whose `Vm` column gives per-bus voltage magnitudes in per-unit.

## 3. Reading `PowerFlowResults`

```julia
pf.branch_flow_mw     # Dict branch => signed flow (MW)
pf.branch_loading_pct # Dict branch => loading (% of rating)
pf.bus_voltage_pu     # Dict bus_number => |V| (pu)
pf.ptdf               # the PTDF matrix
pf.congested          # Vector of branch names at ≥ 98.5 % loading
```

The `PowerFlowResults` fields are:

| Field | Type | Description |
|-------|------|-------------|
| `branch_flow_mw` | `Dict{String,Float64}` | Signed active-power flow per branch (MW). |
| `branch_loading_pct` | `Dict{String,Float64}` | Loading as a percent of branch rating. |
| `bus_voltage_pu` | `Dict{String,Float64}` | AC voltage magnitude per bus (pu). |
| `ptdf` | `PTDF` | The PTDF sensitivity matrix. |
| `congested` | `Vector{String}` | Branches loaded ≥ 98.5 %. |

## 4. Find the bottlenecks

[`SiennaScope.line_utilization`](@ref) screens for the most-loaded branches,
sorted worst-first:

```julia
SiennaScope.line_utilization(pf; threshold = 90.0)
# → [("TIE_C_D", 100.0), ("TIE_H_C", 98.7), …]
```

The three **interties** — `TIE_C_D` (Cape–Mesa), `TIE_D_H` (Basin–Summit) and
`TIE_H_C` (Pass–Bayfront) — are the lowest-rated branches (820/760/720 MW) and
are the first to bind when the Desert and Highlands export to the Coast.

## 5. Custom injection studies with the PTDF

To explore *what-if* injection patterns directly, multiply a vector of nodal net
injections (MW) through the PTDF with [`SiennaScope.ptdf_branch_flows`](@ref):

```julia
# net injection (generation − load) at each bus, in bus order:
injections = [ … ]                       # length = number of buses
flows = SiennaScope.ptdf_branch_flows(sys, injections)   # branch flows (MW)
```

This is the linear DC approximation ``f = \text{PTDF}^\top \cdot p`` — fast enough
to sweep thousands of dispatch points without re-solving a full power flow.

## 6. Locational prices and congestion

In the network-constrained DC-OPF snapshots (produced by the pipeline and shown
in the studio), the **locational marginal price** at each bus decomposes into an
energy component plus a congestion component:

```math
\text{LMP}_b = \lambda^{\text{energy}} \;-\; \sum_{\ell \in \text{binding}} \mu_\ell \, \text{PTDF}_{\ell, b}
```

When a branch binds (``\mu_\ell > 0``), buses on the import side price *up* and
buses on the export side price *down*. In the reference snapshot this is exactly
what separates the **Highlands at ~\$35.69/MWh** (cheap, export-constrained) from
the **Coast at ~\$69.38/MWh** (expensive, import-constrained), with **2 of 17
branches binding at peak**.

See [Formulations](../explanation/formulations.md) for the full LMP
decomposition.

## What you learned

- How to solve DC and AC power flow on a Sienna `System`.
- What the PTDF matrix is and how to use it for fast injection studies.
- How to read branch flows/loadings and identify congested interties.
- How binding branches drive locational price separation.

Return to the [overview](../index.md), or dig into the math in
[Formulations](../explanation/formulations.md).
