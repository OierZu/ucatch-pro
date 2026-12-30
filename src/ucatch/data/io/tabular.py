"""Import and validate CSV and Excel time-series datasets."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from ucatch.core.exceptions import DataValidationError

SUPPORTED_FORMATS = {".csv", ".xlsx", ".xls"}


def read_timeseries(path: Path, date_col: str = "date") -> pd.DataFrame:
    """Read and validate a time-series dataset."""
    path = Path(path)

    if not path.exists():
        raise DataValidationError(f"File not found: {path}")

    if path.suffix.lower() not in SUPPORTED_FORMATS:
        raise DataValidationError(
            f"Unsupported file format: {path.suffix}"
        )

    try:
        df = (
            pd.read_csv(path)
            if path.suffix.lower() == ".csv"
            else pd.read_excel(path)
        )

    except Exception as exc:
        raise DataValidationError(
            f"Could not read file: {exc}"
        ) from exc

    if date_col not in df.columns:
        raise DataValidationError(
            f"Date column '{date_col}' was not found."
        )

    try:
        df[date_col] = pd.to_datetime(
            df[date_col],
            errors="raise"
        )
    except Exception as exc:
        raise DataValidationError(
            f"Invalid dates in column '{date_col}': {exc}"
        ) from exc

    df = df.set_index(date_col).sort_index()

    if len(df.columns) == 0:
        raise DataValidationError(
            "The dataset contains no data columns."
        )

    for column in df.columns:
        df[column] = pd.to_numeric(
            df[column],
            errors="coerce"
        )

    return df