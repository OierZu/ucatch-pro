"""Donor catchment selection by physiographic similarity (standardised Euclidean distance)."""

from __future__ import annotations

import pandas as pd


def rank_donors(target: pd.Series, candidates: pd.DataFrame, n: int = 3) -> pd.Series:
    """Return the n most similar catchments (index = catchment_id, value = distance)."""
    mu, sd = candidates.mean(), candidates.std(ddof=0).replace(0, 1.0)
    z_cand = (candidates - mu) / sd
    z_target = (target[candidates.columns] - mu) / sd
    dist = ((z_cand - z_target) ** 2).sum(axis=1) ** 0.5
    return dist.nsmallest(n)
