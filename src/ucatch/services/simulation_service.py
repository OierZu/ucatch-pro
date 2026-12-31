"""Use case 'simulate an ungauged catchment': training, reliability check and result.

The models, features, periods and parameters come from an experiment YAML, so the app runs exactly
what was validated with LOCO. The target catchment never reaches a model with its observed flow. If
it belongs to the dataset, neither it nor the catchments nested with it take part in the training.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field, replace
from pathlib import Path

import joblib
import pandas as pd
import yaml

from ucatch.core.entities import (
    Catchment,
    CatchmentDescriptors,
    Reliability,
    SimulationResult,
)
from ucatch.core.exceptions import DataValidationError
from ucatch.core.protocols import ProgressCallback
from ucatch.data.dataset_builder import descriptors_path, load_catchments, load_nested
from ucatch.data.io.tabular import read_timeseries
from ucatch.evaluation.metrics import evaluate
from ucatch.hydro import continuous_scs
from ucatch.hydro.pet import hargreaves
from ucatch.ml.features import derive_features
from ucatch.ml.validation.splits import Fold
from ucatch.regional.applicability import LowRunoffAlert, worst
from ucatch.regional.continuous import RegionalContinuousSCSCN
from ucatch.reporting.simulation_run import SimulationRun
from ucatch.services.experiment_service import applicability_by_fold, build_model_factories

PHYSICAL_MODEL = "scs_cn_continuous"
DEFAULT_EXPERIMENT = Path("experiments/exp02_soil_moisture.yaml")
DEFAULT_MODELS = (PHYSICAL_MODEL, "random_forest", "hybrid_continuous_rf")
MAX_MISSING = 0.1   # fraction of days without rainfall or temperature that is still accepted

DESCRIPTOR_LABELS = {"area_km2": "area (km²)", "mean_elev_m": "mean elevation (m)",
                     "mean_slope_pct": "mean slope (%)", "cn_mean": "curve number",
                     "forest_frac": "forest fraction", "aridity_index": "aridity index"}


@dataclass(frozen=True)
class SimulationSettings:
    dynamic: list[str]
    static: list[str]
    train_period: tuple[str, str]
    test_period: tuple[str, str]
    warmup_days: int = 365
    warn_quantile: float = 0.95
    block_quantile: float = 0.99
    random_state: int = 42
    model_params: dict[str, dict[str, object]] = field(default_factory=dict)


class SimulationService:
    """Keeps the dataset and the donor calibrations in memory between simulations."""

    def __init__(self, catchments: dict[str, Catchment], settings: SimulationSettings,
                 nested: dict[str, set[str]] | None = None, cache_path: Path | None = None) -> None:
        self.catchments = {cid: self._with_features(c, settings) for cid, c in catchments.items()}
        self.settings = settings
        self._nested = nested or {}
        self._cache_path = cache_path
        # The factories share one calibration cache, so they live as long as the service.
        self._factories = build_model_factories(
            [PHYSICAL_MODEL, "random_forest", "xgboost", "hybrid_continuous_rf", "hybrid_continuous_xgb"],
            settings.dynamic, settings.static, settings.random_state, settings.model_params)
        if cache_path and cache_path.is_file():
            self._physical().cache.update(joblib.load(cache_path))

    @classmethod
    def from_experiment(cls, root: Path, experiment: Path = DEFAULT_EXPERIMENT) -> SimulationService:
        """Build the service from config/default.yaml plus one experiment file under `root`."""
        defaults = yaml.safe_load((root / "config/default.yaml").read_text(encoding="utf-8"))
        cfg = yaml.safe_load((root / experiment).read_text(encoding="utf-8"))
        validation = defaults["validation"] | cfg["validation"]
        settings = SimulationSettings(
            dynamic=cfg["features"]["dynamic"], static=cfg["features"]["static"],
            train_period=tuple(validation["train_period"]), test_period=tuple(validation["test_period"]),
            warmup_days=defaults["time"]["warmup_days"],
            warn_quantile=defaults["applicability"]["warn_quantile"],
            block_quantile=defaults["applicability"]["block_quantile"],
            random_state=defaults["ml"]["random_state"], model_params=cfg.get("model_params") or {})
        dataset = root / cfg["dataset"]
        catchments = load_catchments(dataset)
        store = root / defaults["paths"]["models_store"]
        return cls(catchments, settings, load_nested(root / cfg["catchments"]),
                   store / f"donor_calibration_{_fingerprint(dataset)}.joblib")

    def training_set(self, target_id: str) -> list[Catchment]:
        """Donors for a target, over the training period: without it or its nested neighbours."""
        excluded = {target_id} | self._nested.get(target_id, set())
        first, last = self.settings.train_period
        return [replace(c, forcing=c.forcing.loc[first:last], observed_q_mm=c.observed_q_mm.loc[first:last])
                for cid, c in self.catchments.items() if cid not in excluded and c.is_gauged]

    @property
    def has_stored_calibrations(self) -> bool:
        return bool(self._physical().cache)

    @property
    def available_models(self) -> list[str]:
        return list(self._factories)

    def simulate(self, target: Catchment, models: list[str],
                 progress: ProgressCallback | None = None) -> SimulationRun:
        """Train on the donors and simulate `target` as an ungauged catchment.

        A catchment of the dataset is scored over the test period. For any other catchment the
        first year of forcings is the warm-up and the rest is the result.
        """
        if not models:
            raise DataValidationError("Choose at least one model")
        report = progress or (lambda fraction, message: None)
        s = self.settings
        target = self._with_features(target, s)
        period = self._period(target)
        train = self.training_set(target.catchment_id)
        start = pd.Timestamp(period[0]) - pd.Timedelta(days=s.warmup_days)
        blind = replace(target, forcing=target.forcing.loc[start:period[1]], observed_q_mm=None)
        observed = self._observed(target, period)

        physical = self._calibrate(train, report)
        report(0.6, "Checking reliability")
        flag, reasons = self._reliability(blind, train, physical, period)

        results = []
        for i, name in enumerate(models):
            report(0.65 + 0.35 * i / len(models), f"Training {name} ({i + 1} of {len(models)})")
            sim = self._factories[name]().fit(train).predict(blind).loc[period[0]:period[1]]
            metrics = evaluate(observed, sim) if observed is not None else {}
            results.append(SimulationResult(target.catchment_id, name, sim, flag, metrics, list(reasons)))
        report(1.0, "Done")
        return SimulationRun(
            target=target, results=results, observed_q_mm=observed,
            precip_mm=blind.forcing["precip_mm"].loc[period[0]:period[1]],
            reliability=flag, reasons=reasons, notes=self._notes(target, observed),
            training_summary=f"{len(train)} catchments, {s.train_period[0]} to {s.train_period[1]}")

    @staticmethod
    def _with_features(c: Catchment, settings: SimulationSettings) -> Catchment:
        return replace(c, forcing=derive_features(c.forcing, settings.dynamic))

    def _period(self, target: Catchment) -> tuple[str, str]:
        if target.catchment_id in self.catchments:
            return self.settings.test_period
        index = target.forcing.index
        if len(index) <= self.settings.warmup_days:
            raise DataValidationError(
                f"The forcings cover {len(index)} days. At least {self.settings.warmup_days + 1} are "
                "needed, because the first year only warms up the models")
        return f"{index[self.settings.warmup_days]:%Y-%m-%d}", f"{index[-1]:%Y-%m-%d}"

    @staticmethod
    def _observed(target: Catchment, period: tuple[str, str]) -> pd.Series | None:
        if not target.is_gauged:
            return None
        observed = target.observed_q_mm.loc[period[0]:period[1]]
        return observed if observed.notna().any() else None

    def _physical(self) -> RegionalContinuousSCSCN:
        return self._factories[PHYSICAL_MODEL]()

    def _calibrate(self, train: list[Catchment], report: ProgressCallback) -> RegionalContinuousSCSCN:
        """Calibrate the donors one by one, so that the slow first run can show progress."""
        model = self._physical()
        known = len(model.cache)
        for i, c in enumerate(train):
            report(0.6 * i / len(train), f"Calibrating donor catchments ({i + 1} of {len(train)})")
            model.fit([c])
        if self._cache_path and len(model.cache) > known:
            self._cache_path.parent.mkdir(parents=True, exist_ok=True)
            joblib.dump(dict(model.cache), self._cache_path)
        return model.fit(train)

    def _reliability(self, target: Catchment, train: list[Catchment], physical: RegionalContinuousSCSCN,
                     period: tuple[str, str]) -> tuple[Reliability, list[str]]:
        """Same two checks as the LOCO experiment: descriptor distance and low simulated runoff."""
        s = self.settings
        everyone = {c.catchment_id: c for c in [*train, target]}
        fold = Fold(target.catchment_id, tuple(c.catchment_id for c in train), s.train_period, period)
        row = applicability_by_fold(everyone, [fold], s.static, s.warn_quantile, s.block_quantile).iloc[0]
        distance_flag = Reliability(row["reliability"])
        reasons = []
        if distance_flag is not Reliability.OK:
            outside = _outside_range(target, train, s.static)
            detail = f" Outside their range: {'; '.join(outside)}." if outside else \
                " Each descriptor is within range, but the combination is unusual."
            reasons.append(f"The catchment does not resemble the {len(train)} training catchments "
                           f"(distance {row['distance']:.1f}).{detail}")

        def runoff_ratio(flow: pd.Series, c: Catchment) -> float:
            return float(flow.mean() / c.forcing["precip_mm"].mean())

        ratios = [runoff_ratio(q, c) for q, c in zip(physical.predict_many(train), train, strict=True)]
        alert = LowRunoffAlert().fit(pd.Series(ratios))
        ratio = runoff_ratio(physical.predict(target), target)
        runoff_flag = alert.assess(ratio)
        if runoff_flag is not Reliability.OK:
            reasons.append(f"Dry catchment: only {ratio:.1%} of the rainfall is expected to become "
                           f"streamflow (alert below {alert.threshold:.1%}). Relative errors are "
                           "usually large here.")
        return worst(distance_flag, runoff_flag), reasons

    def _notes(self, target: Catchment, observed: pd.Series | None) -> list[str]:
        notes = []
        original = self.catchments.get(target.catchment_id)
        if original is not None and original.descriptors != target.descriptors:
            notes.append("The descriptors were edited, so the scores differ from the published ones.")
        if observed is None:
            notes.append("There is no observed flow, so the simulation cannot be scored.")
        return notes


def new_catchment(name: str, descriptors: CatchmentDescriptors, forcing_path: Path,
                  latitude_deg: float) -> Catchment:
    """Catchment outside the dataset, from typed descriptors and a daily CSV or Excel file.

    Columns: date, precip_mm, tmean_c, and either pet_mm or tmin_c + tmax_c (PET is then Hargreaves).
    An optional q_mm column is only used to score the result. The aridity index comes from the file.
    """
    if not name.strip():
        raise DataValidationError("Enter a catchment name")
    _check_descriptors(descriptors)
    forcing, observed = read_forcing(forcing_path, latitude_deg)
    aridity = float(forcing["pet_mm"].mean() / forcing["precip_mm"].mean())
    return Catchment(f"new:{name.strip()}", name.strip(), replace(descriptors, aridity_index=aridity),
                     forcing, observed)


def read_forcing(forcing_path: Path, latitude_deg: float) -> tuple[pd.DataFrame, pd.Series | None]:
    """Read and check a forcing file. Raises DataValidationError with the reason if it cannot be used."""
    table = read_timeseries(forcing_path)
    required = ["precip_mm", "tmean_c"]
    if "pet_mm" not in table:
        required += ["tmin_c", "tmax_c"]
    missing = [column for column in required if column not in table]
    if missing:
        raise DataValidationError(f"{forcing_path.name}: missing columns {missing}")
    for column in [c for c in [*required, "pet_mm", "q_mm"] if c in table]:
        if not pd.api.types.is_numeric_dtype(table[column]):
            raise DataValidationError(f"{forcing_path.name}: column '{column}' has values that are "
                                      "not numbers")
    if "pet_mm" not in table:
        table["pet_mm"] = hargreaves(table["tmean_c"], table["tmin_c"], table["tmax_c"], latitude_deg)
    forcing = table[["precip_mm", "tmean_c", "pet_mm"]]
    gaps = forcing.isna().mean()
    if gaps.max() > MAX_MISSING:
        raise DataValidationError(f"{forcing_path.name}: '{gaps.idxmax()}' is missing on "
                                  f"{gaps.max():.0%} of the days (the limit is {MAX_MISSING:.0%})")
    if (forcing["precip_mm"] < 0).any():
        raise DataValidationError(f"{forcing_path.name}: negative rainfall")
    if forcing["precip_mm"].sum() == 0:
        raise DataValidationError(f"{forcing_path.name}: there is no rainfall in the file")
    observed = table["q_mm"].where(table["q_mm"] >= 0) if "q_mm" in table else None
    return forcing, observed


def _check_descriptors(d: CatchmentDescriptors) -> None:
    if d.area_km2 <= 0:
        raise DataValidationError("The area must be greater than zero")
    if not 30 <= d.cn_mean <= 98:
        raise DataValidationError("The curve number must be between 30 and 98")
    if not 0 <= d.forest_frac <= 1:
        raise DataValidationError("The forest fraction must be between 0 and 1")


def _outside_range(target: Catchment, train: list[Catchment], features: list[str]) -> list[str]:
    table = pd.DataFrame([c.descriptors.as_dict() for c in train])
    values = target.descriptors.as_dict()
    return [f"{DESCRIPTOR_LABELS.get(f, f)} {_short(values[f])}, training {_short(table[f].min())} to "
            f"{_short(table[f].max())}"
            for f in features if not table[f].min() <= values[f] <= table[f].max()]


def _short(value: float) -> str:
    return f"{value:.0f}" if abs(value) >= 1000 else f"{value:.3g}"


def _fingerprint(dataset: Path) -> str:
    """Changes with the data or with the physical model, so stale calibrations are never reused."""
    digest = hashlib.sha256()
    for path in (dataset, descriptors_path(dataset), Path(continuous_scs.__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()[:12]
