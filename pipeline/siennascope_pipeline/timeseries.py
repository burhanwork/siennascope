"""Deterministic synthesis of hourly load and variable-resource profiles.

Everything is driven by :data:`config.RANDOM_SEED`, so the entire 8,760-hour
weather/demand year is reproducible to the bit. Profiles are calibrated to the
annual capacity factors declared in :mod:`config` so downstream energy totals
land on realistic values.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from . import config

_HOURS = config.HOURS_PER_YEAR
_DAYS = _HOURS // 24

# Days in each (non-leap) month -> month index per hour.
_MONTH_LENGTHS = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]


def _month_of_hour() -> np.ndarray:
    months = []
    for m, length in enumerate(_MONTH_LENGTHS, start=1):
        months.extend([m] * length * 24)
    return np.array(months[:_HOURS])


def _hour_of_day() -> np.ndarray:
    return np.tile(np.arange(24), _DAYS)


def _day_of_week() -> np.ndarray:
    return np.repeat(np.arange(_DAYS) % 7, 24)  # 0 = Monday


@dataclass
class Profiles:
    load_system: np.ndarray                 # (8760,) MW
    load_zone: dict[str, np.ndarray]        # zone -> (8760,) MW
    solar: dict[str, np.ndarray]            # zone -> (8760,) availability [0,1]
    wind_onshore: dict[str, np.ndarray]     # zone -> (8760,) availability [0,1]
    wind_offshore: np.ndarray               # (8760,) availability [0,1] (Coast)
    hydro_daily_energy_frac: np.ndarray     # (365,) share of annual hydro energy
    month: np.ndarray
    hour_of_day: np.ndarray


def _daily_load_shape() -> np.ndarray:
    """A normalized 24-hour residential+commercial load template in [0, 1]."""
    base = np.array([
        0.58, 0.54, 0.52, 0.51, 0.53, 0.60,   # 0-5  overnight trough
        0.70, 0.82, 0.88, 0.86, 0.84, 0.85,   # 6-11 morning ramp / plateau
        0.86, 0.85, 0.84, 0.85, 0.89, 0.96,   # 12-17 afternoon build
        1.00, 0.99, 0.93, 0.84, 0.73, 0.64,   # 18-23 evening peak / decline
    ])
    return base


def _seasonal_factor(month: np.ndarray) -> np.ndarray:
    """Amplitude multiplier capturing summer-AC and winter-heating peaks."""
    factor = np.full(month.shape, 0.86)
    factor[np.isin(month, config.SUMMER_PEAK_MONTHS)] = 1.00
    factor[np.isin(month, config.WINTER_PEAK_MONTHS)] = 0.94
    # Shoulder months sit between.
    factor[np.isin(month, (5, 9))] = 0.90
    return factor


def build_profiles() -> Profiles:
    rng = np.random.default_rng(config.RANDOM_SEED)
    month = _month_of_hour()
    hod = _hour_of_day()
    dow = _day_of_week()

    # ---- Demand --------------------------------------------------------- #
    daily = _daily_load_shape()[hod]
    seasonal = _seasonal_factor(month)
    weekend = np.where(dow >= 5, config.WEEKEND_DERATE, 1.0)
    noise = 1.0 + rng.normal(0.0, 0.018, _HOURS)
    raw = daily * seasonal * weekend * noise
    # Rescale so the annual maximum equals 1.0 and the trough respects the floor.
    raw = config.LOAD_BASE_FRACTION + (1.0 - config.LOAD_BASE_FRACTION) * (
        (raw - raw.min()) / (raw.max() - raw.min())
    )
    system_peak = sum(config.ZONE_PEAK_MW.values())
    load_system = raw * system_peak

    load_zone = {
        z: raw * peak for z, peak in config.ZONE_PEAK_MW.items()
    }

    # ---- Solar ---------------------------------------------------------- #
    solar = {}
    for zone, target_cf in config.SOLAR_CF.items():
        # Daylight bell centered at noon, width widening in summer.
        summer = np.isin(month, config.SUMMER_PEAK_MONTHS)
        winter = np.isin(month, config.WINTER_PEAK_MONTHS)
        half_width = np.where(summer, 7.0, np.where(winter, 4.5, 6.0))
        peak_irr = np.where(summer, 1.0, np.where(winter, 0.62, 0.85))
        bell = np.clip(1.0 - ((hod - 12.5) / half_width) ** 2, 0.0, None)
        shape = bell * peak_irr * (1.0 + rng.normal(0.0, 0.05, _HOURS))
        shape = np.clip(shape, 0.0, 1.0)
        shape *= target_cf / shape.mean()
        solar[zone] = np.clip(shape, 0.0, 1.0)

    # ---- Wind (AR(1) around the target capacity factor) ----------------- #
    def _ar1_series(target_cf: float, rho: float, vol: float) -> np.ndarray:
        z = np.zeros(_HOURS)
        eps = rng.normal(0.0, vol, _HOURS)
        for t in range(1, _HOURS):
            z[t] = rho * z[t - 1] + eps[t]
        # Logistic squashing keeps availability in (0, 1); shift to hit the CF.
        avail = 1.0 / (1.0 + np.exp(-z))
        avail *= target_cf / avail.mean()
        return np.clip(avail, 0.0, 1.0)

    wind_onshore = {
        z: _ar1_series(config.WIND_CF[z], rho=0.92, vol=0.45)
        for z in ("Desert", "Highlands")
    }
    # Coast onshore is not used as a resource here; provide a placeholder so the
    # mapping is total over zones.
    wind_onshore["Coast"] = _ar1_series(0.30, rho=0.92, vol=0.45)
    wind_offshore = _ar1_series(config.WIND_CF["Coast"], rho=0.95, vol=0.40)

    # ---- Hydro seasonal energy budget (spring runoff) ------------------- #
    day_month = np.repeat(
        np.concatenate([[m] * d for m, d in enumerate(_MONTH_LENGTHS, start=1)]), 1
    )[:_DAYS]
    runoff_shape = {
        1: 0.6, 2: 0.6, 3: 0.9, 4: 1.4, 5: 1.7, 6: 1.6,
        7: 1.1, 8: 0.9, 9: 0.8, 10: 0.8, 11: 0.7, 12: 0.6,
    }
    daily_weight = np.array([runoff_shape[m] for m in day_month])
    hydro_daily_energy_frac = daily_weight / daily_weight.sum()

    return Profiles(
        load_system=load_system,
        load_zone=load_zone,
        solar=solar,
        wind_onshore=wind_onshore,
        wind_offshore=wind_offshore,
        hydro_daily_energy_frac=hydro_daily_energy_frac,
        month=month,
        hour_of_day=hod,
    )


def availability_for_generator(profiles: Profiles, tech: str, zone: str) -> np.ndarray:
    """Map a generator's (tech, zone) to its hourly availability factor."""
    if tech == "solar_pv":
        return profiles.solar[zone]
    if tech == "wind_onshore":
        return profiles.wind_onshore[zone]
    if tech == "wind_offshore":
        return profiles.wind_offshore
    return np.ones(_HOURS)
