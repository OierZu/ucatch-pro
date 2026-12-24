"""Permutation importance of the RF hybrid, for poster figure F9. Takes about a minute.

Usage: python scripts/feature_importance.py experiments/exp02_soil_moisture.yaml
"""

from __future__ import annotations

import sys
from dataclasses import replace
from pathlib import Path

import yaml
from run_experiment import TABLES, read_nested, related_groups

from ucatch.data.dataset_builder import load_catchments
from ucatch.ml.features import derive_features
from ucatch.services.experiment_service import build_model_factories, feature_importance_by_group

MODEL = "hybrid_continuous_rf"


def main(config_path: str) -> None:
    cfg = yaml.safe_load(Path(config_path).read_text(encoding="utf-8"))
    dynamic, static = cfg["features"]["dynamic"], cfg["features"]["static"]
    catchments = {cid: replace(c, forcing=derive_features(c.forcing, dynamic))
                  for cid, c in load_catchments(Path(cfg["dataset"])).items()}
    factory = build_model_factories([MODEL], dynamic, static, model_params=cfg["model_params"])[MODEL]
    periods = cfg["validation"]
    importance = feature_importance_by_group(
        factory, catchments, related_groups(read_nested(Path(cfg["catchments"]))),
        tuple(periods["train_period"]), tuple(periods["test_period"]))
    importance.rename("r2_drop").rename_axis("feature").round(4).to_csv(
        TABLES / f"{cfg['name']}_importance.csv")
    print(importance.round(3).to_string())


if __name__ == "__main__":
    main(sys.argv[1])
