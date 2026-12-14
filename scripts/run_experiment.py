"""Runs a LOCO experiment from YAML and saves the metrics table to reports/tables.

Usage: python scripts/run_experiment.py experiments/exp01_loco_rf_vs_scscn.yaml
"""

from __future__ import annotations

import sys
from pathlib import Path

import yaml


def main(config_path: str) -> None:
    cfg = yaml.safe_load(Path(config_path).read_text(encoding="utf-8"))
    # TODO: load the dataset (ucatch.data.dataset_builder), build folds and call
    # ucatch.services.experiment_service.run_cross_validation for each model in cfg["models"].
    print(f"Experiment {cfg['name']}: waiting for the real dataset")


if __name__ == "__main__":
    main(sys.argv[1])
