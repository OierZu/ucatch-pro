"""Results ViewModel: observable state + service calls. No widgets.

MVVM rule: a ViewModel may import QtCore (Signals) but never QtWidgets.
"""

from __future__ import annotations

import pandas as pd
from matplotlib.figure import Figure
from PySide6.QtCore import QObject, Signal

from ucatch.core.entities import Reliability, SimulationResult
from ucatch.reporting import plots


class ResultsViewModel(QObject):
    figure_changed = Signal(object)          # Figure
    metrics_changed = Signal(object)         # pd.DataFrame
    reliability_changed = Signal(str, str)   # level, message

    def __init__(self) -> None:
        super().__init__()
        self._results: list[SimulationResult] = []
        self._observed: pd.Series | None = None

    def set_results(self, results: list[SimulationResult], observed: pd.Series | None) -> None:
        self._results, self._observed = results, observed
        sims = {r.model_name: r.simulated_q_mm for r in results}
        self.figure_changed.emit(plots.hydrograph(observed, sims, "Simulated hydrograph"))
        self.metrics_changed.emit(pd.DataFrame({r.model_name: r.metrics for r in results}).T)
        worst = max((r.reliability for r in results), default=Reliability.OK,
                    key=lambda x: list(Reliability).index(x))
        if worst is not Reliability.OK:
            self.reliability_changed.emit(
                worst.value, "The target catchment lies outside the range of the training catchments.")

    def show_fdc(self) -> Figure:
        fig = plots.fdc_plot(self._observed, {r.model_name: r.simulated_q_mm for r in self._results})
        self.figure_changed.emit(fig)
        return fig
