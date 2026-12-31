from dataclasses import asdict

import pandas as pd
import pytest

from tests.unit.services.test_simulation_service import catchments, service  # noqa: F401
from ucatch.core.exceptions import DataValidationError
from ucatch.hydro.continuous_scs import BOUNDS
from ucatch.services.workspace_service import WorkspaceService, middle_parameters


@pytest.fixture
def workspace(service, tmp_path):  # noqa: F811
    return WorkspaceService(tmp_path, lambda: service)


def test_overview_has_one_row_per_catchment(workspace):
    table = workspace.overview
    assert len(table) == 7
    assert table["runoff_ratio"].between(0, 1.5).all()
    assert (table["missing_train_pct"] == 0).all()


def test_donors_leave_out_the_target_and_its_nested_neighbour(workspace):
    donors = workspace.donors("C0")
    assert not {"C0", "C1"} & set(donors.index)
    assert donors["weight"].sum() == pytest.approx(1.0)
    assert donors["distance"].is_monotonic_increasing


def test_donors_are_the_ones_the_regional_model_uses(workspace, service):  # noqa: F811
    from ucatch.regional.continuous import RegionalContinuousSCSCN
    model = RegionalContinuousSCSCN(cache=service._physical().cache).fit(service.training_set("C0"))
    expected = model.donor_weights(service.catchments["C0"])
    pd.testing.assert_series_equal(workspace.donors("C0")["weight"], expected, check_names=False)


def test_physical_model_never_shows_the_test_period(workspace):
    c, sim, metrics = workspace.run_physical("C0", middle_parameters(BOUNDS))
    assert sim.index[-1] == c.observed_q_mm.index[-1] == pd.Timestamp("2007-12-31")
    assert "KGE" in metrics


def test_calibration_improves_on_the_starting_point(workspace):
    start = workspace.run_physical("C0", middle_parameters(BOUNDS))[2]["KGE"]
    best = workspace.calibrate("C0")
    assert workspace.run_physical("C0", best)[2]["KGE"] > start
    assert all(BOUNDS[k][0] <= v <= BOUNDS[k][1] for k, v in asdict(best).items())


def test_missing_files_are_explained(workspace):
    with pytest.raises(DataValidationError, match="shapefiles"):
        _ = workspace.boundaries
    with pytest.raises(DataValidationError, match="exp03"):
        _ = workspace.loco_results
