"""Hydrological metrics. Observed/simulated series are aligned and NaNs dropped first."""

from __future__ import annotations

import numpy as np
import pandas as pd


def _align(obs: pd.Series, sim: pd.Series) -> tuple[np.ndarray, np.ndarray]:
    df = pd.concat([obs.rename("obs"), sim.rename("sim")], axis=1, join="inner").dropna()
    if df.empty:
        raise ValueError("No overlapping data between observed and simulated")
    return df["obs"].to_numpy(float), df["sim"].to_numpy(float)


def nse(obs: pd.Series, sim: pd.Series) -> float:
    o, s = _align(obs, sim)
    return float(1.0 - np.sum((s - o) ** 2) / np.sum((o - o.mean()) ** 2))


def kge(obs: pd.Series, sim: pd.Series) -> float:
    """KGE (Gupta et al., 2009)."""
    o, s = _align(obs, sim)
    r = np.corrcoef(o, s)[0, 1]
    alpha = s.std() / o.std()
    beta = s.mean() / o.mean()
    return float(1.0 - np.sqrt((r - 1) ** 2 + (alpha - 1) ** 2 + (beta - 1) ** 2))


def rmse(obs: pd.Series, sim: pd.Series) -> float:
    o, s = _align(obs, sim)
    return float(np.sqrt(np.mean((s - o) ** 2)))


def mae(obs: pd.Series, sim: pd.Series) -> float:
    o, s = _align(obs, sim)
    return float(np.mean(np.abs(s - o)))


def pbias(obs: pd.Series, sim: pd.Series) -> float:
    """Positive = overestimation (convention: 100*sum(sim-obs)/sum(obs))."""
    o, s = _align(obs, sim)
    return float(100.0 * np.sum(s - o) / np.sum(o))


def r2(obs: pd.Series, sim: pd.Series) -> float:
    o, s = _align(obs, sim)
    return float(np.corrcoef(o, s)[0, 1] ** 2)


ALL_METRICS = {"NSE": nse, "KGE": kge, "RMSE": rmse, "MAE": mae, "PBIAS": pbias, "R2": r2}


def evaluate(obs: pd.Series, sim: pd.Series) -> dict[str, float]:
    return {name: fn(obs, sim) for name, fn in ALL_METRICS.items()}
