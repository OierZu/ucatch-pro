"""Opens every module without the dataset: the app must explain what is missing, not crash."""

import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PySide6.QtWidgets", exc_type=ImportError)

from PySide6.QtWidgets import QApplication  # noqa: E402

from ucatch.gui import main_window  # noqa: E402


@pytest.fixture
def window(tmp_path, monkeypatch):
    app = QApplication.instance() or QApplication([])
    monkeypatch.setattr(main_window, "PROJECT_ROOT", tmp_path)
    window = main_window.MainWindow()
    window.show()
    yield window
    window.close()
    app.processEvents()


@pytest.mark.parametrize("name", ["Data Management", "GIS Workspace", "Physical Modelling",
                                  "Machine Learning", "Regionalisation & Hybrid"])
def test_module_without_data_shows_a_message(window, name):
    window._nav.setCurrentRow(main_window.MODULES.index(name))
    assert window._stack.currentWidget().status.text()


def test_dashboard_reports_what_is_missing_and_opens_modules(window):
    page = window._stack.currentWidget()
    assert page._rows["Project"].text().endswith("None open")
    assert page._rows["Training data"].text().startswith("○")
    page.module_requested.emit("Machine Learning")
    assert window._nav.currentRow() == main_window.MODULES.index("Machine Learning")
