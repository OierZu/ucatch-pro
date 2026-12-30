
"""GIS Workspace interface for U-CATCH PRO."""

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFileDialog,
    QFrame,
    QLabel,
    QListWidget,
    QMessageBox,
    QPushButton,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ucatch.gui.viewmodels.gis_workspace_viewmodel import (
    GISWorkspaceViewModel,
)


class GISWorkspaceView(QWidget):
    """Spatial data workspace for catchment analysis."""

    def __init__(self, vm: GISWorkspaceViewModel):
        super().__init__()

        self._vm = vm
        self.setWindowTitle("GIS Workspace")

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

            QListWidget, QTableWidget {
                background-color: white;
                color: #202020;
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

        heading = QLabel("GIS WORKSPACE")
        heading.setObjectName("heading")
        root.addWidget(heading)

        description = QLabel(
            "Manage spatial datasets, inspect catchment characteristics "
            "and prepare GIS information for hydrological modelling."
        )
        description.setWordWrap(True)
        root.addWidget(description)

        splitter = QSplitter(Qt.Orientation.Horizontal)

        # Left: spatial layer management
        layer_panel = QFrame()
        layer_panel.setObjectName("panel")
        layer_layout = QVBoxLayout(layer_panel)

        layer_heading = QLabel("Spatial Layers")
        layer_heading.setObjectName("section")
        layer_layout.addWidget(layer_heading)

        self.layer_list = QListWidget()
        self.layer_list.addItems([
            "Digital Elevation Model (DEM)",
            "Catchment Boundary",
            "River Network",
            "Land Cover",
            "Soil",
        ])
        layer_layout.addWidget(self.layer_list)

        self.load_dem_button = QPushButton("Load DEM")
        self.load_boundary_button = QPushButton("Load Boundary")
        self.load_river_button = QPushButton("Load River Network")
        self.load_landcover_button = QPushButton("Load Land Cover")
        self.load_soil_button = QPushButton("Load Soil")

        self.remove_layer_button = QPushButton("Remove Selected Layer")

        for button in (
            self.load_dem_button,
            self.load_boundary_button,
            self.load_river_button,
            self.load_landcover_button,
            self.load_soil_button,
            self.remove_layer_button,
        ):
            layer_layout.addWidget(button)

        self.calculate_button = QPushButton(
            "Calculate Catchment Descriptors"
        )
        layer_layout.addWidget(self.calculate_button)

        # Right: layer information and descriptors
        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)

        information_panel = QFrame()
        information_panel.setObjectName("panel")
        information_layout = QVBoxLayout(information_panel)

        information_heading = QLabel("Layer Information")
        information_heading.setObjectName("section")
        information_layout.addWidget(information_heading)

        self.layer_information = QTableWidget()
        self.layer_information.setColumnCount(2)
        self.layer_information.setHorizontalHeaderLabels([
            "Property",
            "Value",
        ])
        self.layer_information.horizontalHeader().setStretchLastSection(
            True
        )
        self.layer_information.setEditTriggers(
            QTableWidget.EditTrigger.NoEditTriggers
        )

        information_layout.addWidget(self.layer_information)

        descriptor_panel = QFrame()
        descriptor_panel.setObjectName("panel")
        descriptor_layout = QVBoxLayout(descriptor_panel)

        descriptor_heading = QLabel("Catchment Descriptors")
        descriptor_heading.setObjectName("section")
        descriptor_layout.addWidget(descriptor_heading)

        self.descriptor_table = QTableWidget()
        self.descriptor_table.setColumnCount(2)
        self.descriptor_table.setHorizontalHeaderLabels([
            "Descriptor",
            "Value",
        ])
        self.descriptor_table.horizontalHeader().setStretchLastSection(
            True
        )
        self.descriptor_table.setEditTriggers(
            QTableWidget.EditTrigger.NoEditTriggers
        )

        descriptor_layout.addWidget(self.descriptor_table)

        right_layout.addWidget(information_panel, stretch=1)
        right_layout.addWidget(descriptor_panel, stretch=1)

        splitter.addWidget(layer_panel)
        splitter.addWidget(right_panel)
        splitter.setSizes([300, 850])

        root.addWidget(splitter, stretch=1)

        self.status_label = QLabel("GIS workspace ready.")
        self.status_label.setWordWrap(True)
        self.status_label.setStyleSheet(
            "background-color: #DCE8F5;"
            "color: #102B50;"
            "padding: 9px;"
            "font-weight: bold;"
        )
        root.addWidget(self.status_label)

        # Connections
        self.load_dem_button.clicked.connect(self.load_dem)
        self.load_boundary_button.clicked.connect(self.load_boundary)
        self.load_river_button.clicked.connect(self.load_river_network)
        self.load_landcover_button.clicked.connect(self.load_landcover)
        self.load_soil_button.clicked.connect(self.load_soil)
        self.remove_layer_button.clicked.connect(self.remove_selected_layer)
        self.calculate_button.clicked.connect(
            self.calculate_descriptors
        )

        self.layer_list.currentRowChanged.connect(
            self.display_selected_layer
        )

        self._vm.status_changed.connect(self.show_status)
        self._vm.layer_changed.connect(self.on_layer_changed)
        self._vm.descriptors_changed.connect(
            self.display_descriptors
        )

    def _select_file(self, title: str, file_filter: str) -> str:
        path, _ = QFileDialog.getOpenFileName(
            self,
            title,
            str(Path.home()),
            file_filter,
        )
        return path

    def load_dem(self):
        path = self._select_file(
            "Select Digital Elevation Model",
            "Raster files (*.tif *.tiff)",
        )

        if path:
            self._vm.load_dem(path)

    def load_boundary(self):
        path = self._select_file(
            "Select Catchment Boundary",
            "Vector files (*.shp *.gpkg *.geojson)",
        )

        if path:
            self._vm.load_boundary(path)

    def load_river_network(self):
        path = self._select_file(
            "Select River Network",
            "Vector files (*.shp *.gpkg *.geojson)",
        )

        if path:
            self._vm.load_river_network(path)

    def load_landcover(self):
        path = self._select_file(
            "Select Land Cover Raster",
            "Raster files (*.tif *.tiff)",
        )

        if path:
            self._vm.load_landcover(path)

    def load_soil(self):
        path = self._select_file(
            "Select Soil Raster",
            "Raster files (*.tif *.tiff)",
        )

        if path:
            self._vm.load_soil(path)

    def remove_selected_layer(self):
        row = self.layer_list.currentRow()

        layer_types = [
            "dem",
            "boundary",
            "river_network",
            "landcover",
            "soil",
        ]

        if row < 0 or row >= len(layer_types):
            QMessageBox.warning(
                self,
                "GIS Workspace",
                "Select a spatial layer first.",
            )
            return

        self._vm.remove_layer(layer_types[row])

    def display_selected_layer(self, row: int):
        layer_types = [
            "dem",
            "boundary",
            "river_network",
            "landcover",
            "soil",
        ]

        if row < 0 or row >= len(layer_types):
            return

        layer = self._vm.get_layer(layer_types[row])

        self.layer_information.setRowCount(0)

        if not layer or not layer.get("path"):
            return

        information = layer.get("information", {})
        information = {
            "File": layer["path"],
            **information,
        }

        for key, value in information.items():
            row_index = self.layer_information.rowCount()
            self.layer_information.insertRow(row_index)

            self.layer_information.setItem(
                row_index,
                0,
                QTableWidgetItem(str(key)),
            )
            self.layer_information.setItem(
                row_index,
                1,
                QTableWidgetItem(str(value)),
            )

    def on_layer_changed(self, layer_type: str, layer: object):
        self.display_selected_layer(
            self.layer_list.currentRow()
        )

    def calculate_descriptors(self):
        descriptors = self._vm.calculate_descriptors()

        if descriptors is None:
            return

        self.display_descriptors(descriptors)

    def display_descriptors(self, descriptors: dict):
        self.descriptor_table.setRowCount(0)

        if not isinstance(descriptors, dict):
            return

        for key, value in descriptors.items():
            row = self.descriptor_table.rowCount()
            self.descriptor_table.insertRow(row)

            self.descriptor_table.setItem(
                row,
                0,
                QTableWidgetItem(str(key)),
            )
            self.descriptor_table.setItem(
                row,
                1,
                QTableWidgetItem(str(value)),
            )

    def show_status(self, level: str, message: str):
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
