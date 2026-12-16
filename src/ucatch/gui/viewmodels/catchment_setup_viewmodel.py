
"""ViewModel for Catchment Setup."""

from pathlib import Path

from PySide6.QtCore import QObject, Signal

from ucatch.project.project_file import (
    create_project,
    save_project,
    load_project,
)
from ucatch.gis.io_raster import validate_dem
from ucatch.gis.io_vector import validate_boundary


class CatchmentSetupViewModel(QObject):
    status_changed = Signal(str, str)
    project_loaded = Signal(dict)

    def __init__(self):
        super().__init__()
        self.project = None

    def create_project(self, name, area):
        try:
            if not name.strip():
                raise ValueError("Enter a project name.")

            if area <= 0:
                raise ValueError("Catchment area must be greater than zero.")

            self.project = create_project(name, area)

            self.status_changed.emit(
                "success", "Project created successfully."
            )
            return True

        except Exception as exc:
            self.status_changed.emit("error", str(exc))
            return False

    def save(self, file_path):
        try:
            if self.project is None:
                raise ValueError("Create or open a project first.")

            save_project(self.project, file_path)

            self.status_changed.emit(
                "success", f"Project saved: {file_path}"
            )
            return True

        except Exception as exc:
            self.status_changed.emit("error", str(exc))
            return False

    def open(self, file_path):
        try:
            self.project = load_project(file_path)
            self.project_loaded.emit(self.project)

            self.status_changed.emit(
                "success", "Project opened successfully."
            )
            return True

        except Exception as exc:
            self.status_changed.emit("error", str(exc))
            return False

    def validate_and_set_dem(self, file_path):
        try:
            if self.project is None:
                raise ValueError("Create or open a project first.")

            information = validate_dem(file_path)

            self.project["inputs"]["dem"] = information["path"]
            self.project.setdefault("spatial_metadata", {})
            self.project["spatial_metadata"]["dem"] = information

            self.status_changed.emit(
                "success",
                f"DEM validated successfully: {information['filename']}"
            )
            return information

        except Exception as exc:
            self.status_changed.emit("error", str(exc))
            return None

    def validate_and_set_boundary(self, file_path):
        try:
            if self.project is None:
                raise ValueError("Create or open a project first.")

            information = validate_boundary(file_path)

            self.project["inputs"]["boundary"] = information["path"]
            self.project.setdefault("spatial_metadata", {})
            self.project["spatial_metadata"]["boundary"] = information

            self.status_changed.emit(
                "success",
                f"Catchment boundary validated: "
                f"{information['filename']}"
            )
            return information

        except Exception as exc:
            self.status_changed.emit("error", str(exc))
            return None

    def set_input_file(self, input_type, file_path):
        if self.project is None:
            self.status_changed.emit(
                "error", "Create or open a project first."
            )
            return

        if input_type not in ("dem", "boundary"):
            raise ValueError("Unsupported input type.")

        self.project["inputs"][input_type] = str(Path(file_path))
