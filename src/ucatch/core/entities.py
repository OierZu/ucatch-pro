"""Domain entities shared by all engines. No Qt or GIS dependencies."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum

import pandas as pd


class Reliability(str, Enum):
    OK = "ok"
    WARNING = "warning"        # outside the bulk of the training catchments
    UNRELIABLE = "unreliable"  # clear extrapolation


@dataclass(frozen=True)
class CatchmentDescriptors:
    """Static catchment attributes. Fixed units to avoid silent errors."""

    area_km2: float
    mean_elev_m: float
    mean_slope_pct: float
    cn_mean: float
    forest_frac: float = 0.0
    aridity_index: float | None = None
    extra: dict[str, float] = field(default_factory=dict)

    def as_dict(self) -> dict[str, float]:
        base = {k: v for k, v in self.__dict__.items() if k != "extra" and v is not None}
        return {**base, **self.extra}


@dataclass
class Catchment:
    """Gauged catchment (non-empty observed) or ungauged (observed=None)."""

    catchment_id: str
    name: str
    descriptors: CatchmentDescriptors
    forcing: pd.DataFrame                 # daily index; precip_mm, tmean_c, pet_mm...
    observed_q_mm: pd.Series | None = None
    boundary_wkt: str | None = None       # serialised geometry: core does not depend on shapely

    @property
    def is_gauged(self) -> bool:
        return self.observed_q_mm is not None and not self.observed_q_mm.dropna().empty


@dataclass
class SimulationResult:
    catchment_id: str
    model_name: str
    simulated_q_mm: pd.Series
    reliability: Reliability = Reliability.OK
    metrics: dict[str, float] = field(default_factory=dict)
    notes: list[str] = field(default_factory=list)
