from dataclasses import replace

import numpy as np
import pandas as pd
import pytest

from ucatch.evaluation.metrics import kge
from ucatch.hydro.continuous_scs import (
    ContinuousSCSParameters,
    as_columns,
    calibrate_continuous,
    potential_retention_mm,
    simulate,
)

PARAMETERS = ContinuousSCSParameters(1.5, 1.0, 0.02, 3.0, 60.0)


@pytest.fixture
def catchment(synthetic_catchments):
    c = synthetic_catchments["C1"]
    pet = 2.5 + 2 * np.sin(2 * np.pi * (c.forcing.index.day_of_year - 110) / 365)
    return replace(c, forcing=c.forcing.assign(pet_mm=pet))


def run(c, parameters=PARAMETERS):
    f = c.forcing
    return simulate(f[["precip_mm"]].to_numpy(), f[["pet_mm"]].to_numpy(),
                    potential_retention_mm(c.descriptors.cn_mean), as_columns([parameters]))[:, 0]


def test_without_evaporation_all_the_rain_ends_up_as_flow():
    rain = np.zeros((6000, 1))
    rain[:2000] = 5.0
    flow = simulate(rain, np.zeros_like(rain), 100.0, as_columns([replace(PARAMETERS, percolation_rate=0.3)]))
    # The store drains ever more slowly, so a small part of the water is still in the soil.
    assert flow.sum() == pytest.approx(rain.sum(), rel=0.02)
    assert flow[1999, 0] == pytest.approx(5.0, rel=0.01)


def test_flow_never_exceeds_the_available_water(catchment):
    flow = run(catchment)
    stored = 0.5 * PARAMETERS.capacity_factor * potential_retention_mm(catchment.descriptors.cn_mean)
    assert (flow >= 0).all()
    assert flow.sum() < catchment.forcing["precip_mm"].sum() + stored


def test_a_storm_runs_off_more_on_wet_soil():
    def peak(days_of_rain):
        rain = np.zeros((60, 1))
        rain[30 - days_of_rain:30] = 10.0
        rain[30] = 60.0
        return simulate(rain, np.full_like(rain, 3.0), 100.0, as_columns([PARAMETERS]))[30, 0]
    assert peak(15) > 1.5 * peak(0)


def test_calibration_reproduces_a_known_catchment(catchment):
    truth = pd.Series(run(catchment), index=catchment.forcing.index)
    p = calibrate_continuous(replace(catchment, observed_q_mm=truth), n_samples=1500)
    assert kge(truth.iloc[365:], pd.Series(run(catchment, p), index=truth.index).iloc[365:]) > 0.85
