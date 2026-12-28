"""Regionalisation & Hybrid ViewModel: donors of a catchment treated as ungauged."""

from __future__ import annotations

from ucatch.gui.viewmodels.module_viewmodel import ModuleViewModel
from ucatch.reporting import plots
from ucatch.services.workspace_service import BEST_MODEL

CHARTS = {"weights": "Donor weights", "map": "Donors on the map", "distance": "Skill against distance"}
COLUMNS = {"name": "Donor", "distance": "Distance", "weight": "Weight (%)", "area_km2": "Area (km²)",
           "mean_elev_m": "Elevation (m)", "mean_slope_pct": "Slope (%)", "forest_frac": "Forest",
           "aridity_index": "Aridity"}
DECIMALS = {"distance": 2, "weight": 0, "area_km2": 0, "mean_elev_m": 0, "mean_slope_pct": 1,
            "forest_frac": 2, "aridity_index": 2}
FLAGS = {"ok": "within the usual range", "warning": "unusual, treat the result with care",
         "unreliable": "outside the range of the training catchments"}


class RegionalisationViewModel(ModuleViewModel):
    _catchment: str | None = None
    _chart: str = "weights"

    def select(self, catchment_id: str) -> None:
        self._catchment = catchment_id
        with self.reported():
            table = self.workspace.donors(catchment_id)[list(COLUMNS)]
            table["weight"] *= 100
            for column, decimals in DECIMALS.items():
                table[column] = table[column].map(f"{{:.{decimals}f}}".format)
            table["name"] = table["name"].str.title()
            table.index = [cid.split("_")[-1] for cid in table.index]
            self.table_changed.emit(table.rename(columns=COLUMNS))
        self.show_chart(self._chart)

    def show_chart(self, chart: str) -> None:
        self._chart = chart
        if self._catchment is None:
            return
        with self.reported():
            donors = self.workspace.donors(self._catchment)
            if chart == "map":
                figure = plots.catchment_map(self.workspace.boundaries, 100 * donors["weight"],
                                             "Donor weight (%)", self._catchment)
            elif chart == "distance":
                figure = plots.skill_vs_distance(self.workspace.loco_results, BEST_MODEL)
            else:
                figure = plots.donor_weights(donors.assign(name=donors["name"].str.title()))
            self.figure_changed.emit(figure)
            flag, distance = self.workspace.distance_check(self._catchment)
            self.message.emit("info" if flag == "ok" else "error",
                              f"Distance to the training set {distance:.1f}: {FLAGS[flag]}. "
                              "The dryness alert needs a run in Simulation & Results.")
