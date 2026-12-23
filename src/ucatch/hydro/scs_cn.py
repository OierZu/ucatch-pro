"""Daily SCS-CN runoff generation with antecedent moisture condition (AMC) adjustment."""

from __future__ import annotations

import numpy as np
import pandas as pd

# 5-day antecedent rainfall thresholds (mm), growing season (USDA NEH-4).
AMC_DRY_MM = 35.6
AMC_WET_MM = 53.3

MAX_CN = 98.0  # impervious surfaces; upper bound when a CN factor is applied


def cn_for_amc(cn_ii: float | np.ndarray, amc: str) -> np.ndarray:
    """Convert CN(II) to CN(I) or CN(III) (Chow et al., 1988)."""
    cn_ii = np.asarray(cn_ii, dtype=float)
    if amc == "I":
        return 4.2 * cn_ii / (10.0 - 0.058 * cn_ii)
    if amc == "III":
        return 23.0 * cn_ii / (10.0 + 0.13 * cn_ii)
    return cn_ii


def direct_runoff_mm(precip_mm: np.ndarray, cn: np.ndarray, ia_ratio: float = 0.2) -> np.ndarray:
    """Q = (P - Ia)^2 / (P - Ia + S) if P > Ia, with S = 25400/CN - 254 (mm)."""
    s = 25400.0 / np.clip(cn, 1.0, 100.0) - 254.0
    ia = ia_ratio * s
    excess = np.maximum(precip_mm - ia, 0.0)
    return np.where(excess > 0, excess**2 / (excess + s), 0.0)


def runoff_series(precip: pd.Series, cn_ii: float, ia_ratio: float = 0.2,
                  dynamic_amc: bool = True) -> pd.Series:
    """Daily direct runoff; with dynamic_amc, CN varies with rainfall over the previous 5 days."""
    p = precip.fillna(0.0).to_numpy(dtype=float)
    if dynamic_amc:
        p5 = precip.fillna(0.0).rolling(5, min_periods=1).sum().shift(1).fillna(0.0).to_numpy()
        cn = np.where(p5 < AMC_DRY_MM, cn_for_amc(cn_ii, "I"),
                      np.where(p5 > AMC_WET_MM, cn_for_amc(cn_ii, "III"), cn_ii))
    else:
        cn = np.full_like(p, cn_ii)
    return pd.Series(direct_runoff_mm(p, cn, ia_ratio), index=precip.index, name="runoff_mm")
