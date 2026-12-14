"""Applicability domain: warns when the target catchment does not resemble the training catchments.

Method: Mahalanobis distance in static-descriptor space. Thresholds come from the
leave-one-out distance distribution of the training catchments themselves, so there are
no magic numbers.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from ucatch.core.entities import Reliability


@dataclass
class ApplicabilityDomain:
    warn_quantile: float = 0.95
    block_quantile: float = 0.99
    _mean: np.ndarray | None = None
    _inv_cov: np.ndarray | None = None
    _thresholds: tuple[float, float] | None = None
    _features: list[str] | None = None

    def fit(self, descriptors: pd.DataFrame) -> ApplicabilityDomain:
        """descriptors: one row per training catchment, columns = attributes."""
        x = descriptors.to_numpy(float)
        self._features = list(descriptors.columns)
        self._mean = x.mean(axis=0)
        self._inv_cov = np.linalg.pinv(np.cov(x, rowvar=False))  # pinv: robust with few catchments
        loo = [self._distance_with(np.delete(x, i, axis=0), x[i]) for i in range(len(x))]
        self._thresholds = (float(np.quantile(loo, self.warn_quantile)),
                            float(np.quantile(loo, self.block_quantile)))
        return self

    @staticmethod
    def _distance_with(ref: np.ndarray, point: np.ndarray) -> float:
        diff = point - ref.mean(axis=0)
        inv = np.linalg.pinv(np.cov(ref, rowvar=False))
        return float(np.sqrt(diff @ inv @ diff))

    def distance(self, target: pd.Series) -> float:
        diff = target[self._features].to_numpy(float) - self._mean
        return float(np.sqrt(diff @ self._inv_cov @ diff))

    def assess(self, target: pd.Series) -> tuple[Reliability, float]:
        if self._thresholds is None:
            raise RuntimeError("Call fit() before assess()")
        d = self.distance(target)
        warn, block = self._thresholds
        if d > block:
            return Reliability.UNRELIABLE, d
        if d > warn:
            return Reliability.WARNING, d
        return Reliability.OK, d
