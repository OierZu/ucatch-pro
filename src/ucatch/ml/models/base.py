"""Common adapter: any sklearn estimator is wrapped as a tabular StreamflowModel."""

from __future__ import annotations

from dataclasses import dataclass, field

import pandas as pd
from sklearn.base import RegressorMixin
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from ucatch.core.entities import Catchment


@dataclass
class TabularStreamflowModel:
    """Concatenates dynamic forcings + static descriptors and trains a regressor.

    The scaler lives INSIDE the Pipeline: it is fitted on training catchments only.
    """

    name: str
    estimator: RegressorMixin
    dynamic_features: list[str]
    static_features: list[str]
    pipeline: Pipeline | None = field(default=None, init=False)

    def _design_matrix(self, c: Catchment) -> pd.DataFrame:
        x = c.forcing[self.dynamic_features].copy()
        static = c.descriptors.as_dict()
        for f in self.static_features:
            x[f] = static[f]
        return x

    def fit(self, catchments: list[Catchment]) -> TabularStreamflowModel:
        xs, ys = [], []
        for c in catchments:
            if not c.is_gauged:
                continue
            x = self._design_matrix(c)
            y = c.observed_q_mm.reindex(x.index)
            mask = x.notna().all(axis=1) & y.notna()
            xs.append(x[mask])
            ys.append(y[mask])
        self.pipeline = Pipeline([("scale", StandardScaler()), ("model", self.estimator)])
        self.pipeline.fit(pd.concat(xs), pd.concat(ys))
        return self

    def predict(self, catchment: Catchment) -> pd.Series:
        if self.pipeline is None:
            raise RuntimeError("Model not trained")
        x = self._design_matrix(catchment).ffill().fillna(0.0)
        pred = self.pipeline.predict(x).clip(min=0.0)
        return pd.Series(pred, index=x.index, name=self.name)
