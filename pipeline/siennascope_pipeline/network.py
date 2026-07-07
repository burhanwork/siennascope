"""DC optimal power flow and PTDF-based power-flow analysis.

For a chosen snapshot hour we solve a network-constrained DC-OPF over the PTDF
model, recovering locational marginal prices (LMPs) decomposed into energy and
congestion components, branch flows, and line loadings. This is the pipeline
analogue of the ``PowerFlows.jl`` + network-constrained ``PowerSimulations.jl``
workflow in the Julia package.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.optimize import linprog

from . import config
from .system import PowerSystem
from .timeseries import Profiles, availability_for_generator


@dataclass
class SnapshotResult:
    label: str
    hour: int
    total_load_mw: float
    energy_price: float                      # uniform energy component ($/MWh)
    lmp: dict[str, float]                    # bus_id -> LMP
    zone_price: dict[str, float]             # zone -> load-weighted LMP
    gen_by_bus: dict[str, float]             # bus_id -> dispatched MW
    load_by_bus: dict[str, float]
    flows: dict[str, float]                  # branch_id -> MW (signed)
    loading: dict[str, float]                # branch_id -> |flow| / rating
    congested: list[str]                     # branch_ids at their limit
    by_tech: dict[str, float]                # tech -> MW at this snapshot


def _bus_load_vector(system: PowerSystem, load_total: float) -> np.ndarray:
    return np.array([
        system.bus_load_share[b] * load_total for b in system.network.bus_ids
    ])


def solve_snapshot(system: PowerSystem, profiles: Profiles, hour: int,
                   label: str) -> SnapshotResult:
    net = system.network
    bus_ids = net.bus_ids
    bidx = {b: i for i, b in enumerate(bus_ids)}
    nb = net.n_bus

    total_load = float(profiles.load_system[hour])
    load_vec = _bus_load_vector(system, total_load)

    gens = system.generators
    storage = system.storage

    # Decision variables: every generator, every storage (discharge inj), every
    # bus unserved-energy slack.
    var_bus = []      # bus index of each variable
    cost = []
    ub = []
    var_meta = []     # ("gen"/"stor"/"uns", id, tech)

    for _, g in gens.iterrows():
        cap = g["capacity_mw"]
        if g["tech"] in ("solar_pv", "wind_onshore", "wind_offshore"):
            avail = availability_for_generator(profiles, g["tech"], g["zone"])[hour]
            cap = avail * cap
        var_bus.append(bidx[g["bus"]])
        cost.append(float(g["var_cost"]))
        ub.append(max(float(cap), 0.0))
        var_meta.append(("gen", g["gen_id"], g["tech"]))

    for _, s in storage.iterrows():
        var_bus.append(bidx[s["bus"]])
        cost.append(0.0)
        ub.append(float(s["power_mw"]))      # snapshot: storage discharges
        var_meta.append(("stor", s["stor_id"], "battery"))

    for b in bus_ids:
        var_bus.append(bidx[b])
        cost.append(config.VOLL)
        ub.append(float(load_vec[bidx[b]]))
        var_meta.append(("uns", b, "unserved"))

    n_var = len(cost)
    cost = np.array(cost)
    var_bus = np.array(var_bus)

    # Map variables -> bus injection contribution (each var injects at its bus).
    G = np.zeros((nb, n_var))
    for v in range(n_var):
        G[var_bus[v], v] = 1.0

    # Balance: total injection equals total load.
    A_eq = np.ones((1, n_var))
    b_eq = np.array([total_load])

    # Line limits via PTDF on net injection = G @ x - load_vec.
    ptdf = net.ptdf                            # (nl, nb)
    with np.errstate(all="ignore"):            # silence spurious macOS BLAS warnings
        M = ptdf @ G                           # (nl, n_var)
        const_flow = ptdf @ load_vec           # PTDF @ load (constant part)
    ratings = net.ratings
    A_ub = np.vstack([M, -M])
    b_ub = np.concatenate([ratings + const_flow, ratings - const_flow])

    res = linprog(cost, A_ub=A_ub, b_ub=b_ub, A_eq=A_eq, b_eq=b_eq,
                  bounds=[(0.0, u) for u in ub], method="highs")
    if not res.success:
        raise RuntimeError(f"DC-OPF failed for snapshot '{label}': {res.message}")

    x = res.x
    energy_price = float(res.eqlin.marginals[0])

    # Congestion duals (mu >= 0). ineqlin.marginals <= 0 for active <= rows.
    mu = -res.ineqlin.marginals                # length 2*nl, >= 0
    nl = net.n_branch
    mu_up, mu_dn = mu[:nl], mu[nl:]
    # Standard PTDF LMP decomposition: LMP_n = lambda - sum_l PTDF[l,n](mu_up - mu_dn)
    congestion_component = ptdf.T @ (mu_up - mu_dn)     # per bus
    lmp_vec = energy_price - congestion_component

    lmp = {b: float(lmp_vec[bidx[b]]) for b in bus_ids}

    # Injections, flows, loadings
    inj = G @ x - load_vec
    flows = net.flows(inj)
    flow_d = {br: float(flows[k]) for k, br in enumerate(net.branch_ids)}
    loading = {br: float(abs(flows[k]) / ratings[k]) for k, br in enumerate(net.branch_ids)}
    congested = [br for br, l in loading.items() if l >= 0.985]

    # Per-bus dispatch and per-tech totals
    gen_by_bus = {b: 0.0 for b in bus_ids}
    by_tech: dict[str, float] = {}
    for v, (kind, vid, tech) in enumerate(var_meta):
        if kind == "uns":
            continue
        gen_by_bus[bus_ids[var_bus[v]]] += x[v]
        by_tech[tech] = by_tech.get(tech, 0.0) + x[v]

    load_by_bus = {b: float(load_vec[bidx[b]]) for b in bus_ids}

    # Load-weighted zonal prices
    zone_price: dict[str, float] = {}
    for zone in config.ZONE_PEAK_MW:
        zbuses = [b for b in bus_ids if net.buses.loc[b, "zone"] == zone]
        wl = np.array([load_by_bus[b] for b in zbuses])
        wp = np.array([lmp[b] for b in zbuses])
        zone_price[zone] = float((wl @ wp) / wl.sum()) if wl.sum() > 0 else energy_price

    return SnapshotResult(
        label=label, hour=int(hour), total_load_mw=total_load,
        energy_price=energy_price, lmp=lmp, zone_price=zone_price,
        gen_by_bus=gen_by_bus, load_by_bus=load_by_bus, flows=flow_d,
        loading=loading, congested=congested, by_tech=by_tech,
    )


def representative_hours(profiles: Profiles) -> dict[str, int]:
    """Pick interesting snapshot hours from the synthesized year."""
    load = profiles.load_system
    solar_sys = sum(profiles.solar.values())   # proxy for system solar output
    peak_hour = int(np.argmax(load))
    # Highest-solar daytime hour (midday surplus / potential reverse flows).
    midday = (profiles.hour_of_day >= 11) & (profiles.hour_of_day <= 14)
    solar_hour = int(np.argmax(np.where(midday, solar_sys, -1)))
    return {"peak": peak_hour, "solar_max": solar_hour}
