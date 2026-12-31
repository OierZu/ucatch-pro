"""Minimal QAbstractTableModel to display DataFrames."""

from __future__ import annotations

from typing import Any

import pandas as pd
from PySide6.QtCore import QAbstractTableModel, QModelIndex, Qt


class DataFrameModel(QAbstractTableModel):
    def __init__(self, df: pd.DataFrame) -> None:
        super().__init__()
        self._df = df

    def rowCount(self, parent: QModelIndex | None = None) -> int:  # noqa: N802 (API Qt)
        return len(self._df)

    def columnCount(self, parent: QModelIndex | None = None) -> int:  # noqa: N802
        return self._df.shape[1]

    def data(self, index: QModelIndex, role: int = Qt.DisplayRole) -> Any:
        if role == Qt.DisplayRole:
            value = self._df.iat[index.row(), index.column()]
            if isinstance(value, float):
                return "" if value != value else f"{value:.3f}"
            return str(value)
        return None

    def headerData(self, section: int, orientation: Qt.Orientation,  # noqa: N802
                   role: int = Qt.DisplayRole) -> Any:
        if role != Qt.DisplayRole:
            return None
        labels = self._df.columns if orientation == Qt.Horizontal else self._df.index
        return str(labels[section])
