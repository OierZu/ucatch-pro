"""Project service for creating, opening, saving and validating U-CATCH PRO projects."""

from pathlib import Path
from typing import Any

from ucatch.project.project_file import (
    create_project,
    load_project,
    save_project,
)


class ProjectService:
    """Manages U-CATCH PRO project files."""

    PROJECT_EXTENSION = ".ucp"

    def create(
        self,
        name: str,
        catchment_area_km2: float | None = None,
    ) -> dict[str, Any]:
        """Create a new project in memory."""

        name = name.strip()

        if not name:
            raise ValueError("Project name cannot be empty.")

        if catchment_area_km2 is not None and catchment_area_km2 <= 0:
            raise ValueError("Catchment area must be greater than zero.")

        return create_project(
            name=name,
            catchment_area_km2=catchment_area_km2,
        )

    def save(
        self,
        project: dict[str, Any],
        file_path: str | Path,
    ) -> Path:
        """Save a project to a .ucp file."""

        path = Path(file_path).expanduser()

        if path.suffix.lower() != self.PROJECT_EXTENSION:
            path = path.with_suffix(self.PROJECT_EXTENSION)

        path.parent.mkdir(parents=True, exist_ok=True)

        save_project(project, path)

        if not path.exists():
            raise OSError(f"Project file was not created: {path}")

        return path.resolve()

    def open(self, file_path: str | Path) -> dict[str, Any]:
        """Open an existing .ucp project."""

        path = Path(file_path).expanduser()

        if not path.exists():
            raise FileNotFoundError(f"Project file not found: {path}")

        if path.suffix.lower() != self.PROJECT_EXTENSION:
            raise ValueError("Please select a valid .ucp project file.")

        return load_project(path)

    def validate(self, project: dict[str, Any]) -> bool:
        """Check the essential project structure."""

        if not isinstance(project, dict):
            return False

        if not project.get("project_name"):
            return False

        if not isinstance(project.get("inputs"), dict):
            return False

        return isinstance(project.get("catchment"), dict)