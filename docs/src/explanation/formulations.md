```@meta
CurrentModule = SiennaScope
```

# Explanation: Formulations

This page sets out the mathematics behind the three studies: the
unit-commitment and economic-dispatch problems, the DC-OPF/PTDF locational-price
decomposition, and the multi-period capacity-expansion LP. It explains *what the
optimizers actually solve* and how that maps onto the code.

Throughout, ``g`` indexes generators, ``b`` buses, ``\ell`` branches, ``t`` time
periods, and (for expansion) ``p`` planning periods and ``d`` representative days.

## 1. Economic dispatch

Economic dispatch is the inner problem of operations: with commitment fixed, find
the least-cost generation that meets demand. On the copper-plate network
(`CopperPlatePowerModel`) the problem is

```math
\begin{aligned}
\min_{p_{g,t}} \quad & \sum_{g,t} c_g\,p_{g,t} \\
\text{s.t.}\quad
& \sum_g p_{g,t} + \text{shed}_t = D_t && \forall t \quad (\lambda_t) \\
& \underline{P}_g \le p_{g,t} \le \overline{P}_g && \forall g,t \\
& p_{g,t} - p_{g,t-1} \le R^{\uparrow}_g,\;\; p_{g,t-1} - p_{g,t} \le R^{\downarrow}_g && \forall g,t \\
& p_{g,t} \le A_{g,t}\,\overline{P}_g && \forall g \in \text{VRE},\,t \\
& \text{storage SOC dynamics, charge/discharge limits} && \forall t
\end{aligned}
```

The dual ``\lambda_t`` of the energy balance is the **system marginal price** —
the cost of serving one more MW at time ``t``. The marginal cost ``c_g`` of a
thermal unit is its heat rate × fuel price plus variable O&M, exactly as
assembled from `generators.csv` into the `FuelCurve`/`ThermalGenerationCost`
during system build. Variable renewables have ``c_g = 0`` and are limited by their
availability ``A_{g,t}``; hydro is run-of-river at near-zero cost.

In code this is `template_economic_dispatch` with `ThermalStandardDispatch`
(commitment supplied from upstream) or `ThermalBasicDispatch` for the standalone
[`run_economic_dispatch`](@ref).

## 2. Unit commitment

Unit commitment is the outer problem: it additionally decides each thermal unit's
**binary on/off status** ``u_{g,t}`` (with start-up ``v_{g,t}`` and shut-down
``w_{g,t}``), respecting start-up/shut-down costs and minimum up/down times. It is
a mixed-integer program:

```math
\begin{aligned}
\min_{p,u,v,w} \quad & \sum_{g,t}\Big( c_g\,p_{g,t} + C^{\text{su}}_g v_{g,t} + C^{\text{sd}}_g w_{g,t} \Big) \\
\text{s.t.}\quad
& \sum_g p_{g,t} + \text{shed}_t = D_t && \forall t \\
& u_{g,t}\,\underline{P}_g \le p_{g,t} \le u_{g,t}\,\overline{P}_g && \forall g,t \\
& u_{g,t} - u_{g,t-1} = v_{g,t} - w_{g,t} && \forall g,t \\
& \text{minimum up/down time constraints} && \forall g,t \\
& u_{g,t} \in \{0,1\} && \forall g,t
\end{aligned}
```

This is `template_unit_commitment` with `ThermalStandardUnitCommitment`. The
coupling term ``u_{g,t}\,\underline{P}_g \le p_{g,t} \le u_{g,t}\,\overline{P}_g``
is what the next section feeds forward.

### Coupling UC → ED: the SemiContinuousFeedforward

SiennaScope solves the day-ahead UC, then fixes its commitment in the
real-time ED via a `SemiContinuousFeedforward`. The realized binary
``\hat u_{g,t}`` from UC enters ED as a parameter that re-imposes the
semi-continuous bound:

```math
\hat u_{g,t}\,\underline{P}_g \;\le\; p^{\text{ED}}_{g,t} \;\le\; \hat u_{g,t}\,\overline{P}_g.
```

A unit committed off (``\hat u = 0``) is held at zero; a committed unit dispatches
continuously between its limits. This is the canonical two-stage production-cost
model, and it keeps ED a pure LP — fast, and with meaningful marginal prices.

## 3. DC optimal power flow and the PTDF

The copper-plate model ignores transmission. The power-flow study reintroduces it
through the **DC approximation**, in which branch flows are a linear function of
nodal net injections via the **Power Transfer Distribution Factor** matrix:

```math
f_\ell = \sum_b \text{PTDF}_{\ell,b}\, p_b, \qquad f = \text{PTDF}^\top p,
```

where ``p_b`` is the net injection (generation − load) at bus ``b``. This is
exactly [`SiennaScope.ptdf_branch_flows`](@ref). The network-constrained DC-OPF
adds the thermal limits ``|f_\ell| \le \overline{F}_\ell`` to economic dispatch:

```math
\begin{aligned}
\min_{p_{g}} \quad & \sum_g c_g\,p_g \\
\text{s.t.}\quad
& \sum_g p_g = \sum_b D_b && (\lambda) \\
& -\overline{F}_\ell \le \sum_b \text{PTDF}_{\ell,b}\,p_b \le \overline{F}_\ell && \forall \ell \quad (\mu^-_\ell,\,\mu^+_\ell)
\end{aligned}
```

### LMP decomposition: energy + congestion

The locational marginal price at bus ``b`` is the dual of that bus's balance.
Using the PTDF, it decomposes into an **energy** term shared by all buses and a
**congestion** term that depends on which branches bind:

