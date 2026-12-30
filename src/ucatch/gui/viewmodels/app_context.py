
from __future__ import annotations

from typing import Any

from PySide6.QtCore import QObject, Signal


class AppContext(QObject):
    """Shared application state for all U-CATCH PRO modules."""

    project_changed = Signal(object)
    dataset_changed = Signal(str, object)
    catchment_changed = Signal(object)
    models_changed = Signal(object)
    simulation_results_changed = Signal(object)
    validation_results_changed = Signal(object)

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)

        self.project: dict[str, Any] | None = None

        self.datasets: dict[str, Any] = {
            "rainfall": None,
            "temperature": None,
            "pet": None,
            "streamflow": None,
        }

        self.dataset_paths: dict[str, str] = {}
        self.quality_reports: dict[str, dict[str, Any]] = {}

        self.catchment_descriptors: Any = None
        self.models: dict[str, Any] = {}
        self.model_configs: dict[str, dict[str, Any]] = {}

        self.simulation_results: Any = None
        self.validation_results: Any = None

    def set_project(self, project: dict[str, Any] | None) -> None:
        """Set the active project and notify connected modules."""
        if project is not None and not isinstance(project, dict):
            raise TypeError("Project must be a dictionary or None.")

        self.project = project
        self.project_changed.emit(project)

    def set_dataset(
        self,
        data_type: str,
        dataset: Any,
        file_path: str | None = None,
        quality_report: dict[str, Any] | None = None,
    ) -> None:
        """Store an imported dataset for use across the application."""
        if data_type not in self.datasets:
            raise ValueError(f"Unsupported dataset type: {data_type}")

        self.datasets[data_type] = dataset

        if file_path is not None:
            self.dataset_paths[data_type] = file_path

        if quality_report is not None:
            self.quality_reports[data_type] = quality_report

        self.dataset_changed.emit(data_type, dataset)

    def get_dataset(self, data_type: str) -> Any:
        """Return a dataset by type."""
        if data_type not in self.datasets:
            raise ValueError(f"Unsupported dataset type: {data_type}")

        return self.datasets[data_type]

    def remove_dataset(self, data_type: str) -> None:
        """Remove a dataset from shared application state."""
        if data_type not in self.datasets:
            raise ValueError(f"Unsupported dataset type: {data_type}")

        self.datasets[data_type] = None
        self.dataset_paths.pop(data_type, None)
        self.quality_reports.pop(data_type, None)

        self.dataset_changed.emit(data_type, None)

    def set_catchment_descriptors(self, descriptors: Any) -> None:
        """Update catchment characteristics."""
        self.catchment_descriptors = descriptors
        self.catchment_changed.emit(descriptors)

    def set_model(
        self,
        model_name: str,
        model: Any,
        config: dict[str, Any] | None = None,
    ) -> None:
        """Register a model and its configuration."""
        self.models[model_name] = model

        if config is not None:
            self.model_configs[model_name] = config

        self.models_changed.emit(self.models.copy())

    def set_simulation_results(self, results: Any) -> None:
        """Share physical modelling results."""
        self.simulation_results = results
        self.simulation_results_changed.emit(results)

    def set_validation_results(self, results: Any) -> None:
        """Share model validation results."""
        self.validation_results = results
        self.validation_results_changed.emit(results)

    def clear_results(self) -> None:
        """Clear simulation and validation results."""
        self.simulation_results = None
        self.validation_results = None

        self.simulation_results_changed.emit(None)
        self.validation_results_changed.emit(None)

    def clear_project_data(self) -> None:
        """Clear project-specific data when starting a different project."""
        for data_type in self.datasets:
            self.datasets[data_type] = None

        self.dataset_paths.clear()
        self.quality_reports.clear()

        self.catchment_descriptors = None
        self.models.clear()
        self.model_configs.clear()

        self.simulation_results = None
        self.validation_results = None

        self.catchment_changed.emit(None)
        self.models_changed.emit({})
        self.simulation_results_changed.emit(None)
        self.validation_results_changed.emit(None)

    def reset(self) -> None:
        """Reset the complete application context."""
        self.clear_project_data()
        self.project = None
        self.project_changed.emit(None)
