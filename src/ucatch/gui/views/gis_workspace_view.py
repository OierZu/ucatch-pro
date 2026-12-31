"""GIS Workspace: map of the catchments."""

from __future__ import annotations

from PySide6.QtWidgets import QComboBox, QHBoxLayout

from ucatch.gui.viewmodels.gis_workspace_viewmodel import GisWorkspaceViewModel
from ucatch.gui.widgets.module_page import ModulePage, data_table, fill_catchments, fill_table, labelled
from ucatch.gui.widgets.mpl_canvas import MplCanvas


class GisWorkspaceView(ModulePage):
    def __init__(self, vm: GisWorkspaceViewModel) -> None:
        super().__init__("GIS Workspace")
        self._vm = vm
        self._layer = QComboBox()
        self._layer.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToContents)
        self._catchment = QComboBox()
        self._catchment.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToContents)
        self._canvas = MplCanvas()
        self._table = data_table()
        self._table.setFixedWidth(330)

        content = QHBoxLayout()
        content.addWidget(self._canvas, stretch=1)
        content.addWidget(self._table)
        self.body.addLayout(labelled(("Colour by", self._layer), ("Highlight", self._catchment)))
        self.body.addLayout(content, stretch=1)

        self._layer.activated.connect(lambda _: vm.show_layer(self._layer.currentData()))
        self._catchment.activated.connect(lambda _: vm.select(self._catchment.currentData()))
        vm.layers_changed.connect(self._fill_layers)
        vm.catchments_changed.connect(self._fill_catchments)
        vm.figure_changed.connect(self._canvas.show_figure)
        vm.table_changed.connect(lambda table: fill_table(self._table, table))
        vm.message.connect(self.show_message)

    def load(self) -> None:
        self._vm.load()

    def _fill_layers(self, layers: dict[str, str]) -> None:
        for key, label in layers.items():
            self._layer.addItem(label, key)
        self._vm.show_layer(self._layer.currentData())

    def _fill_catchments(self, names: dict[str, str]) -> None:
        fill_catchments(self._catchment, names)
        self._vm.select(self._catchment.currentData())
