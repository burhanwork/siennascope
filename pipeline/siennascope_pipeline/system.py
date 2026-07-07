"""Load the canonical CSV dataset and assemble the network model.

This module is intentionally a faithful, lightweight mirror of what
``PowerSystems.jl`` does in the Julia package: it ingests the same
``data/raw/*.csv`` files, resolves topology, and derives the linear network
matrices (B-bus and PTDF) that the DC power-flow / DC-OPF study consumes.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from . import config


@dataclass
class Network:
    """DC linear-network representation of the transmission system."""

    buses: pd.DataFrame          # indexed by bus_id
    branches: pd.DataFrame       # indexed by branch_id
    bus_ids: list[str]
    branch_ids: list[str]
    ptdf: np.ndarray             # (n_branch, n_bus) injection-shift factors
    ratings: np.ndarray          # (n_branch,) MW
    slack: str

    @property
    def n_bus(self) -> int:
        return len(self.bus_ids)

    @property
    def n_branch(self) -> int:
        return len(self.branch_ids)

    def flows(self, injection_mw: np.ndarray) -> np.ndarray:
        """Branch active-power flows (MW) for a vector of nodal injections."""
        return self.ptdf @ injection_mw


@dataclass
class PowerSystem:
    """Full system: network + resource fleet + per-bus load shares."""

    network: Network
    generators: pd.DataFrame
    storage: pd.DataFrame
    candidates: pd.DataFrame
    bus_load_share: dict[str, float]   # bus_id -> share of *system* peak

    # Convenience views -----------------------------------------------------
    @property
    def buses(self) -> pd.DataFrame:
        return self.network.buses

    def zone_of_bus(self, bus_id: str) -> str:
        return self.network.buses.loc[bus_id, "zone"]


def _build_ptdf(buses: pd.DataFrame, branches: pd.DataFrame, slack: str) -> np.ndarray:
    """Construct the DC power transfer distribution factor matrix.

    Uses the standard linearized (lossless) model: branch flows are
    ``Bf @ theta`` and nodal injections are ``Bbus @ theta``. Eliminating the
    slack bus angle yields PTDF = Bf_red @ inv(Bbus_red).
    """
    bus_ids = list(buses.index)
    branch_ids = list(branches.index)
    n_bus, n_branch = len(bus_ids), len(branch_ids)
    idx = {b: i for i, b in enumerate(bus_ids)}

    b_series = 1.0 / branches["x_pu"].to_numpy()          # series susceptance
    incidence = np.zeros((n_branch, n_bus))
    for k, br in enumerate(branch_ids):
        incidence[k, idx[branches.loc[br, "from_bus"]]] = 1.0
        incidence[k, idx[branches.loc[br, "to_bus"]]] = -1.0

    # Note: some macOS BLAS builds emit spurious FP warnings from matmul; the
    # result is verified finite below, so we silence them locally.
    with np.errstate(all="ignore"):
        bf = (b_series[:, None]) * incidence                  # (n_branch, n_bus)
        bbus = incidence.T @ (b_series[:, None] * incidence)  # (n_bus, n_bus)

        keep = [i for i, b in enumerate(bus_ids) if b != slack]
        bbus_red = bbus[np.ix_(keep, keep)]
        bf_red = bf[:, keep]

        # Solve B_red @ X = bf_red^T  ->  PTDF_red = X^T (avoids explicit inverse)
        ptdf_red = np.linalg.solve(bbus_red, bf_red.T).T
    ptdf = np.zeros((n_branch, n_bus))
    ptdf[:, keep] = ptdf_red                              # slack column stays 0
    if not np.isfinite(ptdf).all():
        raise RuntimeError("PTDF matrix is not finite; check network connectivity.")
    return ptdf


def load_system() -> PowerSystem:
    """Read every CSV in ``data/raw`` and assemble a :class:`PowerSystem`."""
    buses = pd.read_csv(config.DATA_DIR / "buses.csv").set_index("bus_id")
    branches = pd.read_csv(config.DATA_DIR / "branches.csv").set_index("branch_id")
    generators = pd.read_csv(config.DATA_DIR / "generators.csv")
    storage = pd.read_csv(config.DATA_DIR / "storage.csv")
    candidates = pd.read_csv(config.DATA_DIR / "candidates.csv")

    # Marginal (variable) cost in $/MWh: VOM plus fuel burn for thermal units.
    generators["var_cost"] = (
        generators["vom"] + generators["heat_rate"] * generators["fuel_price"]
    )

    # Normalize each bus's load share to the *system* peak (shares are given
    # per-zone; scale by the zone's fraction of the system peak).
    total_peak = sum(config.ZONE_PEAK_MW.values())
    bus_load_share: dict[str, float] = {}
    for bus_id, row in buses.iterrows():
        zone_peak = config.ZONE_PEAK_MW[row["zone"]]
        bus_load_share[bus_id] = float(row["load_share"]) * zone_peak / total_peak

    slack = buses.index[buses["bustype"] == "REF"][0]
    ptdf = _build_ptdf(buses, branches, slack)

    network = Network(
        buses=buses,
        branches=branches,
        bus_ids=list(buses.index),
        branch_ids=list(branches.index),
        ptdf=ptdf,
        ratings=branches["rating_mw"].to_numpy(),
        slack=slack,
    )
    return PowerSystem(
        network=network,
        generators=generators,
        storage=storage,
        candidates=candidates,
        bus_load_share=bus_load_share,
    )


def summarize_fleet(system: PowerSystem) -> pd.DataFrame:
    """Installed capacity by technology (MW), including storage power."""
    gen = system.generators.groupby("tech")["capacity_mw"].sum()
    stor = pd.Series({"battery": system.storage["power_mw"].sum()})
    return pd.concat([gen, stor]).rename("capacity_mw").reset_index(names="tech")
