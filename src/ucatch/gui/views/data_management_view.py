
"""Data Management interface for U-CATCH PRO."""

from pathlib import Path

import pandas as pd
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ucatch.gui.viewmodels.data_management_viewmodel import (
    DataManagementViewModel,
)


class DataManagementView(QWidget):
    """Import, inspect, manage and export hydrological datasets."""

    DATA_TYPES = {
        "Rainfall": "rainfall",
        "Temperature": "temperature",
        "Potential Evapotranspiration (PET)": "pet",
        "Observed Streamflow": "streamflow",
    }

    def __init__(self, vm: DataManagementViewModel):
        super().__init__()

        self._vm = vm
        self.current_data_type = None
        self.current_dataset = None
        self.current_report = None

        self.setWindowTitle("Data Management")

        self.setStyleSheet("""
            QWidget {
                background-color: #FFFFFF;
                color: #202020;
                font-family: Segoe UI;
                font-size: 10pt;
            }

            QGroupBox {
                color: #102B50;
                font-weight: bold;
            }

            QFrame#panel {
                background-color: #F3F6FA;
                border: 1px solid #C5D2E2;
                border-radius: 5px;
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

            QPushButton {
                background-color: #102B50;
                color: white;
                border: none;
                border-radius: 4px;
                padding: 9px 14px;
                font-weight: bold;
            }

            QPushButton:hover {
                background-color: #244F80;
            }

            QPushButton:disabled {
                background-color: #AAB4C2;
                color: #EEEEEE;
            }

            QComboBox {
                background-color: white;
                color: black;
                border: 1px solid #8FA8C8;
                padding: 7px;
                min-width: 220px;
            }

            QTableWidget {
                background-color: white;
                color: #202020;
                gridline-color: #D5DCE5;
                border: 1px solid #C5D2E2;
                selection-background-color: #DCE8F5;
                selection-color: #102B50;
            }

            QHeaderView::section {
                background-color: #DCE8F5;
                color: #102B50;
                font-weight: bold;
                padding: 7px;
                border: 1px solid #C5D2E2;
            }
        """)

        root = QVBoxLayout(self)
        root.setContentsMargins(8, 8, 8, 8)
        root.setSpacing(12)

        heading = QLabel("DATA MANAGEMENT")
        heading.setObjectName("heading")
        root.addWidget(heading)

        introduction = QLabel(
            "Import, inspect and manage hydrological datasets "
            "for your catchment modelling project."
        )
        introduction.setWordWrap(True)
        root.addWidget(introduction)

        # Import panel
        import_panel = QFrame()
        import_panel.setObjectName("panel")

        import_layout = QVBoxLayout(import_panel)

        section = QLabel("Dataset Import")
        section.setObjectName("section")
        import_layout.addWidget(section)

        selection_layout = QHBoxLayout()

        selection_layout.addWidget(
            QLabel("Dataset type:")
        )

        self.dataset_type_combo = QComboBox()
        self.dataset_type_combo.addItems(self.DATA_TYPES.keys())
        selection_layout.addWidget(self.dataset_type_combo)

        self.browse_button = QPushButton("Browse Dataset")
        self.browse_button.clicked.connect(self.import_dataset)
        selection_layout.addWidget(self.browse_button)

        selection_layout.addStretch()
        import_layout.addLayout(selection_layout)

        self.file_label = QLabel("No dataset selected.")
        self.file_label.setWordWrap(True)
        import_layout.addWidget(self.file_label)

        root.addWidget(import_panel)

        # Dataset management panel
        management_panel = QFrame()
        management_panel.setObjectName("panel")

        management_layout = QVBoxLayout(management_panel)

        management_heading = QLabel("Dataset Management")
        management_heading.setObjectName("section")
        management_layout.addWidget(management_heading)

        management_buttons = QHBoxLayout()

        self.remove_button = QPushButton("Remove Dataset")
        self.remove_button.clicked.connect(self.remove_dataset)
        self.remove_button.setEnabled(False)

        self.export_button = QPushButton("Export Dataset")
        self.export_button.clicked.connect(self.export_dataset)
        self.export_button.setEnabled(False)

        management_buttons.addWidget(self.remove_button)
        management_buttons.addWidget(self.export_button)
        management_buttons.addStretch()

        management_layout.addLayout(management_buttons)

        root.addWidget(management_panel)

        # Preview panel
        preview_panel = QFrame()
        preview_panel.setObjectName("panel")

        preview_layout = QVBoxLayout(preview_panel)

        preview_heading = QLabel("Dataset Preview")
        preview_heading.setObjectName("section")
        preview_layout.addWidget(preview_heading)

        self.dataset_table = QTableWidget()
        self.dataset_table.setAlternatingRowColors(True)
        self.dataset_table.setEditTriggers(
            QTableWidget.EditTrigger.NoEditTriggers
        )
        self.dataset_table.setSelectionBehavior(
            QTableWidget.SelectionBehavior.SelectRows
        )

        self.dataset_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.ResizeToContents
        )

        self.dataset_table.horizontalHeader().setStretchLastSection(
            True
        )

        preview_layout.addWidget(self.dataset_table)

        root.addWidget(preview_panel, stretch=1)

        # Quality report
        quality_panel = QFrame()
        quality_panel.setObjectName("panel")

        quality_layout = QVBoxLayout(quality_panel)

        quality_heading = QLabel("Data Quality Assessment")
        quality_heading.setObjectName("section")
        quality_layout.addWidget(quality_heading)

        self.quality_label = QLabel(
            "Import a dataset to display its quality assessment."
        )
        self.quality_label.setWordWrap(True)
        self.quality_label.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
        )

        quality_layout.addWidget(self.quality_label)

        root.addWidget(quality_panel)

        # Status
        self.status_label = QLabel("Ready.")
        self.status_label.setWordWrap(True)
        self.status_label.setStyleSheet(
            "background-color: #DCE8F5;"
            "padding: 9px;"
            "color: #102B50;"
            "font-weight: bold;"
        )

        root.addWidget(self.status_label)

        # ViewModel connections
        self._vm.status_changed.connect(self.show_status)
        self._vm.dataset_changed.connect(self.on_dataset_changed)

    def import_dataset(self):
        """Select and import a hydrological dataset."""

        selected_name = self.dataset_type_combo.currentText()
        data_type = self.DATA_TYPES[selected_name]

        path, _ = QFileDialog.getOpenFileName(
            self,
            f"Import {selected_name} Dataset",
            str(Path.home()),
            "Supported datasets (*.csv *.xlsx *.xls);;"
            "CSV files (*.csv);;"
            "Excel files (*.xlsx *.xls)",
        )

        if not path:
            return

        self.current_data_type = data_type
        self.file_label.setText(path)

        self.status_label.setText(
            f"Importing {selected_name} dataset..."
        )

        self._vm.import_dataset(data_type, path)

    def on_dataset_changed(
        self,
        data_type: str,
        dataset: object,
        report: dict,
    ):
        """Display imported dataset and its quality report."""

        self.current_data_type = data_type
        self.current_dataset = dataset
        self.current_report = report

        if not isinstance(dataset, (pd.DataFrame, pd.Series)):
            self.show_status(
                "error",
                "The imported dataset has an unsupported format.",
            )
            return

        self.display_dataset(dataset)
        self.display_quality_report(report)

        accepted = self._vm.get_dataset(data_type) is not None

        self.remove_button.setEnabled(accepted)
        self.export_button.setEnabled(accepted)

        if not accepted:
            self.show_status(
                "warning",
                "Dataset was not accepted. Review the quality report.",
            )

    def display_dataset(self, dataset):
        """Display the first 200 rows of the dataset."""

        if isinstance(dataset, pd.Series):
            dataset = dataset.to_frame()

        preview = dataset.head(200)

        self.dataset_table.clear()
        self.dataset_table.setRowCount(len(preview))
        self.dataset_table.setColumnCount(len(preview.columns) + 1)

        headers = ["Date"] + [
            str(column) for column in preview.columns
        ]

        self.dataset_table.setHorizontalHeaderLabels(headers)

        for row_index, (index, row) in enumerate(
            preview.iterrows()
        ):
            date_item = QTableWidgetItem(str(index))
            self.dataset_table.setItem(
                row_index,
                0,
                date_item,
            )

            for column_index, value in enumerate(row):
                item = QTableWidgetItem(str(value))

                self.dataset_table.setItem(
                    row_index,
                    column_index + 1,
                    item,
                )

        self.dataset_table.resizeColumnsToContents()

    def display_quality_report(self, report):
        """Present the dataset quality assessment."""

        if not isinstance(report, dict):
            self.quality_label.setText(
                "Quality report is not available."
            )
            return

        lines = []

        for key, value in report.items():
            label = str(key).replace("_", " ").title()

            if isinstance(value, float):
                value = f"{value:.4f}"

            lines.append(f"{label}: {value}")

        self.quality_label.setText(
            "\n".join(lines)
            if lines
            else "No quality information available."
        )

    def remove_dataset(self):
        """Remove the currently selected accepted dataset."""

        if not self.current_data_type:
            return

        answer = QMessageBox.question(
            self,
            "Remove Dataset",
            "Are you sure you want to remove this dataset?",
        )

        if answer != QMessageBox.StandardButton.Yes:
            return

        self._vm.remove_dataset(self.current_data_type)

        self.current_dataset = None
        self.current_report = None

        self.dataset_table.clear()
        self.dataset_table.setRowCount(0)
        self.dataset_table.setColumnCount(0)

        self.quality_label.setText(
            "Import a dataset to display its quality assessment."
        )

        self.file_label.setText("No dataset selected.")
        self.remove_button.setEnabled(False)
        self.export_button.setEnabled(False)

    def export_dataset(self):
        """Export the currently selected accepted dataset."""

        if not self.current_data_type:
            return

        path, selected_filter = QFileDialog.getSaveFileName(
            self,
            "Export Dataset",
            str(Path.home() / f"{self.current_data_type}.csv"),
            "CSV files (*.csv);;Excel files (*.xlsx)",
        )

        if not path:
            return

        if selected_filter.startswith("CSV"):
            if not path.lower().endswith(".csv"):
                path += ".csv"
        elif not path.lower().endswith(".xlsx"):
            path += ".xlsx"

        try:
            self._vm.export_dataset(
                self.current_data_type,
                path,
            )

        except Exception as exc:
            QMessageBox.critical(
                self,
                "Export Error",
                str(exc),
            )

    def show_status(self, level: str, message: str):
        """Display status messages from the ViewModel."""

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
            f"padding: 9px;"
            f"font-weight: bold;"
        )

        self.status_label.setText(message)
