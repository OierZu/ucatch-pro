from pathlib import Path
from typing import Any

from PySide6.QtCore import QObject, Signal

from ucatch.services.gis_service import GISService


class GISWorkspaceViewModel(QObject):
    """Manages GIS data inspection and catchment descriptors."""

    status_changed = Signal(str, str)
    layer_changed = Signal(str, object)
    descriptors_changed = Signal(object)
    project_data_changed = Signal(object)

    def __init__(
        self,
        gis_service: GISService | None = None,
        app_context: Any = None,
        parent: QObject | None = None,
    ):
        super().__init__(parent)

        self.gis_service = gis_service or GISService()
        self.app_context = app_context

        self.layers: dict[str, dict[str, Any]] = {
            "dem": {},
            "boundary": {},
            "river_network": {},
            "landcover": {},
            "soil": {},
        }

        self.descriptors: dict[str, Any] = {}

    def _validate_path(self, file_path: str) -> bool:
        if not file_path:
            self.status_changed.emit("warning", "No file selected.")
            return False

        if not Path(file_path).is_file():
            self.status_changed.emit(
                "error",
                f"File does not exist: {file_path}",
            )
            return False

        return True

    def _register_layer(
        self,
        layer_type: str,
        file_path: str,
        information: dict[str, Any],
    ) -> None:
        self.layers[layer_type] = {
            "path": str(file_path),
            "information": information,
        }

        self.layer_changed.emit(layer_type, self.layers[layer_type])

    def load_dem(self, file_path: str) -> bool:
        if not self._validate_path(file_path):
            return False

        try:
            information = self.gis_service.inspect_dem(file_path)

            self._register_layer("dem", file_path, information)

            self.status_changed.emit(
                "success",
                "DEM loaded successfully.",
            )
            return True

        except Exception as exc:
            self.status_changed.emit(
                "error",
                f"Could not load DEM: {exc}",
            )
            return False

    def load_boundary(self, file_path: str) -> bool:
        if not self._validate_path(file_path):
            return False

        try:
            information = self.gis_service.inspect_boundary(file_path)

            self._register_layer(
                "boundary",
                file_path,
                information,
            )

            self.status_changed.emit(
                "success",
                "Catchment boundary loaded successfully.",
            )
            return True

        except Exception as exc:
            self.status_changed.emit(
                "error",
                f"Could not load boundary: {exc}",
            )
            return False

    def load_river_network(self, file_path: str) -> bool:
        if not self._validate_path(file_path):
            return False

        try:
            information = self.gis_service.inspect_river_network(
                file_path
            )

            self._register_layer(
                "river_network",
                file_path,
                information,
            )

            self.status_changed.emit(
                "success",
                "River network loaded successfully.",
            )
            return True

        except Exception as exc:
            self.status_changed.emit(
                "error",
                f"Could not load river network: {exc}",
            )
            return False

    def load_landcover(self, file_path: str) -> bool:
        if not self._validate_path(file_path):
            return False

        try:
            information = self.gis_service.inspect_dem(file_path)

            self._register_layer(
                "landcover",
                file_path,
                information,
            )

            self.status_changed.emit(
                "success",
                "Land-cover raster loaded successfully.",
            )
            return True

        except Exception as exc:
            self.status_changed.emit(
                "error",
                f"Could not load land-cover raster: {exc}",
            )
            return False

    def load_soil(self, file_path: str) -> bool:
        if not self._validate_path(file_path):
            return False

        try:
            information = self.gis_service.inspect_dem(file_path)

            self._register_layer(
                "soil",
                file_path,
                information,
            )

            self.status_changed.emit(
                "success",
                "Soil raster loaded successfully.",
            )
            return True

        except Exception as exc:
            self.status_changed.emit(
                "error",
                f"Could not load soil raster: {exc}",
            )
            return False

    def remove_layer(self, layer_type: str) -> None:
        if layer_type not in self.layers:
            self.status_changed.emit(
                "warning",
                f"Unknown layer: {layer_type}",
            )
            return

        self.layers[layer_type] = {}
        self.layer_changed.emit(layer_type, None)

        self.status_changed.emit(
            "info",
            f"{layer_type.replace('_', ' ').title()} removed.",
        )

    def calculate_descriptors(self) -> dict[str, Any] | None:
        dem_path = self.layers["dem"].get("path")
        boundary_path = self.layers["boundary"].get("path")
        landcover_path = self.layers["landcover"].get("path")
        soil_path = self.layers["soil"].get("path")

        if not dem_path:
            self.status_changed.emit(
                "warning",
                "Load a DEM before calculating catchment descriptors.",
            )
            return None

        try:
            self.descriptors = self.gis_service.calculate_descriptors(
                dem_path=dem_path,
                boundary_path=boundary_path,
                landcover_path=landcover_path,
                soil_path=soil_path,
            )

            self.descriptors_changed.emit(self.descriptors)

            if (
                self.app_context is not None
                and hasattr(
                    self.app_context,
                    "set_catchment_descriptors",
                )
            ):
                self.app_context.set_catchment_descriptors(
                    self.descriptors
                )

            self.status_changed.emit(
                "success",
                "Catchment descriptors calculated successfully.",
            )

            return self.descriptors

        except Exception as exc:
            self.status_changed.emit(
                "error",
                f"Descriptor calculation failed: {exc}",
            )
            return None

    def get_layer(self, layer_type: str) -> dict[str, Any] | None:
        if layer_type not in self.layers:
            return None

        return self.layers[layer_type].copy()

    def get_descriptors(self) -> dict[str, Any]:
        return self.descriptors.copy()

    def clear_workspace(self) -> None:
        for layer_type in self.layers:
            self.layers[layer_type] = {}
            self.layer_changed.emit(layer_type, None)

        self.descriptors = {}
        self.descriptors_changed.emit({})

        self.status_changed.emit(
            "info",
            "GIS workspace cleared.",
        )