
"""Catchment delineation from a DEM and an outlet point."""

from pathlib import Path

import geopandas as gpd
import numpy as np
import rasterio
from pyproj import CRS, Transformer
from pysheds.grid import Grid
from rasterio.features import shapes
from rasterio.transform import xy
from shapely.geometry import shape

DEFAULT_D8 = (64, 128, 1, 2, 4, 8, 16, 32)
SNAP_DISTANCE_METRES = 100.0


def _snap_outlet(
    accumulation,
    transform,
    dem_crs,
    latitude,
    longitude,
    original_row,
    original_col,
):
    """Snap the outlet to the highest-accumulation cell within 100 metres."""

    dem_crs = CRS.from_user_input(dem_crs)

    to_dem = Transformer.from_crs(
        "EPSG:4326",
        dem_crs,
        always_xy=True,
    )

    outlet_x, outlet_y = to_dem.transform(longitude, latitude)

    to_utm = Transformer.from_crs(
        dem_crs,
        CRS.from_epsg(
            (32600 if latitude >= 0 else 32700)
            + max(1, min(60, int((longitude + 180) // 6) + 1))
        ),
        always_xy=True,
    )

    outlet_utm_x, outlet_utm_y = to_utm.transform(
        outlet_x, outlet_y
    )

    centre_x, centre_y = xy(
        transform, original_row, original_col, offset="center"
    )
    right_x, right_y = xy(
        transform, original_row, original_col + 1, offset="center"
    )
    bottom_x, bottom_y = xy(
        transform, original_row + 1, original_col, offset="center"
    )

    centre_utm = to_utm.transform(centre_x, centre_y)
    right_utm = to_utm.transform(right_x, right_y)
    bottom_utm = to_utm.transform(bottom_x, bottom_y)

    pixel_width = np.hypot(
        right_utm[0] - centre_utm[0],
        right_utm[1] - centre_utm[1],
    )
    pixel_height = np.hypot(
        bottom_utm[0] - centre_utm[0],
        bottom_utm[1] - centre_utm[1],
    )

    if pixel_width <= 0 or pixel_height <= 0:
        raise ValueError("Could not determine DEM pixel dimensions.")

    radius_cols = int(np.ceil(SNAP_DISTANCE_METRES / pixel_width))
    radius_rows = int(np.ceil(SNAP_DISTANCE_METRES / pixel_height))

    data = np.asarray(np.ma.filled(accumulation, np.nan), dtype=float)

    row_start = max(0, original_row - radius_rows)
    row_end = min(data.shape[0], original_row + radius_rows + 1)
    col_start = max(0, original_col - radius_cols)
    col_end = min(data.shape[1], original_col + radius_cols + 1)

    candidates = []

    for row in range(row_start, row_end):
        for col in range(col_start, col_end):
            value = data[row, col]

            if not np.isfinite(value) or value <= 0:
                continue

            cell_x, cell_y = xy(
                transform, row, col, offset="center"
            )
            cell_utm = to_utm.transform(cell_x, cell_y)

            distance = np.hypot(
                cell_utm[0] - outlet_utm_x,
                cell_utm[1] - outlet_utm_y,
            )

            if distance <= SNAP_DISTANCE_METRES:
                candidates.append((value, distance, row, col))

    if not candidates:
        raise ValueError(
            "No suitable river cell was found within 100 metres "
            "of the selected outlet. Select a point closer to the river."
        )

    # Highest accumulation is preferred; distance breaks ties.
    best = max(candidates, key=lambda item: (item[0], -item[1]))
    _, distance, snapped_row, snapped_col = best

    snapped_x, snapped_y = xy(
        transform, snapped_row, snapped_col, offset="center"
    )

    snapped_lon, snapped_lat = Transformer.from_crs(
        dem_crs,
        "EPSG:4326",
        always_xy=True,
    ).transform(snapped_x, snapped_y)

    return {
        "row": snapped_row,
        "col": snapped_col,
        "x": float(snapped_x),
        "y": float(snapped_y),
        "latitude": float(snapped_lat),
        "longitude": float(snapped_lon),
        "distance_metres": float(distance),
    }


def _save_raster(data, dem_path, output_path, dtype, nodata):
    """Save a derived raster using the original DEM grid and CRS."""

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with rasterio.open(dem_path) as src:
        profile = src.profile.copy()

    array = np.ma.filled(data, nodata)
    array = np.asarray(array, dtype=dtype)

    if array.ndim != 2:
        raise ValueError(
            f"Derived raster has an unexpected shape: {array.shape}"
        )

    profile.update(
        driver="GTiff",
        count=1,
        dtype=dtype,
        nodata=nodata,
        compress="deflate",
    )

    with rasterio.open(output_path, "w", **profile) as dst:
        dst.write(array, 1)

    return str(output_path.resolve())


def delineate_catchment(
    dem_path,
    latitude,
    longitude,
    output_path,
    dirmap=DEFAULT_D8,
):
    """Delineate an upstream catchment from a DEM and outlet coordinates."""

    dem_path = Path(dem_path)
    output_path = Path(output_path)

    if not dem_path.is_file():
        raise FileNotFoundError(f"DEM not found: {dem_path}")

    if dem_path.suffix.lower() not in (".tif", ".tiff"):
        raise ValueError("DEM must be a GeoTIFF file.")

    if not -90 <= latitude <= 90:
        raise ValueError("Latitude must be between -90 and 90.")

    if not -180 <= longitude <= 180:
        raise ValueError("Longitude must be between -180 and 180.")

    if output_path.suffix.lower() not in (".shp", ".gpkg", ".geojson"):
        raise ValueError("Output must be .shp, .gpkg or .geojson.")

    try:
        with rasterio.open(dem_path) as src:
            if src.crs is None:
                raise ValueError(
                    "DEM has no coordinate reference system."
                )

            dem_crs = src.crs
            transform = src.transform
            bounds = src.bounds

            transformer = Transformer.from_crs(
                "EPSG:4326",
                dem_crs,
                always_xy=True,
            )

            outlet_x, outlet_y = transformer.transform(
                longitude, latitude
            )

            if not (
                bounds.left <= outlet_x <= bounds.right
                and bounds.bottom <= outlet_y <= bounds.top
            ):
                raise ValueError(
                    "Outlet point is outside the DEM coverage."
                )

            row, col = rasterio.transform.rowcol(
                transform, outlet_x, outlet_y
            )

            dem = src.read(1, masked=True)

            if dem.mask[row, col]:
                raise ValueError(
                    "Outlet falls on a NoData pixel. Select another point."
                )

        # Create the PySheds grid.
        grid = Grid.from_raster(str(dem_path))
        dem_grid = grid.read_raster(str(dem_path))

        # Condition the DEM.
        pit_filled = grid.fill_pits(dem_grid)
        flooded = grid.fill_depressions(pit_filled)
        conditioned = grid.resolve_flats(flooded)

        # Calculate flow direction and flow accumulation.
        flow_direction = grid.flowdir(
            conditioned,
            dirmap=dirmap,
        )

        accumulation = grid.accumulation(
            flow_direction,
            dirmap=dirmap,
        )

        # Snap the selected outlet to a high-accumulation cell.
        snapped = _snap_outlet(
            accumulation=accumulation,
            transform=transform,
            dem_crs=dem_crs,
            latitude=latitude,
            longitude=longitude,
            original_row=row,
            original_col=col,
        )

        # Delineate the catchment using the snapped outlet.
        catchment = grid.catchment(
            x=snapped["x"],
            y=snapped["y"],
            fdir=flow_direction,
            dirmap=dirmap,
            xytype="coordinate",
        )

        catchment_array = np.asarray(catchment).astype(bool)

        if not np.any(catchment_array):
            raise ValueError(
                "No catchment was delineated. Check the outlet location "
                "and DEM quality."
            )

        # Convert the catchment raster into polygon geometry.
        polygon_features = [
            shape(geometry)
            for geometry, value in shapes(
                catchment_array.astype(np.uint8),
                mask=catchment_array,
                transform=transform,
            )
            if value == 1
        ]

        if not polygon_features:
            raise ValueError("Could not create catchment polygon.")

        boundary = gpd.GeoDataFrame(
            {"catchment_id": [1] * len(polygon_features)},
            geometry=polygon_features,
            crs=dem_crs,
        )

        boundary = boundary.dissolve(
            by="catchment_id"
        ).reset_index()

        # Calculate catchment area in square kilometres.
        area_crs = boundary.estimate_utm_crs()

        if area_crs is None:
            raise ValueError(
                "Could not determine a suitable projected CRS."
            )

        area_km2 = (
            boundary.to_crs(area_crs).geometry.area.sum()
            / 1_000_000
        )

        # Prepare output folder and derived raster paths.
        output_path.parent.mkdir(parents=True, exist_ok=True)

        flow_direction_path = output_path.with_name(
            f"{output_path.stem}_flow_direction.tif"
        )
        flow_accumulation_path = output_path.with_name(
            f"{output_path.stem}_flow_accumulation.tif"
        )

        # Save flow direction and accumulation as GeoTIFF files.
        saved_flow_direction = _save_raster(
            flow_direction,
            dem_path,
            flow_direction_path,
            dtype="uint8",
            nodata=0,
        )

        saved_flow_accumulation = _save_raster(
            accumulation,
            dem_path,
            flow_accumulation_path,
            dtype="float32",
            nodata=-9999.0,
        )

        # Save the delineated catchment boundary.
        boundary.to_file(
            output_path,
            driver={
                ".shp": "ESRI Shapefile",
                ".gpkg": "GPKG",
                ".geojson": "GeoJSON",
            }[output_path.suffix.lower()],
        )

        return {
            "output_path": str(output_path.resolve()),
            "flow_direction_path": saved_flow_direction,
            "flow_accumulation_path": saved_flow_accumulation,
            "area_km2": float(area_km2),
            "outlet_latitude": float(latitude),
            "outlet_longitude": float(longitude),
            "snapped_outlet_latitude": snapped["latitude"],
            "snapped_outlet_longitude": snapped["longitude"],
            "snap_distance_metres": snapped["distance_metres"],
            "crs": str(dem_crs),
            "catchment_pixels": int(catchment_array.sum()),
            "maximum_flow_accumulation": float(
                np.nanmax(
                    np.asarray(
                        np.ma.filled(accumulation, np.nan),
                        dtype=float,
                    )
                )
            ),
        }

    except (ValueError, FileNotFoundError):
        raise
    except Exception as exc:
        raise RuntimeError(
            f"Catchment delineation failed: {exc}"
        ) from exc
