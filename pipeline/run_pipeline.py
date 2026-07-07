#!/usr/bin/env python3
"""Run the full SiennaScope reference study and export all result artifacts.

Usage:
    python pipeline/run_pipeline.py

This builds the canonical Tri-Regional system, runs the annual production-cost
dispatch, the network-constrained DC-OPF snapshots, and the multi-period
capacity-expansion plan, then writes JSON to ``results/`` and ``web/src/data/``.
"""

from __future__ import annotations

import sys
import time
from datetime import datetime, timezone

from siennascope_pipeline import config, exporter
from siennascope_pipeline.dispatch import run_annual_dispatch
from siennascope_pipeline.expansion import run_expansion
from siennascope_pipeline.network import representative_hours, solve_snapshot
from siennascope_pipeline.system import load_system
from siennascope_pipeline.timeseries import build_profiles


def _banner(msg: str):
    print(f"\033[36m▸ {msg}\033[0m", flush=True)


def main() -> int:
    t0 = time.time()
    _banner("Loading canonical system from data/raw …")
    system = load_system()
    print(f"  {system.network.n_bus} buses · {system.network.n_branch} branches · "
          f"{len(system.generators)} generators · {len(system.storage)} batteries")

    _banner("Synthesizing 8,760-hour weather/demand year …")
    profiles = build_profiles()

    _banner("Running annual production-cost dispatch (365 daily LPs) …")
    dispatch = run_annual_dispatch(system, profiles)
    print(f"  avg price ${dispatch.price.mean():.2f}/MWh · "
          f"emissions {dispatch.emissions.sum()/1e6:.2f} MtCO2 · "
          f"unserved {dispatch.unserved.sum():.1f} MWh")

    _banner("Solving network-constrained DC-OPF snapshots (PTDF) …")
    hours = representative_hours(profiles)
    snapshots = {
        key: solve_snapshot(system, profiles, hour, label=key)
        for key, hour in hours.items()
    }
    for key, snap in snapshots.items():
        spread = max(snap.zone_price.values()) - min(snap.zone_price.values())
        print(f"  {key:10s}: load {snap.total_load_mw:6.0f} MW · "
              f"energy ${snap.energy_price:6.2f} · zonal spread ${spread:5.2f} · "
              f"congested {snap.congested}")

    _banner("Solving multi-period capacity-expansion plan …")
    expansion = run_expansion(system, profiles)
    print(f"  net-zero objective (NPV): ${expansion.objective_busd:.1f}B · "
          f"2026 emissions {expansion.emissions[0]:.1f} Mt → "
          f"{expansion.periods[-1]} {expansion.emissions[-1]:.2f} Mt")

    _banner("Exporting JSON artifacts → results/ and web/src/data/ …")
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    exporter.export_system(system)
    exporter.export_operations(system, dispatch, profiles)
    exporter.export_powerflow(system, snapshots)
    exporter.export_expansion(expansion)
    exporter.export_meta(timestamp, system)

    print(f"\n\033[32m✓ Pipeline complete in {time.time()-t0:.1f}s\033[0m")
    print(f"  Results written to {config.RESULTS_DIR}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
