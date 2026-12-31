"""Machine Learning: comparison of the models on held-out catchments."""

from __future__ import annotations

from PySide6.QtWidgets import QComboBox

from ucatch.gui.viewmodels.machine_learning_viewmodel import CHARTS, MachineLearningViewModel
from ucatch.gui.widgets.module_page import ModulePage, data_table, fill_table, labelled
from ucatch.gui.widgets.mpl_canvas import MplCanvas


class MachineLearningView(ModulePage):
    def __init__(self, vm: MachineLearningViewModel) -> None:
        super().__init__("Machine Learning")
        self._vm = vm
        self._chart = QComboBox()
        self._chart.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToContents)
        for key, label in CHARTS.items():
            self._chart.addItem(label, key)
        self._canvas = MplCanvas()
        self._table = data_table(280)
        self.body.addLayout(labelled(("Chart", self._chart)))
        self.body.addWidget(self._canvas, stretch=1)
        self.body.addWidget(self._table)
        self._chart.activated.connect(lambda _: vm.show_chart(self._chart.currentData()))
        vm.figure_changed.connect(self._canvas.show_figure)
        vm.table_changed.connect(lambda table: fill_table(self._table, table))
        vm.message.connect(self.show_message)

    def load(self) -> None:
        self._vm.load()
