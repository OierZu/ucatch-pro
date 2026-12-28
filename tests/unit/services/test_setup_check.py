from ucatch.services import setup_check
from ucatch.services.setup_check import check_files


def by_name(checks):
    return {check.name: check for check in checks}


def test_empty_folder_says_what_is_missing(tmp_path):
    checks = by_name(check_files(tmp_path))
    assert not checks["Published results"].ok
    assert "exp03_tuned_metrics.csv" in checks["Published results"].detail
    assert "docs/DATA.md" in checks["Catchment outlines"].detail
    assert "build_dataset.py" in checks["Dataset"].detail


def test_missing_package_says_how_to_install_it(tmp_path, monkeypatch):
    monkeypatch.setattr(setup_check, "find_spec", lambda name: None)
    maps = by_name(check_files(tmp_path))["geopandas"]
    assert not maps.ok
    assert 'pip install -e ".[gis]"' in maps.detail
