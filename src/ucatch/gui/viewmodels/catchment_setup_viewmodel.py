
"""ViewModel for Catchment Setup."""

from pathlib import Path

from PySide6.QtCore import QObject, Signal

from ucatch.core.exceptions import GISUnavailableError
from ucatch.gis.io_raster import validate_dem
from ucatch.gis.io_vector import validate_boundary
from ucatch.project.project_file import (
    create_project,
    load_project,
    save_project,
)


class CatchmentSetupViewModel(QObject):
    status_changed = Signal(str, str)
    project_loaded = Signal(dict)

    def __init__(self):
        super().__init__()
        self.project = None

    def create_project(self, name, area=None):
        try:
            if not name or not name.strip():
                raise ValueError("Enter a project name.")

            if area in ("", None):
                area = None
            else:
                area = float(area)
                if area <= 0:
                    raise ValueError(
                        "Catchment area must be greater than zero."
                    )

            self.project = create_project(name, area)
            self.status_changed.emit(
                "success", "Project created successfully."
            )
            return True

        except Exception as exc:
            self.status_changed.emit("error", str(exc))
            return False

    def save(self, file_path):
        try:
            if self.project is None:
                raise ValueError("Create or open a project first.")

            save_project(self.project, file_path)
            self.status_changed.emit(
                "success", f"Project saved: {file_path}"
            )
            return True

        except Exception as exc:
            self.status_changed.emit("error", str(exc))
            return False

    def open(self, file_path):
        try:
            self.project = load_project(file_path)
            self.project_loaded.emit(self.project)
            self.status_changed.emit(
                "success", "Project opened successfully."
            )
            return True

        except Exception as exc:
            self.status_changed.emit("error", str(exc))
            return False

    def _clear_derived_outputs(self):
        output_keys = (
            "boundary",
            "boundary_gpkg",
            "boundary_shp",
            "river_network",
            "river_network_gpkg",
            "river_network_shp",
            "flow_direction",
            "flow_accumulation",
        )

        for key in output_keys:
            self.project["inputs"][key] = None

        metadata = self.project.setdefault("spatial_metadata", {})

        for key in (
            "boundary",
            "river_network",
            "flow_direction",
            "flow_accumulation",
        ):
            metadata.pop(key, None)

        self.project.setdefault("catchment", {})
        catchment = self.project["catchment"]
        catchment["area_km2"] = None

        for key in (
            "target_river_length_km",
            "actual_river_length_km",
            "maximum_strahler_order",
            "mean_elev_m",
            "mean_slope_pct",
            "outlet_latitude",
        ):
            catchment.pop(key, None)

    def validate_and_set_dem(self, file_path):
        try:
            if self.project is None:
                raise ValueError("Create or open a project first.")

            information = validate_dem(file_path)

            self.project["inputs"]["dem"] = information["path"]
            self.project.setdefault("spatial_metadata", {})
            self.project["spatial_metadata"]["dem"] = information

            self._clear_derived_outputs()

            self.status_changed.emit(
                "success",
                f"DEM validated successfully: {information['filename']}",
            )
            return information

        except Exception as exc:
            self.status_changed.emit("error", str(exc))
            return None

    def validate_and_set_boundary(self, file_path):
        try:
            if self.project is None:
                raise ValueError("Create or open a project first.")

            information = validate_boundary(file_path)
            terrain = {}
            if dem_path := self.project["inputs"].get("dem"):
                from ucatch.gis.terrain import terrain_summary

                terrain = terrain_summary(dem_path, file_path)

            self.project["inputs"]["boundary"] = information["path"]
            self.project.setdefault("spatial_metadata", {})
            self.project["spatial_metadata"]["boundary"] = information

            self.project.setdefault("catchment", {})
            self.project["catchment"]["area_km2"] = float(
                information["area_km2"]
            )
            for key in ("mean_elev_m", "mean_slope_pct", "outlet_latitude"):
                self.project["catchment"].pop(key, None)  # they belong to the previous outline
            self.project["catchment"].update(terrain)

            self.status_changed.emit(
                "success",
                f"Catchment boundary validated: {information['filename']}",
            )
            return information

        except Exception as exc:
            self.status_changed.emit("error", str(exc))
            return None

    def delineate(
        self,
        latitude,
        longitude,
        output_path,
        target_length_km=50.0,
    ):
        try:
            if self.project is None:
                raise ValueError("Create or open a project first.")

            dem_path = self.project["inputs"].get("dem")

            if not dem_path:
                raise ValueError("Upload and validate a DEM first.")

            target_length_km = float(target_length_km)

            if target_length_km <= 0:
                raise ValueError(
                    "Target river network length must be greater than zero."
                )

            try:  # the app has to open without the GIS packages
                from ucatch.gis.delineation import delineate_catchment
                from ucatch.gis.terrain import terrain_summary
            except ImportError as exc:
                raise GISUnavailableError(
                    'Delineation needs the GIS packages: pip install -e ".[gis]"'
                ) from exc

            information = delineate_catchment(
                dem_path=dem_path,
                latitude=float(latitude),
                longitude=float(longitude),
                output_path=output_path,
                target_length_km=target_length_km,
            )

            boundary_info = validate_boundary(
                information["boundary_gpkg_path"]
            )

            inputs = self.project["inputs"]

            inputs["boundary"] = information["boundary_gpkg_path"]
            inputs["boundary_gpkg"] = information["boundary_gpkg_path"]
            inputs["boundary_shp"] = information["boundary_shp_path"]

            inputs["river_network"] = information["river_gpkg_path"]
            inputs["river_network_gpkg"] = information["river_gpkg_path"]
            inputs["river_network_shp"] = information["river_shp_path"]

            inputs["flow_direction"] = information[
                "flow_direction_path"
            ]
            inputs["flow_accumulation"] = information[
                "flow_accumulation_path"
            ]

            metadata = self.project.setdefault("spatial_metadata", {})

            metadata["boundary"] = boundary_info

            maximum_strahler_order = information[
                "maximum_strahler_order"
            ]

            metadata["river_network"] = {
                "gpkg_path": information["river_gpkg_path"],
                "shp_path": information["river_shp_path"],
                "feature_count": information["river_features"],
                "threshold_cells": information["river_threshold_cells"],
                "target_length_km": information["target_river_length_km"],
                "actual_length_km": information["actual_river_length_km"],
                "maximum_strahler_order": maximum_strahler_order,
            }

            metadata["flow_direction"] = {
                "path": information["flow_direction_path"]
            }

            metadata["flow_accumulation"] = {
                "path": information["flow_accumulation_path"]
            }

            self.project.setdefault("catchment", {})

            area_km2 = float(boundary_info["area_km2"])
            catchment = self.project["catchment"]

            catchment["area_km2"] = area_km2
            catchment["target_river_length_km"] = (
                information["target_river_length_km"]
            )
            catchment["actual_river_length_km"] = (
                information["actual_river_length_km"]
            )
            catchment["maximum_strahler_order"] = (
                maximum_strahler_order
            )
            catchment["outlet_latitude"] = information[
                "snapped_outlet_latitude"
            ]
            catchment.update(
                terrain_summary(dem_path, inputs["boundary"])
            )

            self.status_changed.emit(
                "success",
                (
                    f"Catchment delineated: {area_km2:.2f} km². "
                    f"River network: "
                    f"{information['actual_river_length_km']:.2f} km. "
                    f"Maximum Strahler order: {maximum_strahler_order}."
                ),
            )

            return information

        except Exception as exc:
            self.status_changed.emit("error", str(exc))
            return None

    def set_input_file(self, input_type, file_path):
        if self.project is None:
            self.status_changed.emit(
                "error", "Create or open a project first."
            )
            return

        allowed_types = (
            "dem",
            "boundary",
            "boundary_gpkg",
            "boundary_shp",
            "river_network",
            "river_network_gpkg",
            "river_network_shp",
            "flow_direction",
            "flow_accumulation",
        )

        if input_type not in allowed_types:
            raise ValueError("Unsupported input type.")

        self.project["inputs"][input_type] = str(Path(file_path))
