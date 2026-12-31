"""Delineates a synthetic valley whose catchment is known beforehand."""

import os

import numpy as np
import pytest

rasterio = pytest.importorskip("rasterio")
pytest.importorskip("pysheds")
pytest.importorskip("geopandas")

from pyproj import Transformer  # noqa: E402
from rasterio.transform import from_origin  # noqa: E402

pytestmark = pytest.mark.gis
CELL = 30.0


@pytest.fixture
def valley(tmp_path):
    """A straight valley that drains south between two ridges, and a point of its river."""
    row, col = np.mgrid[0:120, 0:120]
    side = np.abs(col - 50)
    elevation = 500 + (120 - row) + 3.0 * np.minimum(side, 30) - 3.0 * np.maximum(side - 30, 0)
    path = tmp_path / "dem.tif"
    grid = {"height": 120, "width": 120, "transform": from_origin(500000, 4600000, CELL, CELL)}
    with rasterio.open(path, "w", driver="GTiff", count=1, dtype="float32", nodata=-9999, crs="EPSG:25830",
                       **grid) as dst:
        dst.write(elevation.astype("float32"), 1)
    to_degrees = Transformer.from_crs("EPSG:25830", "EPSG:4326", always_xy=True)
    longitude, latitude = to_degrees.transform(500000 + 50.5 * CELL, 4600000 - 100.5 * CELL)
    return path, latitude, longitude


def test_area_and_river_of_a_known_valley(valley, tmp_path):
    from ucatch.gis.delineation import delineate_catchment

    path, latitude, longitude = valley
    result = delineate_catchment(path, latitude, longitude, tmp_path / "out" / "b.gpkg", target_length_km=3)
    # 60 columns between the ridges; the outlet moves down the river by 100 m at most
    assert 100 * 60 <= result["area_km2"] * 1e6 / CELL**2 <= 105 * 62
    assert result["snap_distance_metres"] <= 100
    assert result["actual_river_length_km"] == pytest.approx(3, abs=0.3)
    assert result["maximum_strahler_order"] == 1


def test_a_point_away_from_the_river_is_rejected(valley, tmp_path):
    from ucatch.gis.delineation import delineate_catchment

    path, latitude, longitude = valley
    with pytest.raises(ValueError, match="not on a river"):
        delineate_catchment(path, latitude, longitude + 0.008, tmp_path / "out" / "b.gpkg")
    assert not (tmp_path / "out").exists()


def test_delineated_area_reaches_the_project(valley, tmp_path):
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    pytest.importorskip("PySide6.QtWidgets", exc_type=ImportError)
    from PySide6.QtWidgets import QApplication

    from ucatch.gui.viewmodels.catchment_setup_viewmodel import CatchmentSetupViewModel
    from ucatch.gui.views.catchment_setup_view import CatchmentSetupView

    app = QApplication.instance() or QApplication([])
    path, latitude, longitude = valley
    vm = CatchmentSetupViewModel()
    view = CatchmentSetupView(vm)
    view.name_input.setText("Valley")
    view.create_project()
    assert vm.validate_and_set_dem(path)
    assert vm.delineate(latitude, longitude, tmp_path / "b.gpkg", target_length_km=3), view.status.text()
    vm.save(tmp_path / "valley.ucp")
    vm.open(tmp_path / "valley.ucp")
    assert view.area_input.value() == pytest.approx(vm.project["catchment"]["area_km2"], abs=0.01)
    assert view.map_widget.layer_selector.count() == 4
    view.close()
    app.processEvents()


def test_loading_another_boundary_updates_the_terrain(valley, tmp_path):
    pytest.importorskip("PySide6.QtCore", exc_type=ImportError)
    import geopandas as gpd
    from shapely.geometry import box

    from ucatch.gui.viewmodels.catchment_setup_viewmodel import CatchmentSetupViewModel

    path, latitude, longitude = valley
    vm = CatchmentSetupViewModel()
    vm.create_project("Valley")
    vm.validate_and_set_dem(path)
    assert vm.delineate(latitude, longitude, tmp_path / "b.gpkg", target_length_km=3)
    before = vm.project["catchment"]["mean_elev_m"]
    south = gpd.GeoDataFrame(geometry=[box(500600, 4597000, 502400, 4597900)], crs="EPSG:25830")
    south.to_file(tmp_path / "south.gpkg", driver="GPKG")
    assert vm.validate_and_set_boundary(tmp_path / "south.gpkg")
    assert vm.project["catchment"]["mean_elev_m"] < before
    assert "outlet_latitude" not in vm.project["catchment"]
