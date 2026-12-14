"""Runs a full LOCO validation. Used by the GUI (via a worker) and scripts/run_experiment.py."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace

import pandas as pd

from ucatch.core.entities import Catchment
from ucatch.core.protocols import ProgressCallback, StreamflowModel
from ucatch.evaluation.metrics import evaluate
from ucatch.ml.validation.splits import Fold


def _clip(c: Catchment, period: tuple[str, str] | None, keep_obs: bool) -> Catchment:
    forcing = c.forcing.loc[period[0]:period[1]] if period else c.forcing
    obs = None
    if keep_obs and c.observed_q_mm is not None:
        obs = c.observed_q_mm.loc[period[0]:period[1]] if period else c.observed_q_mm
    return replace(c, forcing=forcing, observed_q_mm=obs)


def run_cross_validation(
    model_factory: Callable[[], StreamflowModel],
    catchments: dict[str, Catchment],
    folds: list[Fold],
    progress: ProgressCallback | None = None,
) -> pd.DataFrame:
    """Return one row per (fold, test catchment) with all metrics.

    The test catchment reaches the model WITHOUT observed flow, so it cannot be used by mistake.
    """
    rows = []
    for i, fold in enumerate(folds):
        train = [_clip(catchments[cid], fold.train_period, keep_obs=True)
                 for cid in fold.train_catchments]
        target_full = catchments[fold.test_catchment]
        target_blind = _clip(target_full, fold.test_period, keep_obs=False)

        model = model_factory().fit(train)  # fresh model for every fold
        sim = model.predict(target_blind)
        obs = _clip(target_full, fold.test_period, keep_obs=True).observed_q_mm
        rows.append({"catchment_id": fold.test_catchment, "model": model.name,
                     **evaluate(obs, sim)})
        if progress:
            progress((i + 1) / len(folds), f"Fold {i + 1}/{len(folds)}: {fold.test_catchment}")
    return pd.DataFrame(rows)
