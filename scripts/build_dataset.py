"""Builds data/processed/dataset_v1.parquet from the raw CAMELS-ES files.

Usage: python scripts/build_dataset.py [data/raw/camels_es]

Download CAMELS-ES_v110.zip from https://zenodo.org/records/15040948 and unzip it there first.
The catchments are the ones listed in data/catchments.csv.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

from ucatch.data.sources.caravan import CaravanDataset
from ucatch.services.dataset_service import build_dataset

CATCHMENTS = Path("data/catchments.csv")
OUTPUT = Path("data/processed/dataset_v1.parquet")


def main(source: Path) -> None:
    ids = pd.read_csv(CATCHMENTS)["catchment_id"].tolist()
    table = build_dataset(CaravanDataset(source), ids, OUTPUT)
    print(table.drop(columns="name").astype(float).describe().round(2).to_string())
    print(f"{len(table)} catchments -> {OUTPUT}")


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else Path("data/raw/camels_es"))
