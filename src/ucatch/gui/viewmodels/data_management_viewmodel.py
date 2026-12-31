"""Data Management ViewModel: the training dataset and the check of the user's own files."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
from PySide6.QtCore import Signal

from ucatch.gui.viewmodels.module_viewmodel import ModuleViewModel
from ucatch.reporting import plots

COLUMNS = {"name": "Name", "area_km2": "Area (km²)", "rain_mm_year": "Rain (mm/year)",
           "flow_mm_year": "Flow (mm/year)", "runoff_ratio": "Runoff ratio",
           "missing_train_pct": "Missing, training (%)", "missing_test_pct": "Missing, test (%)"}
DECIMALS = {"area_km2": 0, "rain_mm_year": 0, "flow_mm_year": 0, "runoff_ratio": 2,
            "missing_train_pct": 1, "missing_test_pct": 1}


class DataManagementViewModel(ModuleViewModel):
    file_checked = Signal(object)   # pd.DataFrame, one row per column of the file

    def _load(self) -> None:
        table = self.workspace.overview[list(COLUMNS)].copy()
        self._ids = list(table.index)
        for column, decimals in DECIMALS.items():
            table[column] = table[column].map(f"{{:.{decimals}f}}".format)
        table["name"] = table["name"].str.title()
        table.index = [cid.split("_")[-1] for cid in table.index]
        self.table_changed.emit(table.rename(columns=COLUMNS))
        self.message.emit("info", f"{len(table)} gauged catchments. Select one to see its record.")
        self.select_row(0)

    def select_row(self, row: int) -> None:
        with self.reported():
            c = self.workspace.simulation.catchments[self._ids[row]]
            self.figure_changed.emit(plots.hydrograph(
                c.observed_q_mm, {}, f"{c.name.title()}: observed record", c.forcing["precip_mm"]))

    def check_file(self, path: str, latitude: float) -> None:
        name = Path(path).name
        self.file_checked.emit(pd.DataFrame())
        try:
            report = self.workspace.check_file(Path(path), latitude)
        except Exception as exc:  # noqa: BLE001 - any unreadable file ends up as a message
            self.message.emit("error", f"{name} cannot be used. {exc}")
            return
        self.file_checked.emit(report.rename(columns={"missing_pct": "Missing (%)", "min": "Minimum",
                                                      "mean": "Mean", "max": "Maximum"}))
        self.message.emit("success", f"{name} is ready for Simulation & Results.")
