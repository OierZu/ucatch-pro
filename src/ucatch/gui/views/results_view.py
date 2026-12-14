"""Results view: only renders what the ViewModel emits."""

from __future__ import annotations

from PySide6.QtWidgets import QLabel, QPushButton, QTableView, QVBoxLayout, QWidget

from ucatch.gui.viewmodels.results_viewmodel import ResultsViewModel
from ucatch.gui.widgets.mpl_canvas import MplCanvas
from ucatch.gui.widgets.table_models import DataFrameModel


class ResultsView(QWidget):
    def __init__(self, vm: ResultsViewModel) -> None:
        super().__init__()
        self._vm = vm
        self._banner = QLabel()
        self._banner.setVisible(False)
        self._canvas = MplCanvas()
        self._table = QTableView()
        fdc_btn = QPushButton("Flow duration curve (FDC)")
        fdc_btn.clicked.connect(vm.show_fdc)

        layout = QVBoxLayout(self)
        for w in (self._banner, self._canvas, fdc_btn, self._table):
            layout.addWidget(w)

        vm.figure_changed.connect(self._canvas.show_figure)
        vm.metrics_changed.connect(lambda df: self._table.setModel(DataFrameModel(df)))
        vm.reliability_changed.connect(self._show_warning)

    def _show_warning(self, level: str, message: str) -> None:
        color = "#b00020" if level == "unreliable" else "#b26a00"
        self._banner.setStyleSheet(f"background:{color};color:white;padding:6px;")
        self._banner.setText(message)
        self._banner.setVisible(True)
