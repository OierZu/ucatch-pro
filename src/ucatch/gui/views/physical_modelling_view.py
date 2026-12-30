
"""Physical Modelling interface for U-CATCH PRO."""

import pandas as pd
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QDoubleSpinBox,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ucatch.gui.viewmodels.physical_modelling_viewmodel import (
    PhysicalModellingViewModel,
)


class PhysicalModellingView(QWidget):
    """Interface for rainfall-runoff simulation."""

    def __init__(self, vm: PhysicalModellingViewModel):
        super().__init__()

        self.vm = vm

        self.setStyleSheet("""
            QWidget {
                background-color: white;
                color: #202020;
                font-family: Segoe UI;
                font-size: 10pt;
            }

            QLabel#heading {
                background-color: #102B50;
                color: white;
                font-size: 18pt;
                font-weight: bold;
                padding: 12px;
            }

            QLabel#section {
                color: #102B50;
                font-size: 12pt;
                font-weight: bold;
            }

            QFrame#panel {
                background-color: #F3F6FA;
                border: 1px solid #C5D2E2;
                border-radius: 5px;
                padding: 8px;
            }

            QDoubleSpinBox {
                background-color: white;
                padding: 5px;
                border: 1px solid #B8C7D9;
            }

            QPushButton {
                background-color: #102B50;
                color: white;
                border: none;
                border-radius: 4px;
                padding: 9px;
                font-weight: bold;
            }

            QPushButton:hover {
                background-color: #244F80;
            }

            QTableWidget {
                background-color: white;
                border: 1px solid #C5D2E2;
                gridline-color: #D5DCE5;
            }

            QHeaderView::section {
                background-color: #DCE8F5;
                color: #102B50;
                font-weight: bold;
                padding: 7px;
            }
        """)

        root = QVBoxLayout(self)
        root.setContentsMargins(8, 8, 8, 8)
        root.setSpacing(10)

        heading = QLabel("PHYSICAL MODELLING")
        heading.setObjectName("heading")
        root.addWidget(heading)

        description = QLabel(
            "Configure the rainfall-runoff model and simulate "
            "streamflow using available rainfall data."
        )
        description.setWordWrap(True)
        root.addWidget(description)

        # Dataset information
        self.dataset_label = QLabel()
        self.dataset_label.setWordWrap(True)
        root.addWidget(self.dataset_label)

        # Model configuration panel
        settings_panel = QFrame()
        settings_panel.setObjectName("panel")

        settings_layout = QVBoxLayout(settings_panel)

        settings_heading = QLabel("Model Configuration")
        settings_heading.setObjectName("section")
        settings_layout.addWidget(settings_heading)

        form = QFormLayout()

        self.curve_number = QDoubleSpinBox()
        self.curve_number.setRange(30.0, 100.0)
        self.curve_number.setDecimals(1)
        self.curve_number.setValue(71.5)

        self.ia_ratio = QDoubleSpinBox()
        self.ia_ratio.setRange(0.0, 1.0)
        self.ia_ratio.setDecimals(3)
        self.ia_ratio.setSingleStep(0.01)
        self.ia_ratio.setValue(0.2)

        self.routing_k = QDoubleSpinBox()
        self.routing_k.setRange(0.01, 365.0)
        self.routing_k.setDecimals(2)
        self.routing_k.setValue(2.5)

        self.initial_flow = QDoubleSpinBox()
        self.initial_flow.setRange(0.0, 10000.0)
        self.initial_flow.setDecimals(3)
        self.initial_flow.setValue(0.0)

        self.dynamic_amc = QCheckBox(
            "Enable dynamic antecedent moisture conditions"
        )
        self.dynamic_amc.setChecked(True)

        form.addRow("Curve Number (CN):", self.curve_number)
        form.addRow("Initial Abstraction Ratio:", self.ia_ratio)
        form.addRow("Routing Constant (days):", self.routing_k)
        form.addRow("Initial Flow (mm):", self.initial_flow)
        form.addRow("", self.dynamic_amc)

        settings_layout.addLayout(form)

        root.addWidget(settings_panel)

        # Action buttons
        actions = QHBoxLayout()

        self.run_button = QPushButton("Run Simulation")
        self.clear_button = QPushButton("Clear Results")

        actions.addWidget(self.run_button)
        actions.addWidget(self.clear_button)

        root.addLayout(actions)

        # Results panel
        results_heading = QLabel("Simulation Results")
        results_heading.setObjectName("section")
        root.addWidget(results_heading)

        self.summary_label = QLabel(
            "No simulation has been completed."
        )
        self.summary_label.setWordWrap(True)
        root.addWidget(self.summary_label)

        self.results_table = QTableWidget()
        self.results_table.setEditTriggers(
            QTableWidget.EditTrigger.NoEditTriggers
        )
        self.results_table.setAlternatingRowColors(True)
        root.addWidget(self.results_table, stretch=1)

        self.status_label = QLabel("Ready.")
        self.status_label.setWordWrap(True)
        self.status_label.setStyleSheet("""
            background-color: #DCE8F5;
            color: #102B50;
            padding: 9px;
            font-weight: bold;
        """)
        root.addWidget(self.status_label)

        # Connections
        self.run_button.clicked.connect(self.run_simulation)
        self.clear_button.clicked.connect(self.clear_results)

        self.vm.status_changed.connect(self.show_status)
        self.vm.results_changed.connect(self.display_results)
        self.vm.simulation_completed.connect(
            self.on_simulation_completed
        )

        self.refresh_dataset_status()

    def refresh_dataset_status(self):
        datasets = self.vm.get_available_datasets()

        rainfall = datasets.get("rainfall")

        if rainfall is None:
            self.dataset_label.setText(
                "Rainfall dataset: Not available. "
                "Import rainfall data in Data Management first."
            )
        else:
            self.dataset_label.setText(
                f"Rainfall dataset available: {len(rainfall)} records."
            )

    def run_simulation(self):
        datasets = self.vm.get_available_datasets()

        rainfall = datasets.get("rainfall")

        if rainfall is None:
            QMessageBox.warning(
                self,
                "Rainfall Data Required",
                "Please import rainfall data in Data Management "
                "before running the simulation.",
            )
            return

        parameters = {
            "method": "scs_cn",
            "curve_number": self.curve_number.value(),
            "ia_ratio": self.ia_ratio.value(),
            "dynamic_amc": self.dynamic_amc.isChecked(),
            "routing_k_days": self.routing_k.value(),
            "initial_flow_mm": self.initial_flow.value(),
        }

        try:
            self.vm.set_parameters(parameters)
            self.vm.run_simulation()

        except Exception as exc:
            QMessageBox.critical(
                self,
                "Simulation Error",
                str(exc),
            )

    def display_results(self, results):
        if results is None:
            self.results_table.clear()
            self.results_table.setRowCount(0)
            self.results_table.setColumnCount(0)
            return

        if isinstance(results, pd.Series):
            results = results.to_frame()

        if not isinstance(results, pd.DataFrame):
            return

        self.results_table.clear()
        self.results_table.setRowCount(len(results))
        self.results_table.setColumnCount(len(results.columns))

        self.results_table.setHorizontalHeaderLabels(
            [str(column) for column in results.columns]
        )

        self.results_table.setVerticalHeaderLabels(
            [str(index) for index in results.index]
        )

        for row in range(len(results)):
            for column in range(len(results.columns)):
                value = results.iloc[row, column]

                item = QTableWidgetItem(str(value))
                item.setTextAlignment(
                    Qt.AlignmentFlag.AlignCenter
                )

                self.results_table.setItem(
                    row,
                    column,
                    item,
                )

        self.results_table.resizeColumnsToContents()

    def on_simulation_completed(self, output):
        summary = output.get("summary", {})

        if summary:
            text = "\n".join(
                f"{key}: {value}"
                for key, value in summary.items()
            )
            self.summary_label.setText(text)

        self.refresh_dataset_status()

    def clear_results(self):
        self.vm.clear_results()

        self.summary_label.setText(
            "No simulation has been completed."
        )

        self.results_table.clear()
        self.results_table.setRowCount(0)
        self.results_table.setColumnCount(0)

    def show_status(self, level, message):
        colors = {
            "success": "#16823B",
            "error": "#B00020",
            "warning": "#A65B00",
            "info": "#102B50",
        }

        color = colors.get(level, "#102B50")

        self.status_label.setStyleSheet(
            f"background-color: #DCE8F5;"
            f"color: {color};"
            "padding: 9px;"
            "font-weight: bold;"
        )

        self.status_label.setText(message)
