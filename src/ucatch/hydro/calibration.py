"""Calibration of the SCS-CN model on one gauged (donor) catchment."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from ucatch.core.entities import Catchment
from ucatch.evaluation.metrics import kge
from ucatch.hydro.routing import linear_reservoir
from ucatch.hydro.scs_cn import MAX_CN, runoff_series

CN_FACTORS = np.round(np.arange(0.70, 1.71, 0.05), 2)  # MAX_CN caps the product
K_DAYS = np.round(np.geomspace(1.0, 60.0, 14), 2)


@dataclass(frozen=True)
class SCSCNParameters:
    cn_factor: float
    k_days: float


def calibrate(catchment: Catchment, ia_ratio: float = 0.2, dynamic_amc: bool = True,
              warmup_days: int = 365) -> SCSCNParameters:
    """Grid search of the CN factor and k that maximise KGE, skipping the warm-up.

    Two parameters and a cheap model: a grid is reproducible and cannot get stuck in the flat
    regions that appear when a low CN produces no runoff at all.
    """
    if not catchment.is_gauged:
        raise ValueError(f"{catchment.catchment_id}: cannot calibrate without observed flow")
    precip = catchment.forcing["precip_mm"]
    obs = catchment.observed_q_mm.iloc[warmup_days:]
    best, best_score = SCSCNParameters(1.0, 2.5), -np.inf
    for factor in CN_FACTORS:
        cn = min(catchment.descriptors.cn_mean * factor, MAX_CN)
        runoff = runoff_series(precip, cn, ia_ratio, dynamic_amc)
        if runoff.sum() == 0:
            continue
        for k in K_DAYS:
            score = kge(obs, linear_reservoir(runoff, k))
            if score > best_score:
                best, best_score = SCSCNParameters(float(factor), float(k)), score
    return best
