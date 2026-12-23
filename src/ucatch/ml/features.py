"""Feature engineering. Causal transformations only (never look ahead)."""

from __future__ import annotations

import re

import pandas as pd


def add_antecedent_precip(df: pd.DataFrame, windows: tuple[int, ...] = (3, 7, 30),
                          col: str = "precip_mm", id_col: str = "catchment_id") -> pd.DataFrame:
    """Rainfall accumulated over past windows, per catchment (never across catchments)."""
    out = df.copy()
    grouped = out.groupby(id_col)[col]
    for w in windows:
        out[f"precip_{w}d"] = grouped.transform(lambda s, w=w: s.rolling(w, min_periods=1).sum())
    return out


def derive_features(forcing: pd.DataFrame, names: list[str]) -> pd.DataFrame:
    """Add the rolling features listed in `names` to the forcings of ONE catchment.

    `precip_<n>d` is the rainfall total of the last n days and `<forcing>_<n>d` the mean of any
    other forcing, both including the current day. Names that are already columns stay as they are.
    """
    out = forcing.copy()
    for name in names:
        if name in out.columns:
            continue
        match = re.fullmatch(r"(\w+)_(\d+)d", name)
        source = "precip_mm" if match and match[1] == "precip" else match and match[1]
        if source not in forcing.columns:
            raise ValueError(f"Cannot derive feature '{name}' from {list(forcing.columns)}")
        rolling = forcing[source].rolling(int(match[2]), min_periods=1)
        out[name] = rolling.sum() if source == "precip_mm" else rolling.mean()
    return out
