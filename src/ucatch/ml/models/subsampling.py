"""Pieces shared by the models that cannot digest every day of every catchment."""

from __future__ import annotations

import numpy as np
from sklearn.base import BaseEstimator, RegressorMixin, clone
from sklearn.compose import TransformedTargetRegressor


class SubsampledRegressor(RegressorMixin, BaseEstimator):
    """Fits the wrapped regressor on at most max_samples random rows."""

    def __init__(self, regressor: RegressorMixin, max_samples: int, random_state: int = 42) -> None:
        self.regressor = regressor
        self.max_samples = max_samples
        self.random_state = random_state

    def fit(self, x: np.ndarray, y: np.ndarray) -> SubsampledRegressor:
        x, y = np.asarray(x), np.asarray(y)
        if len(x) > self.max_samples:
            rows = np.random.default_rng(self.random_state).choice(len(x), self.max_samples, replace=False)
            x, y = x[rows], y[rows]
        self.regressor_ = clone(self.regressor).fit(x, y)
        return self

    def predict(self, x: np.ndarray) -> np.ndarray:
        return self.regressor_.predict(np.asarray(x))


def _square_positive(y: np.ndarray) -> np.ndarray:
    return np.clip(y, 0.0, None) ** 2


def on_square_root(regressor: RegressorMixin) -> TransformedTargetRegressor:
    """Learn the square root of the flow: floods weigh less and low flows more."""
    return TransformedTargetRegressor(regressor, func=np.sqrt, inverse_func=_square_positive,
                                      check_inverse=False)
