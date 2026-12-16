
"""WEAP-inspired Catchment Setup interface."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDoubleSpinBox,
    QFileDialog,
    QFormLayout,
    QFrame,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from ucatch.gui.viewmodels.catchment_setup_viewmodel import (
    CatchmentSetupViewModel,
)


class CatchmentSetupView(QWidget):

    def __init__(self, vm: CatchmentSetupViewModel):
        super().__init__()

        self._vm = vm
        self.setWindowTitle("Catchment Setup")

        self.setStyleSheet("""
            QWidget {
                color: #000000;
                background-color: #FFFFFF;
                font-family: Segoe UI;
                font-size: 10pt;
            }
            QGroupBox {
                color: #17365D;
                background: white;
                border: 1px solid #AABDD5;
                margin-top: 12px;
                padding: 12px;
                font-weight: bold;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
            }
            QLineEdit, QDoubleSpinBox {
                color: black;
                background: white;
                border: 1px solid #8FA8C8;
                padding: 6px;
            }
            QPushButton {
                color: black;
                background: #D3E5FA;
                border: 1px solid #8BAED8;
                padding: 8px 12px;
                min-height: 24px;
            }
            QPushButton:hover {
                background: #B8D5F5;
                border: 1px solid #2675D8;
            }
            QLabel {
                color: black;
            }
        """)

        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("Enter catchment name")

        self.area_input = QDoubleSpinBox()
        self.area_input.setRange(0.01, 100000000)
        self.area_input.setDecimals(2)
        self.area_input.setValue(1.0)
        self.area_input.setSuffix(" km²")

        self.dem_path = QLineEdit()
        self.dem_path.setReadOnly(True)

        self.boundary_path = QLineEdit()
        self.boundary_path.setReadOnly(True)

        self.dem_info = QLabel("No DEM validated.")
        self.boundary_info = QLabel("No boundary validated.")
        self.status = QLabel("Ready. Create a catchment project.")

        heading = QLabel("Catchment Setup")
        heading.setStyleSheet("""
            background-color: #B8D5F5;
            color: #17365D;
            font-size: 19pt;
            font-weight: bold;
            padding: 12px;
        """)

        details = QGroupBox("Catchment Information")
        details_form = QFormLayout(details)
        details_form.addRow("Project name:", self.name_input)
        details_form.addRow("Catchment area:", self.area_input)

        spatial = QGroupBox("Spatial Data")
        spatial_form = QFormLayout(spatial)

        dem_button = QPushButton("Browse DEM...")
        dem_button.clicked.connect(self.select_dem)
        spatial_form.addRow("Digital Elevation Model:", dem_button)
        spatial_form.addRow("Selected DEM:", self.dem_path)
        spatial_form.addRow("DEM validation:", self.dem_info)

        boundary_button = QPushButton("Browse Boundary...")
        boundary_button.clicked.connect(self.select_boundary)
        spatial_form.addRow("Catchment boundary:", boundary_button)
        spatial_form.addRow("Selected boundary:", self.boundary_path)
        spatial_form.addRow("Boundary validation:", self.boundary_info)

        create_button = QPushButton("Create Project")
        create_button.clicked.connect(self.create_project)

        save_button = QPushButton("Save Project")
        save_button.clicked.connect(self.save_project)

        open_button = QPushButton("Open Project")
        open_button.clicked.connect(self.open_project)

        buttons = QHBoxLayout()
        buttons.addWidget(create_button)
        buttons.addWidget(save_button)
        buttons.addWidget(open_button)

        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        left_layout.addWidget(details)
        left_layout.addWidget(spatial)
        left_layout.addLayout(buttons)
        left_layout.addStretch()

        map_panel = QFrame()
        map_panel.setStyleSheet("""
            QFrame {
                background-color: #F1F6FC;
                border: 1px solid #9FB6D2;
            }
        """)

        map_layout = QVBoxLayout(map_panel)

        map_heading = QLabel("Catchment Map Workspace")
        map_heading.setStyleSheet("""
            background-color: #B8D5F5;
            color: #17365D;
            font-size: 12pt;
            font-weight: bold;
            padding: 10px;
        """)

        map_message = QLabel(
            "MAP PREVIEW\n\n"
            "The catchment map will appear here after GIS "
            "visualisation is implemented.\n\n"
            "Planned layers:\n"
            "• Catchment boundary\n"
            "• Digital elevation model\n"
            "• River network\n"
            "• Terrain and drainage features"
        )
        map_message.setAlignment(Qt.AlignmentFlag.AlignCenter)
        map_message.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Expanding,
        )
        map_message.setStyleSheet("""
            background-color: #E5F0FC;
            color: #000000;
            border: 1px dashed #8BAED8;
            padding: 20px;
        """)

        map_layout.addWidget(map_heading)
        map_layout.addWidget(map_message)

        workspace = QHBoxLayout()
        workspace.addWidget(left_panel, 5)
        workspace.addWidget(map_panel, 6)

        status_frame = QFrame()
        status_frame.setStyleSheet("""
            background-color: #C9DDF5;
            border-top: 1px solid #8BAED8;
        """)

        status_layout = QHBoxLayout(status_frame)
        status_layout.addWidget(self.status)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)
        layout.addWidget(heading)
        layout.addLayout(workspace, stretch=1)
        layout.addWidget(status_frame)

        self._vm.status_changed.connect(self.show_status)
        self._vm.project_loaded.connect(self.populate_project)

    def create_project(self):
        success = self._vm.create_project(
            self.name_input.text(),
            self.area_input.value()
        )

        if success:
            QMessageBox.information(
                self,
                "U-CATCH PRO",
                "Catchment project created successfully."
            )
        else:
            QMessageBox.warning(
                self,
                "Project Creation Error",
                self.status.text()
            )

    def save_project(self):
        if self._vm.project is None:
            QMessageBox.warning(
                self, "U-CATCH PRO",
                "Create or open a project first."
            )
            return

        path, _ = QFileDialog.getSaveFileName(
            self, "Save Catchment Project", "",
            "U-CATCH Project (*.ucp)"
        )

        if path:
            if not path.lower().endswith(".ucp"):
                path += ".ucp"
            self._vm.save(path)

    def open_project(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Open Catchment Project", "",
            "U-CATCH Project (*.ucp)"
        )

        if path:
            self._vm.open(path)

    def select_dem(self):
        if self._vm.project is None:
            QMessageBox.warning(
                self, "U-CATCH PRO",
                "Create or open a project before selecting a DEM."
            )
            return

        path, _ = QFileDialog.getOpenFileName(
            self, "Select DEM", "",
            "Raster files (*.tif *.tiff)"
        )

        if path:
            information = self._vm.validate_and_set_dem(path)

            if information:
                self.dem_path.setText(path)
                self.dem_info.setText(
                    f"Validated: {information['width']} × "
                    f"{information['height']} pixels | "
                    f"CRS: {information['crs']} | "
                    f"Elevation: "
                    f"{information['minimum_elevation']:.2f} – "
                    f"{information['maximum_elevation']:.2f}"
                )

    def select_boundary(self):
        if self._vm.project is None:
            QMessageBox.warning(
                self, "U-CATCH PRO",
                "Create or open a project before selecting a boundary."
            )
            return

        path, _ = QFileDialog.getOpenFileName(
            self, "Select Catchment Boundary", "",
            "Vector files (*.shp *.gpkg *.geojson)"
        )

        if path:
            information = self._vm.validate_and_set_boundary(path)

            if information:
                self.boundary_path.setText(path)
                self.boundary_info.setText(
                    f"Validated: "
                    f"{', '.join(information['geometry_types'])} | "
                    f"Area: {information['area_km2']:.2f} km² | "
                    f"CRS: {information['crs']}"
                )

    def populate_project(self, project):
        self.name_input.setText(project["project_name"])

        area = project.get("catchment", {}).get("area_km2")
        if area is not None:
            self.area_input.setValue(area)

        inputs = project.get("inputs", {})
        self.dem_path.setText(inputs.get("dem") or "")
        self.boundary_path.setText(inputs.get("boundary") or "")

        metadata = project.get("spatial_metadata", {})

        dem = metadata.get("dem")
        if dem:
            self.dem_info.setText(
                f"Validated: {dem['width']} × {dem['height']} "
                f"pixels | CRS: {dem['crs']}"
            )
        else:
            self.dem_info.setText("No DEM validated.")

        boundary = metadata.get("boundary")
        if boundary:
            self.boundary_info.setText(
                f"Validated: {', '.join(boundary['geometry_types'])} | "
                f"Area: {boundary['area_km2']:.2f} km²"
            )
        else:
            self.boundary_info.setText("No boundary validated.")

    def show_status(self, level, message):
        color = "#16823B" if level == "success" else "#B00020"
        self.status.setStyleSheet(
            f"color: {color}; padding: 8px; font-weight: bold;"
        )
        self.status.setText(message)
