"""Simulation & Results: choose a catchment, run the models, read and export the result.

Only renders what the ViewModel emits.
"""

from __future__ import annotations

import pandas as pd
from PySide6.QtCore import Qt
from PySide6.QtGui import QShowEvent
from PySide6.QtWidgets import (
    QButtonGroup,
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QProgressBar,
    QPushButton,
    QRadioButton,
    QScrollArea,
    QTableView,
    QVBoxLayout,
    QWidget,
)

from ucatch.core.entities import CatchmentDescriptors
from ucatch.gui.viewmodels.results_viewmodel import ResultsViewModel
from ucatch.gui.widgets.mpl_canvas import MplCanvas
from ucatch.gui.widgets.table_models import DataFrameModel
from ucatch.reporting.simulation_run import SimulationRun

EXPORT_FILTERS = {"csv": "CSV, daily series (*.csv)", "xlsx": "Excel workbook (*.xlsx)",
                  "pdf": "PDF report (*.pdf)"}
BANNER = {"ok": ("#E3F4E6", "#0B5A1E", "No alerts"), "warning": ("#FFF1D6", "#6B4300", "Low reliability"),
          "unreliable": ("#FBE0E0", "#8A0F1C", "Unreliable")}
# field: (label, minimum, maximum, decimals, default)
DESCRIPTOR_FIELDS = {
    "area_km2": ("Area (km²)", 0.01, 1e8, 1, 500.0),
    "mean_elev_m": ("Mean elevation (m)", -400, 8000, 0, 900.0),
    "mean_slope_pct": ("Mean slope (%)", 0, 300, 1, 15.0),
    "cn_mean": ("Curve number, CN II", 30, 98, 1, 72.0),
    "forest_frac": ("Forest fraction (0 to 1)", 0, 1, 2, 0.30),
}


