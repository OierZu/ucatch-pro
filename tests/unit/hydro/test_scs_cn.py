import numpy as np
import pandas as pd
import pytest

from ucatch.hydro.routing import linear_reservoir
from ucatch.hydro.scs_cn import cn_for_amc, direct_runoff_mm


def test_no_runoff_below_initial_abstraction():
    # CN=70 -> S=108.9 mm, Ia=21.8 mm
    assert direct_runoff_mm(np.array([20.0]), np.array([70.0]))[0] == 0.0


def test_known_value_cn70_p50():
    # Q = (50-21.77)^2/(50-21.77+108.86) = 5.81 mm
    assert direct_runoff_mm(np.array([50.0]), np.array([70.0]))[0] == pytest.approx(5.81, abs=0.01)


def test_amc_ordering():
    assert cn_for_amc(70, "I") < 70 < cn_for_amc(70, "III")


def test_linear_reservoir_conserves_mass():
    inflow = pd.Series([10.0] + [0.0] * 199)
    assert linear_reservoir(inflow, k_days=3).sum() == pytest.approx(10.0, rel=1e-3)
