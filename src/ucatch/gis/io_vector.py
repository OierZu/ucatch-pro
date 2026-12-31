
"""Vector input utilities for U-CATCH PRO."""

from pathlib import Path


def validate_boundary(file_path):
    """
    Validate a catchment boundary vector file.

    Accepts polygon and multipolygon geometries only.
    Rejects river networks and other non-polygon layers.
    """
    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"Boundary file not found: {path}")

    if not path.is_file():
        raise ValueError("The selected boundary path is not a file.")

    if path.suffix.lower() not in (".shp", ".gpkg", ".geojson"):
        raise ValueError(
            "Boundary must be a Shapefile, GeoPackage or GeoJSON."
        )

    try:
        import geopandas as gpd
    except ImportError as exc:
        raise ImportError(
            "GeoPandas is required. Install the GIS dependencies."
        ) from exc

    try:
        gdf = gpd.read_file(path)

        if gdf.empty:
            raise ValueError("The boundary file contains no features.")

        if gdf.crs is None:
            raise ValueError(
                "The boundary has no coordinate reference system (CRS)."
            )

        if gdf.geometry.isna().any():
            raise ValueError(
                "The boundary contains features with missing geometry."
            )

        if gdf.geometry.is_empty.any():
            raise ValueError(
                "The boundary contains empty geometries."
            )

        geometry_types = set(gdf.geometry.geom_type.unique())

        allowed_types = {"Polygon", "MultiPolygon"}

        if not geometry_types.issubset(allowed_types):
            raise ValueError(
                "Invalid catchment boundary geometry. "
                f"Found: {', '.join(sorted(geometry_types))}. "
                "Only Polygon or MultiPolygon is accepted. "
                "A river network line shapefile cannot be used "
                "as a catchment boundary."
            )

        if not gdf.geometry.is_valid.all():
            raise ValueError(
                "The boundary contains invalid polygon geometries. "
                "Please repair the geometries in your GIS software."
            )

        # Calculate area in a suitable projected CRS.
        projected = gdf.to_crs(gdf.estimate_utm_crs())

        area_km2 = float(projected.geometry.area.sum() / 1_000_000)

        if area_km2 <= 0:
            raise ValueError("The catchment boundary has zero area.")

        return {
            "path": str(path.resolve()),
            "filename": path.name,
            "feature_count": len(gdf),
            "geometry_types": sorted(geometry_types),
            "crs": gdf.crs.to_string(),
            "area_km2": area_km2,
            "bounds": tuple(gdf.total_bounds),
        }

    except (ValueError, FileNotFoundError):
        raise
    except Exception as exc:
        raise ValueError(
            f"Could not read the boundary file: {exc}"
        ) from exc

