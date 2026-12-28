"""What the modules of the app show about the dataset, the donors, the physical model and the results.

One object is shared by all the modules, so the dataset is read once. Everything is loaded on
first use, because the app has to open even when the dataset or geopandas is missing.
"""

from __future__ import annotations

from collections.abc import Callable
from functools import cached_property
from pathlib import Path
from typing import TYPE_CHECKING

import numpy as np
import pandas as pd

from ucatch.core.entities import Catchment
from ucatch.core.exceptions import DataValidationError
from ucatch.core.protocols import ProgressCallback
from ucatch.data.io.tabular import read_timeseries
from ucatch.data.quality import streamflow_report
from ucatch.evaluation.metrics import evaluate
from ucatch.gis.boundaries import read_boundaries
from ucatch.hydro.continuous_scs import (
    ContinuousSCSParameters,
    as_columns,
    calibrate_continuous,
    potential_retention_mm,
    simulate,
)
from ucatch.ml.validation.splits import Fold
from ucatch.regional.continuous import RegionalContinuousSCSCN
from ucatch.regional.donors import rank_donors
from ucatch.regional.transfer import inverse_distance_weights, similarity_vector
from ucatch.services.experiment_service import applicability_by_fold
from ucatch.services.simulation_service import SimulationService, read_forcing

if TYPE_CHECKING:
    from geopandas import GeoDataFrame

# Published LOCO results. The benchmark (EFAS) is in both tables and counts once.
RESULT_TABLES = ("exp03_tuned_metrics.csv", "exp04_svr_ann_metrics.csv")
IMPORTANCE_TABLE = "exp02_soil_moisture_importance.csv"
BEST_MODEL = "hybrid_continuous_rf"


