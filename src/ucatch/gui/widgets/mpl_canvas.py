"""Reusable Matplotlib canvas. Receives Figures already built in ucatch.reporting.plots."""

from __future__ import annotations

from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg, NavigationToolbar2QT
from matplotlib.figure import Figure
from PySide6.QtWidgets import QVBoxLayout, QWidget


class MplCanvas(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self._layout = QVBoxLayout(self)
        self._canvas: FigureCanvasQTAgg | None = None
        self._toolbar: NavigationToolbar2QT | None = None
        self.show_figure(Figure())

    def show_figure(self, fig: Figure) -> None:
        for w in (self._toolbar, self._canvas):
            if w is not None:
                self._layout.removeWidget(w)
                w.hide()  # deleteLater waits for the event loop
                w.deleteLater()
        fig.set_dpi(self.logicalDpiX())  # screen resolution, whatever matplotlibrc says
        self._canvas = FigureCanvasQTAgg(fig)
        self._toolbar = NavigationToolbar2QT(self._canvas, self)
        self._layout.addWidget(self._toolbar)
        self._layout.addWidget(self._canvas)
        self._canvas.draw_idle()
