"""Regional version of the continuous SCS-CN model (soil moisture + baseflow)."""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from ucatch.core.entities import Catchment
from ucatch.hydro.continuous_scs import (
    ContinuousSCSParameters,
    as_columns,
    calibrate_continuous,
    potential_retention_mm,
    simulate,
)
from ucatch.regional.donors import rank_donors
from ucatch.regional.transfer import DEFAULT_SIMILARITY, inverse_distance_weights, similarity_vector

ContinuousCache = dict[tuple[str, pd.Timestamp, pd.Timestamp], ContinuousSCSParameters]


@dataclass
class RegionalContinuousSCSCN:
    """Runs the target catchment with each donor's parameters and averages the hydrographs.

    Averaging the flows, not the parameters, keeps every parameter set as it was calibrated.
    As in RegionalSCSCN, a catchment is never its own donor.
    """

    n_donors: int = 10
    similarity: tuple[str, ...] = DEFAULT_SIMILARITY
    cache: ContinuousCache = field(default_factory=dict)
    name: str = "scs_cn_continuous"
    _parameters: dict[str, ContinuousSCSParameters] = field(default_factory=dict, init=False)
    _descriptors: pd.DataFrame | None = field(default=None, init=False)

    def fit(self, catchments: list[Catchment]) -> RegionalContinuousSCSCN:
        self._parameters, descriptors = {}, {}
        for c in (c for c in catchments if c.is_gauged):
            key = (c.catchment_id, c.forcing.index[0], c.forcing.index[-1])
            if key not in self.cache:
                self.cache[key] = calibrate_continuous(c)
            self._parameters[c.catchment_id] = self.cache[key]
            descriptors[c.catchment_id] = similarity_vector(c, self.similarity)
        self._descriptors = pd.DataFrame(descriptors).T
        return self

    def donor_weights(self, catchment: Catchment) -> pd.Series:
        if self._descriptors is None:
            raise RuntimeError("Call fit() before predict()")
        candidates = self._descriptors.drop(index=catchment.catchment_id, errors="ignore")
        return inverse_distance_weights(
            rank_donors(similarity_vector(catchment, self.similarity), candidates, self.n_donors))

    def predict(self, catchment: Catchment) -> pd.Series:
        return self.predict_many([catchment])[0]

    def predict_many(self, catchments: list[Catchment]) -> list[pd.Series]:
        """Same result as calling predict one by one, in a single pass over the days."""
        index = catchments[0].forcing.index
        if any(not c.forcing.index.equals(index) for c in catchments):
            return [self.predict(c) for c in catchments]
        weights = [self.donor_weights(c) for c in catchments]
        columns = np.repeat(np.arange(len(catchments)), [len(w) for w in weights])
        parameters = as_columns([self._parameters[d] for w in weights for d in w.index])
        retention = np.array([potential_retention_mm(c.descriptors.cn_mean) for c in catchments])
        precip, pet = (np.column_stack([c.forcing[name] for c in catchments])[:, columns]
                       for name in ("precip_mm", "pet_mm"))
        flows = simulate(precip, pet, retention[columns], parameters)
        return [pd.Series(flows[:, columns == i] @ w.to_numpy(), index=index, name=self.name)
                for i, w in enumerate(weights)]
