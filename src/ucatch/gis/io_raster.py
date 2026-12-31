
"""Raster input utilities for U-CATCH PRO."""

from pathlib import Path


def validate_dem(file_path):
    """
    Validate a DEM GeoTIFF and return its basic properties.

    Parameters
    ----------
    file_path : str or Path
        Path to the DEM GeoTIFF.

    Returns
    -------
    dict
        Basic raster information.
    """
    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"DEM file not found: {path}")

    if not path.is_file():
        raise ValueError("The selected DEM path is not a file.")

    if path.suffix.lower() not in (".tif", ".tiff"):
        raise ValueError("DEM must be a GeoTIFF (.tif or .tiff).")

    try:
        import rasterio
    except ImportError as exc:
        raise ImportError(
            "Rasterio is required. Install the GIS dependencies."
        ) from exc

    try:
        with rasterio.open(path) as src:
            if src.count < 1:
                raise ValueError("The DEM contains no raster bands.")

            if src.width <= 0 or src.height <= 0:
                raise ValueError("The DEM has invalid dimensions.")

            if src.crs is None:
                raise ValueError(
                    "The DEM has no coordinate reference system (CRS)."
                )

            if src.transform is None:
                raise ValueError("The DEM has no valid spatial transform.")

            # Check that the first band contains valid elevation values.
            valid_pixels = 0
            minimum = None
            maximum = None

            for _, window in src.block_windows(1):
                data = src.read(1, window=window, masked=True)
                if data.count() > 0:
                    valid_pixels += int(data.count())
                    block_min = float(data.min())
                    block_max = float(data.max())

                    minimum = (
                        block_min if minimum is None
                        else min(minimum, block_min)
                    )
                    maximum = (
                        block_max if maximum is None
                        else max(maximum, block_max)
                    )

            if valid_pixels == 0:
                raise ValueError("The DEM contains no valid elevation data.")

            return {
                "path": str(path.resolve()),
                "filename": path.name,
                "width": src.width,
                "height": src.height,
                "bands": src.count,
                "crs": src.crs.to_string(),
                "resolution": tuple(
                    abs(value) for value in src.res
                ),
                "bounds": tuple(src.bounds),
                "nodata": src.nodata,
                "valid_pixels": valid_pixels,
                "minimum_elevation": minimum,
                "maximum_elevation": maximum,
            }

    except (ValueError, FileNotFoundError):
        raise
    except Exception as exc:
        raise ValueError(
            f"Could not read the DEM: {exc}"
        ) from exc

