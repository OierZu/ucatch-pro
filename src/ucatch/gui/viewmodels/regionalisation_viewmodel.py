from __future__ import annotations

import math
from typing import Any

import pandas as pd
from PySide6.QtCore import QObject, Signal

from ucatch.regional.applicability import ApplicabilityDomain
from ucatch.regional.donors import rank_donors


class RegionalisationViewModel(QObject):
    """Manages donor-catchment selection and regionalisation."""

    status_changed = Signal(str, str)
    donors_changed = Signal(object)
    applicability_changed = Signal(object)
    transfer_completed = Signal(object)
    hybrid_completed = Signal(object)

    def __init__(
        self,
        app_context: Any,
        parent: QObject | None = None,
    ) -> None:
        super().__init__(parent)

        self.app_context = app_context
        self.donors: list = []
        self.selected_donors: list = []
        self.applicability_result: Any = None
        self.transfer_results: Any = None
        self.hybrid_results: Any = None
        self.applicability_domain: ApplicabilityDomain | None = None

    def set_donor_catchments(self, catchments: list) -> None:
        """Register available gauged donor catchments."""

        valid_donors = [
            catchment
            for catchment in catchments
            if getattr(catchment, "is_gauged", False)
        ]

        self.donors = valid_donors
        self.selected_donors = []

        self.donors_changed.emit(self.donors)

        self.status_changed.emit(
            "success",
            f"{len(self.donors)} gauged donor catchments loaded.",
        )

    def rank_donor_catchments(
        self,
        target: Any,
        number: int = 3,
    ) -> list:
        """Rank donor catchments by descriptor similarity."""

        try:
            if not self.donors:
                raise ValueError(
                    "No donor catchments have been loaded."
                )

            if number < 1:
                raise ValueError(
                    "The number of donors must be at least one."
                )

            ranked = rank_donors(
                target=target,
                candidates=self.donors,
                n=number,
            )

            self.selected_donors = list(ranked)
            self.donors_changed.emit(self.selected_donors)

            self.status_changed.emit(
                "success",
                "Donor catchments ranked successfully.",
            )

            return self.selected_donors

        except Exception as exc:
            self.status_changed.emit("error", str(exc))
            return []

    def assess_applicability(
        self,
        descriptor_data: pd.DataFrame,
        target_descriptors: Any,
    ) -> Any:
        """Assess whether the target lies within the donor domain."""

        try:
            if not isinstance(descriptor_data, pd.DataFrame):
                raise TypeError(
                    "Descriptor data must be a pandas DataFrame."
                )

            if descriptor_data.empty:
                raise ValueError("Descriptor data is empty.")

            if descriptor_data.isnull().any().any():
                raise ValueError(
                    "Descriptor data contains missing values."
                )

            domain = ApplicabilityDomain()
            domain.fit(descriptor_data)

            result = domain.assess(target_descriptors)

            self.applicability_domain = domain
            self.applicability_result = result

            self.applicability_changed.emit(result)

            self.status_changed.emit(
                "success",
                "Applicability assessment completed.",
            )

            return result

        except Exception as exc:
            self.status_changed.emit("error", str(exc))
            return None

    def transfer_parameters(
        self,
        target: Any,
        donor_parameters: dict,
        number: int = 3,
    ) -> dict | None:
        """Estimate target parameters from the nearest donor catchments."""

        try:
            if not self.selected_donors:
                self.rank_donor_catchments(target, number)

            if not self.selected_donors:
                raise ValueError(
                    "No suitable donor catchments were identified."
                )

            estimates: dict[str, float] = {}

            for parameter, values in donor_parameters.items():
                selected_values = []

                for donor in self.selected_donors:
                    value = values.get(id(donor))

                    if value is None:
                        continue

                    numeric_value = float(value)

                    if math.isfinite(numeric_value):
                        selected_values.append(numeric_value)

                if selected_values:
                    estimates[parameter] = sum(
                        selected_values
                    ) / len(selected_values)

            if not estimates:
                raise ValueError(
                    "No valid parameter values were available "
                    "for the selected donors."
                )

            self.transfer_results = {
                "parameters": estimates,
                "donor_count": len(self.selected_donors),
            }

            self.transfer_completed.emit(self.transfer_results)

            if (
                self.app_context is not None
                and hasattr(
                    self.app_context,
                    "set_regional_results",
                )
            ):
                self.app_context.set_regional_results(
                    self.transfer_results
                )

            self.status_changed.emit(
                "success",
                "Donor parameter estimates calculated.",
            )

            return self.transfer_results

        except Exception as exc:
            self.status_changed.emit("error", str(exc))
            return None

    def run_hybrid_model(
        self,
        hybrid_model: Any,
        gauged_catchments: list,
        target_catchment: Any,
    ) -> Any:
        """Fit a physics-informed hybrid model and predict."""

        try:
            if not gauged_catchments:
                raise ValueError(
                    "Gauged catchments are required to train "
                    "the hybrid model."
                )

            hybrid_model.fit(gauged_catchments)
            predictions = hybrid_model.predict(target_catchment)

            self.hybrid_results = predictions
            self.hybrid_completed.emit(predictions)

            if (
                self.app_context is not None
                and hasattr(
                    self.app_context,
                    "set_hybrid_results",
                )
            ):
                self.app_context.set_hybrid_results(predictions)

            self.status_changed.emit(
                "success",
                "Hybrid model prediction completed.",
            )

            return predictions

        except Exception as exc:
            self.status_changed.emit("error", str(exc))
            return None

    def clear_results(self) -> None:
        """Clear regionalisation and hybrid modelling results."""

        self.selected_donors.clear()
        self.applicability_result = None
        self.transfer_results = None
        self.hybrid_results = None
        self.applicability_domain = None

        self.applicability_changed.emit(None)
        self.transfer_completed.emit(None)
        self.hybrid_completed.emit(None)

        self.status_changed.emit(
            "info",
            "Regionalisation results cleared.",
        )