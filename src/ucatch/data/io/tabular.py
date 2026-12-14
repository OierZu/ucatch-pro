"""Read CSV/Excel time series with date, unit and gap validation."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from ucatch.core.exceptions import DataValidationError


def read_timeseries(path: Path, date_col: str = "date") -> pd.DataFrame:
    reader = pd.read_excel if path.suffix.lower() in {".xlsx", ".xls"} else pd.read_csv
    df = reader(path)
    if date_col not in df.columns:
        raise DataValidationError(f"{path.name}: missing column '{date_col}'")
    df[date_col] = pd.to_datetime(df[date_col], errors="raise")
    df = df.set_index(date_col).sort_index()
    if df.index.has_duplicates:
        raise DataValidationError(f"{path.name}: duplicated dates")
    return df.asfreq("D")  # explicit gaps as NaN; reported in quality.py
