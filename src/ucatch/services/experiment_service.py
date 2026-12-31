"""Runs a full LOCO validation. Used by the GUI (via a worker) and scripts/run_experiment.py."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import replace
from functools import partial

import numpy as np
import pandas as pd
from sklearn.inspection import permutation_importance
from sklearn.model_selection import GroupKFold

from ucatch.core.entities import Catchment, Reliability
from ucatch.core.protocols import ProgressCallback, StreamflowModel
from ucatch.evaluation.metrics import evaluate
from ucatch.ml.models.base import TabularStreamflowModel
from ucatch.ml.registry import available_models, get_builder
from ucatch.ml.tuning import TunedTabularModel
from ucatch.ml.validation.splits import Fold
from ucatch.regional.applicability import ApplicabilityDomain, LowRunoffAlert, worst
from ucatch.regional.baseline import DonorClimatology
from ucatch.regional.continuous import ContinuousCache, RegionalContinuousSCSCN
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


def _build(name: str, dynamic: list[str], static: list[str], random_state: int,
           **params: object) -> TabularStreamflowModel:
    """Module-level, so that joblib can send it to other processes."""
    return get_builder(name)(list(dynamic), list(static), random_state=random_state, **params)


def build_model_factories(
    models: list[str], dynamic: list[str], static: list[str], random_state: int = 42,
    model_params: dict[str, dict[str, object]] | None = None,
    tuning: dict[str, dict[str, object]] | None = None,
    groups: Mapping[str, str] | None = None,
) -> dict[str, Callable[[], StreamflowModel]]:
    """Map the model names used in experiments/*.yaml to factories of untrained models.

    `tuning` holds one entry per tabular model: its `grid` and, if needed, the other options of
    TunedTabularModel. Models with an entry are tuned inside every fold, also within a hybrid.
    """
    params = model_params or {}
    cache: CalibrationCache = {}
    continuous_cache: ContinuousCache = {}

    def physical() -> RegionalSCSCN:
        return RegionalSCSCN(cache=cache, **params.get("scs_cn_regional", {}))

    def continuous() -> RegionalContinuousSCSCN:
        return RegionalContinuousSCSCN(cache=continuous_cache, **params.get("scs_cn_continuous", {}))

    def tabular(name: str) -> TabularStreamflowModel | TunedTabularModel:
        if tuning and name in tuning:
            return TunedTabularModel(name, partial(_build, name, static=list(static),
                                                   random_state=random_state, **params.get(name, {})),
                                     dynamic_features=list(dynamic), groups=groups or {}, **tuning[name])
        return get_builder(name)(list(dynamic), list(static), random_state=random_state,
                                 **params.get(name, {}))

    def hybrid(engine: StreamflowModel, ml_name: str, name: str) -> PhysicsAsFeatureHybrid:
        return PhysicsAsFeatureHybrid(engine, tabular(ml_name), name=name)

    known: dict[str, Callable[[], StreamflowModel]] = {
        "donor_climatology": DonorClimatology,
        "scs_cn_regional": physical,
        "hybrid_scscn_rf": lambda: hybrid(physical(), "random_forest", "hybrid_scscn_rf"),
        "hybrid_scscn_xgb": lambda: hybrid(physical(), "xgboost", "hybrid_scscn_xgb"),
        "scs_cn_continuous": continuous,
        "hybrid_continuous_rf": lambda: hybrid(continuous(), "random_forest", "hybrid_continuous_rf"),
        "hybrid_continuous_xgb": lambda: hybrid(continuous(), "xgboost", "hybrid_continuous_xgb"),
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


def low_runoff_by_fold(catchments: dict[str, Catchment], folds: list[Fold],
                       warmup_days: int = 0) -> pd.DataFrame:
    """Low-runoff warning of each held-out catchment, from the continuous SCS-CN of its own fold.

    The training catchments are simulated with their neighbours' parameters, like the target, so
    both sides of the comparison carry the same kind of error.
    """
    def runoff_ratio(flow: pd.Series, c: Catchment) -> float:
        return float(flow.mean() / c.forcing["precip_mm"].mean())

    cache: ContinuousCache = {}
    rows = []
    for fold in folds:
        train = [_clip(catchments[cid], fold.train_period, keep_obs=True)
                 for cid in fold.train_catchments]
        target = _clip(catchments[fold.test_catchment], fold.test_period, keep_obs=False,
                       warmup_days=warmup_days)
        model = RegionalContinuousSCSCN(cache=cache).fit(train)
        ratios = [runoff_ratio(q, c) for q, c in zip(model.predict_many(train), train, strict=True)]
        ratio = runoff_ratio(model.predict(target), target)
        flag = LowRunoffAlert().fit(pd.Series(ratios)).assess(ratio)
        rows.append({"catchment_id": fold.test_catchment, "simulated_runoff_ratio": ratio,
                     "low_runoff": flag is Reliability.WARNING})
    return pd.DataFrame(rows)


def combine_reliability(applicability: pd.DataFrame, low_runoff: pd.DataFrame) -> pd.DataFrame:
    """Final flag: the worst of descriptor distance and low runoff."""
    table = applicability.merge(low_runoff, on="catchment_id")
    table["distance_flag"] = table["reliability"]
    table["reliability"] = [
        worst(Reliability(flag), Reliability.WARNING if low else Reliability.OK).value
        for flag, low in zip(table["distance_flag"], table["low_runoff"], strict=True)]
    return table


def feature_importance_by_group(
    hybrid_factory: Callable[[], PhysicsAsFeatureHybrid], catchments: dict[str, Catchment],
    groups: Mapping[str, str], train_period: tuple[str, str], test_period: tuple[str, str],
    n_splits: int = 6, n_repeats: int = 3, random_state: int = 42,
) -> pd.Series:
    """Mean drop in R2 when one feature is shuffled, on unseen catchments and period.

    A handful of spatial folds instead of a full LOCO: shuffling a static descriptor only means
    something when several catchments are tested at once.
    """
    ids = list(catchments)
    labels = [groups.get(cid, cid) for cid in ids]
    drops = []
    for inside, outside in GroupKFold(n_splits).split(ids, groups=labels):
        model = hybrid_factory().fit([_clip(catchments[ids[i]], train_period, keep_obs=True)
                                      for i in inside])
        test = model.augment([_clip(catchments[ids[i]], test_period, keep_obs=True) for i in outside])
        x = pd.concat([model.ml.design_matrix(c) for c in test])
        y = pd.concat([c.observed_q_mm.reindex(c.forcing.index) for c in test])
        valid = y.notna().to_numpy() & x.notna().all(axis=1).to_numpy()
        result = permutation_importance(model.ml.pipeline, x[valid], y[valid], scoring="r2",
                                        n_repeats=n_repeats, random_state=random_state)
        drops.append(pd.Series(result.importances_mean, index=x.columns))
    return pd.concat(drops, axis=1).mean(axis=1).sort_values(ascending=False)


def run_cross_validation(
    model_factory: Callable[[], StreamflowModel],
    catchments: dict[str, Catchment],
    folds: list[Fold],
    progress: ProgressCallback | None = None,
    warmup_days: int = 0,
    simulations: dict[str, pd.Series] | None = None,
    on_fitted: Callable[[Fold, StreamflowModel], None] | None = None,
) -> pd.DataFrame:
    """Return one row per (fold, test catchment) with all metrics.

    The test catchment reaches the model WITHOUT observed flow, so it cannot be used by mistake.
    With warmup_days > 0 it also gets the forcings before the test period, to spin up the
    physical model; those days are not scored. Pass a dict as `simulations` to collect the
    simulated series by catchment, and `on_fitted` to inspect each fold's trained model.
    """
    rows = []
    for i, fold in enumerate(folds):
        train = [_clip(catchments[cid], fold.train_period, keep_obs=True)
                 for cid in fold.train_catchments]
        target_full = catchments[fold.test_catchment]
        target_blind = _clip(target_full, fold.test_period, keep_obs=False, warmup_days=warmup_days)

        model = model_factory().fit(train)  # fresh model for every fold
        if on_fitted:
            on_fitted(fold, model)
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
