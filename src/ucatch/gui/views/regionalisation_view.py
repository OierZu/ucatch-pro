
"""Regionalisation and Hybrid Modelling interface."""

from PySide6.QtWidgets import (
    QFrame,
    QLabel,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ucatch.gui.viewmodels.regionalisation_viewmodel import (
    RegionalisationViewModel,
)


class RegionalisationView(QWidget):
    """Interface for donor selection and parameter regionalisation."""

    def __init__(self, vm: RegionalisationViewModel):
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

        heading = QLabel("REGIONALISATION & HYBRID MODELLING")
        heading.setObjectName("heading")
        root.addWidget(heading)

        description = QLabel(
            "Identify suitable gauged donor catchments, assess "
            "hydrological similarity and support parameter transfer "
            "to ungauged catchments."
        )
        description.setWordWrap(True)
        root.addWidget(description)

        # Catchment information
        self.catchment_label = QLabel()
        self.catchment_label.setWordWrap(True)
        root.addWidget(self.catchment_label)

        # Donor catchment panel
        donor_panel = QFrame()
        donor_panel.setObjectName("panel")
        donor_layout = QVBoxLayout(donor_panel)

        donor_heading = QLabel("Donor Catchment Selection")
        donor_heading.setObjectName("section")
        donor_layout.addWidget(donor_heading)

        self.donor_table = QTableWidget()
        self.donor_table.setColumnCount(3)
        self.donor_table.setHorizontalHeaderLabels([
            "Catchment",
            "Status",
            "Similarity / Details",
        ])
        self.donor_table.horizontalHeader().setStretchLastSection(True)
        self.donor_table.setEditTriggers(
            QTableWidget.EditTrigger.NoEditTriggers
        )
        donor_layout.addWidget(self.donor_table)

        self.rank_button = QPushButton("Rank Donor Catchments")
        donor_layout.addWidget(self.rank_button)

        root.addWidget(donor_panel)

        # Parameter transfer panel
        transfer_panel = QFrame()
        transfer_panel.setObjectName("panel")
        transfer_layout = QVBoxLayout(transfer_panel)

        transfer_heading = QLabel("Parameter Transfer")
        transfer_heading.setObjectName("section")
        transfer_layout.addWidget(transfer_heading)

        self.transfer_table = QTableWidget()
        self.transfer_table.setColumnCount(2)
        self.transfer_table.setHorizontalHeaderLabels([
            "Parameter",
            "Transferred Value",
        ])
        self.transfer_table.horizontalHeader().setStretchLastSection(True)
        self.transfer_table.setEditTriggers(
            QTableWidget.EditTrigger.NoEditTriggers
        )
        transfer_layout.addWidget(self.transfer_table)

        self.transfer_button = QPushButton("Transfer Parameters")
        transfer_layout.addWidget(self.transfer_button)

        root.addWidget(transfer_panel)

        # Hybrid modelling panel
        hybrid_panel = QFrame()
        hybrid_panel.setObjectName("panel")
        hybrid_layout = QVBoxLayout(hybrid_panel)

        hybrid_heading = QLabel("Hybrid Modelling")
        hybrid_heading.setObjectName("section")
        hybrid_layout.addWidget(hybrid_heading)

        hybrid_description = QLabel(
            "Combine physical modelling information with machine "
            "learning predictions when the required catchment data "
            "and trained models are available."
        )
        hybrid_description.setWordWrap(True)
        hybrid_layout.addWidget(hybrid_description)

        self.hybrid_button = QPushButton("Run Hybrid Model")
        hybrid_layout.addWidget(self.hybrid_button)

        root.addWidget(hybrid_panel)

        self.clear_button = QPushButton("Clear Regionalisation Results")
        root.addWidget(self.clear_button)

        self.status_label = QLabel("Regionalisation workspace ready.")
        self.status_label.setWordWrap(True)
        self.status_label.setStyleSheet("""
            background-color: #DCE8F5;
            color: #102B50;
            padding: 9px;
            font-weight: bold;
        """)
        root.addWidget(self.status_label)

        # Connections
        self.rank_button.clicked.connect(self.rank_donors)
        self.transfer_button.clicked.connect(self.transfer_parameters)
        self.hybrid_button.clicked.connect(self.run_hybrid)
        self.clear_button.clicked.connect(self.clear_results)

        self.vm.status_changed.connect(self.show_status)
        self.vm.donors_changed.connect(self.display_donors)
        self.vm.transfer_completed.connect(self.display_transfer_results)
        self.vm.hybrid_completed.connect(self.on_hybrid_completed)
        self.vm.applicability_changed.connect(
            self.on_applicability_changed
        )

        self.refresh_catchment_information()
        self.refresh_donors()

    def get_context(self):
        return getattr(self.vm, "app_context", None)

    def get_target(self):
        context = self.get_context()
        return getattr(context, "target_catchment", None) if context else None

    def get_catchments(self):
        context = self.get_context()
        if context is None:
            return []
        return list(getattr(context, "catchments", []) or [])

    def refresh_catchment_information(self):
        target = self.get_target()
        catchments = self.get_catchments()

        gauged = [
            c for c in catchments
            if getattr(c, "is_gauged", False)
        ]

        if target is None:
            target_text = "Target catchment: Not selected"
        else:
            target_text = (
                "Target catchment: "
                f"{getattr(target, 'name', 'Unnamed catchment')}"
            )

        self.catchment_label.setText(
            f"{target_text}\n"
            f"Registered catchments: {len(catchments)} | "
            f"Gauged donor catchments: {len(gauged)}"
        )

    def refresh_donors(self):
        donors = [
            c for c in self.get_catchments()
            if getattr(c, "is_gauged", False)
        ]

        self.vm.set_donor_catchments(donors)
        self.display_donors(donors)
        self.refresh_catchment_information()

    def rank_donors(self):
        target = self.get_target()

        if target is None:
            QMessageBox.warning(
                self,
                "Target Catchment Required",
                "Set an ungauged target catchment before ranking donors.",
            )
            return

        donors = [
            c for c in self.get_catchments()
            if getattr(c, "is_gauged", False)
        ]

        if not donors:
            QMessageBox.warning(
                self,
                "Donor Data Required",
                "No gauged donor catchments are registered.",
            )
            return

        try:
            self.vm.set_donor_catchments(donors)
            self.vm.rank_donor_catchments(target, donors, number=5)

        except Exception as exc:
            QMessageBox.critical(
                self,
                "Donor Ranking Error",
                str(exc),
            )

    def display_donors(self, donors):
        self.donor_table.setRowCount(0)

        for donor in donors or []:
            row = self.donor_table.rowCount()
            self.donor_table.insertRow(row)

            name = getattr(donor, "name", "Unnamed")
            identifier = getattr(donor, "catchment_id", "Unknown")

            values = [
                f"{name} ({identifier})",
                "Gauged",
                "Available donor",
            ]

            for column, value in enumerate(values):
                self.donor_table.setItem(
                    row,
                    column,
                    QTableWidgetItem(str(value)),
                )

        self.donor_table.resizeColumnsToContents()

    def transfer_parameters(self):
        target = self.get_target()

        if target is None:
            QMessageBox.warning(
                self,
                "Target Catchment Required",
                "Select or register an ungauged target catchment first.",
            )
            return

        donors = getattr(self.vm, "selected_donors", [])

        if not donors:
            QMessageBox.warning(
                self,
                "Donors Required",
                "Rank donor catchments first.",
            )
            return

        QMessageBox.information(
            self,
            "Parameter Transfer",
            "Parameter transfer requires parameter values for the "
            "selected donor catchments. Register those values before "
            "running the transfer.",
        )

    def display_transfer_results(self, results):
        self.transfer_table.setRowCount(0)

        if not isinstance(results, dict):
            return

        for parameter, value in results.items():
            row = self.transfer_table.rowCount()
            self.transfer_table.insertRow(row)

            self.transfer_table.setItem(
                row,
                0,
                QTableWidgetItem(str(parameter)),
            )

            self.transfer_table.setItem(
                row,
                1,
                QTableWidgetItem(str(value)),
            )

        self.transfer_table.resizeColumnsToContents()

    def run_hybrid(self):
        QMessageBox.information(
            self,
            "Hybrid Modelling",
            "Hybrid modelling requires a configured hybrid model, "
            "gauged training catchments and a target catchment. "
            "These inputs must be registered before execution.",
        )

    def on_hybrid_completed(self, results):
        self.show_status(
            "success",
            "Hybrid modelling completed.",
        )

    def on_applicability_changed(self, result):
        self.show_status(
            "info",
            f"Applicability assessment updated: {result}",
        )

    def clear_results(self):
        self.vm.clear_results()

        self.donor_table.setRowCount(0)
        self.transfer_table.setRowCount(0)

        self.refresh_donors()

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

        self.status_label.setText(str(message))
