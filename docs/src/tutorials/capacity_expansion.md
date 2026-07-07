```@meta
CurrentModule = SiennaScope
```

# Tutorial: Capacity Expansion

The capacity-expansion study is the investment-planning analogue of the
operations simulation. It is a **multi-period linear program** built directly in
[JuMP](https://jump.dev/) on top of the Sienna `System`, and it co-optimizes
**what to build** with **how it operates** across six planning periods from 2026
to 2046 — under a CO₂ cap that ratchets to zero and a firm-capacity reserve
margin.

This is the **Net-Zero by 2045** scenario.

## 1. Run it

```julia
using SiennaScope

sys = build_tri_regional_system()
plan = run_capacity_expansion(sys)
```

[`run_capacity_expansion`](@ref) reads the same `generators.csv` (existing fleet)
and `candidates.csv` (build options) as the Python pipeline, formulates the LP,
solves it with HiGHS, and returns an `ExpansionResults`.

## 2. Planning assumptions

These constants live at the top of `expansion/capacity_expansion.jl` and are kept
in sync with the pipeline's `config.py`:

| Constant | Value | Meaning |
|----------|-------|---------|
| `EXP_PERIODS` | `[2026, 2030, 2034, 2038, 2042, 2046]` | Planning snapshots (4-year steps). |
| `EXP_GROWTH` | `0.018` | Annual demand growth (1.8 %/yr). |
| `EXP_DISCOUNT` | `0.06` | Discount rate for the NPV objective. |
| `EXP_RESERVE` | `0.15` | Planning reserve margin (firm capacity ≥ 115 % of peak). |
| `EXP_CO2_CAP_FRAC` | `[1.00, 0.72, 0.50, 0.30, 0.12, 0.0]` | CO₂ cap as a fraction of the 2026 baseline. |
| `COAL_RETIRE_YEAR` | `2034` | Coal is removed from the firm/available fleet. |
| `REP_DAY_WEIGHTS` | `[110, 80, 95, 80]` | Annual weights of the four representative days. |

Each period's operations are represented by **four representative days**
(summer / winter / spring-low / fall-mid) of 24 hours, weighted to a full year.

## 3. Decision variables

```julia
@variable(m, build[cand_techs, 1:np] >= 0)    # capacity added per tech per period
@variable(m, th[1:np, 1:nd, 1:T] >= 0)        # existing dispatchable thermal
@variable(m, newgas[1:np, 1:nd, 1:T] >= 0)    # new combined-cycle gas dispatch
@variable(m, vredisp[vre, 1:np, 1:nd, 1:T] >= 0)  # new VRE dispatch by tech
@variable(m, exvre[1:np, 1:nd, 1:T] >= 0)     # existing renewables (aggregate)
@variable(m, charge[1:np, 1:nd, 1:T] >= 0)    # storage charge
@variable(m, discharge[1:np, 1:nd, 1:T] >= 0) # storage discharge
@variable(m, unserved[1:np, 1:nd, 1:T] >= 0)  # load-shed slack
@variable(m, emis_slack[1:np] >= 0)           # CO₂-cap relaxation slack
```

The candidate technologies (`cand_techs`) come straight from `candidates.csv`:
utility solar PV, onshore wind, offshore wind, combined-cycle gas, and 4-hour and
8-hour batteries. Cumulative built capacity is the running sum
`cum(t, p) = Σ_{q ≤ p} build[t, q]`.

## 4. Constraints

For every period `p`, representative day `d`, and hour `t`:

**Power balance** (single-region energy balance with a load-shed slack):

```math
\text{th} + \text{newgas} + \text{exvre} + \textstyle\sum_v \text{vredisp}_v
  + \text{discharge} - \text{charge} + \text{unserved} = \text{load}_{p,d,t}
```

**Resource availability** — each fleet is capped by its (cumulative built)
capacity times the hourly availability profile:

```math
\text{newgas} \le \mathrm{cum}(\text{gas\_cc}, p), \qquad
\text{vredisp}_v \le \pi^{v}_{d,t}\,\mathrm{cum}(v, p), \qquad
\text{exvre} \le V^{0}\,\rho_{d,t}
```

**Existing thermal** is bounded by the surviving dispatchable fleet — coal drops
out from `COAL_RETIRE_YEAR` onward:

```math
\text{th}_{p,d,t} \le \text{thermal}^0 - \mathbb{1}[\,p \ge 2034\,]\cdot \text{coal}^0
```

**Storage energy neutrality** — each representative day cycles to a net-zero
state of charge:

```math
\textstyle\sum_t \text{charge}_{p,d,t} = \sum_t \text{discharge}_{p,d,t}
```

**Planning reserve margin** — firm capacity (existing + capacity-credited new
builds, less retired coal) must cover peak load plus the reserve:

```math
\text{firm}_p \;\ge\; \text{peak}_p \cdot (1 + 0.15)
```

**CO₂ cap** — weighted annual emissions from existing thermal and new gas must
sit below the declining cap, with a penalized slack:

```math
\sum_{d,t} w_d \left( \text{th}\cdot \bar e_{\text{th}}
  + \text{newgas}\cdot e_{\text{gas}} \right) - \text{emis\_slack}_p
  \;\le\; \phi_p \cdot \text{baseline}
```

where ``\phi_p`` is `EXP_CO2_CAP_FRAC[p]`, falling `1.00 → 0` by 2046.

## 5. Objective

Minimize the discounted **net present value** of investment + operations +
penalties:

```math
\min \; \sum_p \delta_p \, d_p \Big[
  \underbrace{\sum_t f_t\, \mathrm{cum}(t,p)}_{\text{annualized capex + FOM}}
  + \underbrace{\sum_{d,t} w_d\,(c_{\text{th}}\text{th} + c_{\text{gas}}\text{newgas})}_{\text{operating cost}}
  + \underbrace{6000\,\text{emis\_slack}_p + 9000\!\sum_{d,t}\text{unserved}}_{\text{penalties}}
\Big]
```

- ``\delta_p`` is the discount factor ``1/(1+0.06)^{(\text{year}-2026)}``.
- Fixed cost ``f_t`` combines the candidate's capex (annualized by a capital
  recovery factor over its lifetime) with its fixed O&M, from `candidates.csv`.
