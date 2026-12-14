"""Full physical model as a StreamflowModel (SCS-CN + linear reservoir)."""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from ucatch.core.entities import Catchment
from ucatch.hydro.routing import linear_reservoir
from ucatch.hydro.scs_cn import runoff_series


@dataclass
class SCSCNModel:
    """No local calibration: CN comes from the descriptors; k can be regionalised.

    For ungauged catchments, `fit` never tunes anything on the target catchment.
    Calibration on donor catchments lives in `ucatch.regional`.
    """

    k_days: float = 2.5
    ia_ratio: float = 0.2
    dynamic_amc: bool = True
    name: str = "scs_cn"

    def fit(self, catchments: list[Catchment]) -> SCSCNModel:
        return self

    def predict(self, catchment: Catchment) -> pd.Series:
        runoff = runoff_series(catchment.forcing["precip_mm"], catchment.descriptors.cn_mean,
                               self.ia_ratio, self.dynamic_amc)
        return linear_reservoir(runoff, self.k_days).rename(self.name)
