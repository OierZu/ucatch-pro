"""Runs a LOCO experiment from YAML and saves the metrics to reports/tables.

Usage: python scripts/run_experiment.py experiments/exp01_loco_rf_vs_scscn.yaml

Writes <name>_metrics.csv (one row per model and held-out catchment), <name>_summary.csv
(median and quartiles), <name>_simulations.parquet (daily series, not committed) and, if
something was tuned, <name>_tuning.csv (parameters chosen in each fold).
"""

from __future__ import annotations

import sys
import time
from dataclasses import replace
from pathlib import Path

import pandas as pd
import yaml

from ucatch.core.protocols import StreamflowModel
from ucatch.data.dataset_builder import load_benchmark, load_catchments
from ucatch.ml.features import derive_features
from ucatch.ml.validation.splits import Fold, loco_temporal
from ucatch.services.experiment_service import (
    applicability_by_fold,
    build_model_factories,
    combine_reliability,
    evaluate_benchmark,
    low_runoff_by_fold,
    run_cross_validation,
)

GLOBAL_CONFIG = Path("config/default.yaml")
TABLES = Path("reports/tables")


def read_nested(path: Path) -> dict[str, set[str]]:
    column = pd.read_csv(path, index_col="catchment_id")["nested_with"].dropna()
    return {cid: set(ids.split(";")) for cid, ids in column.items()}


def related_groups(nested: dict[str, set[str]]) -> dict[str, str]:
    """Label shared by the catchments of one river, to keep them in the same inner fold."""
    return {cid: min({cid} | relatives) for cid, relatives in nested.items()}


def summarise(metrics: pd.DataFrame) -> pd.DataFrame:
    """Median and quartiles per model: one failing catchment would dominate a mean."""
    stats = metrics.groupby("model")[["NSE", "KGE", "RMSE", "MAE", "PBIAS", "R2"]]
    table = stats.quantile([0.25, 0.5, 0.75]).unstack()
    table.columns = [f"{metric}_q{int(100 * q)}" for metric, q in table.columns]
    return table.sort_values("KGE_q50", ascending=False)


def main(config_path: str) -> None:
    defaults = yaml.safe_load(GLOBAL_CONFIG.read_text(encoding="utf-8"))
    cfg = yaml.safe_load(Path(config_path).read_text(encoding="utf-8"))
    validation = defaults["validation"] | cfg["validation"]
    if validation["scheme"] != "loco_temporal":
        raise NotImplementedError(f"Scheme not supported yet: {validation['scheme']}")
    train, test = tuple(validation["train_period"]), tuple(validation["test_period"])
    dynamic, static = cfg["features"]["dynamic"], cfg["features"]["static"]

    dataset = Path(cfg["dataset"])
    catchments = {cid: replace(c, forcing=derive_features(c.forcing, dynamic))
                  for cid, c in load_catchments(dataset).items()}
    nested = read_nested(Path(cfg["catchments"]))
    folds = list(loco_temporal(list(catchments), train, test, nested))
    factories = build_model_factories(cfg["models"], dynamic, static, defaults["ml"]["random_state"],
                                      cfg.get("model_params"), cfg.get("tuning"), related_groups(nested))
    TABLES.mkdir(parents=True, exist_ok=True)

    results, series, chosen = [], [], []

    def record_parameters(fold: Fold, model: StreamflowModel) -> None:
        tuned = getattr(model, "ml", model)
        if getattr(tuned, "best_params", None):
            chosen.append({"model": model.name, "catchment_id": fold.test_catchment,
                           "inner_median_kge": tuned.search_results["median_kge"].max(),
                           **tuned.best_params})

    for name, factory in factories.items():
        started, simulations = time.time(), {}
        results.append(run_cross_validation(factory, catchments, folds, simulations=simulations,
                                            on_fitted=record_parameters,
                                            warmup_days=defaults["time"]["warmup_days"]))
        series.append(pd.concat(simulations, names=["catchment_id", "date"]).rename(name))
        print(f"{name}: median KGE {results[-1]['KGE'].median():.2f}, {time.time() - started:.0f} s",
              flush=True)

    if benchmark := load_benchmark(dataset):
        results.append(evaluate_benchmark("efas_v5", benchmark, catchments, test))

    applicability = applicability_by_fold(catchments, folds, static,
                                          defaults["applicability"]["warn_quantile"],
                                          defaults["applicability"]["block_quantile"])
    reliability = combine_reliability(
        applicability, low_runoff_by_fold(catchments, folds, defaults["time"]["warmup_days"]))
    metrics = pd.concat(results).merge(reliability, on="catchment_id")
    summary = summarise(metrics)
    metrics.round(4).to_csv(TABLES / f"{cfg['name']}_metrics.csv", index=False)
    summary.round(3).to_csv(TABLES / f"{cfg['name']}_summary.csv")
    if chosen:
        pd.DataFrame(chosen).round(4).to_csv(TABLES / f"{cfg['name']}_tuning.csv", index=False)
    pd.concat(series, axis=1).to_parquet(TABLES / f"{cfg['name']}_simulations.parquet")
    print(summary[["KGE_q25", "KGE_q50", "KGE_q75", "NSE_q50", "PBIAS_q50"]].round(2).to_string())


if __name__ == "__main__":
    main(sys.argv[1])
