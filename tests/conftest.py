"""Synthetic catchments: test the whole pipeline without real data or GDAL."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from ucatch.core.entities import Catchment, CatchmentDescriptors
from ucatch.hydro.model import SCSCNModel


def make_catchment(cid: str, cn: float, k: float, seed: int, years: int = 6) -> Catchment:
    rng = np.random.default_rng(seed)
    idx = pd.date_range("2005-01-01", periods=365 * years, freq="D")
    wet = rng.random(len(idx)) < 0.3
    precip = pd.Series(np.where(wet, rng.gamma(0.8, 12.0, len(idx)), 0.0), index=idx)
    forcing = pd.DataFrame({"precip_mm": precip,
                            "tmean_c": 12 + 8 * np.sin(2 * np.pi * idx.day_of_year / 365)})
    forcing["precip_7d"] = precip.rolling(7, min_periods=1).sum()
    desc = CatchmentDescriptors(area_km2=50 + seed * 10, mean_elev_m=300 + 40 * seed,
                                mean_slope_pct=5 + seed, cn_mean=cn, forest_frac=0.1 * (seed % 5))
    truth = SCSCNModel(k_days=k).predict(Catchment(cid, cid, desc, forcing))
    observed = (truth + 0.05 * truth.mean() + rng.normal(0, 0.05, len(idx))).clip(lower=0)
    return Catchment(cid, cid, desc, forcing, observed_q_mm=observed)


@pytest.fixture(scope="session")
def synthetic_catchments() -> dict[str, Catchment]:
    specs = [(65, 2.0), (70, 2.5), (75, 3.0), (80, 2.0), (72, 4.0), (68, 3.5), (78, 2.8)]
    return {f"C{i}": make_catchment(f"C{i}", cn, k, seed=i) for i, (cn, k) in enumerate(specs)}
