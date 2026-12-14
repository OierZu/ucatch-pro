"""Unit conversions. The whole engine works in mm/day; m3/s only at input/output."""

SECONDS_PER_DAY = 86_400.0


def m3s_to_mm_day(q_m3s: float, area_km2: float) -> float:
    return q_m3s * SECONDS_PER_DAY / (area_km2 * 1e6) * 1e3


def mm_day_to_m3s(q_mm: float, area_km2: float) -> float:
    return q_mm / 1e3 * area_km2 * 1e6 / SECONDS_PER_DAY
