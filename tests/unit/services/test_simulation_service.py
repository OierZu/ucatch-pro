from dataclasses import replace

import numpy as np
import pandas as pd
import pytest

from tests.conftest import make_catchment
from ucatch.core.entities import CatchmentDescriptors, Reliability
from ucatch.core.exceptions import DataValidationError
from ucatch.ml.validation.splits import loco_temporal
from ucatch.services.experiment_service import build_model_factories, run_cross_validation
from ucatch.services.simulation_service import SimulationService, SimulationSettings, new_catchment

DYNAMIC = ["precip_mm", "tmean_c", "pet_mm", "precip_7d"]
STATIC = ["area_km2", "mean_elev_m", "cn_mean", "aridity_index"]
TRAIN, TEST = ("2005-01-01", "2007-12-31"), ("2009-01-01", "2010-06-30")
PARAMS = {"random_forest": {"n_estimators": 5, "min_samples_leaf": 20, "n_jobs": 1}}
MODELS = ["scs_cn_continuous", "random_forest", "hybrid_continuous_rf"]


@pytest.fixture(scope="module")
def catchments():
    result = {}
    for i, cn in enumerate([65, 70, 75, 80, 72, 68, 78]):
        c = make_catchment(f"C{i}", cn, 2.5, seed=i)
        forcing = c.forcing[["precip_mm", "tmean_c"]].assign(pet_mm=2.0)
        aridity = 2.0 / forcing["precip_mm"].mean()
        result[c.catchment_id] = replace(
            c, forcing=forcing, descriptors=replace(c.descriptors, aridity_index=aridity))
    return result


@pytest.fixture(scope="module")
def service(catchments):
    settings = SimulationSettings(DYNAMIC, STATIC, TRAIN, TEST, model_params=PARAMS)
    return SimulationService(catchments, settings, nested={"C0": {"C1"}})


@pytest.fixture(scope="module")
def run(service):
    return service.simulate(service.catchments["C0"], MODELS)


def test_gives_the_same_scores_as_the_loco_experiment(service, run):
    folds = [f for f in loco_temporal(list(service.catchments), TRAIN, TEST, {"C0": {"C1"}})
             if f.test_catchment == "C0"]
    factories = build_model_factories(MODELS, DYNAMIC, STATIC, model_params=PARAMS)
    for result in run.results:
        expected = run_cross_validation(factories[result.model_name], service.catchments, folds,
                                        warmup_days=365).iloc[0]
        assert result.metrics["KGE"] == pytest.approx(expected["KGE"])


def test_observed_flow_of_the_target_never_changes_the_simulation(service, run):
    target = service.catchments["C0"]
    tampered = replace(target, observed_q_mm=target.observed_q_mm * 100)
    other = service.simulate(tampered, MODELS)
    for a, b in zip(run.results, other.results, strict=True):
        pd.testing.assert_series_equal(a.simulated_q_mm, b.simulated_q_mm)


def test_target_and_nested_catchments_are_left_out_of_training(service):
    assert {c.catchment_id for c in service._training_set("C0")} == {"C2", "C3", "C4", "C5", "C6"}


def test_catchment_unlike_the_donors_is_unreliable(service):
    target = service.catchments["C0"]
    edited = replace(target, descriptors=replace(target.descriptors, mean_elev_m=9000))
    result = service.simulate(edited, ["scs_cn_continuous"])
    assert result.reliability is Reliability.UNRELIABLE
    assert "mean elevation (m) 9000" in result.reasons[0]
    assert "edited" in result.notes[0]


def _write_forcing(path, days=800, **columns):
    index = pd.date_range("2012-01-01", periods=days, freq="D", name="date")
    base = {"precip_mm": np.arange(days) % 7, "tmean_c": 12.0, "tmin_c": 6.0, "tmax_c": 18.0}
    pd.DataFrame(base | columns, index=index).to_csv(path)
    return path


DESCRIPTORS = CatchmentDescriptors(area_km2=80, mean_elev_m=420, mean_slope_pct=8, cn_mean=72,
                                   forest_frac=0.2)


def test_new_catchment_runs_without_observed_flow(service, tmp_path):
    target = new_catchment("My river", DESCRIPTORS, _write_forcing(tmp_path / "f.csv"), 42.0)
    result = service.simulate(target, ["scs_cn_continuous"])
    assert result.observed_q_mm is None
    assert result.results[0].metrics == {}
    assert len(result.precip_mm) == 800 - 365  # the first year is the warm-up
    assert target.descriptors.aridity_index > 0


def test_new_catchment_rejects_bad_files(service, tmp_path):
    with pytest.raises(DataValidationError, match="missing columns"):
        path = tmp_path / "a.csv"
        pd.DataFrame({"date": ["2012-01-01"], "precip_mm": [1.0]}).to_csv(path, index=False)
        new_catchment("x", DESCRIPTORS, path, 42.0)
    with pytest.raises(DataValidationError, match="negative rainfall"):
        new_catchment("x", DESCRIPTORS, _write_forcing(tmp_path / "b.csv", precip_mm=-1.0), 42.0)
    short = new_catchment("x", DESCRIPTORS, _write_forcing(tmp_path / "c.csv", days=300), 42.0)
    with pytest.raises(DataValidationError, match="300 days"):
        service.simulate(short, ["scs_cn_continuous"])
