
"""ViewModel for importing and validating U-CATCH PRO datasets."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
from PySide6.QtCore import QObject, Signal

from ucatch.data.io.tabular import read_timeseries
from ucatch.data.quality import quality_report


class DataManagementViewModel(QObject):
    """Manage dataset imports, validation, storage and export."""

    status_changed = Signal(str, str)
    dataset_changed = Signal(str, object, dict)

    DATA_TYPES = ("rainfall", "temperature", "pet", "streamflow")

    def __init__(self):
        super().__init__()

        self.datasets = {
            item: None for item in self.DATA_TYPES
        }

        self.dataset_paths = {
            item: None for item in self.DATA_TYPES
        }

        self.quality_reports = {
            item: None for item in self.DATA_TYPES
        }

    @staticmethod
    def _detect_frequency(index):
        """Estimate the time frequency from the date index."""

        if not isinstance(index, pd.DatetimeIndex):
            return "Unknown"

        if len(index) < 2:
            return "Insufficient dates"

        if index.has_duplicates:
            return "Irregular"

        try:
            inferred = pd.infer_freq(index)

            if inferred:
                frequency = inferred.upper()

                if frequency.startswith(("D", "B")):
                    return "Daily"

                if frequency.startswith(("W",)):
                    return "Weekly"

                if frequency.startswith(("M", "ME", "MS")):
                    return "Monthly"

                if frequency.startswith(("Q",)):
                    return "Quarterly"

                if frequency.startswith(("Y", "A", "YE", "YS")):
                    return "Annual"

                return f"Regular ({inferred})"

        except (ValueError, TypeError):
            pass

        differences = (
            index.to_series()
            .diff()
            .dropna()
            .dt.total_seconds()
            / 86400
        )

        if differences.empty:
            return "Unknown"

        median_days = float(differences.median())

        if 0.8 <= median_days <= 1.2:
            return "Daily"

        if 6 <= median_days <= 8:
            return "Weekly"

        if 27 <= median_days <= 32:
            return "Monthly"

        if 89 <= median_days <= 93:
            return "Quarterly"

        if 350 <= median_days <= 380:
            return "Annual"

        return "Irregular or unsupported frequency"

    @staticmethod
    def _check_dataset_type(data_type, df):
        """Check whether the imported values are suitable for the dataset."""

        errors = []
        warnings = []

        numeric = df.select_dtypes(include="number")

        if numeric.empty:
            errors.append(
                "No valid numeric data columns were found."
            )
            return errors, warnings

        if data_type != "temperature":
            negative_count = int(
                (numeric < 0).sum().sum()
            )

            if negative_count > 0:
                errors.append(
                    f"{negative_count} negative value(s) detected. "
                    "Negative values are not accepted for this dataset."
                )

        return errors, warnings

    def import_dataset(self, data_type, file_path):
        """Import a dataset and validate its contents."""

        try:
            if data_type not in self.DATA_TYPES:
                raise ValueError("Unsupported dataset type.")

            path = Path(file_path)

            if not path.is_file():
                raise ValueError("Selected file does not exist.")

            df = read_timeseries(path)

            report = quality_report(df)

            errors = []
            warnings = []

            # Check missing values.
            if report["missing_cells"] > 0:
                errors.append(
                    f"{report['missing_cells']} missing value(s) detected."
                )

            # Check duplicate dates.
            if report["duplicate_dates"] > 0:
                errors.append(
                    f"{report['duplicate_dates']} duplicate date(s) detected."
                )

            # Check negative values according to dataset type.
            type_errors, type_warnings = self._check_dataset_type(
                data_type,
                df,
            )

            errors.extend(type_errors)
            warnings.extend(type_warnings)

            # Possible outliers are warnings, not automatic rejection.
            if report["outliers"] > 0:
                warnings.append(
                    f"{report['outliers']} possible outlier(s) detected. "
                    "Please review these values."
                )

            # Negative temperatures are permitted.
            if data_type == "temperature":
                numeric = df.select_dtypes(include="number")

                negative_count = int(
                    (numeric < 0).sum().sum()
                )

                if negative_count > 0:
                    warnings.append(
                        f"{negative_count} negative temperature value(s) "
                        "detected. These values are permitted."
                    )

            # Detect the temporal resolution.
            frequency = self._detect_frequency(df.index)

            if frequency == "Insufficient dates":
                warnings.append(
                    "At least two dates are required to determine "
                    "the dataset frequency."
                )

            elif frequency.startswith("Irregular"):
                warnings.append(
                    "The dataset has an irregular or unsupported "
                    "time frequency. Please review the dates."
                )

            report["frequency"] = frequency
            report["accepted"] = len(errors) == 0
            report["errors"] = errors
            report["warnings"] = warnings

            # Retain the report for inspection, even if rejected.
            self.quality_reports[data_type] = report

            # Send the imported data and report to the interface.
            self.dataset_changed.emit(
                data_type,
                df,
                report,
            )

            if errors:
                self.status_changed.emit(
                    "error",
                    "Dataset rejected. Correct the reported errors "
                    "and import it again.",
                )
                return False

            # Store only datasets that pass validation.
            self.datasets[data_type] = df.copy()
            self.dataset_paths[data_type] = str(path)

            self.status_changed.emit(
                "success",
                f"{data_type.capitalize()} dataset accepted: "
                f"{path.name}",
            )

            return True

        except Exception as exc:
            self.status_changed.emit(
                "error",
                str(exc),
            )
            return False

    def get_dataset(self, data_type):
        """Return an accepted dataset."""

        if data_type not in self.DATA_TYPES:
            return None

        return self.datasets[data_type]

    def get_quality_report(self, data_type):
        """Return the latest quality report."""

        if data_type not in self.DATA_TYPES:
            return None

        return self.quality_reports[data_type]

    def remove_dataset(self, data_type):
        """Remove an accepted dataset."""

        if data_type not in self.DATA_TYPES:
            self.status_changed.emit(
                "error",
                "Unsupported dataset type.",
            )
            return False

        self.datasets[data_type] = None
        self.dataset_paths[data_type] = None
        self.quality_reports[data_type] = None

        self.dataset_changed.emit(
            data_type,
            None,
            {},
        )

        self.status_changed.emit(
            "success",
            f"{data_type.capitalize()} dataset removed.",
        )

        return True

    def export_dataset(self, data_type, output_path):
        """Export an accepted dataset to CSV or Excel."""

        try:
            if data_type not in self.DATA_TYPES:
                raise ValueError("Unsupported dataset type.")

            df = self.datasets[data_type]

            if df is None:
                raise ValueError(
                    "No accepted dataset is available to export."
                )

            output_path = Path(output_path)
            suffix = output_path.suffix.lower()

            if suffix == ".csv":
                df.to_csv(
                    output_path,
                    index_label="date",
                )

            elif suffix == ".xlsx":
                df.to_excel(
                    output_path,
                    index_label="date",
                )

            else:
                raise ValueError(
                    "Export format must be CSV or XLSX."
                )

            self.status_changed.emit(
                "success",
                f"Dataset exported: {output_path.name}",
            )

            return True

        except Exception as exc:
            self.status_changed.emit(
                "error",
                str(exc),
            )
            return False
