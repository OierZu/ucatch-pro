
"""GIS service for U-CATCH PRO.

Coordinates raster/vector operations and catchment descriptor calculations.
Keeps GUI code separate from GIS processing.
"""

from pathlib import Path
from typing import Any

from ucatch.gis.descriptors import calculate_catchment_descriptors
from ucatch.gis.io_raster import inspect_raster, validate_dem
from ucatch.gis.io_vector import (
    inspect_vector,
    validate_boundary,
    validate_river_network,
)


class GISService:
    """Provides GIS operations for application workflows."""

    def inspect_dem(self, dem_path: str | Path) -> dict[str, Any]:
        """Inspect and validate a DEM file."""
        path = Path(dem_path)

        if not path.exists():
            raise FileNotFoundError(f"DEM file not found: {path}")

        validation = validate_dem(path)
        if not validation:
            raise ValueError(f"Invalid DEM: {path}")

        return inspect_raster(path)

    def inspect_boundary(self, boundary_path: str | Path) -> dict[str, Any]:
        """Inspect and validate a catchment boundary."""
        path = Path(boundary_path)

        if not path.exists():
            raise FileNotFoundError(f"Boundary file not found: {path}")

        validation = validate_boundary(path)
        if not validation:
            raise ValueError(f"Invalid catchment boundary: {path}")

        return inspect_vector(path)

    def inspect_river_network(
        self,
        river_path: str | Path,
    ) -> dict[str, Any]:
        """Inspect and validate a river network."""
        path = Path(river_path)

        if not path.exists():
            raise FileNotFoundError(f"River network not found: {path}")

        validation = validate_river_network(path)
        if not validation:
            raise ValueError(f"Invalid river network: {path}")

        return inspect_vector(path)

    def calculate_descriptors(
        self,
        dem_path: str | Path,
        boundary_path: str | Path | None = None,
        landcover_path: str | Path | None = None,
        soil_path: str | Path | None = None,
    ) -> dict[str, Any]:
        """Calculate available catchment physical descriptors."""
        dem = Path(dem_path)

        if not dem.exists():
            raise FileNotFoundError(f"DEM file not found: {dem}")

        boundary = Path(boundary_path) if boundary_path else None
        landcover = Path(landcover_path) if landcover_path else None
        soil = Path(soil_path) if soil_path else None

        for label, path in (
            ("Boundary", boundary),
            ("Land-cover", landcover),
            ("Soil", soil),
        ):
            if path is not None and not path.exists():
                raise FileNotFoundError(f"{label} file not found: {path}")

        return calculate_catchment_descriptors(
            dem_path=dem,
            boundary_path=boundary,
            landcover_path=landcover,
            soil_path=soil,
        )
