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
from ucatch.ml.tuning import TunedTabularModel


@dataclass
class PhysicsAsFeatureHybrid:
    physical: StreamflowModel
    ml: TabularStreamflowModel | TunedTabularModel
    name: str = "hybrid_scscn_ml"

    def _augment(self, catchments: list[Catchment]) -> list[Catchment]:
        if hasattr(self.physical, "predict_many"):
            flows = self.physical.predict_many(catchments)
        else:
            flows = [self.physical.predict(c) for c in catchments]
        return [replace(c, forcing=c.forcing.assign(q_scscn=q))
                for c, q in zip(catchments, flows, strict=True)]

    def fit(self, catchments: list[Catchment]) -> PhysicsAsFeatureHybrid:
        self.physical.fit(catchments)
        if "q_scscn" not in self.ml.dynamic_features:
            self.ml.dynamic_features = [*self.ml.dynamic_features, "q_scscn"]
        self.ml.fit(self._augment(catchments))
        return self

    def predict(self, catchment: Catchment) -> pd.Series:
        return self.ml.predict(self._augment([catchment])[0]).rename(self.name)
