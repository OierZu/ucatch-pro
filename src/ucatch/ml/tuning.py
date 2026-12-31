"""Hyperparameter search nested inside the fold: the held-out catchment never takes part.

GroupKFold keeps whole catchments together, so each candidate is scored on catchments it has not
seen, the same situation as an ungauged one.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field

import numpy as np
import pandas as pd
from joblib import Parallel, delayed
from sklearn.model_selection import GroupKFold, ParameterGrid

from ucatch.core.entities import Catchment
from ucatch.evaluation.metrics import kge
from ucatch.ml.models.base import TabularStreamflowModel

ModelFactory = Callable[..., TabularStreamflowModel]


def _validation_scores(factory: ModelFactory, params: dict[str, object], train: list[Catchment],
                       validation: list[Catchment]) -> list[float]:
    model = factory(**params).fit(train)
    return [kge(c.observed_q_mm, model.predict(c)) for c in validation]


@dataclass
class TunedTabularModel:
    """Picks the parameters with the best median KGE over unseen catchments, then refits on all.

    `groups` puts related catchments (nested ones) in the same inner fold; those not listed form
    their own group. `day_step` = 3 trains the candidates on every third day: consecutive days say
    almost the same and the search is about three times faster. `search_params` are fixed values used only
    while searching, e.g. fewer trees. The final fit uses every day and the full model.
    """

    name: str
    factory: ModelFactory
    grid: dict[str, list[object]]
    dynamic_features: list[str]
    groups: Mapping[str, str] = field(default_factory=dict)
    n_splits: int = 5
    day_step: int = 1
    search_params: dict[str, object] = field(default_factory=dict)
    n_jobs: int = 4
    best_params: dict[str, object] | None = field(default=None, init=False)
    search_results: pd.DataFrame | None = field(default=None, init=False)
    _model: TabularStreamflowModel | None = field(default=None, init=False)

    def fit(self, catchments: list[Catchment]) -> TunedTabularModel:
        gauged = [c for c in catchments if c.is_gauged]
        thinned = [Catchment(c.catchment_id, c.name, c.descriptors, c.forcing.iloc[::self.day_step],
                             c.observed_q_mm) for c in gauged]
        candidates = list(ParameterGrid(self.grid))
        labels = [self.groups.get(c.catchment_id, c.catchment_id) for c in gauged]
        splits = list(GroupKFold(self.n_splits).split(gauged, groups=labels))
        scores = Parallel(n_jobs=self.n_jobs)(
            delayed(_validation_scores)(self._candidate_factory, params, [thinned[i] for i in inside],
                                        [gauged[i] for i in outside])
            for params in candidates for inside, outside in splits)
        medians = []
        for i in range(len(candidates)):
            kges = np.concatenate(scores[i * len(splits):(i + 1) * len(splits)])
            # KGE is undefined for a constant prediction: count it as the worst possible one.
            medians.append(float(np.median(np.nan_to_num(kges, nan=-np.inf, neginf=-np.inf))))
        self.search_results = pd.DataFrame(candidates).assign(median_kge=medians)
        self.best_params = candidates[int(np.argmax(medians))]
        self._model = self.factory(self.dynamic_features, **self.best_params).fit(gauged)
        return self

    def _candidate_factory(self, **params: object) -> TabularStreamflowModel:
        model = self.factory(self.dynamic_features, **{**params, **self.search_params})
        if "n_jobs" in model.estimator.get_params():
            model.estimator.set_params(n_jobs=1)  # the parallelism is one level up
        return model

    def predict(self, catchment: Catchment) -> pd.Series:
        if self._model is None:
            raise RuntimeError("Model not trained")
        return self._model.predict(catchment).rename(self.name)
