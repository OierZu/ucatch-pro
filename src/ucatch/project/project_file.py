
"""Project format .ucp: JSON with paths and parameters."""

import json
from datetime import datetime, timezone
from pathlib import Path

PROJECT_SCHEMA_VERSION = 1


def create_project(name, catchment_area_km2=None):
    """Create a new U-CATCH PRO project."""

    if not name or not name.strip():
        raise ValueError("Project name cannot be empty.")

    if (
        catchment_area_km2 is not None
        and catchment_area_km2 <= 0
    ):
        raise ValueError("Catchment area must be greater than zero.")

    return {
        "schema_version": PROJECT_SCHEMA_VERSION,
        "project_name": name.strip(),
        "created_at": datetime.now(timezone.utc).isoformat(),

        "catchment": {
            "area_km2": catchment_area_km2
        },

        "inputs": {
            "dem": None,
            "boundary": None,
            "boundary_gpkg": None,
            "boundary_shp": None,
            "river_network": None,
            "river_network_gpkg": None,
            "river_network_shp": None,
            "flow_direction": None,
            "flow_accumulation": None,
            "rainfall": None,
            "temperature": None,
            "pet": None,
            "streamflow": None
        },

        "spatial_metadata": {}
    }


def save_project(project, file_path):
    """Save a project as a .ucp JSON file."""

    file_path = Path(file_path)

    if file_path.suffix.lower() != ".ucp":
        raise ValueError("Project files must use the .ucp extension.")

    file_path.parent.mkdir(parents=True, exist_ok=True)

    data = dict(project)
    data["schema_version"] = PROJECT_SCHEMA_VERSION

    with file_path.open("w", encoding="utf-8") as file:
        json.dump(data, file, indent=4)

    return file_path


def load_project(file_path):
    """Load and validate a U-CATCH PRO project."""

    file_path = Path(file_path)

    if not file_path.is_file():
        raise FileNotFoundError(f"Project not found: {file_path}")

    if file_path.suffix.lower() != ".ucp":
        raise ValueError("Invalid project file extension.")

    with file_path.open("r", encoding="utf-8") as file:
        project = json.load(file)

    if project.get("schema_version") != PROJECT_SCHEMA_VERSION:
        raise ValueError("Unsupported project schema version.")

    if not project.get("project_name"):
        raise ValueError("Project name is missing.")

    # Ensure projects created with the earlier format remain compatible.
    project.setdefault("inputs", {})
    project.setdefault("catchment", {})
    project.setdefault("spatial_metadata", {})

    for key in (
        "dem",
        "boundary",
        "boundary_gpkg",
        "boundary_shp",
        "river_network",
        "river_network_gpkg",
        "river_network_shp",
        "flow_direction",
        "flow_accumulation",
        "rainfall",
        "temperature",
        "pet",
        "streamflow",
    ):
        project["inputs"].setdefault(key, None)

    project["catchment"].setdefault("area_km2", None)

    return project
