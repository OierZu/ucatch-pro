"""Common frame of the module pages: heading, body and a status line."""

from __future__ import annotations

import pandas as pd
from PySide6.QtCore import Qt
from PySide6.QtGui import QShowEvent
from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QTableView,
    QVBoxLayout,
    QWidget,
)

from ucatch.gui.widgets.table_models import DataFrameModel

STATUS_COLOURS = {"error": "#B00020", "success": "#16823B", "info": "#17365D"}


class ModulePage(QWidget):
    """Subclasses fill `self.body` and override `load`, called every time the page is opened."""

    def __init__(self, title: str) -> None:
        super().__init__()
        heading = QLabel(title)
        heading.setStyleSheet("background-color: #B8D5F5; color: #17365D; font-size: 19pt; "
                              "font-weight: bold; padding: 12px;")
        self.body = QVBoxLayout()
        self.body.setContentsMargins(10, 6, 10, 0)
        self.status = QLabel()
        self.status.setWordWrap(True)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)
        layout.addWidget(heading)
        layout.addLayout(self.body, stretch=1)
        layout.addWidget(self.status)

    def load(self) -> None:
        """Nothing to load by default."""

    def showEvent(self, event: QShowEvent) -> None:  # noqa: N802 (API Qt)
        super().showEvent(event)
        self.load()

    def show_message(self, level: str, text: str) -> None:
        self.status.setStyleSheet(f"color: {STATUS_COLOURS[level]}; padding: 8px; font-weight: bold;")
        self.status.setText(text)


def data_table(height: int | None = None) -> QTableView:
    table = QTableView()
    table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
    table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
    if height:
        table.setFixedHeight(height)
    return table


def fill_table(table: QTableView, data: pd.DataFrame) -> None:
    table.setModel(DataFrameModel(data))


def fill_catchments(combo: QComboBox, names: dict[str, str]) -> None:
    """Fill once. The caller decides which catchment to show first."""
    combo.blockSignals(True)
    combo.clear()
    for cid, name in sorted(names.items(), key=lambda item: item[1]):
        combo.addItem(f"{name.title()} ({cid.split('_')[-1]})", cid)
    combo.blockSignals(False)


def labelled(*pairs: tuple[str, QWidget]) -> QHBoxLayout:
    row = QHBoxLayout()
    for text, widget in pairs:
        if text:
            row.addWidget(QLabel(text), alignment=Qt.AlignmentFlag.AlignVCenter)
        row.addWidget(widget)
    row.addStretch()
    return row
