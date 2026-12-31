"""Catchment outlines for the maps. geopandas is imported lazily: the rest of the app works without it."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from ucatch.core.exceptions import DataValidationError, GISUnavailableError

if TYPE_CHECKING:
    from geopandas import GeoDataFrame

DISPLAY_TOLERANCE_DEG = 0.003  # about 300 m: invisible at map scale and much faster to draw


def read_boundaries(path: Path, id_column: str | None = None) -> GeoDataFrame:
    """Read outlines in longitude and latitude, indexed by `id_column` if it is given."""
    try:
        import geopandas as gpd
    except ImportError as exc:
        raise GISUnavailableError('Maps need geopandas: pip install -e ".[gis]"') from exc
    if not path.is_file():
        raise DataValidationError(f"Boundary file not found: {path}")
    try:
        shapes = gpd.read_file(path)
    except Exception as exc:  # the driver errors do not share a base class
        raise DataValidationError(f"Could not read {path.name}: {exc}") from exc
    if shapes.crs is None:
        raise DataValidationError(f"{path.name} has no coordinate reference system")
    if id_column:
        shapes = shapes.set_index(id_column)
    shapes = shapes.to_crs("EPSG:4326")
    shapes["geometry"] = shapes.geometry.simplify(DISPLAY_TOLERANCE_DEG)
    return shapes[["geometry"]]
