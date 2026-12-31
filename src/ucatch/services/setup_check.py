"""Is this computer ready for the demo? Used by `ucatch --check`."""

from __future__ import annotations

from dataclasses import dataclass
from importlib.util import find_spec
from pathlib import Path

import pandas as pd

from ucatch.services.simulation_service import DEFAULT_EXPERIMENT, DEFAULT_MODELS, SimulationService
from ucatch.services.workspace_service import IMPORTANCE_TABLE, RESULT_TABLES

DEMO_CATCHMENT = "camelses_2104"  # Villaverde de Arcayos, the first one of docs/DEMO.md
TOLERANCE = 0.02                  # in KGE; the forests change slightly between library versions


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


def check_simulation(root: Path) -> list[Check]:
    """Simulate the demo catchment and compare its KGE with the published one. Takes up to a minute."""
    service = SimulationService.from_experiment(root)
    table = pd.read_csv(root / "reports/tables" / f"{DEFAULT_EXPERIMENT.stem}_metrics.csv")
    published = table[table["catchment_id"] == DEMO_CATCHMENT].set_index("model")["KGE"]
    run = service.simulate(service.catchments[DEMO_CATCHMENT], list(DEFAULT_MODELS))
    return [compare(r.model_name, r.metrics["KGE"], published[r.model_name]) for r in run.results]


def compare(model: str, kge: float, published: float) -> Check:
    return Check(model, bool(abs(kge - published) <= TOLERANCE), f"KGE {kge:.3f}, published {published:.3f}")
