"""Annual copper-plate economic dispatch (8,760 hourly periods).

A linear economic-dispatch problem is solved one day at a time. Each daily LP
co-optimizes thermal generation, curtailable variable renewables, energy-limited
hydro, and battery storage against demand, with an unserved-energy slack priced
at the value of lost load. Dual values of the demand-balance constraint give the
hourly system marginal price.

This mirrors the production-cost role that ``PowerSimulations.jl`` plays in the
Julia package; here we use an LP relaxation (no commitment binaries) so the run
is fast and fully reproducible.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from scipy.optimize import linprog
from scipy.sparse import lil_matrix

from . import config
from .system import PowerSystem
from .timeseries import Profiles, availability_for_generator

_THERMAL = {"nuclear", "coal", "gas_cc", "gas_ct"}
_VRE = {"solar_pv", "wind_onshore", "wind_offshore"}
_T = 24


@dataclass
class DispatchResult:
    load: np.ndarray                          # (8760,)
    price: np.ndarray                         # (8760,) $/MWh
    by_tech: dict[str, np.ndarray]            # tech -> (8760,) MW
    charge: np.ndarray                        # (8760,) MW
    discharge: np.ndarray                     # (8760,) MW
    curtailment: np.ndarray                   # (8760,) MW
    emissions: np.ndarray                     # (8760,) tCO2
    fuel_cost: np.ndarray                     # (8760,) $
    unserved: np.ndarray                      # (8760,) MWh
    gen_by_unit: dict[str, np.ndarray] = field(default_factory=dict)


def _solve_day(system, profiles, day, load_day):
    gens = system.generators
    thermal = gens[gens["tech"].isin(_THERMAL)].reset_index(drop=True)
    vre = gens[gens["tech"].isin(_VRE)].reset_index(drop=True)
    hydro = gens[gens["tech"] == "hydro"].reset_index(drop=True)
    storage = system.storage.reset_index(drop=True)

    nT, nV, nH, nS = len(thermal), len(vre), len(hydro), len(storage)
    h0 = day * _T
    hours = np.arange(h0, h0 + _T)

    # ---- variable index layout ----------------------------------------- #
    cursor = 0
    def block(n):
        nonlocal cursor
        sl = slice(cursor, cursor + n)
        cursor += n
        return sl

    th = [block(_T) for _ in range(nT)]           # thermal MW per unit
    vr = [block(_T) for _ in range(nV)]           # VRE MW per unit
    hy = [block(_T) for _ in range(nH)]           # hydro MW per unit
    ch = [block(_T) for _ in range(nS)]           # storage charge
    di = [block(_T) for _ in range(nS)]           # storage discharge
    so = [block(_T) for _ in range(nS)]           # storage state of charge
    un = block(_T)                                # unserved energy
    n_var = cursor

    cost = np.zeros(n_var)
    lb = np.zeros(n_var)
    ub = np.full(n_var, np.inf)

    # Thermal bounds & cost
    for i in range(nT):
        cap = thermal.loc[i, "capacity_mw"]
        pmin = thermal.loc[i, "min_mw"] if thermal.loc[i, "must_run"] == 1 else 0.0
        lb[th[i]] = pmin
        ub[th[i]] = cap
        cost[th[i]] = thermal.loc[i, "var_cost"]

    # VRE bounds (availability) & ~zero cost
    for j in range(nV):
        cap = vre.loc[j, "capacity_mw"]
        avail = availability_for_generator(profiles, vre.loc[j, "tech"], vre.loc[j, "zone"])[hours]
        ub[vr[j]] = np.maximum(avail * cap, 1e-6)
        cost[vr[j]] = vre.loc[j, "vom"]

    # Hydro bounds, cost, and a daily energy budget (energy-limited resource)
    hydro_budget = []
    for k in range(nH):
        cap = hydro.loc[k, "capacity_mw"]
        ub[hy[k]] = cap
        cost[hy[k]] = max(hydro.loc[k, "vom"], 0.5)
        annual_energy = cap * config.HOURS_PER_YEAR * config.HYDRO_ANNUAL_CF
        e_day = min(annual_energy * profiles.hydro_daily_energy_frac[day], cap * _T * 0.95)
        hydro_budget.append(e_day)

    # Storage bounds & small throughput cost to discourage idle cycling
    eff_one = np.sqrt(storage["efficiency"].to_numpy()) if nS else np.array([])
    for s in range(nS):
        P, E = storage.loc[s, "power_mw"], storage.loc[s, "energy_mwh"]
        ub[ch[s]] = P
        ub[di[s]] = P
        ub[so[s]] = E
        cost[di[s]] = 0.5

    # Unserved
    lb[un] = 0.0
    ub[un] = load_day
    cost[un] = config.VOLL

    # ---- equality constraints ------------------------------------------ #
    rows_eq, b_eq = [], []

    # Demand balance per hour
    balance_rows = []
    for t in range(_T):
        row = lil_matrix((1, n_var))
        for i in range(nT):
            row[0, th[i].start + t] = 1.0
        for j in range(nV):
            row[0, vr[j].start + t] = 1.0
        for k in range(nH):
            row[0, hy[k].start + t] = 1.0
        for s in range(nS):
            row[0, di[s].start + t] = 1.0
            row[0, ch[s].start + t] = -1.0
        row[0, un.start + t] = 1.0
        rows_eq.append(row)
        b_eq.append(load_day[t])
        balance_rows.append(len(rows_eq) - 1)

    # Storage SoC dynamics + cyclic boundary
    for s in range(nS):
        start_soc = 0.5 * storage.loc[s, "energy_mwh"]
        for t in range(_T):
            row = lil_matrix((1, n_var))
            row[0, so[s].start + t] = 1.0
            row[0, ch[s].start + t] = -eff_one[s]
            row[0, di[s].start + t] = 1.0 / eff_one[s]
            if t == 0:
                rows_eq.append(row)
                b_eq.append(start_soc)
            else:
                row[0, so[s].start + t - 1] = -1.0
                rows_eq.append(row)
                b_eq.append(0.0)
        # cyclic: end-of-day SoC returns to the start value
        row = lil_matrix((1, n_var))
        row[0, so[s].start + _T - 1] = 1.0
        rows_eq.append(row)
        b_eq.append(start_soc)

    A_eq = lil_matrix((len(rows_eq), n_var))
    for r, row in enumerate(rows_eq):
        A_eq[r] = row
    A_eq = A_eq.tocsr()
    b_eq = np.array(b_eq)

    # ---- inequality constraints (hydro daily energy) ------------------- #
    A_ub = lil_matrix((nH, n_var))
    b_ub = np.zeros(nH)
    for k in range(nH):
        for t in range(_T):
            A_ub[k, hy[k].start + t] = 1.0
        b_ub[k] = hydro_budget[k]
    A_ub = A_ub.tocsr()

    bounds = list(zip(lb, ub))
    res = linprog(cost, A_ub=A_ub, b_ub=b_ub, A_eq=A_eq, b_eq=b_eq,
                  bounds=bounds, method="highs")
    if not res.success:
        raise RuntimeError(f"Dispatch LP failed on day {day}: {res.message}")

    x = res.x
    # Hourly system marginal price = shadow price of the demand-balance rows.
    # scipy's equality marginals give d(objective)/d(rhs); raising demand raises
    # cost by the marginal unit's price, so the price is the marginal directly.
    price = res.eqlin.marginals[balance_rows]

    out = {
        "thermal": {thermal.loc[i, "gen_id"]: x[th[i]] for i in range(nT)},
        "thermal_tech": [thermal.loc[i, "tech"] for i in range(nT)],
        "thermal_co2": thermal["co2_tons_per_mwh"].to_numpy(),
        "thermal_cost": thermal["var_cost"].to_numpy(),
        "thermal_arr": np.array([x[th[i]] for i in range(nT)]),
        "vre": {vre.loc[j, "gen_id"]: x[vr[j]] for j in range(nV)},
        "vre_tech": [vre.loc[j, "tech"] for j in range(nV)],
        "vre_avail_cap": np.array([ub[vr[j]] for j in range(nV)]),
        "vre_arr": np.array([x[vr[j]] for j in range(nV)]),
        "hydro_arr": np.array([x[hy[k]] for k in range(nH)]) if nH else np.zeros((0, _T)),
        "charge": np.sum([x[ch[s]] for s in range(nS)], axis=0) if nS else np.zeros(_T),
        "discharge": np.sum([x[di[s]] for s in range(nS)], axis=0) if nS else np.zeros(_T),
        "unserved": x[un],
        "price": price,
    }
    return out, thermal, vre, hydro


def run_annual_dispatch(system: PowerSystem, profiles: Profiles) -> DispatchResult:
    H = config.HOURS_PER_YEAR
    techs = ["nuclear", "coal", "gas_cc", "gas_ct", "hydro",
             "wind_onshore", "wind_offshore", "solar_pv"]
    by_tech = {t: np.zeros(H) for t in techs}
    by_tech["battery"] = np.zeros(H)

    load = profiles.load_system.copy()
    price = np.zeros(H)
    charge = np.zeros(H)
    discharge = np.zeros(H)
    curtail = np.zeros(H)
    emissions = np.zeros(H)
    fuel_cost = np.zeros(H)
    unserved = np.zeros(H)

    n_days = H // _T
    for day in range(n_days):
        h0 = day * _T
        sl = slice(h0, h0 + _T)
        out, thermal, vre, hydro = _solve_day(system, profiles, day, load[sl])

        # Aggregate thermal by tech, plus emissions and fuel cost
        for i, tech in enumerate(out["thermal_tech"]):
            gen = out["thermal_arr"][i]
            by_tech[tech][sl] += gen
            emissions[sl] += gen * out["thermal_co2"][i]
            fuel_cost[sl] += gen * out["thermal_cost"][i]

        # VRE by tech + curtailment (available minus dispatched)
        for j, tech in enumerate(out["vre_tech"]):
            by_tech[tech][sl] += out["vre_arr"][j]
            curtail[sl] += np.maximum(out["vre_avail_cap"][j] - out["vre_arr"][j], 0.0)

        if out["hydro_arr"].size:
            by_tech["hydro"][sl] += out["hydro_arr"].sum(axis=0)

        net_storage = out["discharge"] - out["charge"]
        by_tech["battery"][sl] += net_storage
        charge[sl] += out["charge"]
        discharge[sl] += out["discharge"]
        price[sl] = out["price"]
        unserved[sl] += out["unserved"]

    return DispatchResult(
        load=load, price=price, by_tech=by_tech, charge=charge, discharge=discharge,
        curtailment=curtail, emissions=emissions, fuel_cost=fuel_cost, unserved=unserved,
    )
