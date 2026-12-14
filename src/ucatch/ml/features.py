"""Feature engineering. Causal transformations only (never look ahead)."""

from __future__ import annotations

import pandas as pd


def add_antecedent_precip(df: pd.DataFrame, windows: tuple[int, ...] = (3, 7, 30),
                          col: str = "precip_mm", id_col: str = "catchment_id") -> pd.DataFrame:
    """Rainfall accumulated over past windows, per catchment (never across catchments)."""
    out = df.copy()
    grouped = out.groupby(id_col)[col]
    for w in windows:
        out[f"precip_{w}d"] = grouped.transform(lambda s, w=w: s.rolling(w, min_periods=1).sum())
    return out
