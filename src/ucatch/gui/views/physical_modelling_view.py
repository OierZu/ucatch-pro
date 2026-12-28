"""Physical Modelling: SCS-CN parameters by hand or calibrated."""

from __future__ import annotations

from PySide6.QtWidgets import (
    QComboBox,
    QDoubleSpinBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ucatch.gui.viewmodels.physical_modelling_viewmodel import BOUNDS, PhysicalModellingViewModel
from ucatch.gui.widgets.module_page import ModulePage, data_table, fill_catchments, fill_table
from ucatch.gui.widgets.mpl_canvas import MplCanvas

LABELS = {"capacity_factor": "Soil capacity (x S)", "et_factor": "Evaporation factor",
          "percolation_rate": "Percolation rate (1/day)", "k_quick": "Quick flow, k (days)",
          "k_slow": "Baseflow, k (days)"}


class PhysicalModellingView(ModulePage):
    def __init__(self, vm: PhysicalModellingViewModel) -> None:
        super().__init__("Physical Modelling")
        self._vm = vm
        self._catchment = QComboBox()
        self._run = QPushButton("Run with these parameters")
        self._calibrate = QPushButton("Calibrate")
        box = QGroupBox("SCS-CN with soil moisture and baseflow")
        form = QFormLayout(box)
        form.addRow("Catchment", self._catchment)
        self._fields: dict[str, QDoubleSpinBox] = {}
        for name, (low, high) in BOUNDS.items():
            field = QDoubleSpinBox()
            field.setDecimals(3)
            field.setRange(low, high)
            field.setSingleStep((high - low) / 50)
            self._fields[name] = field
            form.addRow(LABELS[name], field)
        form.addRow(self._run)
        form.addRow(self._calibrate)
        left = QWidget()
        left.setFixedWidth(370)
        left_layout = QVBoxLayout(left)
        left_layout.addWidget(box)
        left_layout.addStretch()

        self._canvas = MplCanvas()
        self._table = data_table(70)
        right = QVBoxLayout()
        right.addWidget(self._canvas, stretch=1)
        right.addWidget(self._table)
        content = QHBoxLayout()
        content.addWidget(left)
        content.addLayout(right, stretch=1)
        self.body.addLayout(content, stretch=1)

        self._run.clicked.connect(self._run_model)
        self._catchment.activated.connect(self._run_model)
        self._calibrate.clicked.connect(lambda: vm.calibrate(self._catchment.currentData()))
        vm.catchments_changed.connect(self._fill_catchments)
        vm.parameters_changed.connect(self._show_parameters)
        vm.busy_changed.connect(self._set_busy)
        vm.figure_changed.connect(self._canvas.show_figure)
        vm.table_changed.connect(lambda table: fill_table(self._table, table))
        vm.message.connect(self.show_message)

    def load(self) -> None:
        self._vm.load()

    def _fill_catchments(self, names: dict[str, str]) -> None:
        fill_catchments(self._catchment, names)
        self._run_model()

    def _run_model(self) -> None:
        self._vm.run(self._catchment.currentData(), {k: f.value() for k, f in self._fields.items()})

    def _show_parameters(self, parameters: dict[str, float]) -> None:
        for name, value in parameters.items():
            self._fields[name].setValue(value)

    def _set_busy(self, busy: bool) -> None:
        for widget in (self._run, self._calibrate, self._catchment):
            widget.setEnabled(not busy)
