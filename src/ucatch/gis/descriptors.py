"""Calculate physical and hydrological catchment descriptors."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np


def _get_rasterio():
    try:
        import rasterio
    except ImportError as exc:
        raise ImportError(
            "Rasterio is required. Install the GIS dependencies."
        ) from exc

    return rasterio


def _get_geopandas():
    try:
        import geopandas as gpd
    except ImportError as exc:
        raise ImportError(
            "GeoPandas is required. Install the GIS dependencies."
        ) from exc

    return gpd


def calculate_catchment_area(boundary_path: str | Path) -> float:
    """Calculate catchment area in square kilometres."""

    from ucatch.gis.io_vector import validate_boundary

    information = validate_boundary(boundary_path)
    return float(information["area_km2"])


def calculate_dem_descriptors(
    dem_path: str | Path,
    boundary_path: str | Path | None = None,
) -> dict[str, Any]:
    """Calculate elevation and terrain descriptors from a DEM."""

    rasterio = _get_rasterio()

    dem_path = Path(dem_path)

    if not dem_path.is_file():
        raise FileNotFoundError(f"DEM not found: {dem_path}")

    try:
        with rasterio.open(dem_path) as src:
            if src.crs is None:
                raise ValueError("DEM has no coordinate reference system.")

            if src.count < 1:
                raise ValueError("DEM contains no raster bands.")

            if boundary_path is not None:
                gpd = _get_geopandas()
                from rasterio.mask import mask

                boundary = gpd.read_file(boundary_path)

                if boundary.empty:
                    raise ValueError("Catchment boundary is empty.")

                if boundary.crs is None:
                    raise ValueError("Boundary has no CRS.")

                if boundary.crs != src.crs:
                    boundary = boundary.to_crs(src.crs)

                geometries = [
                    geometry.__geo_interface__
                    for geometry in boundary.geometry
                    if geometry is not None and not geometry.is_empty
                ]

                if not geometries:
                    raise ValueError("Boundary has no valid geometry.")

                elevation, _ = mask(
                    src,
                    geometries,
                    crop=True,
                    filled=False,
                )

                values = np.ma.asarray(elevation[0])

            else:
                values = src.read(1, masked=True)

            values = np.ma.masked_invalid(values)
            elevation_values = values.compressed()

            if elevation_values.size == 0:
                raise ValueError(
                    "No valid elevation pixels were found."
                )

            elevation_values = elevation_values.astype(float)

            minimum = float(np.min(elevation_values))
            maximum = float(np.max(elevation_values))
            mean = float(np.mean(elevation_values))
            median = float(np.median(elevation_values))
            standard_deviation = float(
                np.std(elevation_values)
            )

            return {
                "minimum_elevation_m": minimum,
                "maximum_elevation_m": maximum,
                "mean_elevation_m": mean,
                "median_elevation_m": median,
                "elevation_std_m": standard_deviation,
                "valid_elevation_pixels": int(
                    elevation_values.size
                ),
            }

    except (ValueError, FileNotFoundError):
        raise
    except Exception as exc:
        raise ValueError(
            f"Could not calculate DEM descriptors: {exc}"
        ) from exc


def calculate_slope(
    dem_path: str | Path,
    boundary_path: str | Path | None = None,
) -> dict[str, float]:
    """Calculate mean and maximum terrain slope in degrees."""

    rasterio = _get_rasterio()

    dem_path = Path(dem_path)

    if not dem_path.is_file():
        raise FileNotFoundError(f"DEM not found: {dem_path}")

    try:
        with rasterio.open(dem_path) as src:
            if src.crs is None:
                raise ValueError("DEM has no CRS.")

            from rasterio.mask import mask

            if boundary_path is not None:
                gpd = _get_geopandas()
                boundary = gpd.read_file(boundary_path)

                if boundary.empty:
                    raise ValueError("Boundary is empty.")

                if boundary.crs is None:
                    raise ValueError("Boundary has no CRS.")

                if boundary.crs != src.crs:
                    boundary = boundary.to_crs(src.crs)

                geometries = [
                    geometry.__geo_interface__
                    for geometry in boundary.geometry
                    if geometry is not None and not geometry.is_empty
                ]

                if not geometries:
                    raise ValueError("Boundary has no valid geometry.")

                elevation, _ = mask(
                    src,
                    geometries,
                    crop=True,
                    filled=False,
                )

                dem = np.ma.asarray(elevation[0])

            else:
                dem = src.read(1, masked=True)

            dem = np.ma.masked_invalid(dem)

            if dem.count() < 9:
                raise ValueError(
                    "Insufficient valid DEM pixels to calculate slope."
                )

            x_resolution = abs(src.res[0])
            y_resolution = abs(src.res[1])

            if x_resolution <= 0 or y_resolution <= 0:
                raise ValueError("Invalid DEM pixel resolution.")

            # Convert masked elevation cells to NaN.
            elevation_array = dem.filled(np.nan).astype(float)

            gradient_y, gradient_x = np.gradient(
                elevation_array,
                y_resolution,
                x_resolution,
            )

            slope = np.degrees(
                np.arctan(
                    np.sqrt(
                        gradient_x ** 2 + gradient_y ** 2
                    )
                )
            )

            valid = np.isfinite(slope)

            if not np.any(valid):
                raise ValueError("Could not calculate valid slope values.")

            return {
                "mean_slope_degrees": float(
                    np.mean(slope[valid])
                ),
                "maximum_slope_degrees": float(
                    np.max(slope[valid])
                ),
            }

    except (ValueError, FileNotFoundError):
        raise
    except Exception as exc:
        raise ValueError(
            f"Could not calculate terrain slope: {exc}"
        ) from exc


def calculate_landcover_percentages(
    landcover_path: str | Path,
    boundary_path: str | Path | None = None,
) -> dict[str, Any]:
    """Calculate the percentage occupied by each land-cover class."""

    rasterio = _get_rasterio()

    landcover_path = Path(landcover_path)

    if not landcover_path.is_file():
        raise FileNotFoundError(
            f"Land-cover raster not found: {landcover_path}"
        )

    try:
        with rasterio.open(landcover_path) as src:
            if src.crs is None:
                raise ValueError("Land-cover raster has no CRS.")

            if boundary_path is not None:
                gpd = _get_geopandas()
                from rasterio.mask import mask

                boundary = gpd.read_file(boundary_path)

                if boundary.empty or boundary.crs is None:
                    raise ValueError(
                        "Invalid catchment boundary."
                    )

                if boundary.crs != src.crs:
                    boundary = boundary.to_crs(src.crs)

                geometries = [
                    geometry.__geo_interface__
                    for geometry in boundary.geometry
                    if geometry is not None and not geometry.is_empty
                ]

                if not geometries:
                    raise ValueError("Boundary has no valid geometry.")

                data, _ = mask(
                    src,
                    geometries,
                    crop=True,
                    filled=False,
                )

                classes = np.ma.asarray(data[0])

            else:
                classes = src.read(1, masked=True)

            values = classes.compressed()

            if values.size == 0:
                raise ValueError(
                    "No valid land-cover pixels were found."
                )

            unique, counts = np.unique(
                values,
                return_counts=True,
            )

            total = int(counts.sum())

            percentages = {
                str(value): round(
                    int(count) / total * 100,
                    2,
                )
                for value, count in zip(
                    unique, counts, strict=True
                )
            }

            return {
                "class_percentages": percentages,
                "valid_pixels": total,
            }

    except (ValueError, FileNotFoundError):
        raise
    except Exception as exc:
        raise ValueError(
            f"Could not calculate land-cover descriptors: {exc}"
        ) from exc


def calculate_catchment_descriptors(
    dem_path: str | Path,
    boundary_path: str | Path | None = None,
    landcover_path: str | Path | None = None,
    soil_path: str | Path | None = None,
) -> dict[str, Any]:
    """Calculate available catchment physical and land-cover descriptors.

    Soil and curve-number calculations require a compatible soil dataset
    and a validated land-cover-to-CN classification table. Those are not
    inferred automatically by this function.
    """

    result: dict[str, Any] = {}

    if boundary_path is not None:
        result["area_km2"] = calculate_catchment_area(
            boundary_path
        )

    result["elevation"] = calculate_dem_descriptors(
        dem_path,
        boundary_path,
    )

    result["slope"] = calculate_slope(
        dem_path,
        boundary_path,
    )

    if landcover_path is not None:
        result["landcover"] = calculate_landcover_percentages(
            landcover_path,
            boundary_path,
        )

    if soil_path is not None:
        soil_file = Path(soil_path)

        if not soil_file.is_file():
            raise FileNotFoundError(
                f"Soil dataset not found: {soil_file}"
            )

        result["soil_dataset_path"] = str(
            soil_file.resolve()
        )

        result["curve_number"] = None

    return result