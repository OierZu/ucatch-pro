"""Generates the poster figures (300 dpi PNG + vector PDF) with ucatch.reporting.plots.

Usage: python scripts/make_figures.py exp03_tuned

Reads the tables that scripts/run_experiment.py left in reports/tables. Same code as the GUI: what
you see in the app is exactly what goes on the poster. Done so far: F5, F8 and table T1.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
from matplotlib.figure import Figure

from ucatch.reporting.plots import metric_boxplot, metrics_summary_table, skill_vs_distance

TABLES = Path("reports/tables")
FIGURES = Path("reports/figures")
HYBRID = "hybrid_continuous_rf"


def save(figure: Figure, name: str) -> None:
    for extension in ("png", "pdf"):
        figure.savefig(FIGURES / f"{name}.{extension}", dpi=300)


def main(experiment: str) -> None:
    metrics = pd.read_csv(TABLES / f"{experiment}_metrics.csv")
    save(metric_boxplot(metrics, "KGE"), f"{experiment}_F5_kge")
    save(skill_vs_distance(metrics, HYBRID), f"{experiment}_F8_distance")
    print(metrics_summary_table(metrics).to_string())


if __name__ == "__main__":
    main(sys.argv[1])
