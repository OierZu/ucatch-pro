"""Quality report of daily streamflow series, used to screen candidate catchments."""

from __future__ import annotations

import pandas as pd


def missing_fraction(q: pd.Series, period: tuple[str, str]) -> float:
    """Fraction of days without data; days outside the record count as missing."""
    days = pd.date_range(period[0], period[1], freq="D")
    return float(q.reindex(days).isna().mean())


def streamflow_report(df: pd.DataFrame, periods: dict[str, tuple[str, str]]) -> dict[str, float]:
    """Summary of one catchment. df needs precip_mm and q_mm on a daily index.

    The runoff ratio only uses days with observed flow. A value near or above 1 means that the
    water balance does not close: water transfers, springs, wrong area or underestimated rainfall.
    """
    q = df["q_mm"]
    valid = df.loc[q.notna() & df["precip_mm"].notna()]
    precip = valid["precip_mm"].sum()
    report = {f"missing_{name}": missing_fraction(q, period) for name, period in periods.items()}
    report["negative_days"] = int((q < 0).sum())
    report["zero_flow_fraction"] = float((q.dropna() == 0).mean())
    report["runoff_ratio"] = float(valid["q_mm"].sum() / precip) if precip > 0 else float("nan")
    return report