class WorkspaceService:
    def __init__(self, root: Path, load: Callable[[], SimulationService] | None = None) -> None:
        self.root = root
        self._load = load or (lambda: SimulationService.from_experiment(root))

    @cached_property
    def simulation(self) -> SimulationService:
        return self._load()

    @property
    def names(self) -> dict[str, str]:
        return {cid: c.name for cid, c in self.simulation.catchments.items()}

    # --- data ---------------------------------------------------------------------------------
    @cached_property
    def overview(self) -> pd.DataFrame:
        """One row per catchment: descriptors, mean rainfall and flow, and gaps in the record."""
        s = self.simulation.settings
        rows = {}
        for cid, c in self.simulation.catchments.items():
            table = c.forcing[["precip_mm"]].assign(q_mm=c.observed_q_mm)
            report = streamflow_report(table, {"train": s.train_period, "test": s.test_period})
            rows[cid] = {"name": c.name, **c.descriptors.as_dict(),
                         "rain_mm_year": 365.25 * c.forcing["precip_mm"].mean(),
                         "flow_mm_year": 365.25 * c.observed_q_mm.mean(),
                         "runoff_ratio": report["runoff_ratio"],
                         "missing_train_pct": 100 * report["missing_train"],
                         "missing_test_pct": 100 * report["missing_test"]}
        table = pd.DataFrame(rows).T
        return table.astype({column: float for column in table.columns.drop("name")})

    def check_file(self, path: Path, latitude_deg: float) -> pd.DataFrame:
        """Summary of each column of a forcing file. Raises DataValidationError if it is not usable."""
        read_forcing(path, latitude_deg)
        table = read_timeseries(path).select_dtypes("number")
        return pd.DataFrame({"missing_pct": 100 * table.isna().mean(), "min": table.min(),
                             "mean": table.mean(), "max": table.max()})

    # --- maps ---------------------------------------------------------------------------------
    @cached_property
    def boundaries(self) -> GeoDataFrame:
        """Outlines of every CAMELS-ES catchment, from the raw files."""
        path = next((self.root / "data/raw").glob("**/*basin_shapes.shp"), None)
        if path is None:
            raise DataValidationError("The CAMELS-ES shapefiles are not in data/raw. See docs/DATA.md")
        return read_boundaries(path, "gauge_id")

    # --- physical model -----------------------------------------------------------------------
    def training_catchment(self, catchment_id: str) -> Catchment:
        """A gauged catchment over the training period only. The test period stays out of sight."""
        first, last = self.simulation.settings.train_period
        c = self.simulation.catchments[catchment_id]
        return Catchment(c.catchment_id, c.name, c.descriptors, c.forcing.loc[first:last],
                         c.observed_q_mm.loc[first:last])

    def calibrate(self, catchment_id: str,
                  progress: ProgressCallback | None = None) -> ContinuousSCSParameters:
        if progress:
            progress(0.1, "Trying 3000 parameter sets")
        return calibrate_continuous(self.training_catchment(catchment_id))

    def run_physical(self, catchment_id: str, parameters: ContinuousSCSParameters
                     ) -> tuple[Catchment, pd.Series, dict[str, float]]:
        """Simulate with the given parameters. Returns catchment and flow without the warm-up, and scores."""
        c = self.training_catchment(catchment_id)
        forcing = c.forcing
        flow = simulate(forcing[["precip_mm"]].to_numpy(float), forcing[["pet_mm"]].to_numpy(float),
                        potential_retention_mm(c.descriptors.cn_mean), as_columns([parameters]))
        scored = forcing.index[self.simulation.settings.warmup_days:]
        sim = pd.Series(flow[:, 0], index=forcing.index).loc[scored]
        c = Catchment(c.catchment_id, c.name, c.descriptors, forcing.loc[scored], c.observed_q_mm.loc[scored])
        return c, sim, evaluate(c.observed_q_mm, sim)

    # --- regionalisation ----------------------------------------------------------------------
    def donors(self, catchment_id: str) -> pd.DataFrame:
        """Donors that the regional SCS-CN uses for a catchment, with their distance and weight."""
        model = RegionalContinuousSCSCN()
        target = self.simulation.catchments[catchment_id]
        candidates = pd.DataFrame({c.catchment_id: similarity_vector(c, model.similarity)
                                   for c in self.simulation.training_set(catchment_id)}).T
        distance = rank_donors(similarity_vector(target, model.similarity), candidates, model.n_donors)
        table = pd.DataFrame({"distance": distance, "weight": inverse_distance_weights(distance)})
        return self.overview.loc[table.index, ["name"]].join(table).join(
            self.overview.loc[table.index, list(model.similarity)])

    def distance_check(self, catchment_id: str) -> tuple[str, float]:
        """Reliability flag and Mahalanobis distance of a catchment to its training set."""
        s = self.simulation.settings
        train = tuple(c.catchment_id for c in self.simulation.training_set(catchment_id))
        fold = Fold(catchment_id, train, s.train_period, s.test_period)
        row = applicability_by_fold(self.simulation.catchments, [fold], s.static,
                                    s.warn_quantile, s.block_quantile).iloc[0]
        return str(row["reliability"]), float(row["distance"])

    # --- published results --------------------------------------------------------------------
    @cached_property
    def loco_results(self) -> pd.DataFrame:
        """One row per model and held-out catchment, from the committed tables."""
        paths = [self.root / "reports/tables" / name for name in RESULT_TABLES]
        missing = [p.name for p in paths if not p.is_file()]
        if missing:
            raise DataValidationError(f"Results not found in reports/tables: {missing}")
        return pd.concat([pd.read_csv(p) for p in paths], ignore_index=True).drop_duplicates(
            ["model", "catchment_id"])

    @cached_property
    def importances(self) -> pd.Series:
        path = self.root / "reports/tables" / IMPORTANCE_TABLE
        if not path.is_file():
            raise DataValidationError(f"Results not found in reports/tables: {IMPORTANCE_TABLE}")
        return pd.read_csv(path, index_col="feature")["r2_drop"]

    def skill(self, model: str = BEST_MODEL, metric: str = "KGE") -> pd.Series:
        results = self.loco_results
        return results[results["model"] == model].set_index("catchment_id")[metric]


def middle_parameters(bounds: dict[str, tuple[float, float]]) -> ContinuousSCSParameters:
    """Geometric centre of the search ranges: a neutral starting point."""
    return ContinuousSCSParameters(**{k: float(np.sqrt(low * high)) for k, (low, high) in bounds.items()})
