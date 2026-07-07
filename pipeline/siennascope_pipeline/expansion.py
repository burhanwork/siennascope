"""Multi-period capacity-expansion (generation & storage planning) LP.

Investment decisions (new solar, wind, offshore wind, combined-cycle gas, and
4-/8-hour battery storage) are co-optimized with representative-day operations
across a sequence of planning periods, subject to:

* a load-balance constraint each operating hour (with priced unserved energy),
* a planning-reserve-margin (firm-capacity) constraint each period,
* a CO2 emissions cap that ratchets down to net-zero, and
* policy retirement of legacy coal.

The objective minimizes the discounted sum of annualized investment cost,
fixed O&M, and variable operating cost. This is the screening-level analogue of
a ``PowerSimulations.jl`` / JuMP investment formulation built on the same system.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.optimize import linprog
from scipy.sparse import coo_matrix

from . import config
from .system import PowerSystem
from .timeseries import Profiles

_THERMAL = {"nuclear", "coal", "gas_cc", "gas_ct"}
_T = 24
_EMIS_SLACK_PENALTY = 6000.0   # $/tCO2 — keeps the cap soft but expensive


@dataclass
class ExpansionResult:
    periods: list[int]
    capacity: dict[str, list[float]]         # tech -> capacity (MW) per period
    new_builds: dict[str, list[float]]       # tech -> MW added in each period
    generation: dict[str, list[float]]       # tech -> annual GWh per period
    emissions: list[float]                   # annual MtCO2 per period
    emissions_cap: list[float]               # MtCO2 cap per period
    annual_cost: list[float]                 # $B/yr per period
    investment: list[float]                  # $B new investment per period
    reserve_margin: list[float]              # achieved firm-capacity margin
    objective_busd: float                    # NPV objective ($B)


# --------------------------------------------------------------------------- #
# Representative-day construction
# --------------------------------------------------------------------------- #
def _pick_rep_days(profiles: Profiles) -> dict[str, int]:
    load = profiles.load_system
    month = profiles.month
    days = config.HOURS_PER_YEAR // _T
    day_load = load.reshape(days, _T).mean(axis=1)
    day_month = month.reshape(days, _T)[:, 0]

    peak_day = int(np.argmax(load) // _T)
    winter_mask = np.isin(day_month, config.WINTER_PEAK_MONTHS)
    winter_day = int(np.where(winter_mask)[0][np.argmax(day_load[winter_mask])])
    spring_mask = np.isin(day_month, (3, 4, 5))
    spring_day = int(np.where(spring_mask)[0][np.argmin(day_load[spring_mask])])
    fall_mask = np.isin(day_month, (9, 10, 11))
    fall_days = np.where(fall_mask)[0]
    fall_day = int(fall_days[np.argsort(day_load[fall_days])[len(fall_days) // 2]])
    return {
        "summer_peak": peak_day,
        "winter_peak": winter_day,
        "spring_low": spring_day,
        "fall_mid": fall_day,
    }


def _rep_profiles(profiles: Profiles) -> dict[str, dict]:
    """Per representative day: load + best-resource availability profiles."""
    rep = _pick_rep_days(profiles)
    out = {}
    for name, day in rep.items():
        sl = slice(day * _T, day * _T + _T)
        out[name] = {
            "load": profiles.load_system[sl].copy(),
            "solar_pv": profiles.solar["Desert"][sl].copy(),
            "wind_onshore": profiles.wind_onshore["Highlands"][sl].copy(),
            "wind_offshore": profiles.wind_offshore[sl].copy(),
        }
    return out


# --------------------------------------------------------------------------- #
# Existing-fleet aggregation
# --------------------------------------------------------------------------- #
def _aggregate_existing(system: PowerSystem) -> dict:
    gens = system.generators
    agg = {}
    for tech in _THERMAL:
        sub = gens[gens["tech"] == tech]
        cap = float(sub["capacity_mw"].sum())
        if cap == 0:
            continue
        w = sub["capacity_mw"]
        agg[tech] = {
            "cap": cap,
            "var_cost": float((sub["var_cost"] * w).sum() / cap),
            "co2": float((sub["co2_tons_per_mwh"] * w).sum() / cap),
            "cc": float((sub["capacity_credit"] * w).sum() / cap),
            "must_run": float(sub.loc[sub["must_run"] == 1, "min_mw"].sum()),
        }
    for tech in ("solar_pv", "wind_onshore", "wind_offshore"):
        sub = gens[gens["tech"] == tech]
        if len(sub):
            agg[tech] = {"cap": float(sub["capacity_mw"].sum()),
                         "cc": float((sub["capacity_credit"] * sub["capacity_mw"]).sum()
                                     / sub["capacity_mw"].sum())}
    hydro = gens[gens["tech"] == "hydro"]
    agg["hydro"] = {
        "cap": float(hydro["capacity_mw"].sum()),
        "cc": float((hydro["capacity_credit"] * hydro["capacity_mw"]).sum()
                    / hydro["capacity_mw"].sum()),
        "daily_energy": float(hydro["capacity_mw"].sum() * 24 * config.HYDRO_ANNUAL_CF),
    }
    stor = system.storage
    agg["battery"] = {
        "power": float(stor["power_mw"].sum()),
        "energy": float(stor["energy_mwh"].sum()),
        "eff": float(stor["efficiency"].mean()),
        "cc": float((stor["capacity_credit"] * stor["power_mw"]).sum() / stor["power_mw"].sum()),
    }
    return agg


def _crf(rate: float, life: int) -> float:
    return rate * (1 + rate) ** life / ((1 + rate) ** life - 1)


# --------------------------------------------------------------------------- #
# The expansion model
# --------------------------------------------------------------------------- #
class _Registry:
    """Allocates flat variable indices and tracks bounds + objective coeffs."""

    def __init__(self):
        self.n = 0
        self.lb, self.ub, self.cost = [], [], []

    def add(self, n=1, lo=0.0, hi=np.inf, cost=0.0):
        sl = slice(self.n, self.n + n)
        self.n += n
        self.lb += [lo] * n
        self.ub += [hi] * n
        self.cost += [cost] * n
        return sl


def run_expansion(system: PowerSystem, profiles: Profiles) -> ExpansionResult:
    scen = config.EXPANSION
    rep = _rep_profiles(profiles)
    existing = _aggregate_existing(system)
    candidates = system.candidates.set_index("tech")
    periods = list(scen.periods)
    rep_names = list(scen.rep_days)
    rep_w = dict(zip(scen.rep_days, scen.rep_day_weights))

    cand_techs = list(candidates.index)
    vre_cand = [t for t in cand_techs if t in ("solar_pv", "wind_onshore", "wind_offshore")]
    gas_cand = [t for t in cand_techs if t == "gas_cc"]
    stor_cand = [t for t in cand_techs if t.startswith("battery")]

    reg = _Registry()
    rows, cols, vals, b = [], [], [], []         # equalities
    urows, ucols, uvals, ub_ = [], [], [], []    # inequalities

    def eq(row_terms, rhs):
        r = len(b)
        for c, v in row_terms:
            rows.append(r); cols.append(c); vals.append(v)
        b.append(rhs)
        return r

    def ineq(row_terms, rhs):
        r = len(ub_)
        for c, v in row_terms:
            urows.append(r); ucols.append(c); uvals.append(v)
        ub_.append(rhs)
        return r

    # ---- investment variables ------------------------------------------ #
    # build[tech][p] = MW of new capacity added in period p (>= 0)
    build = {t: reg.add(len(periods)) for t in cand_techs}

    # discount + duration weights per period
    disc = [1.0 / (1 + scen.discount_rate) ** (yr - periods[0]) for yr in periods]
    dur = [4.0] * len(periods)

    # annualized fixed cost per MW for each candidate ($/MW-yr)
    fixed_cost = {}
    for t in cand_techs:
        c = candidates.loc[t]
        ann_capex = c["capex_usd_per_kw"] * 1000.0 * _crf(scen.discount_rate, int(c["lifetime_yr"]))
        fixed_cost[t] = ann_capex + c["fom_usd_per_kw_yr"] * 1000.0

    # cumulative built capacity (linear expression helper)
    def cum_cap_terms(tech, p):
        return [(build[tech].start + q, 1.0) for q in range(p + 1)]

    # Objective: fixed costs on cumulative capacity, discounted & duration-weighted
    for p, _yr in enumerate(periods):
        for t in cand_techs:
            for q in range(p + 1):
                reg.cost[build[t].start + q] += disc[p] * dur[p] * fixed_cost[t]

    # ---- baseline emissions (2026 existing-only operations) ------------- #
    baseline_emis = _baseline_emissions(existing, rep, rep_w)

    # ---- operations per (period, rep-day) ------------------------------ #
    op = {}    # (p, rd) -> dict of variable slices
    emis_terms_by_p = {p: [] for p in range(len(periods))}
    opcost_terms_by_p = {p: [] for p in range(len(periods))}
    gen_terms = {}   # (p, tech) -> list of (col, weight) for annual energy

    for p, yr in enumerate(periods):
        growth = (1 + scen.demand_growth_per_year) ** (yr - periods[0])
        coal_alive = yr < scen.coal_retirement_year
        for rd in rep_names:
            w = rep_w[rd]
            load = rep[rd]["load"] * growth
            v = _add_operations(reg, existing, candidates, build, p, periods,
                                rep[rd], coal_alive, vre_cand, gas_cand, stor_cand,
                                eq, ineq, cum_cap_terms)
            op[(p, rd)] = v
            # accumulate emissions, operating cost, energy by tech (weighted)
            for (col, coef) in v["emis"]:
                emis_terms_by_p[p].append((col, coef * w))
            for (col, coef) in v["cost"]:
                opcost_terms_by_p[p].append((col, coef * w * disc[p] * dur[p]))
                reg.cost[col] += coef * w * disc[p] * dur[p]
            for tech, tech_cols in v["gen_by_tech"].items():
                gen_terms.setdefault((p, tech), [])
                for col in tech_cols:
                    gen_terms[(p, tech)].append((col, w))
            # balance per hour
            for t in range(_T):
                eq(v["balance"][t], load[t])

    # ---- planning reserve margin per period ---------------------------- #
    for p, yr in enumerate(periods):
        growth = (1 + scen.demand_growth_per_year) ** (yr - periods[0])
        peak = max(profiles.load_system) * growth
        req = peak * (1 + scen.planning_reserve_margin)
        terms = []
        firm_const = 0.0
        # existing firm capacity (credited)
        for tech, d in existing.items():
            cc = d.get("cc", 0.9)
            cap = d.get("cap", d.get("power", 0.0))
            if tech == "coal" and yr >= scen.coal_retirement_year:
                cap = 0.0
            firm_const += cc * cap
        # new firm capacity
        for t in cand_techs:
            cc = candidates.loc[t, "capacity_credit"]
            for q in range(p + 1):
                terms.append((build[t].start + q, cc))
        # firm_const + sum(cc*build) >= req  ->  -sum <= firm_const - req
        ineq([(c, -v) for c, v in terms], firm_const - req)

    # ---- emissions cap per period -------------------------------------- #
    emis_cap_abs = []
    for p, frac in enumerate(scen.emissions_cap_fraction):
        cap = frac * baseline_emis
        emis_cap_abs.append(cap)
        # emissions - slack <= cap ; slack penalized
        slack = reg.add(1, cost=_EMIS_SLACK_PENALTY * disc[p] * dur[p])
        terms = list(emis_terms_by_p[p]) + [(slack.start, -1.0)]
        ineq(terms, cap)

    # ---- assemble & solve ---------------------------------------------- #
    A_eq = coo_matrix((vals, (rows, cols)), shape=(len(b), reg.n)).tocsr()
    A_ub = coo_matrix((uvals, (urows, ucols)), shape=(len(ub_), reg.n)).tocsr()
    bounds = list(zip(reg.lb, reg.ub))
    res = linprog(np.array(reg.cost), A_ub=A_ub, b_ub=np.array(ub_),
                  A_eq=A_eq, b_eq=np.array(b), bounds=bounds, method="highs")
    if not res.success:
        raise RuntimeError(f"Expansion LP failed: {res.message}")
    x = res.x

    return _extract(x, reg, build, periods, existing, candidates, cand_techs, scen,
                    profiles, emis_terms_by_p, opcost_terms_by_p, gen_terms,
                    emis_cap_abs, res.fun)


# --------------------------------------------------------------------------- #
# Operations sub-block builder
# --------------------------------------------------------------------------- #
def _add_operations(reg, existing, candidates, build, p, periods, rep, coal_alive,
                    vre_cand, gas_cand, stor_cand, eq, ineq, cum_cap_terms):
    balance = [[] for _ in range(_T)]
    emis, cost, gen_by_tech = [], [], {}

    # existing dispatchable thermal (aggregate per tech)
    for tech in ("nuclear", "coal", "gas_cc", "gas_ct"):
        if tech not in existing:
            continue
        d = existing[tech]
        cap = d["cap"] if not (tech == "coal" and not coal_alive) else 0.0
        sl = reg.add(_T, hi=max(cap, 1e-6), cost=d["var_cost"])
        for t in range(_T):
            col = sl.start + t
            balance[t].append((col, 1.0))
            emis.append((col, d["co2"]))
            cost.append((col, d["var_cost"]))
        # must-run floor for nuclear
        if d.get("must_run", 0) > 0 and cap > 0:
            for t in range(_T):
                reg.lb[sl.start + t] = min(d["must_run"], cap)
        gen_by_tech.setdefault(tech, []).extend(range(sl.start, sl.stop))

    # existing hydro (daily energy budget)
    if existing["hydro"]["cap"] > 0:
        hd = existing["hydro"]
        sl = reg.add(_T, hi=hd["cap"], cost=0.5)
        for t in range(_T):
            balance[t].append((sl.start + t, 1.0))
            cost.append((sl.start + t, 0.5))
        ineq([(sl.start + t, 1.0) for t in range(_T)], hd["daily_energy"])
        gen_by_tech.setdefault("hydro", []).extend(range(sl.start, sl.stop))

    # existing VRE (availability-limited, free)
    for tech in ("solar_pv", "wind_onshore", "wind_offshore"):
        if tech not in existing:
            continue
        cap = existing[tech]["cap"]
        avail = rep[tech]
        sl = reg.add(_T)
        for t in range(_T):
            reg.ub[sl.start + t] = max(avail[t] * cap, 1e-6)
            balance[t].append((sl.start + t, 1.0))
        gen_by_tech.setdefault(tech, []).extend(range(sl.start, sl.stop))

    # existing storage (aggregate)
    _add_storage_block(reg, existing["battery"]["power"], existing["battery"]["energy"],
                       existing["battery"]["eff"], balance, eq, gen_by_tech, "battery")

    # ---- new candidate capacity ---------------------------------------- #
    # gas candidates (dispatchable): dispatch <= cumulative built cap
    for tech in gas_cand:
        c = candidates.loc[tech]
        sl = reg.add(_T, cost=c["vom"] + c["heat_rate"] * c["fuel_price"])
        vc = c["vom"] + c["heat_rate"] * c["fuel_price"]
        for t in range(_T):
            col = sl.start + t
            balance[t].append((col, 1.0))
            emis.append((col, c["co2_tons_per_mwh"]))
            cost.append((col, vc))
            # dispatch_t - sum(build) <= 0
            ineq([(col, 1.0)] + [(bc, -1.0) for bc, _ in cum_cap_terms(tech, p)], 0.0)
        gen_by_tech.setdefault(tech, []).extend(range(sl.start, sl.stop))

    # VRE candidates: dispatch <= avail * cumulative built cap
    for tech in vre_cand:
        avail = rep[tech]
        sl = reg.add(_T)
        for t in range(_T):
            col = sl.start + t
            balance[t].append((col, 1.0))
            ineq([(col, 1.0)] + [(bc, -avail[t]) for bc, _ in cum_cap_terms(tech, p)], 0.0)
        gen_by_tech.setdefault(tech, []).extend(range(sl.start, sl.stop))

    # storage candidates: power/energy scale with cumulative built capacity
    for tech in stor_cand:
        c = candidates.loc[tech]
        dur_h = c["duration_h"]
        _add_storage_candidate(reg, build[tech], p, dur_h, 0.90, balance, eq, ineq,
                               cum_cap_terms, tech, gen_by_tech)

    return {"balance": balance, "emis": emis, "cost": cost, "gen_by_tech": gen_by_tech}


def _add_storage_block(reg, power, energy, eff, balance, eq, gen_by_tech, label):
    if power <= 0:
        return
    eff_one = np.sqrt(eff)
    ch = reg.add(_T, hi=power)
    di = reg.add(_T, hi=power, cost=0.3)
    so = reg.add(_T, hi=energy)
    start = 0.5 * energy
    for t in range(_T):
        balance[t].append((di.start + t, 1.0))
        balance[t].append((ch.start + t, -1.0))
        if t == 0:
            eq([(so.start, 1.0), (ch.start, -eff_one), (di.start, 1.0 / eff_one)], start)
        else:
            eq([(so.start + t, 1.0), (so.start + t - 1, -1.0),
                (ch.start + t, -eff_one), (di.start + t, 1.0 / eff_one)], 0.0)
    eq([(so.start + _T - 1, 1.0)], start)
    gen_by_tech.setdefault(label, []).extend(range(di.start, di.stop))


def _add_storage_candidate(reg, build_sl, p, dur_h, eff, balance, eq, ineq,
                           cum_cap_terms, tech, gen_by_tech):
    eff_one = np.sqrt(eff)
    ch = reg.add(_T)
    di = reg.add(_T, cost=0.3)
    so = reg.add(_T)
    for t in range(_T):
        balance[t].append((di.start + t, 1.0))
        balance[t].append((ch.start + t, -1.0))
        # power limits tied to cumulative built MW
        ineq([(ch.start + t, 1.0)] + [(bc, -1.0) for bc, _ in cum_cap_terms(tech, p)], 0.0)
        ineq([(di.start + t, 1.0)] + [(bc, -1.0) for bc, _ in cum_cap_terms(tech, p)], 0.0)
        # energy limit tied to cumulative built MW * duration
        ineq([(so.start + t, 1.0)] + [(bc, -dur_h) for bc, _ in cum_cap_terms(tech, p)], 0.0)
        if t == 0:
            eq([(so.start, 1.0), (ch.start, -eff_one), (di.start, 1.0 / eff_one)], 0.0)
        else:
            eq([(so.start + t, 1.0), (so.start + t - 1, -1.0),
                (ch.start + t, -eff_one), (di.start + t, 1.0 / eff_one)], 0.0)
    # cyclic (start == end), both free but equal
    eq([(so.start + _T - 1, 1.0), (so.start, -1.0)], 0.0)
    gen_by_tech.setdefault(tech, []).extend(range(di.start, di.stop))


def _baseline_emissions(existing, rep, rep_w) -> float:
    """Quick estimate of 2026 annual emissions from existing thermal fleet."""
    total = 0.0
    for rd, w in rep_w.items():
        load = rep[rd]["load"]
        # crude merit dispatch: subtract must-run + VRE + hydro, fill with gas/coal
        vre = 0.0
        for tech in ("solar_pv", "wind_onshore", "wind_offshore"):
            if tech in existing:
                vre = vre + rep[rd][tech] * existing[tech]["cap"]
        net = np.maximum(load - vre - existing["hydro"]["cap"] * 0.5, 0.0)
        # assume gas_cc + coal supply net energy at their average emission rate
        rate = np.mean([existing[t]["co2"] for t in ("gas_cc", "coal") if t in existing])
        total += w * float(net.sum()) * rate * 0.6   # 0.6: share met by fossil
    return max(total, 1.0)


def _extract(x, reg, build, periods, existing, candidates, cand_techs, scen,
             profiles, emis_terms_by_p, opcost_terms_by_p, gen_terms,
             emis_cap_abs, objective):
    np_ = len(periods)
    # capacity by tech per period
    techs_all = ["nuclear", "coal", "gas_cc", "gas_ct", "hydro",
                 "wind_onshore", "wind_offshore", "solar_pv", "battery"]
    capacity = {t: [0.0] * np_ for t in techs_all}
    new_builds = {t: [0.0] * np_ for t in cand_techs}

    for p, yr in enumerate(periods):
        for tech in techs_all:
            if tech == "battery":
                base = existing["battery"]["power"]
            else:
                base = existing.get(tech, {}).get("cap", 0.0)
            if tech == "coal" and yr >= scen.coal_retirement_year:
                base = 0.0
            capacity[tech][p] = base
        for t in cand_techs:
            added = float(x[build[t].start + p])
            new_builds[t][p] = added
            cum = float(sum(x[build[t].start + q] for q in range(p + 1)))
            target = "battery" if t.startswith("battery") else t
            if target in capacity:
                capacity[target][p] += cum

    generation = {t: [0.0] * np_ for t in techs_all}
    for (p, tech), terms in gen_terms.items():
        if tech not in generation:
            generation[tech] = [0.0] * np_
        generation[tech][p] += sum(x[c] * w for c, w in terms) / 1000.0  # MWh->GWh

    emissions = [sum(x[c] * coef for c, coef in emis_terms_by_p[p]) / 1e6 for p in range(np_)]
    emissions_cap = [c / 1e6 for c in emis_cap_abs]
    invest = []
    for p in range(np_):
        amt = 0.0
        for t in cand_techs:
            c = candidates.loc[t]
            amt += float(x[build[t].start + p]) * 1000.0 * c["capex_usd_per_kw"]
        invest.append(amt / 1e9)
    annual_cost = []
    for p in range(np_):
        op = sum(x[c] * coef for c, coef in opcost_terms_by_p[p]) / max(
            1e-9, (1.0 / (1 + scen.discount_rate) ** (periods[p] - periods[0])) * 4.0)
        annual_cost.append(op / 1e9)

    reserve = []
    for p, yr in enumerate(periods):
        peak = max(profiles.load_system) * (1 + scen.demand_growth_per_year) ** (yr - periods[0])
        firm = 0.0
        for tech, d in existing.items():
            cc = d.get("cc", 0.9)
            cap = d.get("cap", d.get("power", 0.0))
            if tech == "coal" and yr >= scen.coal_retirement_year:
                cap = 0.0
            firm += cc * cap
        for t in cand_techs:
            cc = candidates.loc[t, "capacity_credit"]
            cum = float(sum(x[build[t].start + q] for q in range(p + 1)))
            firm += cc * cum
        reserve.append(firm / peak - 1.0)

    return ExpansionResult(
        periods=periods, capacity=capacity, new_builds=new_builds,
        generation=generation, emissions=emissions, emissions_cap=emissions_cap,
        annual_cost=annual_cost, investment=invest, reserve_margin=reserve,
        objective_busd=objective / 1e9,
    )
