"""Processed dataset: a long time-series table plus one row of descriptors per catchment.

`<name>.parquet` holds date (index), catchment_id, forcings and q_mm.
`<name>_descriptors.csv` holds the static attributes, so it can be read and reviewed by hand.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from ucatch.core.entities import Catchment, CatchmentDescriptors
from ucatch.core.exceptions import DataValidationError

_CORE_DESCRIPTORS = ("area_km2", "mean_elev_m", "mean_slope_pct", "cn_mean", "forest_frac",
                     "aridity_index")
BENCHMARK_COLUMN = "q_efas_mm"


def descriptors_path(dataset_path: Path) -> Path:
    return dataset_path.with_name(f"{dataset_path.stem}_descriptors.csv")


def save_dataset(series: pd.DataFrame, descriptors: pd.DataFrame, path: Path) -> None:
    only_one_side = set(series["catchment_id"]) ^ set(descriptors.index)
    if only_one_side:
        raise DataValidationError(f"Catchments without series or descriptors: {sorted(only_one_side)}")
    path.parent.mkdir(parents=True, exist_ok=True)
    series.to_parquet(path)
    descriptors.to_csv(descriptors_path(path), index_label="catchment_id")


def load_catchments(path: Path) -> dict[str, Catchment]:
    """Read a processed dataset back as domain entities, ready for the experiment service."""
    if not path.is_file():
        raise DataValidationError(f"Dataset not found: {path}. Run scripts/build_dataset.py first")
    table = pd.read_csv(descriptors_path(path), dtype={"catchment_id": str}).set_index("catchment_id")
    catchments = {}
    not_forcings = ["catchment_id", "q_mm", BENCHMARK_COLUMN]
    for cid, group in pd.read_parquet(path).groupby("catchment_id"):
        row = table.loc[cid]
        numeric = pd.to_numeric(row.drop("name"))
        descriptors = CatchmentDescriptors(
            **{k: float(numeric[k]) for k in _CORE_DESCRIPTORS},
            extra={k: float(v) for k, v in numeric.drop(list(_CORE_DESCRIPTORS)).items()},
        )
        catchments[cid] = Catchment(cid, str(row["name"]), descriptors,
                                    forcing=group.drop(columns=not_forcings, errors="ignore"),
                                    observed_q_mm=group["q_mm"])
    return catchments


def load_benchmark(path: Path) -> dict[str, pd.Series]:
    """Streamflow simulated by EFASv5 for each catchment; empty if the source does not have it."""
    series = pd.read_parquet(path)
    if BENCHMARK_COLUMN not in series:
        return {}
    return {cid: group[BENCHMARK_COLUMN] for cid, group in series.groupby("catchment_id")}


def load_nested(path: Path) -> dict[str, set[str]]:
    """Catchments that share area with each one, from the `nested_with` column of catchments.csv."""
    column = pd.read_csv(path, index_col="catchment_id")["nested_with"].dropna()
    return {cid: set(ids.split(";")) for cid, ids in column.items()}
