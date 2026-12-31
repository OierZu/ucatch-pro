"""Downloads the Copernicus 30 m elevation model around a CAMELS-ES catchment, for Catchment Setup.

Usage: python scripts/get_dem.py [camelses_2104]

It needs the shapefiles of CAMELS-ES (docs/DATA.md) and writes data/raw/dem/<catchment>.tif.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import geopandas as gpd
import rasterio
from rasterio.errors import RasterioIOError
from rasterio.merge import merge

SHAPES = Path("data/raw/camels_es")
OUTPUT = Path("data/raw/dem")
URL = "https://copernicus-dem-30m.s3.amazonaws.com/{0}/{0}.tif"
NODATA = -9999  # cells of the crop that no tile covers
MARGIN = 0.03  # degrees around the catchment, about 3 km


def tile_name(latitude: int, longitude: int) -> str:
    """Tiles are named after their south-west corner."""
    north = f"{'N' if latitude >= 0 else 'S'}{abs(latitude):02d}"
    east = f"{'E' if longitude >= 0 else 'W'}{abs(longitude):03d}"
    return f"Copernicus_DSM_COG_10_{north}_00_{east}_00_DEM"


def main(catchment_id: str) -> None:
    shapes = next(SHAPES.rglob("*basin_shapes.shp"), None)
    if shapes is None:
        sys.exit(f"No catchment outlines in {SHAPES}: see docs/DATA.md")
    outlines = gpd.read_file(shapes).set_index("gauge_id")
    if catchment_id not in outlines.index:
        sys.exit(f"{catchment_id} is not a CAMELS-ES catchment")
    west, south, east, north = outlines.loc[[catchment_id]].total_bounds
    bounds = (west - MARGIN, south - MARGIN, east + MARGIN, north + MARGIN)
    names = [tile_name(lat, lon) for lat in range(math.floor(bounds[1]), math.floor(bounds[3]) + 1)
             for lon in range(math.floor(bounds[0]), math.floor(bounds[2]) + 1)]
    try:
        tiles = [rasterio.open(URL.format(name)) for name in names]
        elevation, transform = merge(tiles, bounds=bounds, nodata=NODATA)
    except RasterioIOError as exc:
        sys.exit(f"Could not download the DEM: {exc}")
    OUTPUT.mkdir(parents=True, exist_ok=True)
    path = OUTPUT / f"{catchment_id}.tif"
    with rasterio.open(path, "w", driver="GTiff", count=1, dtype="float32", height=elevation.shape[1],
                       width=elevation.shape[2], crs="EPSG:4326", transform=transform,
                       nodata=NODATA, compress="deflate") as dst:
        dst.write(elevation[0], 1)
    print(f"{len(names)} tiles -> {path} ({path.stat().st_size / 1e6:.0f} MB)")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "camelses_2104")
