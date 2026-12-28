"""Data Management: the training catchments and a check for the user's own file."""

from __future__ import annotations

import pandas as pd
from PySide6.QtWidgets import QDoubleSpinBox, QFileDialog, QPushButton

from ucatch.gui.viewmodels.data_management_viewmodel import DataManagementViewModel
from ucatch.gui.widgets.module_page import ModulePage, data_table, fill_table, labelled
from ucatch.gui.widgets.mpl_canvas import MplCanvas


class DataManagementView(ModulePage):
    def __init__(self, vm: DataManagementViewModel) -> None:
        super().__init__("Data Management")
        self._vm = vm
        self._table = data_table()
        self._canvas = MplCanvas()
        self._latitude = QDoubleSpinBox()
        self._latitude.setRange(-90, 90)
        self._latitude.setValue(42.0)
        check = QPushButton("Check a rainfall and temperature file...")
        check.clicked.connect(self._choose_file)
        self._report = data_table(150)
        self._report.setVisible(False)

        self.body.addWidget(self._table, stretch=2)
        self.body.addWidget(self._canvas, stretch=3)
        self.body.addLayout(labelled(("", check), ("Latitude (°)", self._latitude)))
        self.body.addWidget(self._report)
        vm.table_changed.connect(self._show_table)
        vm.figure_changed.connect(self._canvas.show_figure)
        vm.file_checked.connect(self._show_report)
        vm.message.connect(self.show_message)

    def load(self) -> None:
        self._vm.load()

    def _show_table(self, table: pd.DataFrame) -> None:
        fill_table(self._table, table)
        self._table.selectionModel().currentRowChanged.connect(
            lambda current, _: self._vm.select_row(current.row()))

    def _choose_file(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Rainfall and temperature", "",
                                              "Tables (*.csv *.xlsx *.xls)")
        if path:
            self._vm.check_file(path, self._latitude.value())

    def _show_report(self, report: pd.DataFrame) -> None:
        self._report.setVisible(not report.empty)
        fill_table(self._report, report)
