from pathlib import Path

from ucatch.services import setup_check
from ucatch.services.setup_check import check_files, compare
from ucatch.services.simulation_service import DEFAULT_EXPERIMENT

ROOT = Path(__file__).resolve().parents[3]


def by_name(checks):
    return {check.name: check for check in checks}


def test_empty_folder_says_what_is_missing(tmp_path):
    checks = by_name(check_files(tmp_path))
    assert not checks["Published results"].ok
    assert "exp03_tuned_metrics.csv" in checks["Published results"].detail
    assert "docs/DATA.md" in checks["Catchment outlines"].detail
    assert "build_dataset.py" in checks["Dataset"].detail


def test_fresh_clone_without_the_dataset_says_how_to_build_it(tmp_path):
    for name in (DEFAULT_EXPERIMENT, "config/default.yaml"):
        copy = tmp_path / name
        copy.parent.mkdir(parents=True)
        copy.write_bytes((ROOT / name).read_bytes())
    dataset = by_name(check_files(tmp_path))["Dataset"]
    assert not dataset.ok
    assert "build_dataset.py" in dataset.detail


def fail_to_import(error):
    def import_module(name):
        raise error
    return import_module


def test_missing_package_says_how_to_install_it(tmp_path, monkeypatch):
    monkeypatch.setattr(setup_check, "import_module", fail_to_import(ModuleNotFoundError("geopandas")))
    maps = by_name(check_files(tmp_path))["geopandas"]
    assert not maps.ok
    assert 'pip install -e ".[gis]"' in maps.detail


def test_package_that_does_not_load_is_not_ready(tmp_path, monkeypatch):
    monkeypatch.setattr(setup_check, "import_module", fail_to_import(ImportError("DLL load failed")))
    qt = by_name(check_files(tmp_path))["PySide6"]
    assert not qt.ok
    assert "DLL load failed" in qt.detail


def test_simulation_has_to_match_the_published_score():
    assert compare("random_forest", 0.771, 0.767).ok
    failed = compare("random_forest", 0.60, 0.767)
    assert not failed.ok
    assert failed.detail == "KGE 0.600, published 0.767"
