"""Validation schemes without data leakage.

Golden rule: the split is decided BEFORE fitting scalers, aggregated features,
hyperparameter selection or any statistic. All of that is fitted inside the fold.
"""

from __future__ import annotations

from collections.abc import Iterator, Mapping
from dataclasses import dataclass

import pandas as pd

from ucatch.core.exceptions import DataLeakageError


@dataclass(frozen=True)
class Fold:
    test_catchment: str | None
    train_catchments: tuple[str, ...]
    train_period: tuple[str, str] | None
    test_period: tuple[str, str] | None


def leave_one_catchment_out(catchment_ids: list[str],
                            nested: Mapping[str, set[str]] | None = None) -> Iterator[Fold]:
    """LOCO: each catchment acts once as 'ungauged'.

    `nested` maps a catchment to those that share area with it. They leave the training set too:
    a gauge a few km downstream measures mostly the same water as the held-out one.
    """
    nested = nested or {}
    for test_id in catchment_ids:
        train = tuple(c for c in catchment_ids
                      if c != test_id and c not in nested.get(test_id, ()))
        yield Fold(test_id, train, None, None)


def loco_temporal(catchment_ids: list[str], train_period: tuple[str, str],
                  test_period: tuple[str, str],
                  nested: Mapping[str, set[str]] | None = None) -> Iterator[Fold]:
    """Strictest scheme: unseen catchment AND unseen period. This is the one for the poster."""
    if pd.Timestamp(train_period[1]) >= pd.Timestamp(test_period[0]):
        raise DataLeakageError("The test period must start after the training period")
    for fold in leave_one_catchment_out(catchment_ids, nested):
        yield Fold(fold.test_catchment, fold.train_catchments, train_period, test_period)


def slice_fold(df: pd.DataFrame, fold: Fold, id_col: str = "catchment_id"
               ) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Apply a Fold to a long DataFrame (index = date, column catchment_id)."""
    train = df[df[id_col].isin(fold.train_catchments)]
    test = df[df[id_col] == fold.test_catchment]
    if fold.train_period:
        train = train.loc[fold.train_period[0]:fold.train_period[1]]
    if fold.test_period:
        test = test.loc[fold.test_period[0]:fold.test_period[1]]
    if set(train[id_col]) & set(test[id_col]):
        raise DataLeakageError(f"Test catchment {fold.test_catchment} present in training data")
    return train, test
