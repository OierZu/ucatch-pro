"""Contracts every model must satisfy. The GUI and services only know these interfaces."""

from __future__ import annotations

from typing import Protocol, runtime_checkable

import pandas as pd

from ucatch.core.entities import Catchment


@runtime_checkable
class StreamflowModel(Protocol):
    """Any model (physical, ML or hybrid) producing daily streamflow in mm/day."""

    name: str

    def fit(self, catchments: list[Catchment]) -> StreamflowModel:
        """Train/calibrate ONLY on the catchments received (never on the target catchment)."""
        ...

    def predict(self, catchment: Catchment) -> pd.Series:
        """Predict for a catchment without using its observed streamflow."""
        ...


class ProgressCallback(Protocol):
    def __call__(self, fraction: float, message: str) -> None: ...
