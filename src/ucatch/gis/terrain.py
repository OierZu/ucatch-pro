"""Mean elevation and slope of a catchment, comparable with the HydroATLAS values of the dataset."""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np

# Slope depends on the cell size. Averaging the 30 m Copernicus DEM to 120 m came closest to the HydroATLAS
# slope the models were trained with: +4 % in the median of 12 CAMELS-ES catchments (+1 to +17 %).
SLOPE_CELL_M = 120.0


def terrain_summary(dem_path: str | Path, boundary_path: str | Path) -> dict[str, float]:
    """Return ``mean_elev_m`` and ``mean_slope_pct`` inside the boundary."""
    import geopandas as gpd
    import rasterio
    from rasterio.features import geometry_mask
    from rasterio.warp import Resampling, calculate_default_transform, reproject

    boundary = gpd.read_file(boundary_path)
    crs = boundary.estimate_utm_crs()
    boundary = boundary.to_crs(crs)
    with rasterio.open(dem_path) as src:
        native, _, _ = calculate_default_transform(src.crs, crs, src.width, src.height, *src.bounds)
        cell = max(SLOPE_CELL_M, native.a)
        transform, width, height = calculate_default_transform(
            src.crs, crs, src.width, src.height, *src.bounds, resolution=cell)
        elevation = np.full((height, width), np.nan, dtype="float32")
        reproject(rasterio.band(src, 1), elevation, dst_transform=transform, dst_crs=crs,
                  dst_nodata=np.nan, resampling=Resampling.average)
    dy, dx = np.gradient(elevation, cell)
    degrees = np.degrees(np.arctan(np.hypot(dx, dy)))
    inside = ~geometry_mask(boundary.geometry, elevation.shape, transform)
    if not np.isfinite(elevation[inside]).any() or not np.isfinite(degrees[inside]).any():
        raise ValueError("The DEM has no elevation data inside the catchment boundary.")
    return {"mean_elev_m": float(np.nanmean(elevation[inside])),
            "mean_slope_pct": 100 * math.tan(math.radians(float(np.nanmean(degrees[inside]))))}
