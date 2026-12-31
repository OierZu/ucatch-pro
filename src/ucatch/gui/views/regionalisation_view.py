"""Regionalisation & Hybrid: the donors behind an ungauged prediction."""

from __future__ import annotations

from PySide6.QtWidgets import QComboBox

from ucatch.gui.viewmodels.regionalisation_viewmodel import CHARTS, RegionalisationViewModel
from ucatch.gui.widgets.module_page import ModulePage, data_table, fill_catchments, fill_table, labelled
from ucatch.gui.widgets.mpl_canvas import MplCanvas


class RegionalisationView(ModulePage):
    def __init__(self, vm: RegionalisationViewModel) -> None:
        super().__init__("Regionalisation & Hybrid")
        self._vm = vm
        self._catchment = QComboBox()
        self._chart = QComboBox()
        for combo in (self._catchment, self._chart):
            combo.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToContents)
        for key, label in CHARTS.items():
            self._chart.addItem(label, key)
        self._canvas = MplCanvas()
        self._table = data_table(300)
        self.body.addLayout(labelled(("Catchment treated as ungauged", self._catchment),
                                     ("Chart", self._chart)))
        self.body.addWidget(self._canvas, stretch=1)
        self.body.addWidget(self._table)
        self._catchment.activated.connect(lambda _: vm.select(self._catchment.currentData()))
        self._chart.activated.connect(lambda _: vm.show_chart(self._chart.currentData()))
        vm.catchments_changed.connect(self._fill_catchments)
        vm.figure_changed.connect(self._canvas.show_figure)
        vm.table_changed.connect(lambda table: fill_table(self._table, table))
        vm.message.connect(self.show_message)

    def load(self) -> None:
        self._vm.load()

    def _fill_catchments(self, names: dict[str, str]) -> None:
        fill_catchments(self._catchment, names)
        self._vm.select(self._catchment.currentData())
