"""Hybrid model: ML learns the physical model's residual (or uses its output as a feature).

Recommended MVP variant: 'physics-as-feature' -> q_scscn is added to the forcings and
a standard RF/XGB is trained. Simpler, and it usually beats pure residual learning.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

import pandas as pd

from ucatch.core.entities import Catchment
from ucatch.core.protocols import StreamflowModel
from ucatch.ml.models.base import TabularStreamflowModel


@dataclass
class PhysicsAsFeatureHybrid:
    physical: StreamflowModel
    ml: TabularStreamflowModel
    name: str = "hybrid_scscn_ml"

    def _augment(self, c: Catchment) -> Catchment:
        forcing = c.forcing.copy()
        forcing["q_scscn"] = self.physical.predict(c)
        return replace(c, forcing=forcing)

    def fit(self, catchments: list[Catchment]) -> PhysicsAsFeatureHybrid:
        self.physical.fit(catchments)
        if "q_scscn" not in self.ml.dynamic_features:
            self.ml.dynamic_features = [*self.ml.dynamic_features, "q_scscn"]
        self.ml.fit([self._augment(c) for c in catchments])
        return self

    def predict(self, catchment: Catchment) -> pd.Series:
        return self.ml.predict(self._augment(catchment)).rename(self.name)
