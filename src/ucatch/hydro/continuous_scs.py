"""Continuous SCS-CN: the curve number sets the size of a soil store that fills and dries.

Replaces the three AMC classes with a daily water balance and adds baseflow:

    deficit     D  = capacity - V                     capacity = capacity_factor * S(CN II)
    direct flow Q  = (P - 0.2 D)^2 / (P + 0.8 D)       the SCS equation with the current deficit
    evaporation E  = et_factor * PET * min(1, V / (0.6 capacity))
    percolation G  = percolation_rate * V * (V / capacity)^3
    streamflow     = reservoir(Q, k_quick) + reservoir(G, k_slow)

Everything is in mm and days. The code runs many columns at once: either one catchment with many
parameter sets (calibration) or many catchments with one set each (prediction).
"""

from __future__ import annotations

from dataclasses import astuple, dataclass

import numpy as np
from scipy.stats import qmc

from ucatch.core.entities import Catchment

IA_RATIO = 0.2
STRESS_POINT = 0.6      # fraction of the capacity below which evaporation is water-limited
INITIAL_FILLING = 0.5   # forgotten during the warm-up year


@dataclass(frozen=True)
class ContinuousSCSParameters:
    capacity_factor: float
    et_factor: float
    percolation_rate: float
    k_quick: float
    k_slow: float


# Search ranges, sampled in log space.
BOUNDS = {
    "capacity_factor": (0.5, 6.0),
    "et_factor": (0.5, 2.0),
    "percolation_rate": (0.002, 0.3),
    "k_quick": (1.0, 15.0),
    "k_slow": (15.0, 200.0),
}


def potential_retention_mm(cn_ii: float) -> float:
    return 25400.0 / cn_ii - 254.0


def simulate(precip: np.ndarray, pet: np.ndarray, retention_mm: np.ndarray | float,
             parameters: np.ndarray) -> np.ndarray:
    """Daily streamflow, shape (days, n).

    precip and pet have shape (days, 1) or (days, n); parameters has shape (5, n), in the order
    of ContinuousSCSParameters. Missing forcings count as 0.
    """
    capacity_factor, et_factor, percolation_rate, k_quick, k_slow = parameters
    capacity = capacity_factor * retention_mm
    keep_quick, keep_slow = np.exp(-1.0 / k_quick), np.exp(-1.0 / k_slow)
    precip, pet = np.nan_to_num(precip), np.nan_to_num(pet)

    soil = INITIAL_FILLING * capacity
    quick, slow = np.zeros_like(capacity), np.zeros_like(capacity)
    out = np.empty((len(precip), len(capacity)))
    for day in range(len(precip)):
        deficit = capacity - soil
        excess = np.maximum(precip[day] - IA_RATIO * deficit, 0.0)
        direct = excess * excess / (excess + deficit + 1e-9)
        soil = soil + precip[day] - direct
        spill = np.maximum(soil - capacity, 0.0)
        soil = soil - spill
        filling = soil / capacity
        soil = soil - np.minimum(et_factor * pet[day] * np.minimum(filling / STRESS_POINT, 1.0), soil)
        filling = soil / capacity
        percolation = percolation_rate * soil * filling * filling * filling
        soil = soil - percolation
        quick = quick * keep_quick + (direct + spill) * (1.0 - keep_quick)
        slow = slow * keep_slow + percolation * (1.0 - keep_slow)
        out[day] = quick + slow
    return out


def _kge_by_column(obs: np.ndarray, sim: np.ndarray) -> np.ndarray:
    o, s = obs - obs.mean(), sim - sim.mean(axis=0)
    std = np.maximum(sim.std(axis=0), 1e-12)
    r = (o[:, None] * s).mean(axis=0) / (obs.std() * std)
    return 1.0 - np.sqrt((r - 1) ** 2 + (std / obs.std() - 1) ** 2
                         + (sim.mean(axis=0) / obs.mean() - 1) ** 2)


def sample_parameters(n: int, seed: int = 42) -> np.ndarray:
    """Latin hypercube over BOUNDS, shape (5, n)."""
    low, high = np.log(np.array(list(BOUNDS.values()))).T
    unit = qmc.LatinHypercube(d=len(BOUNDS), rng=np.random.default_rng(seed)).random(n)
    return np.exp(low + unit * (high - low)).T


def calibrate_continuous(catchment: Catchment, n_samples: int = 3000, warmup_days: int = 365,
                         seed: int = 42) -> ContinuousSCSParameters:
    """Best of a fixed Latin hypercube sample, by the mean KGE of flow and of its square root.

    Plain KGE only sees floods. The square root makes recessions and low flows count.
    """
    if not catchment.is_gauged:
        raise ValueError(f"{catchment.catchment_id}: cannot calibrate without observed flow")
    candidates = sample_parameters(n_samples, seed)
    forcing = catchment.forcing
    sim = simulate(forcing[["precip_mm"]].to_numpy(float), forcing[["pet_mm"]].to_numpy(float),
                   potential_retention_mm(catchment.descriptors.cn_mean), candidates)
    obs = catchment.observed_q_mm.reindex(forcing.index).to_numpy(float)
    valid = ~np.isnan(obs)
    valid[:warmup_days] = False
    obs, sim = obs[valid], sim[valid]
    score = _kge_by_column(obs, sim) + _kge_by_column(np.sqrt(obs), np.sqrt(sim))
    return ContinuousSCSParameters(*(float(v) for v in candidates[:, int(np.argmax(score))]))


def as_columns(parameters: list[ContinuousSCSParameters]) -> np.ndarray:
    return np.array([astuple(p) for p in parameters]).T
