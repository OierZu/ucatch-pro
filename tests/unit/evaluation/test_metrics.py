import numpy as np
import pandas as pd
import pytest

from ucatch.evaluation.metrics import evaluate, kge, nse, pbias


def test_perfect_simulation_scores_one():
    obs = pd.Series(np.linspace(1, 10, 50))
    assert nse(obs, obs) == pytest.approx(1.0)
    assert kge(obs, obs) == pytest.approx(1.0)
    assert pbias(obs, obs) == pytest.approx(0.0)


def test_mean_prediction_has_zero_nse():
    obs = pd.Series(np.arange(1.0, 21.0))
    assert nse(obs, pd.Series(np.full(20, obs.mean()))) == pytest.approx(0.0)


def test_overestimation_gives_positive_pbias():
    obs = pd.Series([1.0, 2.0, 3.0])
    assert pbias(obs, obs * 1.1) == pytest.approx(10.0)


def test_nan_are_ignored():
    obs = pd.Series([1.0, np.nan, 3.0, 4.0])
    assert set(evaluate(obs, obs)) == {"NSE", "KGE", "RMSE", "MAE", "PBIAS", "R2"}
