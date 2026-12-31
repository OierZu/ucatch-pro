"""Physical Modelling ViewModel: run and calibrate the SCS-CN model on one gauged catchment."""

from __future__ import annotations

from dataclasses import asdict

import pandas as pd
from PySide6.QtCore import QThreadPool, Signal

from ucatch.gui.viewmodels.module_viewmodel import ModuleViewModel
from ucatch.gui.workers import ServiceWorker
from ucatch.hydro.continuous_scs import BOUNDS, ContinuousSCSParameters
from ucatch.reporting import plots
from ucatch.services.workspace_service import WorkspaceService, middle_parameters


class PhysicalModellingViewModel(ModuleViewModel):
    parameters_changed = Signal(object)   # {name: value}
    busy_changed = Signal(bool)

    def __init__(self, workspace: WorkspaceService) -> None:
        super().__init__(workspace)
        self._worker: ServiceWorker | None = None

    def _load(self) -> None:
        self.parameters_changed.emit(asdict(middle_parameters(BOUNDS)))
        super()._load()  # the view runs the first catchment with those parameters

    def run(self, catchment_id: str, parameters: dict[str, float]) -> None:
        with self.reported():
            c, sim, metrics = self.workspace.run_physical(catchment_id, ContinuousSCSParameters(**parameters))
            last = sim.index[-1] - pd.DateOffset(years=2)
            self.figure_changed.emit(plots.hydrograph(
                c.observed_q_mm.loc[last:], {"scs_cn_continuous": sim.loc[last:]},
                f"{c.name.title()}: last two years of the training period",
                c.forcing["precip_mm"].loc[last:]))
            self.table_changed.emit(pd.DataFrame({"SCS-CN": metrics}).T)
            self.message.emit("info", f"Scores over {sim.index[0]:%Y} to {sim.index[-1]:%Y}, the training "
                                      "period. They measure the fit, not the skill without a gauge.")

    def calibrate(self, catchment_id: str) -> None:
        if self._worker is not None:
            return
        self._worker = ServiceWorker(self.workspace.calibrate, catchment_id)
        self._worker.signals.finished.connect(lambda p: self._on_calibrated(catchment_id, p))
        self._worker.signals.failed.connect(self._on_failed)
        self.busy_changed.emit(True)
        self.message.emit("info", "Calibrating: 3000 parameter sets...")
        QThreadPool.globalInstance().start(self._worker)

    def _on_calibrated(self, catchment_id: str, parameters: ContinuousSCSParameters) -> None:
        self._worker = None
        self.busy_changed.emit(False)
        self.parameters_changed.emit(asdict(parameters))
        self.run(catchment_id, asdict(parameters))

    def _on_failed(self, text: str) -> None:
        self._worker = None
        self.busy_changed.emit(False)
        self.message.emit("error", text)
