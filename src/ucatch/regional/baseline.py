"""Trivial benchmark that every model has to beat."""

from __future__ import annotations

from dataclasses import dataclass, field

import pandas as pd

from ucatch.core.entities import Catchment


@dataclass
class DonorClimatology:
    """Mean flow of the training catchments for each day of the year (15-day smoothing)."""

    window: int = 15
    name: str = "donor_climatology"
    _by_day: pd.Series | None = field(default=None, init=False)

    def fit(self, catchments: list[Catchment]) -> DonorClimatology:
        per_catchment = [c.observed_q_mm.groupby(c.observed_q_mm.index.day_of_year).mean()
                         for c in catchments if c.is_gauged]
        mean = pd.concat(per_catchment, axis=1).mean(axis=1).reindex(range(1, 367)).interpolate()
        around_new_year = pd.concat([mean.iloc[-self.window:], mean, mean.iloc[:self.window]])
        smooth = around_new_year.rolling(self.window, center=True).mean()
        self._by_day = smooth.iloc[self.window:-self.window]
        return self

    def predict(self, catchment: Catchment) -> pd.Series:
        if self._by_day is None:
            raise RuntimeError("Model not trained")
        index = catchment.forcing.index
        return pd.Series(self._by_day.loc[index.day_of_year].to_numpy(), index=index, name=self.name)
