"""Dashboard: what is ready and a way into each module."""

from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QGridLayout, QGroupBox, QLabel, QPushButton

from ucatch.gui.viewmodels.dashboard_viewmodel import MODULE_SUMMARIES, DashboardViewModel
from ucatch.gui.widgets.module_page import ModulePage


class DashboardView(ModulePage):
    module_requested = Signal(str)

    def __init__(self, vm: DashboardViewModel) -> None:
        super().__init__("Dashboard")
        self._vm = vm
        status = QGroupBox("Status")
        self._grid = QGridLayout(status)
        self._grid.setColumnStretch(1, 1)
        self._rows: dict[str, QLabel] = {}

        modules = QGroupBox("Modules")
        grid = QGridLayout(modules)
        grid.setColumnStretch(1, 1)
        for row, (name, summary) in enumerate(MODULE_SUMMARIES.items()):
            button = QPushButton(name.replace("&", "&&"))
            button.clicked.connect(lambda _=False, name=name: self.module_requested.emit(name))
            text = QLabel(summary)
            text.setStyleSheet("font-weight: normal; color: #000000; padding-left: 8px;")
            grid.addWidget(button, row, 0)
            grid.addWidget(text, row, 1)

        self.body.addWidget(status)
        self.body.addWidget(modules)
        self.body.addStretch()
        vm.status_changed.connect(self._show_status)

    def load(self) -> None:
        self._vm.load()

    def _show_status(self, rows: list[tuple[str, str, bool]]) -> None:
        for i, (label, text, ready) in enumerate(rows):
            if label not in self._rows:
                self._rows[label] = QLabel()
                self._rows[label].setWordWrap(True)
                self._grid.addWidget(QLabel(label), i, 0)
                self._grid.addWidget(self._rows[label], i, 1)
            self._rows[label].setStyleSheet(
                f"font-weight: normal; padding-left: 8px; color: {'#0B5A1E' if ready else '#6B4300'};")
            self._rows[label].setText(f"{'✓' if ready else '○'}  {text}")
