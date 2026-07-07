"""Scenario configuration for the SiennaScope reference study.

All numbers here are deliberately transparent and reproducible. They describe a
synthetic three-zone test system ("Tri-Regional Interconnection") that is small
enough to reason about by hand yet rich enough to exhibit congestion, renewable
curtailment, storage arbitrage, and a multi-decade decarbonization pathway.

The same dataset (``data/raw/*.csv``) drives both this pipeline and the Julia
``SiennaScope.jl`` package, so results are directly comparable.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

# --------------------------------------------------------------------------- #
# Paths
# --------------------------------------------------------------------------- #
ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "data" / "raw"
RESULTS_DIR = ROOT / "results"

# Power base for the per-unit network model (MVA).
BASE_POWER_MVA = 100.0

# Deterministic seed so every run produces byte-identical results.
RANDOM_SEED = 20260101

# --------------------------------------------------------------------------- #
# Operational study (single weather/demand year, hourly)
# --------------------------------------------------------------------------- #
HOURS_PER_YEAR = 8760

# Coincident zonal peak demand (MW). Buses inherit a share via ``load_share``.
ZONE_PEAK_MW = {
    "Coast": 3700.0,
    "Desert": 1600.0,
    "Highlands": 1200.0,
}

# Value of lost load used to price the unserved-energy slack ($/MWh). Keeping it
# finite guarantees the LP is always feasible while making shedding a last resort.
VOLL = 9000.0

# Hourly profile shaping knobs (documented in timeseries.py).
LOAD_BASE_FRACTION = 0.46          # minimum load as a share of the annual peak
WEEKEND_DERATE = 0.92
SUMMER_PEAK_MONTHS = (6, 7, 8)
WINTER_PEAK_MONTHS = (12, 1, 2)

# Zone-level annual capacity factors for variable resources (used to calibrate
# the synthetic profiles so totals land on realistic values).
SOLAR_CF = {"Coast": 0.205, "Desert": 0.265, "Highlands": 0.215}
WIND_CF = {"Coast": 0.430, "Desert": 0.300, "Highlands": 0.380}  # Coast = offshore
HYDRO_ANNUAL_CF = 0.46             # energy-limited; shaped seasonally by runoff

# --------------------------------------------------------------------------- #
# Capacity-expansion study (multi-period)
# --------------------------------------------------------------------------- #
@dataclass(frozen=True)
class ExpansionScenario:
    name: str = "Net-Zero by 2045"
    periods: tuple[int, ...] = (2026, 2030, 2034, 2038, 2042, 2046)
    demand_growth_per_year: float = 0.018       # 1.8%/yr compound
    discount_rate: float = 0.06
    planning_reserve_margin: float = 0.15        # firm capacity above peak
    # CO2 cap as a fraction of the 2026 baseline emissions, by period.
    emissions_cap_fraction: tuple[float, ...] = (1.00, 0.72, 0.50, 0.30, 0.12, 0.0)
    # Coal is retired on policy grounds; year a unit's capacity goes to zero.
    coal_retirement_year: int = 2034
    # Representative days (per period) used to approximate annual operations.
    rep_days: tuple[str, ...] = ("summer_peak", "winter_peak", "spring_low", "fall_mid")
    rep_day_weights: tuple[float, ...] = (110.0, 80.0, 95.0, 80.0)  # ~365 days
    new_build_label_year: int = 2026


EXPANSION = ExpansionScenario()

# --------------------------------------------------------------------------- #
# Presentation metadata shared with the web "results studio"
# --------------------------------------------------------------------------- #
# Canonical technology ordering, human labels, and colors. The web app reads
# these straight out of the exported JSON so the two never drift.
TECH_META = {
    "nuclear":       {"label": "Nuclear",        "color": "#c026d3", "group": "firm",        "order": 0},
    "coal":          {"label": "Coal",           "color": "#57534e", "group": "fossil",      "order": 1},
    "gas_cc":        {"label": "Gas CC",         "color": "#0ea5e9", "group": "fossil",      "order": 2},
    "gas_ct":        {"label": "Gas CT",         "color": "#38bdf8", "group": "fossil",      "order": 3},
    "hydro":         {"label": "Hydro",          "color": "#2563eb", "group": "renewable",   "order": 4},
    "wind_onshore":  {"label": "Onshore Wind",   "color": "#14b8a6", "group": "renewable",   "order": 5},
    "wind_offshore": {"label": "Offshore Wind",  "color": "#0d9488", "group": "renewable",   "order": 6},
    "solar_pv":      {"label": "Solar PV",       "color": "#f59e0b", "group": "renewable",   "order": 7},
    "battery":       {"label": "Battery",        "color": "#a3e635", "group": "storage",     "order": 8},
    "battery_4h":    {"label": "Battery (4h)",   "color": "#a3e635", "group": "storage",     "order": 8},
    "battery_8h":    {"label": "Battery (8h)",   "color": "#84cc16", "group": "storage",     "order": 9},
    "unserved":      {"label": "Unserved",       "color": "#ef4444", "group": "unserved",    "order": 99},
    "curtailment":   {"label": "Curtailed",      "color": "#475569", "group": "curtailment", "order": 98},
}

ZONE_META = {
    "Coast":     {"color": "#38bdf8", "blurb": "Dense coastal load center; nuclear + offshore wind + gas."},
    "Desert":    {"color": "#f59e0b", "blurb": "Solar-rich exporter with midday surplus and gas backup."},
    "Highlands": {"color": "#22d3ee", "blurb": "Hydro and wind resource hub; legacy coal retiring."},
}


def tech_color(tech: str) -> str:
    return TECH_META.get(tech, {}).get("color", "#64748b")


def tech_label(tech: str) -> str:
    return TECH_META.get(tech, {}).get("label", tech.replace("_", " ").title())
