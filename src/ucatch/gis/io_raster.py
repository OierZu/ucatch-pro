
"""Raster input, inspection and validation utilities for U-CATCH PRO."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np

SUPPORTED_RASTER_FORMATS = {".tif", ".tiff"}


def _get_rasterio():
    """Import rasterio when raster functionality is required."""
    try:
        import rasterio
        return rasterio
    except ImportError as exc:
        raise ImportError(
            "Rasterio is required for raster operations. "
            "Install it in the active environment."
        ) from exc


def _validate_raster_path(path: str | Path) -> Path:
    """Check that a raster file exists and has a supported extension."""
    raster_path = Path(path).expanduser()

    if not raster_path.exists():
        raise FileNotFoundError(
            f"Raster file does not exist: {raster_path}"
        )

    if not raster_path.is_file():
        raise ValueError(
            f"Raster path is not a file: {raster_path}"
        )

    if raster_path.suffix.lower() not in SUPPORTED_RASTER_FORMATS:
        raise ValueError(
            "Unsupported raster format. Use GeoTIFF (.tif or .tiff)."
        )

    return raster_path.resolve()


def inspect_raster(path: str | Path) -> dict[str, Any]:
    """Return basic information about a raster dataset."""
    rasterio = _get_rasterio()
    raster_path = _validate_raster_path(path)

    with rasterio.open(raster_path) as src:
        information = {
            "path": str(raster_path),
            "filename": raster_path.name,
            "width": src.width,
            "height": src.height,
            "count": src.count,
            "bands": src.count,
            "crs": str(src.crs) if src.crs else None,
            "transform": tuple(src.transform),
            "bounds": tuple(src.bounds),
            "resolution": tuple(src.res),
            "nodata": src.nodata,
            "dtype": src.dtypes[0] if src.count else None,
            "driver": src.driver,
            "pixel_count": src.width * src.height,
        }

    return information


def validate_dem(path: str | Path) -> dict[str, Any]:
    """Validate a DEM raster for hydrological analysis."""
    rasterio = _get_rasterio()
    raster_path = _validate_raster_path(path)

    errors: list[str] = []
    warnings: list[str] = []

    with rasterio.open(raster_path) as src:
        if src.count < 1:
            errors.append("The raster contains no data bands.")

        if src.crs is None:
            errors.append("The DEM has no coordinate reference system.")

        if src.width < 2 or src.height < 2:
            errors.append("The DEM is too small for terrain analysis.")

        if src.count >= 1:
            data = src.read(1, masked=True)

            valid_data = np.asarray(data.compressed(), dtype=float)

            if valid_data.size == 0:
                errors.append("The DEM contains no valid elevation values.")
            else:
                if not np.all(np.isfinite(valid_data)):
                    errors.append(
                        "The DEM contains invalid elevation values."
                    )

                minimum = float(np.min(valid_data))
                maximum = float(np.max(valid_data))

                if minimum == maximum:
                    warnings.append(
                        "All valid DEM cells have the same elevation."
                    )

                if minimum < -500:
                    warnings.append(
                        "The DEM contains unusually low elevation values."
                    )

                if maximum > 9000:
                    warnings.append(
                        "The DEM contains unusually high elevation values."
                    )
        else:
            minimum = None
            maximum = None

        information = {
            "path": str(raster_path),
            "width": src.width,
            "height": src.height,
            "crs": str(src.crs) if src.crs else None,
            "resolution": tuple(src.res),
            "nodata": src.nodata,
            "minimum_elevation": minimum,
            "maximum_elevation": maximum,
        }

    return {
        "valid": not errors,
        "errors": errors,
        "warnings": warnings,
        "information": information,
    }


def read_raster_band(
    path: str | Path,
    band: int = 1,
    masked: bool = True,
) -> np.ndarray:
    """Read one raster band as a NumPy array."""
    rasterio = _get_rasterio()
    raster_path = _validate_raster_path(path)

    with rasterio.open(raster_path) as src:
        if band < 1 or band > src.count:
            raise ValueError(
                f"Band {band} is unavailable. "
                f"The raster has {src.count} band(s)."
            )

        return src.read(band, masked=masked)


def read_raster_preview(
    path: str | Path,
    band: int = 1,
    max_size: int = 500,
) -> dict[str, Any]:
    """Read a resized raster preview for display in the GIS interface."""
    rasterio = _get_rasterio()
    raster_path = _validate_raster_path(path)

    if max_size < 1:
        raise ValueError("max_size must be greater than zero.")

    with rasterio.open(raster_path) as src:
        if band < 1 or band > src.count:
            raise ValueError(
                f"Band {band} is unavailable. "
                f"The raster has {src.count} band(s)."
            )

        scale = min(
            1.0,
            max_size / max(src.width, src.height),
        )

        preview_width = max(1, int(src.width * scale))
        preview_height = max(1, int(src.height * scale))

        from rasterio.enums import Resampling

        preview = src.read(
            band,
            out_shape=(preview_height, preview_width),
            resampling=Resampling.bilinear,
            masked=True,
        )

        preview_transform = src.transform * src.transform.scale(
            src.width / preview_width,
            src.height / preview_height,
        )

        return {
            "path": str(raster_path),
            "band": band,
            "data": preview,
            "transform": preview_transform,
            "crs": src.crs,
            "nodata": src.nodata,
            "width": preview_width,
            "height": preview_height,
        }
