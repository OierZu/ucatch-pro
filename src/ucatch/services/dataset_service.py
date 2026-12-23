"""Use cases: screen candidate catchments and build the processed dataset."""

from __future__ import annotations

import math
from pathlib import Path

import pandas as pd

from ucatch.core.exceptions import DataValidationError
from ucatch.data.dataset_builder import save_dataset
from ucatch.data.quality import streamflow_report
from ucatch.data.sources.caravan import CaravanDataset
from ucatch.hydro.curve_number import mean_curve_number
from ucatch.hydro.pet import hargreaves

# HydroATLAS percentages used for each CN class (sub-basin aggregation, 0-100).
LAND_COVER = {"forest": "for_pc_sse", "cropland": "crp_pc_sse", "pasture": "pst_pc_sse",
              "urban": "urb_pc_sse"}


def screen_catchments(source: CaravanDataset, periods: dict[str, tuple[str, str]]) -> pd.DataFrame:
    """One row per gauge: attributes plus the streamflow quality report."""
    reports = {g: streamflow_report(source.timeseries(g), periods) for g in source.gauge_ids}
    return source.attributes().join(pd.DataFrame(reports).T, how="inner")


def _descriptors(attributes: pd.Series, forcing: pd.DataFrame) -> dict[str, object]:
    fractions = {cls: attributes[col] / 100 for cls, col in LAND_COVER.items()}
    return {
        "name": attributes["gauge_name"],
        "area_km2": attributes["area"],
        "mean_elev_m": attributes["ele_mt_sav"],
        "mean_slope_pct": 100 * degrees_tenths_to_gradient(attributes["slp_dg_sav"]),
        "cn_mean": mean_curve_number(fractions, attributes["cly_pc_sav"], attributes["snd_pc_sav"]),
        "forest_frac": fractions["forest"],
        "aridity_index": forcing["pet_mm"].mean() / forcing["precip_mm"].mean(),
    }


def degrees_tenths_to_gradient(slope: float) -> float:
    """HydroATLAS stores terrain slope as degrees x 10."""
    return math.tan(math.radians(slope / 10))


def build_dataset(source: CaravanDataset, catchment_ids: list[str], output: Path) -> pd.DataFrame:
    """Write the processed dataset for the chosen catchments and return the descriptor table."""
    missing = sorted(set(catchment_ids) - set(source.gauge_ids))
    if missing:
        raise DataValidationError(f"Catchments not in the source dataset: {missing}")
    attributes = source.attributes()
    series, descriptors = [], {}
    for cid in catchment_ids:
        df = source.timeseries(cid)
        df["pet_mm"] = hargreaves(df["tmean_c"], df["tmin_c"], df["tmax_c"],
                                  attributes.loc[cid, "gauge_lat"])
        df["q_mm"] = df["q_mm"].where(df["q_mm"] >= 0)
        descriptors[cid] = _descriptors(attributes.loc[cid], df)
        series.append(df.assign(catchment_id=cid))
    table = pd.DataFrame(descriptors).T
    save_dataset(pd.concat(series), table, output)
    return table
