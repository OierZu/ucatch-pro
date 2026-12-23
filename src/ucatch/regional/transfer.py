"""Regional SCS-CN: parameters calibrated on donors and transferred to the target catchment."""

from __future__ import annotations

from dataclasses import dataclass, field, replace

import numpy as np
import pandas as pd

from ucatch.core.entities import Catchment
from ucatch.hydro.calibration import SCSCNParameters, calibrate
from ucatch.hydro.model import SCSCNModel
from ucatch.hydro.scs_cn import MAX_CN
from ucatch.regional.donors import rank_donors

DEFAULT_SIMILARITY = ("area_km2", "mean_elev_m", "mean_slope_pct", "forest_frac", "aridity_index")
CalibrationCache = dict[tuple[str, pd.Timestamp, pd.Timestamp], SCSCNParameters]


def inverse_distance_weights(distances: pd.Series, power: float = 1.0) -> pd.Series:
    """Weights that sum to 1. A donor at distance 0 does not produce infinities."""
    raw = 1.0 / (distances + 1e-6) ** power
    return raw / raw.sum()


def similarity_vector(c: Catchment, similarity: tuple[str, ...]) -> pd.Series:
    values = pd.Series(c.descriptors.as_dict())[list(similarity)]
    if "area_km2" in values:
        values["area_km2"] = np.log10(values["area_km2"])  # areas span orders of magnitude
    return values


@dataclass
class RegionalSCSCN:
    """SCS-CN for ungauged catchments.

    A catchment is never its own donor. When this model feeds a hybrid, the training catchments
    therefore get transferred parameters too, with the same kind of error as the real target.

    `cache` may be shared between folds: calibrating one donor over one period does not depend
    on which catchment is held out.
    """

    n_donors: int = 5
    similarity: tuple[str, ...] = DEFAULT_SIMILARITY
    ia_ratio: float = 0.2
    dynamic_amc: bool = True
    cache: CalibrationCache = field(default_factory=dict)
    name: str = "scs_cn_regional"
    _parameters: pd.DataFrame | None = field(default=None, init=False)
    _descriptors: pd.DataFrame | None = field(default=None, init=False)

    def fit(self, catchments: list[Catchment]) -> RegionalSCSCN:
        parameters, descriptors = {}, {}
        for c in (c for c in catchments if c.is_gauged):
            key = (c.catchment_id, c.forcing.index[0], c.forcing.index[-1])
            if key not in self.cache:
                self.cache[key] = calibrate(c, self.ia_ratio, self.dynamic_amc)
            parameters[c.catchment_id] = vars(self.cache[key])
            descriptors[c.catchment_id] = similarity_vector(c, self.similarity)
        self._parameters = pd.DataFrame(parameters).T
        self._descriptors = pd.DataFrame(descriptors).T
        return self

    def transfer(self, catchment: Catchment) -> SCSCNParameters:
        """Inverse-distance weighted mean over the most similar donors (geometric for k)."""
        if self._parameters is None:
            raise RuntimeError("Call fit() before predict()")
        candidates = self._descriptors.drop(index=catchment.catchment_id, errors="ignore")
        donors = rank_donors(similarity_vector(catchment, self.similarity), candidates, self.n_donors)
        weights = inverse_distance_weights(donors)
        chosen = self._parameters.loc[donors.index]
        return SCSCNParameters(
            cn_factor=float((chosen["cn_factor"] * weights).sum()),
            k_days=float(np.exp((np.log(chosen["k_days"]) * weights).sum())),
        )

    def predict(self, catchment: Catchment) -> pd.Series:
        p = self.transfer(catchment)
        cn = min(catchment.descriptors.cn_mean * p.cn_factor, MAX_CN)
        scaled = replace(catchment, descriptors=replace(catchment.descriptors, cn_mean=cn))
        return SCSCNModel(p.k_days, self.ia_ratio, self.dynamic_amc).predict(scaled).rename(self.name)
