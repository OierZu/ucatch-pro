"""Main window: sidebar with the 8 modules and a QStackedWidget."""

from __future__ import annotations

from PySide6.QtWidgets import QHBoxLayout, QListWidget, QMainWindow, QStackedWidget, QWidget

from ucatch.gui.viewmodels.results_viewmodel import ResultsViewModel
from ucatch.gui.views.placeholder_view import PlaceholderView
from ucatch.gui.views.results_view import ResultsView

MODULES = [
    "Dashboard", "Catchment Setup", "Data Management", "GIS Workspace",
    "Physical Modelling", "Machine Learning", "Regionalisation & Hybrid", "Simulation & Results",
]


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("U-CATCH PRO")
        self.resize(1280, 800)

        self._nav = QListWidget()
        self._nav.addItems(MODULES)
        self._nav.setFixedWidth(220)
        self._stack = QStackedWidget()

        # Each module: View(ViewModel). Replace placeholders as modules are implemented.
        for name in MODULES[:-1]:
            self._stack.addWidget(PlaceholderView(name))
        self._stack.addWidget(ResultsView(ResultsViewModel()))

        self._nav.currentRowChanged.connect(self._stack.setCurrentIndex)
        self._nav.setCurrentRow(0)

        central = QWidget()
        layout = QHBoxLayout(central)
        layout.addWidget(self._nav)
        layout.addWidget(self._stack, stretch=1)
        self.setCentralWidget(central)
