
from pathlib import Path
from typing import Any

from PySide6.QtCore import QObject, Signal


class DashboardViewModel(QObject):
    """Manages dashboard project information and navigation requests."""

    create_project_requested = Signal()
    open_project_requested = Signal()
    open_recent_project_requested = Signal(str)
    module_requested = Signal(str)

    project_changed = Signal(object)
    recent_projects_changed = Signal(list)
    status_changed = Signal(str, str)

    def __init__(self, parent: QObject | None = None):
        super().__init__(parent)

        self._project: dict[str, Any] | None = None
        self._recent_projects: list[str] = []

    @property
    def project(self) -> dict[str, Any] | None:
        return self._project

    @property
    def recent_projects(self) -> list[str]:
        return self._recent_projects.copy()

    @property
    def has_project(self) -> bool:
        return self._project is not None

    @property
    def project_name(self) -> str:
        if not self._project:
            return "No project open"

        return str(self._project.get("project_name", "Untitled project"))

    @property
    def catchment_area(self) -> str:
        if not self._project:
            return "Not available"

        catchment = self._project.get("catchment", {})
        area = catchment.get("area_km2")

        if area is None:
            return "Not defined"

        return f"{area:,.2f} km²"

    @property
    def project_inputs(self) -> dict[str, bool]:
        if not self._project:
            return {}

        inputs = self._project.get("inputs", {})

        return {
            "dem": bool(inputs.get("dem")),
            "boundary": bool(
                inputs.get("boundary")
                or inputs.get("boundary_gpkg")
                or inputs.get("boundary_shp")
            ),
            "rainfall": bool(inputs.get("rainfall")),
            "temperature": bool(inputs.get("temperature")),
            "pet": bool(inputs.get("pet")),
            "streamflow": bool(inputs.get("streamflow")),
        }

    @property
    def input_summary(self) -> str:
        inputs = self.project_inputs

        if not inputs:
            return "No project data available"

        loaded = sum(inputs.values())
        total = len(inputs)

        return f"{loaded} of {total} input datasets registered"

    def set_project(self, project: dict[str, Any] | None) -> None:
        """Update the active project displayed on the dashboard."""

        if project is not None and not isinstance(project, dict):
            self.status_changed.emit(
                "error",
                "Invalid project information.",
            )
            return

        self._project = project
        self.project_changed.emit(project)

    def set_recent_projects(self, paths: list[str]) -> None:
        """Update the list of recently opened project files."""

        cleaned_paths = []

        for path in paths:
            if not path:
                continue

            normalised = str(Path(path))

            if normalised not in cleaned_paths:
                cleaned_paths.append(normalised)

        self._recent_projects = cleaned_paths
        self.recent_projects_changed.emit(
            self._recent_projects.copy()
        )

    def add_recent_project(self, file_path: str) -> None:
        """Add a project to the recent-project list."""

        if not file_path:
            return

        path = str(Path(file_path))

        self._recent_projects = [
            item
            for item in self._recent_projects
            if item != path
        ]

        self._recent_projects.insert(0, path)
        self._recent_projects = self._recent_projects[:10]

        self.recent_projects_changed.emit(
            self._recent_projects.copy()
        )

    def remove_recent_project(self, file_path: str) -> None:
        """Remove a project from the recent-project list."""

        self._recent_projects = [
            item
            for item in self._recent_projects
            if item != file_path
        ]

        self.recent_projects_changed.emit(
            self._recent_projects.copy()
        )

    def request_create_project(self) -> None:
        self.create_project_requested.emit()

    def request_open_project(self) -> None:
        self.open_project_requested.emit()

    def request_open_recent_project(self, file_path: str) -> None:
        if not file_path:
            return

        self.open_recent_project_requested.emit(file_path)

    def request_module(self, module_name: str) -> None:
        """Request navigation to another application module."""

        if not module_name:
            return

        self.module_requested.emit(module_name)

    def clear_project(self) -> None:
        """Clear the currently displayed project."""

        self._project = None
        self.project_changed.emit(None)

    def show_status(
        self,
        message: str,
        level: str = "info",
    ) -> None:
        self.status_changed.emit(level, message)
