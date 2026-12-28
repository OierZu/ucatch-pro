"""GIS Workspace ViewModel: which quantity colours the map and which catchment is highlighted."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import pandas as pd
from PySide6.QtCore import Signal

from ucatch.core.exceptions import UCatchError
from ucatch.gis.boundaries import read_boundaries
from ucatch.gui.viewmodels.module_viewmodel import ModuleViewModel
from ucatch.reporting import plots
from ucatch.services.workspace_service import WorkspaceService

LAYERS = {"kge": "KGE of the hybrid model (0 or less in white)", "area_km2": "Area (km²)",
          "mean_elev_m": "Mean elevation (m)",
          "mean_slope_pct": "Mean slope (%)", "cn_mean": "Curve number", "forest_frac": "Forest fraction",
          "aridity_index": "Aridity index", "rain_mm_year": "Rain (mm/year)",
          "flow_mm_year": "Flow (mm/year)", "runoff_ratio": "Runoff ratio"}


class GisWorkspaceViewModel(ModuleViewModel):
    layers_changed = Signal(object)   # {key: label}

    def __init__(self, workspace: WorkspaceService,
                 current_project: Callable[[], dict | None] = lambda: None) -> None:
        super().__init__(workspace)
        self._current_project = current_project
        self._layer, self._selected = "area_km2", None

    def load(self) -> None:
        super().load()
        if self._loaded:
            self._draw()  # the project may have a new boundary since the last visit

    def _load(self) -> None:
        self.workspace.boundaries  # noqa: B018 - fails here if the shapefile or geopandas is missing
        super()._load()
        self.layers_changed.emit(LAYERS)

    def show_layer(self, layer: str) -> None:
        self._layer = layer
        self._draw()

    def select(self, catchment_id: str) -> None:
        self._selected = catchment_id
        self._draw()

    def _draw(self) -> None:
        with self.reported():
            overview = self.workspace.overview
            # A few very negative KGE would take the whole colour scale.
            values = (self.workspace.skill().clip(lower=0) if self._layer == "kge"
                      else overview[self._layer])
            extra, note = self._project_boundary()
            self.figure_changed.emit(plots.catchment_map(
                self.workspace.boundaries, values, LAYERS[self._layer], self._selected, extra))
            if self._selected:
                row = overview.loc[self._selected]
                shown = {"KGE of the hybrid model": self.workspace.skill()[self._selected],
                         **{label: row[key] for key, label in LAYERS.items() if key != "kge"}}
                shown = {k: f"{v:.0f}" if abs(v) >= 100 else f"{v:.2f}" for k, v in shown.items()}
                self.table_changed.emit(pd.DataFrame({"Value": shown}))
            self.message.emit("info", note)

    def _project_boundary(self) -> tuple[object, str]:
        project = self._current_project()
        path = project["inputs"].get("boundary") if project else None
        if not path:
            return None, "Grey catchments belong to CAMELS-ES but are not part of the training data."
        try:
            return read_boundaries(Path(path)), "The dashed line is the boundary of the open project."
        except UCatchError as exc:
            return None, f"The project boundary could not be drawn. {exc}"
