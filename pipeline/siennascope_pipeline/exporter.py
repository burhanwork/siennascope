"""Assemble study results into compact, well-documented JSON artifacts.

Outputs are written to both ``results/`` (canonical) and ``web/src/data/``
(bundled by the results studio), so the dashboard always reflects the latest run.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from . import config
from .dispatch import DispatchResult
from .expansion import ExpansionResult
from .network import SnapshotResult
from .system import PowerSystem

_WEB_DATA = config.ROOT / "web" / "src" / "data"


def _round(x, n=2):
    if isinstance(x, (list, tuple, np.ndarray)):
        return [_round(v, n) for v in x]
    if isinstance(x, dict):
        return {k: _round(v, n) for k, v in x.items()}
    if isinstance(x, (np.floating, float, int, np.integer)):
        return round(float(x), n)
    return x


def _write(name: str, payload: dict):
    config.RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    _WEB_DATA.mkdir(parents=True, exist_ok=True)
    text = json.dumps(payload, indent=2)
    (config.RESULTS_DIR / name).write_text(text)
    (_WEB_DATA / name).write_text(text)


def _week_starting_monday(day_index: int) -> slice:
    monday = (day_index // 7) * 7
    start = monday * 24
    return slice(start, start + 168)


# --------------------------------------------------------------------------- #
def export_system(system: PowerSystem):
    net = system.network
    buses = [
        {
            "id": b, "name": r["name"], "zone": r["zone"], "x": float(r["x"]),
            "y": float(r["y"]), "base_kv": float(r["base_kv"]), "type": r["bustype"],
        }
        for b, r in net.buses.iterrows()
    ]
    branches = [
        {
            "id": br, "name": r["name"], "from": r["from_bus"], "to": r["to_bus"],
            "rating": float(r["rating_mw"]), "x_pu": float(r["x_pu"]), "kind": r["kind"],
        }
        for br, r in net.branches.iterrows()
    ]
    fleet = (system.generators.groupby("tech")["capacity_mw"].sum()).to_dict()
    fleet["battery"] = float(system.storage["power_mw"].sum())
    by_zone = (system.generators.groupby(["zone", "tech"])["capacity_mw"]
               .sum().reset_index())
    fleet_by_zone = {}
    for _, row in by_zone.iterrows():
        fleet_by_zone.setdefault(row["zone"], {})[row["tech"]] = float(row["capacity_mw"])
    for _, s in system.storage.iterrows():
        fleet_by_zone.setdefault(s["zone"], {})
        fleet_by_zone[s["zone"]]["battery"] = (
            fleet_by_zone[s["zone"]].get("battery", 0.0) + float(s["power_mw"])
        )

    generators = [
        {
            "id": r["gen_id"], "name": r["name"], "bus": r["bus"], "zone": r["zone"],
            "tech": r["tech"], "capacity": float(r["capacity_mw"]),
            "var_cost": round(float(r["var_cost"]), 2),
            "co2": float(r["co2_tons_per_mwh"]),
        }
        for _, r in system.generators.iterrows()
    ]

    _write("system.json", {
        "name": "Tri-Regional Interconnection",
        "base_power_mva": config.BASE_POWER_MVA,
        "n_bus": net.n_bus, "n_branch": net.n_branch,
        "n_generators": len(system.generators), "n_storage": len(system.storage),
        "total_capacity_mw": _round(sum(fleet.values()), 1),
        "buses": buses, "branches": branches, "generators": generators,
        "fleet_mw": _round(fleet, 1), "fleet_by_zone_mw": _round(fleet_by_zone, 1),
        "tech_meta": config.TECH_META, "zone_meta": config.ZONE_META,
    })


def export_operations(system: PowerSystem, dispatch: DispatchResult, profiles):
    H = config.HOURS_PER_YEAR
    techs = ["nuclear", "coal", "gas_cc", "gas_ct", "hydro",
             "wind_onshore", "wind_offshore", "solar_pv", "battery"]

    gen_gwh = {t: float(np.clip(dispatch.by_tech[t], 0, None).sum()) / 1000.0 for t in techs}
    total_gwh = float(dispatch.load.sum()) / 1000.0
    renewable = sum(gen_gwh[t] for t in ("hydro", "wind_onshore", "wind_offshore", "solar_pv"))
    clean = renewable + gen_gwh["nuclear"]

    fleet = system.generators.groupby("tech")["capacity_mw"].sum().to_dict()
    cap_factor = {}
    for t in techs:
        cap = fleet.get(t, 0.0) if t != "battery" else system.storage["power_mw"].sum()
        cap_factor[t] = float(gen_gwh[t] * 1000.0 / (cap * H)) if cap > 0 else 0.0

    # representative weeks (summer peak week + winter peak week)
    peak_day = int(np.argmax(dispatch.load) // 24)
    winter_mask = np.isin(profiles.month, config.WINTER_PEAK_MONTHS)
    day_load = dispatch.load.reshape(H // 24, 24).mean(axis=1)
    day_month = profiles.month.reshape(H // 24, 24)[:, 0]
    wmask = np.isin(day_month, config.WINTER_PEAK_MONTHS)
    winter_peak_day = int(np.where(wmask)[0][np.argmax(day_load[wmask])])

    def week_block(day):
        sl = _week_starting_monday(day)
        return {
            "start_hour": sl.start,
            "load": _round(dispatch.load[sl], 1),
            "price": _round(dispatch.price[sl], 2),
            "dispatch": {t: _round(np.clip(dispatch.by_tech[t][sl], -1e6, 1e6), 1) for t in techs},
            "curtailment": _round(dispatch.curtailment[sl], 1),
        }

    # price & load duration curves (downsampled to 240 points)
    def duration_curve(arr, n=240):
        s = np.sort(arr)[::-1]
        idx = np.linspace(0, len(s) - 1, n).astype(int)
        x = idx / (len(s) - 1) * 100.0
        return {"pct": _round(x, 2), "value": _round(s[idx], 2)}

    # monthly generation by tech
    monthly = {t: [0.0] * 12 for t in techs}
    monthly_emis = [0.0] * 12
    for m in range(1, 13):
        mask = profiles.month == m
        for t in techs:
            monthly[t][m - 1] = float(np.clip(dispatch.by_tech[t][mask], 0, None).sum()) / 1000.0
        monthly_emis[m - 1] = float(dispatch.emissions[mask].sum()) / 1e6

    _write("operations.json", {
        "kpis": {
            "demand_gwh": _round(total_gwh, 0),
            "generation_gwh": _round(gen_gwh, 0),
            "renewable_share": _round(renewable / total_gwh, 4),
            "clean_share": _round(clean / total_gwh, 4),
            "emissions_mt": _round(float(dispatch.emissions.sum()) / 1e6, 3),
            "emissions_rate_kg_per_mwh": _round(float(dispatch.emissions.sum()) * 1000.0 / (total_gwh * 1000.0), 1),
            "avg_price": _round(float(dispatch.price.mean()), 2),
            "peak_price": _round(float(dispatch.price.max()), 2),
            "peak_demand_mw": _round(float(dispatch.load.max()), 0),
            "min_demand_mw": _round(float(dispatch.load.min()), 0),
            "load_factor": _round(float(dispatch.load.mean() / dispatch.load.max()), 3),
            "curtailment_gwh": _round(float(dispatch.curtailment.sum()) / 1000.0, 1),
            "curtailment_pct": _round(float(dispatch.curtailment.sum()) /
                                      (renewable * 1000.0 + float(dispatch.curtailment.sum())) * 100.0, 2),
            "unserved_mwh": _round(float(dispatch.unserved.sum()), 1),
            "fuel_cost_busd": _round(float(dispatch.fuel_cost.sum()) / 1e9, 3),
            "storage_throughput_gwh": _round(float(dispatch.discharge.sum()) / 1000.0, 1),
        },
        "capacity_factor": _round(cap_factor, 3),
        "summer_week": week_block(peak_day),
        "winter_week": week_block(winter_peak_day),
        "price_duration": duration_curve(dispatch.price),
        "load_duration": duration_curve(dispatch.load),
        "monthly_generation_gwh": _round(monthly, 1),
        "monthly_emissions_mt": _round(monthly_emis, 4),
        "tech_order": techs,
    })


def export_powerflow(system: PowerSystem, snapshots: dict[str, SnapshotResult]):
    payload = {"snapshots": {}}
    for key, snap in snapshots.items():
        payload["snapshots"][key] = {
            "label": snap.label, "hour": snap.hour,
            "total_load_mw": _round(snap.total_load_mw, 0),
            "energy_price": _round(snap.energy_price, 2),
            "lmp": _round(snap.lmp, 2),
            "zone_price": _round(snap.zone_price, 2),
            "gen_by_bus": _round(snap.gen_by_bus, 1),
            "load_by_bus": _round(snap.load_by_bus, 1),
            "flows": _round(snap.flows, 1),
            "loading": _round({k: v * 100 for k, v in snap.loading.items()}, 1),
            "congested": snap.congested,
            "by_tech": _round(snap.by_tech, 1),
        }
    payload["price_spread"] = {
        key: _round(max(s.zone_price.values()) - min(s.zone_price.values()), 2)
        for key, s in snapshots.items()
    }
    _write("powerflow.json", payload)


def export_expansion(result: ExpansionResult):
    scen = config.EXPANSION
    _write("expansion.json", {
        "scenario": scen.name,
        "periods": result.periods,
        "capacity_mw": _round(result.capacity, 0),
        "new_builds_mw": _round(result.new_builds, 0),
        "generation_gwh": _round(result.generation, 0),
        "emissions_mt": _round(result.emissions, 3),
        "emissions_cap_mt": _round(result.emissions_cap, 3),
        "annual_cost_busd": _round(result.annual_cost, 3),
        "investment_busd": _round(result.investment, 3),
        "reserve_margin": _round(result.reserve_margin, 4),
        "objective_busd": _round(result.objective_busd, 2),
        "assumptions": {
            "demand_growth": scen.demand_growth_per_year,
            "discount_rate": scen.discount_rate,
            "reserve_margin_target": scen.planning_reserve_margin,
            "coal_retirement_year": scen.coal_retirement_year,
        },
    })


def export_meta(timestamp: str, system: PowerSystem):
    _write("meta.json", {
        "generated_at": timestamp,
        "seed": config.RANDOM_SEED,
        "base_power_mva": config.BASE_POWER_MVA,
        "study": "Tri-Regional Interconnection",
        "pipeline_version": "1.0.0",
        "studies": ["operations", "capacity_expansion", "power_flow"],
        "tech_meta": config.TECH_META,
        "zone_meta": config.ZONE_META,
    })