- The large slack penalties (\$6,000/t for CO₂ overage, \$9,000/MWh for unserved
  energy) keep the cap and the balance effectively hard while preserving
  feasibility.

## 6. Reading `ExpansionResults`

```julia
plan.periods            # [2026, 2030, 2034, 2038, 2042, 2046]
plan.capacity_mw        # Dict tech => Vector{MW} per period (the build-out path)
plan.new_builds_mw      # Dict tech => Vector{MW} added in each period
plan.emissions_mt       # Vector{MtCO₂} realized per period
plan.emissions_cap_mt   # Vector{MtCO₂} cap per period
plan.investment_busd    # Vector{$B} capital deployed per period
plan.objective_busd     # scalar NPV of the whole plan ($B)
```

The `ExpansionResults` fields are:

| Field | Type | Description |
|-------|------|-------------|
| `periods` | `Vector{Int}` | Planning years. |
| `capacity_mw` | `Dict{String,Vector{Float64}}` | Installed MW by technology per period. |
| `new_builds_mw` | `Dict{String,Vector{Float64}}` | New MW added per period (candidates only). |
| `emissions_mt` | `Vector{Float64}` | Realized CO₂ (MtCO₂) per period. |
| `emissions_cap_mt` | `Vector{Float64}` | CO₂ cap (MtCO₂) per period. |
| `investment_busd` | `Vector{Float64}` | Capital deployed ($B) per period. |
| `objective_busd` | `Float64` | NPV of the full plan ($B). |

## The Net-Zero by 2045 result

Solving the plan yields the headline storyline:

- **\$19.1 B NPV** for the whole 2026→2046 build-out.
- **Coal retires in 2034**, exactly when the cap tightens to 50 % of baseline.
- Emissions fall from **9.2 MtCO₂ → 0** as the cap ratchets to zero, with solar,
  wind, offshore wind and storage backfilling firm capacity and energy.

```julia
plan.objective_busd                 # ≈ 19.1
plan.emissions_mt[1], plan.emissions_mt[end]   # ≈ 9.2, ≈ 0.0
plan.capacity_mw["coal"]            # nonzero in 2026/2030, zero from 2034
```

## What you learned

- How a multi-period investment LP couples build decisions with
  representative-day operations.
- The role of the reserve-margin and CO₂-cap constraints in forcing the
  transition.
- How the discounted objective trades capex against operating cost and penalties.

Continue to the [Power Flow tutorial](power_flow.md) to see where the grid
itself becomes the binding constraint.
