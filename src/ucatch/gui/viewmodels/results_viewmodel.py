"""Simulation and results ViewModel: observable state + service calls. No widgets.

MVVM rule: a ViewModel may import QtCore (Signals) but never QtWidgets.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace
from pathlib import Path

import pandas as pd
from PySide6.QtCore import QObject, QThreadPool, Signal

from ucatch.core.entities import Catchment, CatchmentDescriptors
from ucatch.core.exceptions import UCatchError
from ucatch.gui.workers import ServiceWorker
from ucatch.reporting import plots
from ucatch.reporting.export import export_run
from ucatch.reporting.simulation_run import SimulationRun
from ucatch.services.simulation_service import DEFAULT_MODELS, SimulationService, new_catchment

PROJECT_ROOT = Path(__file__).resolve().parents[4]
OK_MESSAGE = ("The catchment resembles the training ones and is not especially dry. The alerts do not catch "
              "every failure, so this is not a guarantee.")


def load_service() -> SimulationService:
    return SimulationService.from_experiment(PROJECT_ROOT)


class ResultsViewModel(QObject):
    dataset_changed = Signal(object)         # {catchment_id: name}
    models_changed = Signal(object)          # {model name: (label, checked)}
    descriptors_changed = Signal(object)     # CatchmentDescriptors of the chosen catchment
    busy_changed = Signal(bool)
    progress_changed = Signal(int, str)      # percent, message
    run_changed = Signal(object)             # SimulationRun
    years_changed = Signal(object)           # list of hydrological years
    figure_changed = Signal(object)          # Figure
    metrics_changed = Signal(object)         # pd.DataFrame
    reliability_changed = Signal(str, str)   # level, message
    message = Signal(str, str)               # "success" | "error", text

    def __init__(self, service_loader: Callable[[], SimulationService] = load_service) -> None:
        super().__init__()
        self._load_service = service_loader
        self._service: SimulationService | None = None
        self._worker: ServiceWorker | None = None
        self._run: SimulationRun | None = None
        self._chart, self._year, self._log = "hydrograph", None, False

    @property
    def run(self) -> SimulationRun | None:
        return self._run

    def load_dataset(self) -> None:
        """Called when the module is first opened. Safe to call again after a failure."""
        if self._service is not None:
            return
        try:
            self._service = self._load_service()
        except (UCatchError, OSError, KeyError, ValueError) as exc:
            self.message.emit("error", f"The training dataset could not be loaded. {exc}")
            return
        self.models_changed.emit({m: (plots.model_label(m), m in DEFAULT_MODELS)
                                  for m in self._service.available_models})
        self.dataset_changed.emit({cid: c.name for cid, c in self._service.catchments.items()})

    def select_catchment(self, catchment_id: str) -> None:
        if self._service and catchment_id in self._service.catchments:
            self.descriptors_changed.emit(self._service.catchments[catchment_id].descriptors)

    def simulate_held_out(self, catchment_id: str, descriptors: dict[str, float], models: list[str]) -> None:
        """Simulate a gauged catchment as if it had no gauge; the observed flow only scores it."""
        if self._service is None:
            return
        c = self._service.catchments[catchment_id]
        self._start(replace(c, descriptors=replace(c.descriptors, **descriptors)), models)

    def simulate_new(self, name: str, descriptors: dict[str, float], latitude: float,
                     forcing_path: str, models: list[str]) -> None:
        if not forcing_path:
            self.message.emit("error", "Choose the file with the daily rainfall and temperature.")
            return
        try:
            target = new_catchment(name, CatchmentDescriptors(**descriptors), Path(forcing_path), latitude)
        except Exception as exc:  # noqa: BLE001 - any unreadable file ends up as a message
            self.message.emit("error", str(exc))
            return
        self._start(target, models)

    def _start(self, target: Catchment, models: list[str]) -> None:
        if self._service is None or self._worker is not None:
            return
        self._worker = ServiceWorker(self._service.simulate, target, models)
        self._worker.signals.progress.connect(self._on_progress)
        self._worker.signals.finished.connect(self._on_finished)
        self._worker.signals.failed.connect(self._on_failed)
        self.busy_changed.emit(True)
        QThreadPool.globalInstance().start(self._worker)

    def _on_progress(self, fraction: float, message: str) -> None:
        self.progress_changed.emit(round(100 * fraction), message)

    def _on_finished(self, run: SimulationRun) -> None:
        self._worker = None
        self.busy_changed.emit(False)
        self.set_run(run)

    def _on_failed(self, message: str) -> None:
        self._worker = None
        self.busy_changed.emit(False)
        self.message.emit("error", message)

    def set_run(self, run: SimulationRun) -> None:
        self._run, self._year = run, None
        self.run_changed.emit(run)
        self.metrics_changed.emit(run.metrics_table().rename(index=plots.model_label))
        text = " ".join(run.reasons) or OK_MESSAGE
        self.reliability_changed.emit(run.reliability.value, " ".join([text, *run.notes]))
        years = sorted(set(_hydrological_year(run.precip_mm.index)))
        self.years_changed.emit(years)
        self._draw()

    def show_chart(self, chart: str) -> None:
        self._chart = chart
        self._draw()

    def show_year(self, year: int | None) -> None:
        """None shows the whole period. Hydrological year 2015 starts on 1 October 2014."""
        self._year = year
        self._draw()

    def set_log_scale(self, enabled: bool) -> None:
        self._log = enabled
        self._draw()

    def _draw(self) -> None:
        if self._run is None:
            return
        run = self._run
        if self._chart == "fdc":
            self.figure_changed.emit(plots.fdc_plot(run.observed_q_mm, run.simulated))
            return

        def cut(s: pd.Series | None) -> pd.Series | None:
            if s is None or self._year is None:
                return s
            return s[_hydrological_year(s.index) == self._year]

        self.figure_changed.emit(plots.hydrograph(
            cut(run.observed_q_mm), {name: cut(q) for name, q in run.simulated.items()},
            precip=cut(run.precip_mm), log=self._log))

    def export(self, path: str) -> None:
        if self._run is None:
            return
        try:
            written = export_run(self._run, Path(path))
        except UCatchError as exc:
            self.message.emit("error", str(exc))
        else:
            self.message.emit("success", f"Exported to {written}")


def _hydrological_year(index: pd.DatetimeIndex) -> pd.Index:
    return index.year + (index.month >= 10)
