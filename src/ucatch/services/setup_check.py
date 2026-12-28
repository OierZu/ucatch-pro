"""Is this computer ready for the demo? Used by `ucatch --check`."""

from __future__ import annotations

from dataclasses import dataclass
from importlib.util import find_spec
from pathlib import Path

from ucatch.services.simulation_service import SimulationService
from ucatch.services.workspace_service import IMPORTANCE_TABLE, RESULT_TABLES


@dataclass(frozen=True)
class Check:
    name: str
    ok: bool
    detail: str


def check_files(root: Path) -> list[Check]:
    """Packages and files that the modules need. Quick: nothing is loaded except the dataset."""
    packages = [_check_package("PySide6", "gui"), _check_package("geopandas", "gis")]
    tables = [name for name in (*RESULT_TABLES, IMPORTANCE_TABLE)
              if not (root / "reports/tables" / name).is_file()]
    outlines = next((root / "data/raw").glob("**/*basin_shapes.shp"), None)
    return [
        *packages,
        Check("Published results", not tables, f"Missing: {tables}" if tables else "reports/tables"),
        Check("Catchment outlines", outlines is not None,
              outlines.name if outlines else "Unzip CAMELS-ES into data/raw, see docs/DATA.md"),
        _check_dataset(root),
    ]


def _check_package(name: str, extra: str) -> Check:
    installed = find_spec(name) is not None
    return Check(name, installed, "installed" if installed else f'pip install -e ".[{extra}]"')


def _check_dataset(root: Path) -> Check:
    try:
        service = SimulationService.from_experiment(root)
    except FileNotFoundError:
        return Check("Dataset", False, "Run scripts/build_dataset.py, see docs/DATA.md")
    speed = "donors calibrated" if service.has_stored_calibrations else \
        "the first simulation will take about a minute"
    return Check("Dataset", True, f"{len(service.catchments)} catchments, {speed}")
