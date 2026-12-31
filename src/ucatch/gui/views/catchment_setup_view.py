
"""WEAP-inspired Catchment Setup interface with interactive map."""

from pathlib import Path

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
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
    QScrollArea,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from ucatch.gui.viewmodels.catchment_setup_viewmodel import (
    CatchmentSetupViewModel,
)
from ucatch.gui.views.dem_map_widget import DemMapWidget


class CatchmentSetupView(QWidget):
    """Catchment setup, spatial data and outlet delineation interface."""

    def __init__(self, vm: CatchmentSetupViewModel):
        super().__init__()

        self._vm = vm
        self.outlet_latitude = None
        self.outlet_longitude = None
        self.saved_boundary_path = None

        self.setWindowTitle("Catchment Setup")

        navy = "#102B50"
        navy_hover = "#244F80"

        self.setStyleSheet(f"""
            QWidget {{
                color: #000000;
                background-color: #FFFFFF;
                font-family: Segoe UI;
                font-size: 10pt;
            }}

            QGroupBox {{
                color: {navy};
                background: white;
                border: 1px solid #AABDD5;
                margin-top: 12px;
                padding: 12px;
                font-weight: bold;
            }}

            QGroupBox::title {{
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
            }}

            QLineEdit, QDoubleSpinBox, QComboBox {{
                color: black;
                background: white;
                border: 1px solid #8FA8C8;
                padding: 6px;
            }}

            QPushButton {{
                color: white;
                background: {navy};
                border: 1px solid {navy};
                border-radius: 3px;
                padding: 8px 12px;
                min-height: 24px;
                font-weight: bold;
            }}

            QPushButton:hover {{
                background: {navy_hover};
                border: 1px solid {navy_hover};
            }}

            QPushButton:disabled {{
                background: #AAB4C2;
                border-color: #AAB4C2;
                color: #EEEEEE;
            }}

            QLabel {{
                color: black;
            }}
        """)

        # Catchment information
        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("Enter catchment name")

        self.area_input = QDoubleSpinBox()
        self.area_input.setRange(0, 100000000)
        self.area_input.setDecimals(2)
        self.area_input.setSpecialValueText("Not set")
        self.area_input.setValue(0)
        self.area_input.setSuffix(" km²")

        self.dem_path = QLineEdit()
        self.dem_path.setReadOnly(True)

        self.boundary_path = QLineEdit()
        self.boundary_path.setReadOnly(True)

        self.dem_info = QLabel("No DEM validated.")
        self.dem_info.setWordWrap(True)

        self.boundary_info = QLabel("No boundary validated.")
        self.boundary_info.setWordWrap(True)

        self.status = QLabel(
            "Create a project or open one."
        )
        self.status.setWordWrap(True)

        heading = QLabel("CATCHMENT SETUP")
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

        project_buttons = QHBoxLayout()
        for text, action in (
            ("Create", self.create_project),
            ("Open...", self.open_project),
            ("Save...", self.save_project),
        ):
            button = QPushButton(text)
            button.clicked.connect(action)
            project_buttons.addWidget(button)
        details_form.addRow("Project:", project_buttons)

        # Spatial data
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

        self.open_boundary_folder_button = QPushButton(
            "Open Saved Catchment Folder"
        )
        self.open_boundary_folder_button.clicked.connect(
            self.open_boundary_folder
        )
        self.open_boundary_folder_button.setEnabled(False)

        spatial_form.addRow(
            "Saved catchment:",
            self.open_boundary_folder_button,
        )

        # Catchment delineation
        outlet_group = QGroupBox("Catchment Delineation")
        outlet_layout = QVBoxLayout(outlet_group)

        instructions = QLabel(
            "Select the river outlet by clicking on the DEM map, "
            "or enter its coordinates manually."
        )
        instructions.setWordWrap(True)

        coordinate_form = QFormLayout()

        self.latitude_input = QDoubleSpinBox()
        self.latitude_input.setRange(-90.0, 90.0)
        self.latitude_input.setDecimals(7)
        self.latitude_input.setSingleStep(0.0001)

        self.longitude_input = QDoubleSpinBox()
        self.longitude_input.setRange(-180.0, 180.0)
        self.longitude_input.setDecimals(7)
        self.longitude_input.setSingleStep(0.0001)

        coordinate_form.addRow("Latitude:", self.latitude_input)
        coordinate_form.addRow("Longitude:", self.longitude_input)

        # River network length selection
        self.river_length_combo = QComboBox()
        self.river_length_combo.addItems([
            "25 km",
            "50 km",
            "100 km",
            "Custom",
        ])

        self.custom_river_length = QDoubleSpinBox()
        self.custom_river_length.setRange(1, 100000)
        self.custom_river_length.setDecimals(2)
        self.custom_river_length.setValue(50)
        self.custom_river_length.setSuffix(" km")
        self.custom_river_length.setEnabled(False)

        self.river_length_combo.currentTextChanged.connect(
            self.on_river_length_changed
        )

        coordinate_form.addRow(
            "Target river length:",
            self.river_length_combo,
        )
        coordinate_form.addRow(
            "Custom length:",
            self.custom_river_length,
        )

        self.river_info = QLabel(
            "River network information will appear after delineation."
        )
        self.river_info.setWordWrap(True)

        coordinate_form.addRow(
            "River network:",
            self.river_info,
        )

        show_outlet_button = QPushButton("Show Outlet on Map")
        show_outlet_button.clicked.connect(self.show_manual_outlet)

        self.delineate_button = QPushButton("Delineate Catchment")
        self.delineate_button.clicked.connect(self.run_delineation)
        self.delineate_button.setMinimumHeight(42)

        outlet_layout.addWidget(instructions)
        outlet_layout.addLayout(coordinate_form)
        outlet_layout.addWidget(show_outlet_button)
        outlet_layout.addWidget(self.delineate_button)

        # Left panel
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        left_layout.addWidget(details)
        left_layout.addWidget(spatial)
        left_layout.addWidget(outlet_group)
        left_layout.addStretch()

        # Interactive map panel
        map_panel = QFrame()
        map_panel.setStyleSheet("""
            QFrame {
                background-color: #F1F6FC;
                border: 1px solid #9FB6D2;
            }
        """)

        map_layout = QVBoxLayout(map_panel)

        map_heading = QLabel("INTERACTIVE CATCHMENT MAP")
        map_heading.setStyleSheet("""
            background-color: #B8D5F5;
            color: #17365D;
            font-size: 12pt;
            font-weight: bold;
            padding: 10px;
        """)

        self.map_widget = DemMapWidget()

        map_instruction = QLabel(
            "Upload a DEM to display it. After delineation, select "
            "Flow Accumulation to view the river network over the "
            "flow accumulation background. Select Flow Direction "
            "to view flow directions. Click the map to select the outlet."
        )
        map_instruction.setWordWrap(True)
        map_instruction.setStyleSheet(
            "background-color: #DCE8F5; padding: 7px;"
        )

        map_layout.addWidget(map_heading)
        map_layout.addWidget(self.map_widget, stretch=1)
        map_layout.addWidget(map_instruction)

        # Resizable workspace
        self.workspace_splitter = QSplitter(
            Qt.Orientation.Horizontal
        )
        # The form is taller than a laptop screen
        left_scroll = QScrollArea()
        left_scroll.setWidget(left_panel)
        left_scroll.setWidgetResizable(True)
        left_scroll.setFrameShape(QFrame.Shape.NoFrame)
        left_scroll.setMinimumWidth(460)  # the form and its scroll bar
        self.workspace_splitter.addWidget(left_scroll)
        self.workspace_splitter.addWidget(map_panel)
        self.workspace_splitter.setChildrenCollapsible(False)
        self.workspace_splitter.setHandleWidth(8)
        self.workspace_splitter.setStretchFactor(0, 1)
        self.workspace_splitter.setStretchFactor(1, 2)
        self.workspace_splitter.setSizes([450, 750])

        # Status bar
        status_frame = QFrame()
        status_frame.setStyleSheet("""
            background-color: #DCE8F5;
            border-top: 1px solid #8BAED8;
        """)

        status_layout = QVBoxLayout(status_frame)
        status_layout.addWidget(self.status)

        # Main layout
        layout = QVBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)
        layout.addWidget(heading)
        layout.addWidget(self.workspace_splitter, stretch=1)
        layout.addWidget(status_frame)

        # Connections
        self._vm.status_changed.connect(self.show_status)
        self._vm.project_loaded.connect(self.populate_project)

        self.map_widget.outlet_selected.connect(
            self.receive_map_outlet
        )

    # River length selection

    def on_river_length_changed(self, value):
        self.custom_river_length.setEnabled(value == "Custom")

    def get_target_river_length(self):
        selected = self.river_length_combo.currentText()

        if selected == "Custom":
            return self.custom_river_length.value()

        return float(selected.replace(" km", ""))

    # Project

    def create_project(self):
        area = self.area_input.value() or None
        if not self._vm.create_project(self.name_input.text(), area):
            QMessageBox.warning(self, "U-CATCH PRO", self.status.text())
            return
        self.populate_project(self._vm.project)
        self.map_widget.show_empty_map()

    def save_project(self):
        if self._vm.project is None:
            QMessageBox.warning(self, "U-CATCH PRO", "Create a project or open one first.")
            return

        path, _ = QFileDialog.getSaveFileName(
            self, "Save Catchment Project", "", "U-CATCH Project (*.ucp)"
        )
        if path:
            self._vm.save(path if path.lower().endswith(".ucp") else f"{path}.ucp")

    def open_project(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Open Catchment Project", "", "U-CATCH Project (*.ucp)"
        )
        if path:
            self._vm.open(path)

    # DEM and boundary functions

    def select_dem(self):
        if self._vm.project is None:
            QMessageBox.warning(
                self,
                "U-CATCH PRO",
                "Create a project or open one first.",
            )
            return

        path, _ = QFileDialog.getOpenFileName(
            self,
            "Select DEM",
            "",
            "Raster files (*.tif *.tiff)",
        )

        if not path:
            return

        information = self._vm.validate_and_set_dem(path)

        if not information:
            return

        self.dem_path.setText(path)
        self.dem_info.setText(
            f"Validated: {information['width']} × "
            f"{information['height']} pixels | "
            f"CRS: {information['crs']} | "
            f"Elevation: "
            f"{information['minimum_elevation']:.2f} – "
            f"{information['maximum_elevation']:.2f}"
        )

        self.outlet_latitude = None
        self.outlet_longitude = None
        self.latitude_input.setValue(0.0)
        self.longitude_input.setValue(0.0)

        self.boundary_path.clear()
        self.boundary_info.setText("No boundary validated.")
        self.area_input.setValue(0)
        self.river_info.setText(
            "River network information will appear after delineation."
        )

        self.saved_boundary_path = None
        self.open_boundary_folder_button.setEnabled(False)

        try:
            self.map_widget.load_dem(path)
            self.show_status(
                "success",
                "DEM loaded. Click the map to select the outlet.",
            )
        except Exception as exc:
            QMessageBox.warning(
                self,
                "DEM Display Error",
                str(exc),
            )

    def select_boundary(self):
        if self._vm.project is None:
            QMessageBox.warning(
                self,
                "U-CATCH PRO",
                "Create a project or open one first.",
            )
            return

        path, _ = QFileDialog.getOpenFileName(
            self,
            "Select Catchment Boundary",
            "",
            "Vector files (*.shp *.gpkg *.geojson)",
        )

        if not path:
            return

        information = self._vm.validate_and_set_boundary(path)

        if information:
            self.boundary_path.setText(path)
            self.saved_boundary_path = path

            self.boundary_info.setText(
                f"Validated: "
                f"{', '.join(information['geometry_types'])} | "
                f"Area: {information['area_km2']:.2f} km² | "
                f"CRS: {information['crs']}"
            )

            self.area_input.setValue(information["area_km2"])
            self.open_boundary_folder_button.setEnabled(True)

    # Outlet selection

    def receive_map_outlet(self, latitude, longitude):
        self.outlet_latitude = latitude
        self.outlet_longitude = longitude

        self.latitude_input.setValue(latitude)
        self.longitude_input.setValue(longitude)

        self.show_status(
            "success",
            f"Outlet selected: Latitude {latitude:.7f}, "
            f"Longitude {longitude:.7f}",
        )

    def show_manual_outlet(self):
        if not self._vm.project:
            QMessageBox.warning(
                self,
                "U-CATCH PRO",
                "Create a project or open one first.",
            )
            return

        if not self._vm.project["inputs"].get("dem"):
            QMessageBox.warning(
                self,
                "U-CATCH PRO",
                "Upload a DEM before selecting an outlet.",
            )
            return

        latitude = self.latitude_input.value()
        longitude = self.longitude_input.value()

        self.outlet_latitude = latitude
        self.outlet_longitude = longitude

        self.map_widget.set_outlet(latitude, longitude)

        self.show_status(
            "success",
            f"Outlet coordinates set: {latitude:.7f}, "
            f"{longitude:.7f}",
        )

    # Catchment delineation

    def run_delineation(self):
        if not self._vm.project:
            QMessageBox.warning(
                self,
                "U-CATCH PRO",
                "Create a project or open one first.",
            )
            return

        if not self._vm.project["inputs"].get("dem"):
            QMessageBox.warning(
                self,
                "U-CATCH PRO",
                "Upload a DEM before delineating the catchment.",
            )
            return

        if self.outlet_latitude is None:
            QMessageBox.warning(
                self,
                "Outlet Not Selected",
                "Click on the DEM map or enter coordinates and select "
                "'Show Outlet on Map' first.",
            )
            return

        latitude = self.latitude_input.value()
        longitude = self.longitude_input.value()
        target_length_km = self.get_target_river_length()

        dialog = QFileDialog(
            self,
            "Save Delineated Catchment Boundary",
        )
        dialog.setAcceptMode(QFileDialog.AcceptMode.AcceptSave)
        dialog.setFileMode(QFileDialog.FileMode.AnyFile)
        dialog.setNameFilters([
            "GeoPackage (*.gpkg)",
            "Shapefile (*.shp)",
        ])
        dialog.selectNameFilter("GeoPackage (*.gpkg)")
        dialog.selectFile("catchment_boundary.gpkg")

        if dialog.exec() != QFileDialog.DialogCode.Accepted:
            return

        output_path = dialog.selectedFiles()[0]
        selected_filter = dialog.selectedNameFilter()

        if (
            selected_filter.startswith("GeoPackage")
            and not output_path.lower().endswith(".gpkg")
        ):
            output_path += ".gpkg"

        elif (
            selected_filter.startswith("Shapefile")
            and not output_path.lower().endswith(".shp")
        ):
            output_path += ".shp"

        self.delineate_button.setEnabled(False)
        self.show_status(
            "success",
            "Delineating catchment. Please wait...",
        )

        self.status.repaint()  # the window does not refresh while it calculates
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)

        try:
            try:
                information = self._vm.delineate(
                    latitude,
                    longitude,
                    output_path,
                    target_length_km=target_length_km,
                )
            finally:
                QApplication.restoreOverrideCursor()

            if not information:
                QMessageBox.warning(
                    self,
                    "Delineation Failed",
                    self.status.text(),
                )
                return

            required_files = [
                information["boundary_gpkg_path"],
                information["boundary_shp_path"],
                information["river_gpkg_path"],
                information["river_shp_path"],
                information["flow_direction_path"],
                information["flow_accumulation_path"],
            ]

            missing_files = [
                path for path in required_files
                if not Path(path).is_file()
            ]

            if missing_files:
                raise FileNotFoundError(
                    "The following output files were not created:\n"
                    + "\n".join(missing_files)
                )

            self.saved_boundary_path = information[
                "boundary_gpkg_path"
            ]

            self.boundary_path.setText(
                information["boundary_gpkg_path"]
            )

            self.area_input.setValue(
                information["area_km2"]
            )

            self.boundary_info.setText(
                f"Delineated boundary | "
                f"Area: {information['area_km2']:.2f} km²"
            )

            self.river_info.setText(
                f"Target length: "
                f"{information['target_river_length_km']:.2f} km\n"
                f"Actual length: "
                f"{information['actual_river_length_km']:.2f} km\n"
                f"Stream segments: {information['river_features']}\n"
                f"Maximum Strahler order: "
                f"{information['maximum_strahler_order']}\n"
                f"Accumulation threshold: "
                f"{information['river_threshold_cells']} cells"
            )

            self.open_boundary_folder_button.setEnabled(True)

            # Display boundary and river network on the map
            self.map_widget.set_derived_layers(
                flow_direction_path=information[
                    "flow_direction_path"
                ],
                flow_accumulation_path=information[
                    "flow_accumulation_path"
                ],
                river_network_path=information[
                    "river_gpkg_path"
                ],
                boundary_path=information[
                    "boundary_gpkg_path"
                ],
            )

            snapped_latitude = information[
                "snapped_outlet_latitude"
            ]
            snapped_longitude = information[
                "snapped_outlet_longitude"
            ]

            self.outlet_latitude = snapped_latitude
            self.outlet_longitude = snapped_longitude

            self.latitude_input.setValue(snapped_latitude)
            self.longitude_input.setValue(snapped_longitude)

            self.map_widget.set_outlet(
                snapped_latitude,
                snapped_longitude,
            )

            self.show_status(
                "success",
                f"Catchment delineated successfully. "
                f"Area: {information['area_km2']:.2f} km². "
                f"River length: "
                f"{information['actual_river_length_km']:.2f} km. "
                f"Segments: {information['river_features']}.",
            )

            QMessageBox.information(
                self,
                "Catchment Delineation Completed",
                f"Catchment area: "
                f"{information['area_km2']:.2f} km²\n\n"
                f"Target river length: "
                f"{information['target_river_length_km']:.2f} km\n"
                f"Actual river length: "
                f"{information['actual_river_length_km']:.2f} km\n"
                f"Stream segments: "
                f"{information['river_features']}\n"
                f"Maximum Strahler order: "
                f"{information['maximum_strahler_order']}\n\n"
                f"Catchment Boundary (GeoPackage):\n"
                f"{information['boundary_gpkg_path']}\n\n"
                f"Catchment Boundary (Shapefile):\n"
                f"{information['boundary_shp_path']}\n\n"
                f"River Network (GeoPackage):\n"
                f"{information['river_gpkg_path']}\n\n"
                f"River Network (Shapefile):\n"
                f"{information['river_shp_path']}\n\n"
                f"Flow Direction:\n"
                f"{information['flow_direction_path']}\n\n"
                f"Flow Accumulation:\n"
                f"{information['flow_accumulation_path']}",
            )

        except Exception as exc:
            self.show_status("error", str(exc))
            QMessageBox.critical(
                self,
                "Catchment Delineation Error",
                str(exc),
            )

        finally:
            self.delineate_button.setEnabled(True)

    def open_boundary_folder(self):
        """Open the folder containing the saved catchment boundary."""

        path = self.saved_boundary_path

        if not path:
            path = self.boundary_path.text().strip()

        if not path or not Path(path).exists():
            QMessageBox.warning(
                self,
                "Saved Catchment Not Found",
                "The saved catchment boundary could not be found.",
            )
            return

        QDesktopServices.openUrl(
            QUrl.fromLocalFile(
                str(Path(path).resolve().parent)
            )
        )

    # Project display and status

    def populate_project(self, project):
        self.name_input.setText(project["project_name"])
        area = project.get("catchment", {}).get("area_km2")

        if area is not None:
            self.area_input.setValue(float(area))
        else:
            self.area_input.setValue(0)

        inputs = project.get("inputs", {})

        dem_path = inputs.get("dem") or ""
        boundary_path = (
            inputs.get("boundary_gpkg")
            or inputs.get("boundary")
            or ""
        )

        self.dem_path.setText(dem_path)
        self.boundary_path.setText(boundary_path)

        self.saved_boundary_path = boundary_path or None

        self.open_boundary_folder_button.setEnabled(
            bool(boundary_path and Path(boundary_path).exists())
        )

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
                f"Validated: "
                f"{', '.join(boundary['geometry_types'])} | "
                f"Area: {boundary['area_km2']:.2f} km²"
            )
        else:
            self.boundary_info.setText("No boundary validated.")

        river = metadata.get("river_network")

        if river:
            target = river.get("target_length_km")
            actual = river.get("actual_length_km")
            segments = river.get("feature_count")
            strahler = river.get("maximum_strahler_order")

            if target is not None and actual is not None:
                self.river_info.setText(
                    f"Target length: {target:.2f} km\n"
                    f"Actual length: {actual:.2f} km\n"
                    f"Stream segments: "
                    f"{segments if segments is not None else 'Not available'}\n"
                    f"Maximum Strahler order: "
                    f"{strahler if strahler is not None else 'Not available'}"
                )
            else:
                self.river_info.setText(
                    "River network information is not available."
                )
        else:
            self.river_info.setText(
                "River network information will appear after delineation."
            )

        self.outlet_latitude = None
        self.outlet_longitude = None

        if dem_path:
            try:
                self.map_widget.load_dem(dem_path)

                self.map_widget.set_derived_layers(
                    flow_direction_path=inputs.get(
                        "flow_direction"
                    ),
                    flow_accumulation_path=inputs.get(
                        "flow_accumulation"
                    ),
                    river_network_path=(
                        inputs.get("river_network_gpkg")
                        or inputs.get("river_network")
                    ),
                    boundary_path=(
                        inputs.get("boundary_gpkg")
                        or inputs.get("boundary")
                    ),
                )

            except Exception as exc:
                self.show_status(
                    "error",
                    f"Could not reload project DEM: {exc}",
                )

    def show_status(self, level, message):
        color = (
            "#16823B"
            if level == "success"
            else "#B00020"
        )

        self.status.setStyleSheet(
            f"color: {color}; padding: 8px; font-weight: bold;"
        )
        self.status.setText(message)
