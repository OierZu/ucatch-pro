
"""Quality checks for imported hydrological and climate datasets."""

from __future__ import annotations

import pandas as pd


def quality_report(df: pd.DataFrame) -> dict:
    """Generate a quality report for an imported time-series dataset."""

    if df is None or df.empty:
        raise ValueError("The dataset is empty.")

    total_rows = len(df)
    total_cells = df.size

    missing_cells = int(df.isna().sum().sum())
    missing_percentage = (
        missing_cells / total_cells * 100 if total_cells else 0
    )

    duplicate_dates = (
        int(df.index.duplicated().sum())
        if isinstance(df.index, pd.DatetimeIndex)
        else 0
    )

    numeric = df.select_dtypes(include="number")

    negative_values = int((numeric < 0).sum().sum())

    outlier_count = 0

    for column in numeric.columns:
        values = numeric[column].dropna()

        if len(values) < 4:
            continue

        q1 = values.quantile(0.25)
        q3 = values.quantile(0.75)
        iqr = q3 - q1

        if iqr == 0:
            continue

        lower_limit = q1 - 1.5 * iqr
        upper_limit = q3 + 1.5 * iqr

        outlier_count += int(
            ((values < lower_limit) | (values > upper_limit)).sum()
        )

    if isinstance(df.index, pd.DatetimeIndex) and not df.empty:
        start_date = str(df.index.min().date())
        end_date = str(df.index.max().date())
    else:
        start_date = "Not available"
        end_date = "Not available"

    return {
        "total_rows": total_rows,
        "total_columns": len(df.columns),
        "missing_cells": missing_cells,
        "missing_percentage": round(missing_percentage, 2),
        "duplicate_dates": duplicate_dates,
        "negative_values": negative_values,
        "outliers": outlier_count,
        "start_date": start_date,
        "end_date": end_date,
    }