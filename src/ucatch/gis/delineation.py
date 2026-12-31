"""DEM-based catchment delineation and river-network extraction.

Needs the GIS packages: import this module only when a catchment is going to be delineated.
"""

from collections import deque
from pathlib import Path

import geopandas as gpd
import numpy as np
import rasterio
from pyproj import CRS, Transformer
from pysheds.grid import Grid
from rasterio.features import shapes
from rasterio.transform import rowcol, xy
from shapely.geometry import shape

if not hasattr(np, "in1d"):  # removed from recent numpy, still called by pysheds 0.5
    np.in1d = np.isin

DEFAULT_D8 = (64, 128, 1, 2, 4, 8, 16, 32)
SNAP_DISTANCE_METRES = 100.0
DEFAULT_RIVER_THRESHOLD = 1000
MIN_CATCHMENT_KM2 = 1.0  # less than this means a click on a hillside


def _snap_outlet(
    accumulation,
    transform,
    dem_crs,
    latitude,
    longitude,
    original_row,
    original_col,
):
    """Snap the outlet to the highest-accumulation cell within 100 m."""

    dem_crs = CRS.from_user_input(dem_crs)

    to_dem = Transformer.from_crs(
        "EPSG:4326", dem_crs, always_xy=True
    )
    outlet_x, outlet_y = to_dem.transform(longitude, latitude)

    zone = max(1, min(60, int((longitude + 180) // 6) + 1))
    utm_crs = CRS.from_epsg(
        (32600 if latitude >= 0 else 32700) + zone
    )
    to_utm = Transformer.from_crs(
        dem_crs, utm_crs, always_xy=True
    )

    centre = xy(transform, original_row, original_col, offset="center")
    right = xy(transform, original_row, original_col + 1, offset="center")
    bottom = xy(transform, original_row + 1, original_col, offset="center")

    centre_utm = to_utm.transform(*centre)
    right_utm = to_utm.transform(*right)
    bottom_utm = to_utm.transform(*bottom)
    outlet_utm = to_utm.transform(outlet_x, outlet_y)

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

            cell_x, cell_y = xy(transform, row, col, offset="center")
            cell_utm = to_utm.transform(cell_x, cell_y)

            distance = np.hypot(
                cell_utm[0] - outlet_utm[0],
                cell_utm[1] - outlet_utm[1],
            )

            if distance <= SNAP_DISTANCE_METRES:
                candidates.append((value, distance, row, col))

    if not candidates:
        raise ValueError(
            "No suitable river cell was found within 100 metres "
            "of the selected outlet. Select a point closer to the river."
        )

    _, distance, snapped_row, snapped_col = max(
        candidates, key=lambda item: (item[0], -item[1])
    )

    snapped_x, snapped_y = xy(
        transform, snapped_row, snapped_col, offset="center"
    )

    snapped_lon, snapped_lat = Transformer.from_crs(
        dem_crs, "EPSG:4326", always_xy=True
    ).transform(snapped_x, snapped_y)

    return {
        "row": int(snapped_row),
        "col": int(snapped_col),
        "latitude": float(snapped_lat),
        "longitude": float(snapped_lon),
        "distance_metres": float(distance),
    }


def _save_raster(data, dem_path, output_path, dtype, nodata):
    """Save a derived raster using the original DEM grid."""

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with rasterio.open(dem_path) as src:
        profile = src.profile.copy()

    array = np.asarray(np.ma.filled(data, nodata), dtype=dtype)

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


def _remove_shapefile_files(path):
    """Remove existing files belonging to a shapefile."""

    path = Path(path)

    for suffix in (
        ".shp", ".shx", ".dbf", ".prj",
        ".cpg", ".qix", ".fix",
    ):
        component = path.with_suffix(suffix)
        if component.exists():
            component.unlink()


def _save_vector_pair(gdf, requested_path, base_name):
    """Save a vector layer in GeoPackage and Shapefile formats."""

    requested_path = Path(requested_path)
    folder = requested_path.parent
    folder.mkdir(parents=True, exist_ok=True)

    gpkg_path = folder / f"{base_name}.gpkg"
    shp_path = folder / f"{base_name}.shp"

    if requested_path.suffix.lower() == ".gpkg":
        gpkg_path = requested_path
    elif requested_path.suffix.lower() == ".shp":
        shp_path = requested_path

    if gpkg_path.exists():
        gpkg_path.unlink()

    _remove_shapefile_files(shp_path)

    gdf.to_file(gpkg_path, driver="GPKG")
    gdf.to_file(shp_path, driver="ESRI Shapefile")

    return str(gpkg_path.resolve()), str(shp_path.resolve())


def _river_length_km(rivers):
    """Calculate total river length in kilometres."""

    if rivers.empty:
        return 0.0

    projected_crs = rivers.estimate_utm_crs()

    if projected_crs is None:
        raise ValueError(
            "Could not determine a projected CRS for river length."
        )

    projected = rivers.to_crs(projected_crs)
    return float(projected.geometry.length.sum() / 1000.0)


def _calculate_strahler_order(
    flow_direction,
    river_mask,
    dirmap=DEFAULT_D8,
):
    """Calculate Strahler order for stream cells using D8 routing."""

    fdir = np.asarray(np.ma.filled(flow_direction, 0))
    stream = np.asarray(river_mask, dtype=bool)

    rows, cols = fdir.shape
    order = np.zeros((rows, cols), dtype=np.uint8)
    indegree = np.zeros((rows, cols), dtype=np.uint8)

    # D8 direction codes in the same order as DEFAULT_D8:
    # N, NE, E, SE, S, SW, W, NW.
    offsets = (
        (-1, 0),
        (-1, 1),
        (0, 1),
        (1, 1),
        (1, 0),
        (1, -1),
        (0, -1),
        (-1, -1),
    )

    direction_offsets = dict(zip(dirmap, offsets, strict=True))
    downstream = {}

    stream_rows, stream_cols = np.where(stream)

    for row, col in zip(stream_rows, stream_cols, strict=True):
        code = int(fdir[row, col])

        if code not in direction_offsets:
            continue

        dr, dc = direction_offsets[code]
        next_row = row + dr
        next_col = col + dc

        if (
            0 <= next_row < rows
            and 0 <= next_col < cols
            and stream[next_row, next_col]
        ):
            downstream[(row, col)] = (next_row, next_col)
            indegree[next_row, next_col] += 1

    queue = deque(
        (int(row), int(col))
        for row, col in zip(stream_rows, stream_cols, strict=True)
        if indegree[row, col] == 0
    )

    incoming_orders = {}

    while queue:
        cell = queue.popleft()
        row, col = cell

        tributary_orders = incoming_orders.get(cell, [])

        if not tributary_orders:
            current_order = 1
        else:
            maximum = max(tributary_orders)
            current_order = maximum + (
                tributary_orders.count(maximum) >= 2
            )

        order[row, col] = current_order

        next_cell = downstream.get(cell)

        if next_cell is not None:
            incoming_orders.setdefault(next_cell, []).append(
                current_order
            )
            indegree[next_cell] -= 1

            if indegree[next_cell] == 0:
                queue.append(next_cell)

    return order


def _assign_strahler_order(rivers, order_raster, transform):
    """Assign the maximum sampled Strahler order to each river segment."""

    orders = []

    for geometry in rivers.geometry:
        if geometry.geom_type == "LineString":
            coordinates = list(geometry.coords)
        elif geometry.geom_type == "MultiLineString":
            coordinates = [
                coordinate
                for part in geometry.geoms
                for coordinate in part.coords
            ]
        else:
            orders.append(1)
            continue

        sampled_orders = []

        for x_coord, y_coord in coordinates:
            row, col = rowcol(transform, x_coord, y_coord)

            if (
                0 <= row < order_raster.shape[0]
                and 0 <= col < order_raster.shape[1]
            ):
                value = int(order_raster[row, col])

                if value > 0:
                    sampled_orders.append(value)

        orders.append(max(sampled_orders, default=1))

    result = rivers.copy()
    result["strahler_order"] = orders
    return result


def _extract_river_network(
    grid,
    flow_direction,
    accumulation,
    catchment,
    dem_crs,
    target_length_km,
    threshold=DEFAULT_RIVER_THRESHOLD,
    dirmap=DEFAULT_D8,
):
    """
    Find the flow-accumulation threshold that produces a river
    network closest to the requested total length.
    """

    if target_length_km <= 0:
        raise ValueError("Target river-network length must be positive.")

    accumulation_array = np.asarray(
        np.ma.filled(accumulation, 0), dtype=float
    )
    catchment_array = np.asarray(catchment).astype(bool)

    values = accumulation_array[catchment_array]
    values = values[np.isfinite(values) & (values > 0)]

    if values.size == 0:
        raise ValueError(
            "No positive flow-accumulation cells in catchment."
        )

    maximum = float(values.max())
    minimum = max(1, int(values.min()))

    candidates = {
        int(threshold),
        minimum,
        max(1, int(maximum)),
    }

    if maximum > minimum:
        candidates.update(
            int(value)
            for value in np.geomspace(minimum, maximum, 24)
        )

    candidates = sorted(
        {
            value
            for value in candidates
            if minimum <= value <= maximum
        },
        reverse=True,
    )

    best_rivers = None
    best_threshold = None
    best_length = None
    best_difference = float("inf")
    last_error = None

    for candidate in candidates:
        river_mask = (
            (accumulation >= candidate)
            & catchment
        )

        try:
            river_geojson = grid.extract_river_network(
                flow_direction,
                mask=river_mask,
                dirmap=dirmap,
                routing="d8",
                algorithm="iterative",
            )

            features = river_geojson.get("features", [])

            if not features:
                continue

            rivers = gpd.GeoDataFrame.from_features(
                features, crs=dem_crs
            )

            rivers = rivers[
                rivers.geometry.notna()
                & ~rivers.geometry.is_empty
            ].copy()

            rivers = rivers[
                rivers.geometry.geom_type.isin(
                    ["LineString", "MultiLineString"]
                )
            ].copy()

            if rivers.empty:
                continue

            length = _river_length_km(rivers)
            difference = abs(length - target_length_km)

            if difference < best_difference:
                best_rivers = rivers
                best_threshold = candidate
                best_length = length
                best_difference = difference

            if length >= target_length_km:
                break  # lower thresholds only add more streams

        except Exception as exc:
            last_error = exc

    if best_rivers is None:
        if last_error:
            raise RuntimeError(
                f"River extraction failed: {last_error}"
            ) from last_error

        raise ValueError(
            "No river network could be extracted from this catchment."
        )

    best_rivers = best_rivers.reset_index(drop=True)
    best_rivers["segment_id"] = range(1, len(best_rivers) + 1)

    return best_rivers, int(best_threshold), float(best_length)


def delineate_catchment(
    dem_path,
    latitude,
    longitude,
    output_path,
    dirmap=DEFAULT_D8,
    river_threshold=DEFAULT_RIVER_THRESHOLD,
    target_length_km=50.0,
):
    """Delineate a catchment and extract its river network."""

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

    if output_path.suffix.lower() not in (".shp", ".gpkg"):
        raise ValueError("Output must be .shp or .gpkg.")

    if target_length_km <= 0:
        raise ValueError("Target river-network length must be positive.")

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
                "EPSG:4326", dem_crs, always_xy=True
            )
            outlet_x, outlet_y = transformer.transform(
                longitude, latitude
            )

            if not (
                bounds.left <= outlet_x <= bounds.right
                and bounds.bottom <= outlet_y <= bounds.top
            ):
                raise ValueError(
                    "Outlet point is outside DEM coverage."
                )

            row, col = rasterio.transform.rowcol(
                transform, outlet_x, outlet_y
            )

            dem = src.read(1, masked=True)

            if np.ma.getmaskarray(dem)[row, col]:  # DEMs without NoData have no mask array
                raise ValueError(
                    "Outlet falls on a NoData pixel. Select another point."
                )

        grid = Grid.from_raster(str(dem_path))
        dem_grid = grid.read_raster(str(dem_path))

        pit_filled = grid.fill_pits(dem_grid)
        flooded = grid.fill_depressions(pit_filled)
        conditioned = grid.resolve_flats(flooded)

        flow_direction = grid.flowdir(
            conditioned, dirmap=dirmap
        )
        accumulation = grid.accumulation(
            flow_direction, dirmap=dirmap
        )

        snapped = _snap_outlet(
            accumulation,
            transform,
            dem_crs,
            latitude,
            longitude,
            row,
            col,
        )

        catchment = grid.catchment(
            x=snapped["col"],  # by index: rounding the coordinates can pick the cell next to the river
            y=snapped["row"],
            fdir=flow_direction,
            dirmap=dirmap,
            xytype="index",
        )

        catchment_array = np.asarray(catchment).astype(bool)

        if not np.any(catchment_array):
            raise ValueError("No catchment was delineated.")

        cell = abs(transform.a * transform.e)
        if dem_crs.is_geographic:
            cell *= 111_320**2 * np.cos(np.radians(latitude))
        drained_km2 = catchment_array.sum() * cell / 1e6
        if drained_km2 < MIN_CATCHMENT_KM2:
            raise ValueError(
                f"Only {drained_km2:.2f} km² drain to this point, so it is not on a river. "
                "Click closer to the channel or type the coordinates of the outlet."
            )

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
        ).dissolve().reset_index(drop=True)

        area_crs = boundary.estimate_utm_crs()

        if area_crs is None:
            raise ValueError(
                "Could not determine catchment area CRS."
            )

        area_km2 = float(
            boundary.to_crs(area_crs).geometry.area.sum()
            / 1_000_000
        )

        rivers, effective_threshold, actual_length_km = (
            _extract_river_network(
                grid=grid,
                flow_direction=flow_direction,
                accumulation=accumulation,
                catchment=catchment,
                dem_crs=dem_crs,
                target_length_km=float(target_length_km),
                threshold=river_threshold,
                dirmap=dirmap,
            )
        )

        # Calculate Strahler order for the extracted stream network.
        accumulation_array = np.asarray(
            np.ma.filled(accumulation, 0),
            dtype=float,
        )
        river_mask = (
            (accumulation_array >= effective_threshold)
            & catchment_array
        )

        order_raster = _calculate_strahler_order(
            flow_direction,
            river_mask,
            dirmap=dirmap,
        )

        rivers = _assign_strahler_order(
            rivers,
            order_raster,
            transform,
        )

        maximum_strahler_order = (
            int(rivers["strahler_order"].max())
            if not rivers.empty
            else 0
        )

        output_path.parent.mkdir(parents=True, exist_ok=True)

        boundary_gpkg, boundary_shp = _save_vector_pair(
            boundary, output_path, "catchment_boundary"
        )

        river_output_path = output_path.with_name(
            "river_network.gpkg"
        )

        river_gpkg, river_shp = _save_vector_pair(
            rivers, river_output_path, "river_network"
        )

        flow_direction_path = output_path.with_name(
            f"{output_path.stem}_flow_direction.tif"
        )
        flow_accumulation_path = output_path.with_name(
            f"{output_path.stem}_flow_accumulation.tif"
        )

        saved_flow_direction = _save_raster(
            flow_direction,
            dem_path,
            flow_direction_path,
            "uint8",
            0,
        )

        saved_flow_accumulation = _save_raster(
            accumulation,
            dem_path,
            flow_accumulation_path,
            "float32",
            -9999.0,
        )

        return {
            "output_path": (
                boundary_gpkg
                if output_path.suffix.lower() == ".gpkg"
                else boundary_shp
            ),
            "boundary_gpkg_path": boundary_gpkg,
            "boundary_shp_path": boundary_shp,
            "river_gpkg_path": river_gpkg,
            "river_shp_path": river_shp,
            "flow_direction_path": saved_flow_direction,
            "flow_accumulation_path": saved_flow_accumulation,
            "area_km2": area_km2,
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
            "river_features": int(len(rivers)),
            "river_threshold_cells": effective_threshold,
            "target_river_length_km": float(target_length_km),
            "actual_river_length_km": actual_length_km,
            "maximum_strahler_order": maximum_strahler_order,
        }

    except (ValueError, FileNotFoundError):
        raise
    except Exception as exc:
        raise RuntimeError(
            f"Catchment delineation failed: {exc}"
        ) from exc
