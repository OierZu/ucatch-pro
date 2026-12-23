"""Runs a full LOCO validation. Used by the GUI (via a worker) and scripts/run_experiment.py."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace

import numpy as np
import pandas as pd

from ucatch.core.entities import Catchment
from ucatch.core.protocols import ProgressCallback, StreamflowModel
from ucatch.evaluation.metrics import evaluate
from ucatch.ml.models.base import TabularStreamflowModel
from ucatch.ml.registry import available_models, get_builder
from ucatch.ml.validation.splits import Fold
from ucatch.regional.applicability import ApplicabilityDomain
from ucatch.regional.baseline import DonorClimatology
from ucatch.regional.hybrid import PhysicsAsFeatureHybrid
from ucatch.regional.transfer import CalibrationCache, RegionalSCSCN


def _clip(c: Catchment, period: tuple[str, str] | None, keep_obs: bool,
          warmup_days: int = 0) -> Catchment:
    forcing = c.forcing
    if period:
        start = pd.Timestamp(period[0]) - pd.Timedelta(days=warmup_days)
        forcing = forcing.loc[start:period[1]]
    obs = None
    if keep_obs and c.observed_q_mm is not None:
        obs = c.observed_q_mm.loc[period[0]:period[1]] if period else c.observed_q_mm
    return replace(c, forcing=forcing, observed_q_mm=obs)


def build_model_factories(
    models: list[str], dynamic: list[str], static: list[str], random_state: int = 42,
    model_params: dict[str, dict[str, object]] | None = None,
) -> dict[str, Callable[[], StreamflowModel]]:
    """Map the model names used in experiments/*.yaml to factories of untrained models."""
    params = model_params or {}
    cache: CalibrationCache = {}

    def physical() -> RegionalSCSCN:
        return RegionalSCSCN(cache=cache, **params.get("scs_cn_regional", {}))

    def tabular(name: str) -> TabularStreamflowModel:
        return get_builder(name)(list(dynamic), list(static), random_state=random_state,
                                 **params.get(name, {}))

    def hybrid(ml_name: str, name: str) -> PhysicsAsFeatureHybrid:
        return PhysicsAsFeatureHybrid(physical(), tabular(ml_name), name=name)

    known: dict[str, Callable[[], StreamflowModel]] = {
        "donor_climatology": DonorClimatology,
        "scs_cn_regional": physical,
        "hybrid_scscn_rf": lambda: hybrid("random_forest", "hybrid_scscn_rf"),
        "hybrid_scscn_xgb": lambda: hybrid("xgboost", "hybrid_scscn_xgb"),
        **{name: (lambda name=name: tabular(name)) for name in available_models()},
    }
    unknown = sorted(set(models) - set(known))
    if unknown:
        raise ValueError(f"Unknown models: {unknown}. Available: {sorted(known)}")
    return {name: known[name] for name in models}


def evaluate_benchmark(name: str, simulated: dict[str, pd.Series], catchments: dict[str, Catchment],
                       period: tuple[str, str]) -> pd.DataFrame:
    """Score an external simulation (e.g. EFAS) with the same metrics, catchments and days."""
    rows = []
    for cid, c in catchments.items():
        obs = c.observed_q_mm.loc[period[0]:period[1]]
        rows.append({"catchment_id": cid, "model": name, **evaluate(obs, simulated[cid])})
    return pd.DataFrame(rows)


def applicability_by_fold(catchments: dict[str, Catchment], folds: list[Fold],
                          features: list[str], warn_quantile: float = 0.95,
                          block_quantile: float = 0.99) -> pd.DataFrame:
    """Distance and reliability flag of each held-out catchment, from its own fold's training set."""
    table = pd.DataFrame({cid: c.descriptors.as_dict() for cid, c in catchments.items()}).T[features]
    if "area_km2" in table:
        table["area_km2"] = np.log10(table["area_km2"])
    rows = []
    for fold in folds:
        domain = ApplicabilityDomain(warn_quantile, block_quantile)
        domain.fit(table.loc[list(fold.train_catchments)])
        flag, distance = domain.assess(table.loc[fold.test_catchment])
        rows.append({"catchment_id": fold.test_catchment, "distance": distance,
                     "reliability": flag.value})
    return pd.DataFrame(rows)


def run_cross_validation(
    model_factory: Callable[[], StreamflowModel],
    catchments: dict[str, Catchment],
    folds: list[Fold],
    progress: ProgressCallback | None = None,
    warmup_days: int = 0,
    simulations: dict[str, pd.Series] | None = None,
) -> pd.DataFrame:
    """Return one row per (fold, test catchment) with all metrics.

    The test catchment reaches the model WITHOUT observed flow, so it cannot be used by mistake.
    With warmup_days > 0 it also gets the forcings before the test period, to spin up the
    physical model; those days are not scored. Pass a dict as `simulations` to collect the
    simulated series by catchment.
    """
    rows = []
    for i, fold in enumerate(folds):
        train = [_clip(catchments[cid], fold.train_period, keep_obs=True)
                 for cid in fold.train_catchments]
        target_full = catchments[fold.test_catchment]
        target_blind = _clip(target_full, fold.test_period, keep_obs=False, warmup_days=warmup_days)

        model = model_factory().fit(train)  # fresh model for every fold
        sim = model.predict(target_blind)
        if fold.test_period:
            sim = sim.loc[fold.test_period[0]:fold.test_period[1]]
        if simulations is not None:
            simulations[fold.test_catchment] = sim
        obs = _clip(target_full, fold.test_period, keep_obs=True).observed_q_mm
        rows.append({"catchment_id": fold.test_catchment, "model": model.name,
                     **evaluate(obs, sim)})
        if progress:
            progress((i + 1) / len(folds), f"Fold {i + 1}/{len(folds)}: {fold.test_catchment}")
    return pd.DataFrame(rows)
