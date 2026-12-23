import numpy as np
import pandas as pd
import pytest

from ucatch.hydro.curve_number import mean_curve_number, soil_group
from ucatch.hydro.pet import extraterrestrial_radiation_mm, hargreaves
from ucatch.hydro.routing import linear_reservoir


def test_extraterrestrial_radiation_matches_fao56_example_8():
    # FAO-56, example 8: 20 deg S on 3 September -> Ra = 32.2 MJ m-2 day-1
    assert extraterrestrial_radiation_mm(np.array([246]), -20.0)[0] / 0.408 == pytest.approx(32.2, abs=0.1)


def test_hargreaves_is_higher_in_summer_and_never_negative():
    idx = pd.date_range("2001-01-01", "2001-12-31")
    t = pd.Series(np.where((idx.month > 5) & (idx.month < 9), 22.0, -20.0), index=idx)
    pet = hargreaves(t, t - 6, t + 6, latitude_deg=41.5)
    assert pet.min() == 0.0
    assert 4 < pet.loc["2001-07"].mean() < 8


def test_curve_number_rises_with_clay_and_fills_the_gap_with_shrub():
    assert (soil_group(5, 95), soil_group(15, 50), soil_group(25, 40), soil_group(45, 20)) == tuple("ABCD")
    assert mean_curve_number({"forest": 1.0}, 15, 50) == 60
    assert mean_curve_number({"forest": 0.5}, 15, 50) == pytest.approx((60 + 56) / 2)
    assert mean_curve_number({"cropland": 1.0}, 45, 20) > mean_curve_number({"cropland": 1.0}, 15, 50)


def test_curve_number_rejects_unknown_classes():
    with pytest.raises(ValueError, match="glacier"):
        mean_curve_number({"glacier": 1.0}, 15, 50)


def test_linear_reservoir_recession_starts_from_initial_flow():
    dry = pd.Series(np.zeros(3), index=pd.date_range("2001-01-01", periods=3))
    expected = 2.0 * np.exp(-np.arange(1, 4) / 5.0)
    np.testing.assert_allclose(linear_reservoir(dry, k_days=5.0, q0_mm=2.0), expected)
