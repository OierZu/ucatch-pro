"""Screens CAMELS-ES and writes the study catchments to data/catchments.csv.

Usage: python scripts/select_catchments.py [data/raw/camels_es] [--basins 2 9]

The first digit of a CEDEX gauge code is the river basin district (2 = Duero, 9 = Ebro).
Needs geopandas (pip install -e ".[gis]") to find nested catchments. Nobody has to run this
again unless the region or the criteria change: the resulting list is committed.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import geopandas as gpd
import pandas as pd

from ucatch.data.sources.caravan import CaravanDataset
from ucatch.services.dataset_service import screen_catchments

BASINS = {"1": "Norte", "2": "Duero", "3": "Tajo", "4": "Guadiana", "5": "Guadalquivir",
          "8": "Jucar", "9": "Ebro"}
PERIODS = {"train": ("1991-10-01", "2010-09-30"), "test": ("2010-10-01", "2020-09-30")}
MAX_MISSING = 0.10
MAX_RUNOFF_RATIO = 1.0
MIN_SHARED_AREA = 0.01  # of the smaller catchment; below this it is digitising noise


def nested_catchments(shapes: gpd.GeoDataFrame) -> dict[str, list[str]]:
    """Catchments that share area with each one, i.e. upstream or downstream of it."""
    equal_area = shapes.to_crs("EPSG:3035").geometry.buffer(0)
    nested: dict[str, list[str]] = {cid: [] for cid in equal_area.index}
    ids = list(equal_area.index)
    for i, a in enumerate(ids):
        for b in ids[i + 1:]:
            shared = equal_area[a].intersection(equal_area[b]).area
            if shared > MIN_SHARED_AREA * min(equal_area[a].area, equal_area[b].area):
                nested[a].append(b)
                nested[b].append(a)
    return nested


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", nargs="?", type=Path, default=Path("data/raw/camels_es"))
    parser.add_argument("--basins", nargs="+", default=["2", "9"], choices=sorted(BASINS))
    parser.add_argument("--output", type=Path, default=Path("data/catchments.csv"))
    args = parser.parse_args()

    table = screen_catchments(CaravanDataset(args.source), PERIODS)
    basin = table.index.str.split("_").str[1].str[0]
    steps = {
        "in the chosen basins": basin.isin(args.basins),
        "gaps <= 10 % in both periods": table[["missing_train", "missing_test"]].max(axis=1) <= MAX_MISSING,
        "no reservoirs upstream": (table["reserv_vol"] == 0) & (table["dor_pc_pva"] == 0),
        "runoff ratio < 1": table["runoff_ratio"] < MAX_RUNOFF_RATIO,
    }
    keep = pd.Series(True, index=table.index)
    print(f"{len(table):4d} gauges in the dataset")
    for name, passed in steps.items():
        keep &= passed
        print(f"{keep.sum():4d} after: {name}")

    chosen = table[keep]
    shapefile = next(args.source.glob("**/*basin_shapes.shp"))
    shapes = gpd.read_file(shapefile).set_index("gauge_id").loc[chosen.index]
    nested = nested_catchments(shapes)
    out = pd.DataFrame({
        "name": chosen["gauge_name"],
        "basin": basin[keep].map(BASINS),
        "area_km2": chosen["area"].round(1),
        "missing_train": chosen["missing_train"].round(3),
        "missing_test": chosen["missing_test"].round(3),
        "runoff_ratio": chosen["runoff_ratio"].round(2),
        "nested_with": pd.Series({cid: ";".join(ids) for cid, ids in nested.items()}),
    }).rename_axis("catchment_id")
    out.to_csv(args.output)
    print(f"{(out['nested_with'] != '').sum():4d} of them are nested with another one\n-> {args.output}")


if __name__ == "__main__":
    main()
