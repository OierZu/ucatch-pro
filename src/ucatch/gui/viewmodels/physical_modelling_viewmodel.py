
from __future__ import annotations

from typing import Any

import pandas as pd
from PySide6.QtCore import QObject, Signal

from ucatch.services.simulation_service import SimulationService


class PhysicalModellingViewModel(QObject):
    """Controls physical rainfall-runoff modelling."""

    status_changed = Signal(str, str)
    simulation_completed = Signal(object)
    results_changed = Signal(object)
    parameters_changed = Signal(dict)

    def __init__(
        self,
        app_context: Any,
        simulation_service: SimulationService | None = None,
        parent: QObject | None = None,
    ) -> None:
        super().__init__(parent)

        self.app_context = app_context
        self.simulation_service = (
            simulation_service or SimulationService()
        )

        self.parameters = {
            "method": "scs_cn",
            "curve_number": 71.5,
            "ia_ratio": 0.2,
            "dynamic_amc": True,
            "routing_k_days": 2.5,
            "initial_flow_mm": 0.0,
        }

        self.results: pd.DataFrame | None = None
        self.summary: dict = {}

    def set_parameter(self, name: str, value: Any) -> bool:
        """Update a physical model parameter."""
        if name not in self.parameters:
            self.status_changed.emit(
                "error", f"Unknown parameter: {name}"
            )
            return False

        self.parameters[name] = value
        self.parameters_changed.emit(self.parameters.copy())
        return True

    def set_parameters(self, parameters: dict) -> bool:
        """Update multiple physical model parameters."""
        unknown = set(parameters) - set(self.parameters)

        if unknown:
            self.status_changed.emit(
                "error",
                f"Unknown parameters: {', '.join(sorted(unknown))}",
            )
            return False

        self.parameters.update(parameters)
        self.parameters_changed.emit(self.parameters.copy())
        return True

    def get_available_datasets(self) -> dict:
        """Return imported datasets from the shared application context."""
        return {
            name: dataset
            for name, dataset in self.app_context.datasets.items()
            if dataset is not None
        }

    def run_simulation(
        self,
        rainfall: pd.Series | None = None,
        catchment_area_km2: float | None = None,
        curve_number: float | None = None,
        **kwargs: Any,
    ) -> pd.DataFrame | None:
        """Run the SCS-CN rainfall-runoff simulation."""
        try:
            if rainfall is None:
                rainfall = self.app_context.get_dataset("rainfall")

            if rainfall is None:
                raise ValueError(
                    "Import rainfall data before running the simulation."
                )

            if not isinstance(rainfall, pd.Series):
                raise TypeError(
                    "Rainfall must be a pandas Series with a date index."
                )

            if catchment_area_km2 is None:
                project = self.app_context.project or {}
                catchment_area_km2 = (
                    project.get("catchment", {}).get("area_km2")
                )

            if catchment_area_km2 is None or catchment_area_km2 <= 0:
                raise ValueError(
                    "A valid catchment area is required."
                )

            parameters = self.parameters.copy()
            parameters.update(kwargs)

            selected_cn = (
                curve_number
                if curve_number is not None
                else parameters["curve_number"]
            )

            output = self.simulation_service.simulate(
                rainfall=rainfall,
                catchment_area_km2=float(catchment_area_km2),
                curve_number=float(selected_cn),
                ia_ratio=float(parameters["ia_ratio"]),
                dynamic_amc=bool(parameters["dynamic_amc"]),
                routing_k_days=float(parameters["routing_k_days"]),
                initial_flow_mm=float(parameters["initial_flow_mm"]),
            )

            self.results = output["results"]
            self.summary = output.get("summary", {})

            self.app_context.set_simulation_results(output)

            self.results_changed.emit(self.results)
            self.simulation_completed.emit(output)

            self.status_changed.emit(
                "success", "Physical simulation completed."
            )

            return self.results

        except Exception as exc:
            self.status_changed.emit("error", str(exc))
            return None

    def clear_results(self) -> None:
        """Clear the current physical simulation results."""
        self.results = None
        self.summary = {}

        self.app_context.set_simulation_results(None)
        self.results_changed.emit(None)

    def get_summary(self) -> dict:
        """Return the latest simulation summary."""
        return self.summary.copy()