class ResultsView(QWidget):
    def __init__(self, vm: ResultsViewModel) -> None:
        super().__init__()
        self._vm = vm
        self._project: tuple[str, dict] | None = None  # name and catchment last shown
        self._shown: dict[str, float] = {}   # descriptor values as displayed, to spot edits

        heading = QLabel("Simulation & Results")
        heading.setStyleSheet("background-color: #B8D5F5; color: #17365D; font-size: 19pt; "
                              "font-weight: bold; padding: 12px;")
        self._status = QLabel("Choose a catchment and run the models.")
        self._status.setWordWrap(True)
        self._status.setStyleSheet("padding: 8px;")

        body = QHBoxLayout()
        body.addWidget(self._build_controls())
        body.addWidget(self._build_results(), stretch=1)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)
        layout.addWidget(heading)
        layout.addLayout(body, stretch=1)
        layout.addWidget(self._status)
        self._connect()
        self._update_mode()

    # --- construction -------------------------------------------------------------------------
    def _build_controls(self) -> QWidget:
        self._held_out = QRadioButton("Gauged catchment, treated as ungauged")
        self._new = QRadioButton("New catchment")
        self._held_out.setChecked(True)
        self._mode = QButtonGroup(self)
        self._mode.addButton(self._held_out)
        self._mode.addButton(self._new)
        self._catchment = QComboBox()
        self._catchment.setSizeAdjustPolicy(
            QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self._name = QLineEdit()
        self._name.setPlaceholderText("Catchment name")

        target = QGroupBox("Target catchment")
        target_layout = QVBoxLayout(target)
        for w in (self._held_out, self._catchment, self._new, self._name):
            target_layout.addWidget(w)

        self._fields: dict[str, QDoubleSpinBox] = {}
        descriptors = QGroupBox("Descriptors")
        form = QFormLayout(descriptors)
        for key, (label, low, high, decimals, default) in DESCRIPTOR_FIELDS.items():
            self._fields[key] = _spin_box(low, high, decimals, default)
            form.addRow(label, self._fields[key])

        self._forcing = QGroupBox("Daily rainfall and temperature")
        self._path = QLineEdit()
        self._path.setReadOnly(True)
        self._path.setPlaceholderText("CSV or Excel file")
        self._browse = QPushButton("Browse...")
        self._latitude = _spin_box(-90, 90, 2, 42.0)
        hint = QLabel("Columns: date, precip_mm, tmean_c, and pet_mm or tmin_c and tmax_c. "
                      "Optional: q_mm, only used to score the result.")
        hint.setWordWrap(True)
        hint.setStyleSheet("color: #444444; font-weight: normal;")
        forcing_form = QFormLayout(self._forcing)
        forcing_form.addRow(self._path)
        forcing_form.addRow(self._browse)
        forcing_form.addRow("Latitude (°)", self._latitude)
        forcing_form.addRow(hint)

        models = QGroupBox("Models")
        self._models_layout = QVBoxLayout(models)
        self._models: dict[str, QCheckBox] = {}

        self._run_button = QPushButton("Run simulation")
        self._run_button.setEnabled(False)
        self._run_button.setStyleSheet(
            "QPushButton { background: #2675D8; color: white; font-weight: bold; padding: 10px; }"
            "QPushButton:disabled { background: #B9C6D6; }")
        self._progress = QProgressBar()
        self._progress.setVisible(False)

        panel = QWidget()
        layout = QVBoxLayout(panel)
        for w in (target, descriptors, self._forcing, models):
            layout.addWidget(w)
        layout.addStretch()
        scroll = QScrollArea()
        scroll.setWidget(panel)
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        column = QWidget()
        column.setFixedWidth(370)
        column_layout = QVBoxLayout(column)
        column_layout.setContentsMargins(0, 0, 0, 0)
        column_layout.addWidget(scroll, stretch=1)
        column_layout.addWidget(self._run_button)
        column_layout.addWidget(self._progress)
        return column

    def _build_results(self) -> QWidget:
        self._title = QLabel("No simulation yet")
        self._title.setWordWrap(True)
        self._title.setStyleSheet("font-size: 12pt; font-weight: bold; color: #17365D;")
        self._banner = QLabel()
        self._banner.setWordWrap(True)
        self._banner.setVisible(False)

        self._chart = QComboBox()
        self._chart.addItem("Hydrograph", "hydrograph")
        self._chart.addItem("Flow duration curve", "fdc")
        self._year = QComboBox()
        self._year.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToContents)
        self._log = QCheckBox("Log scale")
        self._export = {ext: QPushButton(f"Export {ext.upper()}") for ext in ("csv", "xlsx", "pdf")}
        self._export["xlsx"].setText("Export Excel")
        toolbar = QHBoxLayout()
        for w in (self._chart, self._year, self._log):
            toolbar.addWidget(w)
        toolbar.addStretch()
        for w in self._export.values():
            toolbar.addWidget(w)

        self._canvas = MplCanvas()
        self._table = QTableView()
        self._table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self._table.setFixedHeight(170)

        self._results = QWidget()
        layout = QVBoxLayout(self._results)
        layout.addWidget(self._title)
        layout.addWidget(self._banner)
        layout.addLayout(toolbar)
        layout.addWidget(self._canvas, stretch=1)
        layout.addWidget(self._table)
        self._set_result_controls(False)
        return self._results

    def _connect(self) -> None:
        vm = self._vm
        self._held_out.toggled.connect(self._update_mode)
        self._catchment.currentIndexChanged.connect(self._select_catchment)
        self._browse.clicked.connect(self._choose_forcing)
        self._run_button.clicked.connect(self._run)
        self._chart.currentIndexChanged.connect(self._change_chart)
        self._year.activated.connect(lambda _: vm.show_year(self._year.currentData()))
        self._log.toggled.connect(vm.set_log_scale)
        for ext, button in self._export.items():
            button.clicked.connect(lambda _=False, ext=ext: self._choose_export(ext))

        vm.dataset_changed.connect(self._fill_catchments)
        vm.models_changed.connect(self._fill_models)
        vm.descriptors_changed.connect(self._fill_descriptors)
        vm.busy_changed.connect(self._set_busy)
        vm.progress_changed.connect(self._show_progress)
        vm.run_changed.connect(self._show_run)
        vm.years_changed.connect(self._fill_years)
        vm.figure_changed.connect(self._canvas.show_figure)
        vm.metrics_changed.connect(self._show_metrics)
        vm.reliability_changed.connect(self._show_reliability)
        vm.message.connect(self._show_message)

    # --- user actions -------------------------------------------------------------------------
    def showEvent(self, event: QShowEvent) -> None:  # noqa: N802 (API Qt)
        super().showEvent(event)
        self._vm.load_dataset()

    def use_project(self, project: dict | None) -> None:
        """Take what Catchment Setup knows about the catchment, again only if it has changed there."""
        if project is None:
            return
        catchment = dict(project.get("catchment", {}))
        if (project["project_name"], catchment) == self._project:
            return
        self._project = (project["project_name"], catchment)
        self._new.setChecked(True)
        self._name.setText(project["project_name"])
        self._fill_from_project()

    def _fill_from_project(self) -> None:
        catchment = self._project[1] if self._project else {}
        for key in ("area_km2", "mean_elev_m", "mean_slope_pct"):
            if catchment.get(key) is not None:
                self._fields[key].setValue(catchment[key])
        if catchment.get("outlet_latitude") is not None:
            self._latitude.setValue(catchment["outlet_latitude"])

    def _new_catchment_hint(self) -> str:
        if self._project and self._project[1].get("mean_elev_m") is not None:
            return ("Area, elevation, slope and latitude come from Catchment Setup. "
                    "Fill in the rest: the other values are only placeholders.")
        return "Fill in the descriptors. The values shown are only placeholders."

    def _run(self) -> None:
        models = [name for name, box in self._models.items() if box.isChecked()]
        values = {key: box.value() for key, box in self._fields.items()}
        if self._held_out.isChecked():
            # Untouched fields keep the exact dataset value, not the rounded one on screen.
            edited = {k: v for k, v in values.items() if v != self._shown.get(k)}
            self._vm.simulate_held_out(self._catchment.currentData(), edited, models)
        else:
            self._vm.simulate_new(self._name.text(), values, self._latitude.value(), self._path.text(),
                                  models)

    def _choose_forcing(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Daily rainfall and temperature", "",
                                              "Tables (*.csv *.xlsx *.xls)")
        if path:
            self._path.setText(path)

    def _choose_export(self, ext: str) -> None:
        name = self._vm.run.target.name if self._vm.run else "simulation"
        safe = "".join(ch if ch.isalnum() else "_" for ch in name).strip("_").lower()
        path, _ = QFileDialog.getSaveFileName(self, "Export", f"{safe}.{ext}", EXPORT_FILTERS[ext])
        if path:
            self._vm.export(path if path.lower().endswith(f".{ext}") else f"{path}.{ext}")

    def _change_chart(self) -> None:
        chart = self._chart.currentData()
        self._year.setVisible(chart == "hydrograph")
        self._log.setVisible(chart == "hydrograph")
        self._vm.show_chart(chart)

    def _select_catchment(self) -> None:
        if self._held_out.isChecked() and self._catchment.currentData():
            self._vm.select_catchment(self._catchment.currentData())

    def _update_mode(self) -> None:
        held_out = self._held_out.isChecked()
        self._catchment.setEnabled(held_out)
        self._name.setEnabled(not held_out)
        self._forcing.setVisible(not held_out)
        if held_out:
            self._select_catchment()
        else:  # do not leave another catchment's values behind
            for key, (*_, default) in DESCRIPTOR_FIELDS.items():
                self._fields[key].setValue(default)
            self._fill_from_project()
            self._show_message("info", self._new_catchment_hint())

    # --- ViewModel signals --------------------------------------------------------------------
    def _fill_catchments(self, names: dict[str, str]) -> None:
        self._catchment.clear()
        for cid, name in sorted(names.items(), key=lambda item: item[1]):
            self._catchment.addItem(f"{name.title()} ({cid.split('_')[-1]})", cid)
        self._run_button.setEnabled(True)

    def _fill_models(self, models: dict[str, tuple[str, bool]]) -> None:
        for name, (label, checked) in models.items():
            self._models[name] = QCheckBox(label)
            self._models[name].setChecked(checked)
            self._models_layout.addWidget(self._models[name])

    def _fill_descriptors(self, descriptors: CatchmentDescriptors) -> None:
        for key, box in self._fields.items():
            box.setValue(getattr(descriptors, key))
        self._shown = {key: box.value() for key, box in self._fields.items()}

    def _set_busy(self, busy: bool) -> None:
        self._run_button.setEnabled(not busy)
        self._progress.setVisible(busy)
        self._progress.setValue(0)

    def _show_progress(self, percent: int, message: str) -> None:
        self._progress.setValue(percent)
        self._show_message("info", message)

    def _show_run(self, run: SimulationRun) -> None:
        index = run.precip_mm.index
        self._title.setText(f"{run.target.name.title()}, {index[0]:%d %b %Y} to {index[-1]:%d %b %Y}. "
                            f"Trained on {run.training_summary}.")
        self._set_result_controls(True)
        self._show_message("success", "Simulation finished.")

    def _fill_years(self, years: list[int]) -> None:
        self._year.clear()
        self._year.addItem("Whole period", None)
        for year in years:
            self._year.addItem(f"Oct {year - 1} to Sep {year}", year)

    def _show_metrics(self, table: pd.DataFrame) -> None:
        self._table.setModel(DataFrameModel(table))

    def _show_reliability(self, level: str, message: str) -> None:
        background, ink, label = BANNER[level]
        self._banner.setStyleSheet(f"background: {background}; color: {ink}; padding: 8px; "
                                   f"border-left: 5px solid {ink};")
        self._banner.setText(f"<b>{label}.</b> {message}")
        self._banner.setVisible(True)

    def _show_message(self, level: str, text: str) -> None:
        ink = {"error": "#B00020", "success": "#16823B"}.get(level, "#17365D")
        self._status.setStyleSheet(f"color: {ink}; padding: 8px; font-weight: bold;")
        self._status.setText(text)

    def _set_result_controls(self, enabled: bool) -> None:
        for w in (self._chart, self._year, self._log, *self._export.values()):
            w.setEnabled(enabled)


def _spin_box(low: float, high: float, decimals: int, value: float) -> QDoubleSpinBox:
    box = QDoubleSpinBox()
    box.setRange(low, high)
    box.setDecimals(decimals)
    box.setValue(value)
    return box