```math
\boxed{\;\text{LMP}_b \;=\; \underbrace{\lambda}_{\text{energy}}
  \;-\; \underbrace{\sum_{\ell} \mu_\ell\,\text{PTDF}_{\ell,b}}_{\text{congestion}}\;}
```

where ``\mu_\ell = \mu^+_\ell - \mu^-_\ell`` is nonzero only for **binding**
branches. With no congestion every bus prices at the single energy value
``\lambda``. When an intertie saturates, buses on the import side price *up* and
buses on the export side price *down* — the mechanism behind the reference
snapshot's **Highlands ~\$35.69/MWh vs. Coast ~\$69.38/MWh** separation, with
**2 of 17 branches binding at peak**. The companion **AC power flow**
(`ACPowerFlow`) additionally returns bus voltage magnitudes for a voltage check.

## 4. Multi-period capacity expansion

The expansion study is a deterministic **linear program** that co-optimizes
investment with representative-day operations across planning periods
``p \in \{2026, 2030, 2034, 2038, 2042, 2046\}``. Let ``x_{t,p} \ge 0`` be the
capacity of candidate technology ``t`` built in period ``p``, with cumulative
capacity ``X_{t,p} = \sum_{q \le p} x_{t,q}``.

**Objective — discounted NPV of investment + operations + penalties:**

```math
\min \; \sum_p \delta_p\, d_p \left[
  \sum_t f_t\, X_{t,p}
  + \sum_{d,t} w_d\big(c_{\text{th}}\,\text{th}_{p,d,t} + c_{\text{gas}}\,\text{newgas}_{p,d,t}\big)
  + \pi^{\text{co2}}\,s^{\text{co2}}_p + \pi^{\text{lol}}\!\sum_{d,t}\text{unserved}_{p,d,t}
\right]
```

- ``\delta_p = (1+0.06)^{-(\text{year}_p - 2026)}`` is the discount factor and
  ``d_p`` the period duration weight.
- ``f_t`` is the annualized fixed cost: capex × capital-recovery factor
  ``\text{CRF}(r, L) = \tfrac{r(1+r)^L}{(1+r)^L - 1}`` over the technology's
  lifetime ``L``, plus fixed O&M — all from `candidates.csv`.
- ``\pi^{\text{co2}} = \$6{,}000/\text{t}`` and ``\pi^{\text{lol}} = \$9{,}000/\text{MWh}``
  are slack penalties that keep the cap and energy balance effectively hard while
  preserving feasibility.

**Subject to**, for every period ``p``, representative day ``d`` and hour ``t``:

```math
\begin{aligned}
& \text{th} + \text{newgas} + \text{exvre} + \textstyle\sum_v \text{vredisp}_v
  + \text{discharge} - \text{charge} + \text{unserved} = L_{p,d,t}
  && \text{(power balance)} \\[2pt]
& \text{th}_{p,d,t} \le \Theta^0 - \mathbb{1}[\text{year}_p \ge 2034]\,\text{coal}^0
  && \text{(surviving thermal)} \\
& \text{newgas}_{p,d,t} \le X_{\text{gas},p}, \quad
  \text{vredisp}_{v,p,d,t} \le \pi^v_{d,t}\,X_{v,p}
  && \text{(build-limited dispatch)} \\
& \textstyle\sum_t \text{charge}_{p,d,t} = \sum_t \text{discharge}_{p,d,t}
  && \text{(daily storage neutrality)} \\
& \textstyle\sum_t \text{cc}_t\, X_{t,p} + \text{firm}^0_p \ge (1 + 0.15)\,\text{peak}_p
  && \text{(reserve margin)} \\
& \textstyle\sum_{d,t} w_d\big(\bar e_{\text{th}}\,\text{th} + e_{\text{gas}}\,\text{newgas}\big)
  - s^{\text{co2}}_p \le \phi_p\,E^{\text{base}}
  && \text{(CO}_2\text{ cap)}
\end{aligned}
```

The CO₂ cap fraction ``\phi_p`` follows `EXP_CO2_CAP_FRAC = [1.00, 0.72, 0.50,
0.30, 0.12, 0.0]`, so by 2046 fossil emissions must be fully offset. The reserve
margin credits each technology's firm contribution ``\text{cc}_t``
(capacity credit) against a peak that grows at 1.8 %/yr. Together these two
constraints drive the **Net-Zero by 2045** storyline: **coal retires in 2034**
when the cap reaches 50 % of baseline, solar/wind/offshore-wind/storage backfill
firm capacity and energy, and emissions fall **9.2 → 0 MtCO₂** at a **\$19.1 B**
NPV.

## From formulation to code

| Formulation | Implementation |
|-------------|----------------|
| Economic dispatch | `template_economic_dispatch` · `ThermalStandardDispatch` / `ThermalBasicDispatch` |
| Unit commitment | `template_unit_commitment` · `ThermalStandardUnitCommitment` |
| UC→ED coupling | `SemiContinuousFeedforward(OnVariable → ActivePowerVariable)` in [`run_production_cost`](@ref) |
| DC flows / PTDF | `PowerNetworkMatrices.PTDF`, `solve_powerflow(DCPowerFlow(), sys)`, [`SiennaScope.ptdf_branch_flows`](@ref) |
| AC voltages | `solve_powerflow(ACPowerFlow(), sys)` in [`run_power_flow`](@ref) |
| Expansion LP | JuMP model in [`run_capacity_expansion`](@ref) |

For the practical walk-throughs, see the
[Production-Cost](../tutorials/production_cost.md),
[Capacity Expansion](../tutorials/capacity_expansion.md) and
[Power Flow](../tutorials/power_flow.md) tutorials.
