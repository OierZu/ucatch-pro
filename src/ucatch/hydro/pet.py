"""Potential evapotranspiration from temperature (Hargreaves and Samani, 1985)."""

from __future__ import annotations

import numpy as np
import pandas as pd

SOLAR_CONSTANT = 0.0820  # MJ m-2 min-1
MJ_TO_MM = 0.408         # evaporation equivalent of 1 MJ m-2


def extraterrestrial_radiation_mm(day_of_year: np.ndarray, latitude_deg: float) -> np.ndarray:
    """Daily extraterrestrial radiation as mm/day of evaporation (FAO-56, eq. 21)."""
    lat = np.radians(latitude_deg)
    angle = 2 * np.pi * np.asarray(day_of_year, dtype=float) / 365
    inverse_distance = 1 + 0.033 * np.cos(angle)
    declination = 0.409 * np.sin(angle - 1.39)
    sunset = np.arccos(np.clip(-np.tan(lat) * np.tan(declination), -1.0, 1.0))
    ra_mj = (24 * 60 / np.pi) * SOLAR_CONSTANT * inverse_distance * (
        sunset * np.sin(lat) * np.sin(declination)
        + np.cos(lat) * np.cos(declination) * np.sin(sunset))
    return MJ_TO_MM * ra_mj


def hargreaves(tmean_c: pd.Series, tmin_c: pd.Series, tmax_c: pd.Series,
               latitude_deg: float) -> pd.Series:
    """Daily PET in mm/day. The input series need a daily DatetimeIndex."""
    ra = extraterrestrial_radiation_mm(tmean_c.index.day_of_year.to_numpy(), latitude_deg)
    daily_range = (tmax_c - tmin_c).clip(lower=0.0)
    pet = 0.0023 * ra * (tmean_c + 17.8) * np.sqrt(daily_range)
    return pet.clip(lower=0.0).rename("pet_mm")
