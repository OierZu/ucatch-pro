
"""Vector input, validation and export utilities for U-CATCH PRO."""

from __future__ import annotations

from pathlib import Path
from typing import Any

SUPPORTED_VECTOR_FORMATS = {".shp", ".gpkg", ".geojson"}


def _get_geopandas():
    """Import GeoPandas when GIS functionality is required."""

    try:
        import geopandas as gpd
    except ImportError as exc:
        raise ImportError(
            "GeoPandas is required. Install the GIS dependencies."
        ) from exc

    return gpd


def _validate_vector_path(file_path: str | Path) -> Path:
    """Check that a vector file exists and has a supported format."""

    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"Vector file not found: {path}")

    if not path.is_file():
        raise ValueError("The selected vector path is not a file.")

    if path.suffix.lower() not in SUPPORTED_VECTOR_FORMATS:
        raise ValueError(
            "Unsupported vector format. Use Shapefile, GeoPackage or GeoJSON."
        )

    return path


def load_vector(file_path: str | Path):
    """Load a vector layer into a GeoDataFrame."""

    path = _validate_vector_path(file_path)
    gpd = _get_geopandas()

    try:
        gdf = gpd.read_file(path)

        if gdf.empty:
            raise ValueError("The vector file contains no features.")

        if gdf.crs is None:
            raise ValueError(
                "The vector layer has no coordinate reference system (CRS)."
            )

        if gdf.geometry.isna().any():
            raise ValueError(
                "The vector layer contains missing geometries."
            )

        if gdf.geometry.is_empty.any():
            raise ValueError(
                "The vector layer contains empty geometries."
            )

        return gdf

    except ValueError:
        raise
    except Exception as exc:
        raise ValueError(
            f"Could not load vector layer: {exc}"
        ) from exc


def inspect_vector(file_path: str | Path) -> dict[str, Any]:
    """Inspect a vector layer and return its properties."""

    path = _validate_vector_path(file_path)
    gdf = load_vector(path)

    geometry_types = sorted(
        str(value)
        for value in gdf.geometry.geom_type.unique()
    )

    return {
        "path": str(path.resolve()),
        "filename": path.name,
        "feature_count": len(gdf),
        "attribute_columns": [
            str(column)
            for column in gdf.columns
            if column != gdf.geometry.name
        ],
        "geometry_column": gdf.geometry.name,
        "geometry_types": geometry_types,
        "crs": gdf.crs.to_string(),
        "bounds": tuple(float(value) for value in gdf.total_bounds),
    }


def validate_boundary(file_path: str | Path) -> dict[str, Any]:
    """Validate a catchment boundary polygon layer."""

    path = _validate_vector_path(file_path)
    gdf = load_vector(path)

    geometry_types = set(gdf.geometry.geom_type.unique())
    allowed_types = {"Polygon", "MultiPolygon"}

    if not geometry_types.issubset(allowed_types):
        raise ValueError(
            "Invalid catchment boundary geometry. "
            f"Found: {', '.join(sorted(geometry_types))}. "
            "Only Polygon or MultiPolygon is accepted. "
            "A river network line layer cannot be used as a boundary."
        )

    if not gdf.geometry.is_valid.all():
        raise ValueError(
            "The boundary contains invalid polygon geometries. "
            "Please repair them before use."
        )

    projected_crs = gdf.estimate_utm_crs()

    if projected_crs is None:
        raise ValueError(
            "Could not determine a suitable projected CRS for area calculation."
        )

    projected = gdf.to_crs(projected_crs)

    area_km2 = float(
        projected.geometry.area.sum() / 1_000_000
    )

    if area_km2 <= 0:
        raise ValueError("The catchment boundary has zero area.")

    return {
        "path": str(path.resolve()),
        "filename": path.name,
        "feature_count": len(gdf),
        "geometry_types": sorted(geometry_types),
        "crs": gdf.crs.to_string(),
        "area_km2": area_km2,
        "bounds": tuple(float(value) for value in gdf.total_bounds),
    }


def validate_river_network(file_path: str | Path) -> dict[str, Any]:
    """Validate a river network line layer."""

    path = _validate_vector_path(file_path)
    gdf = load_vector(path)

    allowed_types = {"LineString", "MultiLineString"}
    geometry_types = set(gdf.geometry.geom_type.unique())

    if not geometry_types.issubset(allowed_types):
        raise ValueError(
            "Invalid river network geometry. "
            "Only LineString and MultiLineString are accepted."
        )

    projected_crs = gdf.estimate_utm_crs()

    if projected_crs is None:
        raise ValueError(
            "Could not determine a suitable projected CRS for length calculation."
        )

    projected = gdf.to_crs(projected_crs)

    length_km = float(
        projected.geometry.length.sum() / 1000
    )

    if length_km <= 0:
        raise ValueError("The river network has zero length.")

    information = inspect_vector(path)

    information["length_km"] = length_km

    if "strahler_order" in gdf.columns:
        information["maximum_strahler_order"] = int(
            gdf["strahler_order"].max()
        )
    else:
        information["maximum_strahler_order"] = None

    return information


def save_vector(
    gdf,
    output_path: str | Path,
    layer_name: str | None = None,
) -> str:
    """Export a GeoDataFrame to Shapefile, GeoPackage or GeoJSON."""

    gpd = _get_geopandas()

    if not isinstance(gdf, gpd.GeoDataFrame):
        raise TypeError(
            "The supplied data must be a GeoDataFrame."
        )

    if gdf.empty:
        raise ValueError("Cannot export an empty vector layer.")

    if gdf.crs is None:
        raise ValueError(
            "The vector layer must have a CRS before export."
        )

    path = Path(output_path)

    if path.suffix.lower() not in SUPPORTED_VECTOR_FORMATS:
        raise ValueError(
            "Unsupported output format. Use .shp, .gpkg or .geojson."
        )

    path.parent.mkdir(parents=True, exist_ok=True)

    try:
        if path.suffix.lower() == ".gpkg":
            gdf.to_file(
                path,
                driver="GPKG",
                layer=layer_name or path.stem,
            )
        elif path.suffix.lower() == ".geojson":
            gdf.to_file(
                path,
                driver="GeoJSON",
            )
        else:
            gdf.to_file(
                path,
                driver="ESRI Shapefile",
            )

        return str(path.resolve())

    except Exception as exc:
        raise ValueError(
            f"Could not export vector layer: {exc}"
        ) from exc
