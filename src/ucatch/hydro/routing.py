"""Linear-reservoir routing: S = k*Q, exact solution for a daily time step."""

from __future__ import annotations

import numpy as np
import pandas as pd


def linear_reservoir(inflow_mm: pd.Series, k_days: float, q0_mm: float = 0.0) -> pd.Series:
    """Q_t = Q_{t-1}*exp(-1/k) + I_t*(1 - exp(-1/k)). Conserves mass in the long run."""
    if k_days <= 0:
        raise ValueError("k_days must be > 0")
    alpha = np.exp(-1.0 / k_days)
    inflow = inflow_mm.fillna(0.0).to_numpy(dtype=float)
    out = np.empty_like(inflow)
    q = q0_mm
    for t, i in enumerate(inflow):
        q = q * alpha + i * (1.0 - alpha)
        out[t] = q
    return pd.Series(out, index=inflow_mm.index, name="q_routed_mm")
