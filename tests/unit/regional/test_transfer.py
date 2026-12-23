from dataclasses import replace

import pandas as pd
import pytest

from ucatch.hydro.calibration import calibrate
from ucatch.hydro.model import SCSCNModel
from ucatch.regional.baseline import DonorClimatology
from ucatch.regional.continuous import RegionalContinuousSCSCN
from ucatch.regional.transfer import RegionalSCSCN, inverse_distance_weights

SIMILARITY = ("area_km2", "mean_elev_m", "mean_slope_pct")


def test_calibration_recovers_the_generating_parameters(synthetic_catchments):
    c = synthetic_catchments["C2"]
    noise_free = replace(c, observed_q_mm=SCSCNModel(k_days=3.0).predict(c))
    p = calibrate(noise_free)
    assert p.cn_factor == pytest.approx(1.0)
    assert p.k_days == pytest.approx(3.0, rel=0.2)  # the k grid is coarse


def test_weights_sum_to_one_and_favour_the_closest():
    w = inverse_distance_weights(pd.Series({"near": 0.0, "far": 2.0}))
    assert w.sum() == pytest.approx(1.0)
    assert w["near"] > w["far"]


def test_a_catchment_is_never_its_own_donor(synthetic_catchments):
    catchments = list(synthetic_catchments.values())
    target = catchments[0]
    with_target = RegionalSCSCN(n_donors=3, similarity=SIMILARITY).fit(catchments)
    # A wildly different own calibration must not reach its own transferred parameters.
    with_target._parameters.loc[target.catchment_id] = [9.0, 900.0]
    p = with_target.transfer(target)
    assert p.cn_factor < 2 and p.k_days < 60


def test_prediction_does_not_depend_on_target_flow(synthetic_catchments):
    catchments = list(synthetic_catchments.values())
    target = catchments[0]
    for model in (RegionalSCSCN(n_donors=3, similarity=SIMILARITY), DonorClimatology()):
        model.fit(catchments[1:])
        blind = model.predict(replace(target, observed_q_mm=None))
        pd.testing.assert_series_equal(blind, model.predict(target))
        assert blind.notna().all()


def test_continuous_model_batches_and_excludes_the_target(synthetic_catchments):
    catchments = [replace(c, forcing=c.forcing.assign(pet_mm=2.0)) for c in synthetic_catchments.values()]
    model = RegionalContinuousSCSCN(n_donors=3, similarity=SIMILARITY).fit(catchments)
    for c, batched in zip(catchments, model.predict_many(catchments), strict=True):
        assert c.catchment_id not in model.donor_weights(c).index
        pd.testing.assert_series_equal(batched, model.predict(replace(c, observed_q_mm=None)))
