"""Drives the real widgets without a screen. Skipped where PySide6 is not installed."""

import os
from dataclasses import replace

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PySide6.QtWidgets", exc_type=ImportError)

from PySide6.QtCore import QThreadPool  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from ucatch.core.exceptions import DataValidationError  # noqa: E402
from ucatch.gui.viewmodels.results_viewmodel import ResultsViewModel  # noqa: E402
from ucatch.gui.views.results_view import ResultsView  # noqa: E402
from ucatch.services.simulation_service import SimulationService, SimulationSettings  # noqa: E402


@pytest.fixture(scope="module")
def app():
    return QApplication.instance() or QApplication([])


def test_run_and_export_from_the_view(app, synthetic_catchments, tmp_path):
    catchments = {cid: replace(c, forcing=c.forcing.assign(pet_mm=2.0),
                               descriptors=replace(c.descriptors, aridity_index=1.0 + i / 10))
                  for i, (cid, c) in enumerate(synthetic_catchments.items())}
    settings = SimulationSettings(["precip_mm", "tmean_c", "pet_mm"], ["area_km2", "cn_mean"],
                                  ("2005-01-01", "2007-12-31"), ("2009-01-01", "2010-06-30"))
    vm = ResultsViewModel(lambda: SimulationService(catchments, settings))
    view = ResultsView(vm)
    view.show()
    for name, box in view._models.items():
        box.setChecked(name == "scs_cn_continuous")
    view._run_button.click()
    assert not view._run_button.isEnabled()
    assert QThreadPool.globalInstance().waitForDone(60_000)
    app.processEvents()
    assert vm.run is not None, view._status.text()
    assert view._run_button.isEnabled()
    assert view._table.model().rowCount() == 1
    assert view._banner.isVisible()
    vm.export(str(tmp_path / "run.csv"))
    assert (tmp_path / "run.csv").is_file()


def test_missing_dataset_is_explained_and_nothing_can_run(app):
    def fail():
        raise DataValidationError("Run scripts/build_dataset.py first")

    view = ResultsView(ResultsViewModel(fail))
    view.show()
    assert "build_dataset.py" in view._status.text()
    assert not view._run_button.isEnabled()
