
from __future__ import annotations

from typing import Any

from PySide6.QtCore import QObject, Signal

from ucatch.ml.models.base import TabularStreamflowModel
from ucatch.ml.registry import available_models, get_builder
from ucatch.services.experiment_service import run_cross_validation


class MachineLearningViewModel(QObject):
    """Manages machine-learning model training and prediction."""

    status_changed = Signal(str, str)
    models_changed = Signal(list)
    training_completed = Signal(object)
    prediction_completed = Signal(object)
    validation_completed = Signal(object)

    def __init__(
        self,
        app_context: Any,
        parent: QObject | None = None,
    ) -> None:
        super().__init__(parent)

        self.app_context = app_context
        self.available_models = available_models()
        self.trained_models: dict[str, TabularStreamflowModel] = {}
        self.validation_results: Any = None
        self.active_model_name: str | None = None

    def get_available_models(self) -> list[str]:
        return list(self.available_models)

    def train_model(
        self,
        model_name: str,
        catchments: list,
        dynamic_features: list[str],
        static_features: list[str],
        random_state: int = 42,
    ) -> TabularStreamflowModel | None:
        try:
            if model_name not in self.available_models:
                raise ValueError(
                    f"Model '{model_name}' is not available."
                )

            if not catchments:
                raise ValueError("No catchment training data was provided.")

            if not dynamic_features:
                raise ValueError("Select at least one dynamic feature.")

            gauged = [c for c in catchments if c.is_gauged]

            if not gauged:
                raise ValueError(
                    "Training requires at least one gauged catchment."
                )

            builder = get_builder(model_name)

            estimator = builder(
                dynamic=dynamic_features,
                static=static_features,
                random_state=random_state,
            )

            model = TabularStreamflowModel(
                name=model_name,
                estimator=estimator,
                dynamic_features=list(dynamic_features),
                static_features=list(static_features),
            )

            model.fit(gauged)

            if model.pipeline is None:
                raise RuntimeError(
                    "Model training did not produce a fitted pipeline."
                )

            metadata = {
                "dynamic_features": list(dynamic_features),
                "static_features": list(static_features),
                "random_state": random_state,
            }

            self.trained_models[model_name] = model
            self.active_model_name = model_name

            self.app_context.set_model(
                model_name,
                model,
                metadata,
            )

            self.models_changed.emit(
                self.get_trained_models()
            )

            self.training_completed.emit(model)

            self.status_changed.emit(
                "success",
                f"{model_name} training completed.",
            )

            return model

        except Exception as exc:
            self.status_changed.emit("error", str(exc))
            return None

    def predict(
        self,
        catchment: Any,
        model_name: str | None = None,
    ) -> Any:
        try:
            selected_name = model_name or self.active_model_name

            if selected_name is None:
                raise ValueError("No trained model is selected.")

            model = self.trained_models.get(selected_name)

            if model is None:
                raise ValueError(
                    f"Trained model '{selected_name}' was not found."
                )

            predictions = model.predict(catchment)

            self.prediction_completed.emit(predictions)

            self.status_changed.emit(
                "success",
                f"Prediction completed using {selected_name}.",
            )

            return predictions

        except Exception as exc:
            self.status_changed.emit("error", str(exc))
            return None

    def validate_models(
        self,
        model_factory: Any,
        catchments: list,
        folds: list,
    ) -> Any:
        try:
            if not catchments:
                raise ValueError(
                    "No catchment data was provided for validation."
                )

            if not folds:
                raise ValueError(
                    "No validation folds were provided."
                )

            results = run_cross_validation(
                model_factory=model_factory,
                catchments=catchments,
                folds=folds,
            )

            self.validation_results = results
            self.app_context.set_validation_results(results)

            self.validation_completed.emit(results)

            self.status_changed.emit(
                "success",
                "Cross-validation completed.",
            )

            return results

        except Exception as exc:
            self.status_changed.emit("error", str(exc))
            return None

    def select_model(self, model_name: str) -> bool:
        if model_name not in self.trained_models:
            self.status_changed.emit(
                "error",
                f"Model '{model_name}' has not been trained.",
            )
            return False

        self.active_model_name = model_name
        return True

    def get_trained_models(self) -> list[str]:
        return list(self.trained_models.keys())

    def get_model(self, model_name: str) -> Any:
        return self.trained_models.get(model_name)

    def clear_models(self) -> None:
        self.trained_models.clear()
        self.active_model_name = None
        self.validation_results = None

        for model_name in list(getattr(self.app_context, "models", {})):
            self.app_context.models.pop(model_name, None)

        self.app_context.set_validation_results(None)

        self.models_changed.emit([])
        self.status_changed.emit(
            "info",
            "Trained models and validation results cleared.",
        )
