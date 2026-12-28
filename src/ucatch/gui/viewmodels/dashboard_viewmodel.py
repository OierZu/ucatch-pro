"""Dashboard ViewModel: state of the project, the data and the results."""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import QObject, Signal

from ucatch.core.exceptions import UCatchError
from ucatch.reporting.plots import model_label
from ucatch.services.workspace_service import WorkspaceService

MODULE_SUMMARIES = {
    "Catchment Setup": "Create or open a project. Check a DEM and a catchment boundary.",
    "Data Management": "Look at the training catchments and check your own rainfall files.",
    "GIS Workspace": "Map of the catchments, coloured by any descriptor or by model skill.",
    "Physical Modelling": "Move the SCS-CN parameters by hand or calibrate them on a gauged catchment.",
    "Machine Learning": "Compare the models on catchments they never saw.",
    "Regionalisation & Hybrid": "See which donor catchments stand in for an ungauged one.",
    "Simulation & Results": "Simulate a catchment, read the reliability alerts and export.",
}


class DashboardViewModel(QObject):
    status_changed = Signal(object)   # list of (label, text, ready)

    def __init__(self, workspace: WorkspaceService, current_project: Callable[[], dict | None]) -> None:
        super().__init__()
        self._workspace = workspace
        self._current_project = current_project

    def load(self) -> None:
        project = self._current_project()
        rows = [("Project", project["project_name"] if project else "None open", project is not None)]
        checks = {"Training data": self._data, "Donor calibrations": self._calibrations,
                  "Map": self._map, "Results": self._results}
        for label, check in checks.items():
            try:
                rows.append((label, *check()))
            except (UCatchError, OSError, ValueError, KeyError) as exc:
                rows.append((label, str(exc), False))
        self.status_changed.emit(rows)

    def _data(self) -> tuple[str, bool]:
        simulation = self._workspace.simulation
        s = simulation.settings
        return (f"{len(simulation.catchments)} catchments. Training {s.train_period[0][:4]} to "
                f"{s.train_period[1][:4]}, test {s.test_period[0][:4]} to {s.test_period[1][:4]}", True)

    def _calibrations(self) -> tuple[str, bool]:
        if self._workspace.simulation.has_stored_calibrations:
            return "Stored, so simulations start at once", True
        return "Not stored yet. The first simulation will take about a minute", False

    def _map(self) -> tuple[str, bool]:
        return f"{len(self._workspace.boundaries)} catchment outlines", True

    def _results(self) -> tuple[str, bool]:
        table = self._workspace.loco_results
        median = table[table["model"] != "efas_v5"].groupby("model")["KGE"].median()
        low, high = median.idxmin(), median.idxmax()
        return (f"{len(median)} models tested on held-out catchments. Median KGE from {median[low]:.2f} "
                f"({model_label(low)}) to {median[high]:.2f} ({model_label(high)})", True)
