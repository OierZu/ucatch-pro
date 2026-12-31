"""Checks elevation and slope on a plane, where both are known."""

import numpy as np
import pytest

rasterio = pytest.importorskip("rasterio")
gpd = pytest.importorskip("geopandas")

from rasterio.transform import from_origin  # noqa: E402
from shapely.geometry import box  # noqa: E402

pytestmark = pytest.mark.gis


@pytest.fixture
def plane(tmp_path):
    """A plane that drops 10 m every 100 m towards the south, from 1000 m."""
    row = np.mgrid[0:200, 0:200][0]
    with rasterio.open(tmp_path / "dem.tif", "w", driver="GTiff", count=1, dtype="float32", height=200,
                       width=200, crs="EPSG:25830", transform=from_origin(500000, 4600000, 30, 30)) as dst:
        dst.write((1000 - 0.1 * 30 * (row + 0.5)).astype("float32"), 1)
    return tmp_path / "dem.tif"


def write_box(path, *bounds):
    gpd.GeoDataFrame(geometry=[box(*bounds)], crs="EPSG:25830").to_file(path, driver="GPKG")
    return path


def test_elevation_and_slope_of_a_plane(plane, tmp_path):
    from ucatch.gis.terrain import terrain_summary

    inside = write_box(tmp_path / "in.gpkg", 501200, 4596400, 503600, 4598800)  # centred 2400 m from the top
    summary = terrain_summary(plane, inside)
    assert summary["mean_elev_m"] == pytest.approx(760, abs=2)
    assert summary["mean_slope_pct"] == pytest.approx(10, abs=0.1)


def test_boundary_outside_the_dem(plane, tmp_path):
    from ucatch.gis.terrain import terrain_summary

    with pytest.raises(ValueError, match="no elevation data"):
        terrain_summary(plane, write_box(tmp_path / "out.gpkg", 600000, 4500000, 601000, 4501000))
