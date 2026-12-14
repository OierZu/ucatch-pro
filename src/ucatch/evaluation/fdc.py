"""Flow duration curve (FDC)."""

from __future__ import annotations

import numpy as np
import pandas as pd


def flow_duration_curve(q: pd.Series) -> pd.DataFrame:
    """Return exceedance probability (%) and flows sorted in descending order (Weibull)."""
    values = np.sort(q.dropna().to_numpy(float))[::-1]
    exceedance = 100.0 * np.arange(1, len(values) + 1) / (len(values) + 1)
    return pd.DataFrame({"exceedance_pct": exceedance, "q": values})
