"""Generates the poster figures: 300 dpi PNG and vector PDF, plus SVG for the ones in the layout.

Usage: python scripts/make_figures.py

Needs the outputs of scripts/run_experiment.py for exp03_tuned and exp04_svr_ann, the ones of
scripts/feature_importance.py, and the CAMELS-ES files for the map (pip install -e ".[gis]").
Same code as the GUI: what you see in the app is exactly what goes on the poster.

The two diagrams (F2, F3) come first and need none of that.

F1 map, F2 architecture, F3 hybrid workflow, F4 validation scheme, F5 boxplots,
F6 hydrographs, F7 flow duration curves, F8 skill against distance, F9 feature importance, T1 metrics table.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
from matplotlib import rc_context
from matplotlib.figure import Figure

from ucatch.reporting import diagrams, plots

TABLES, FIGURES = Path("reports/tables"), Path("reports/figures")
POSTER = Path("reports/poster/figures")
DATASET = Path("data/processed/dataset_v1.parquet")
SHAPES = Path("data/raw/camels_es")
EXPERIMENTS = ("exp03_tuned", "exp04_svr_ann")
IMPORTANCE = TABLES / "exp02_soil_moisture_importance.csv"
BEST = "hybrid_continuous_rf"
COMPARED = ["scs_cn_continuous", "random_forest", BEST]
TRAIN, TEST = ("1991-10-01", "2010-09-30"), ("2010-10-01", "2020-09-30")


def save(figure: Figure, name: str) -> None:
    FIGURES.mkdir(parents=True, exist_ok=True)
    for extension in ("png", "pdf"):
        figure.savefig(FIGURES / f"{name}.{extension}", dpi=300)
    print(name)


def save_for_poster(figure: Figure, name: str, size: tuple[float, float]) -> None:
    """SVG for reports/poster/poster.html, `size` in inches.

    A column of the poster is 9.8 inches wide. The figure is drawn at half of that and enlarged
    there, so that its 10 pt labels are printed at 20 pt.
    """
    POSTER.mkdir(parents=True, exist_ok=True)
    figure.set_size_inches(size)
    with rc_context({"svg.hashsalt": name}):  # same input, same file
        figure.savefig(POSTER / f"{name}.svg", metadata={"Date": None})


def compact_hydrograph(figure: Figure) -> None:
    """The poster has a single legend for both hydrographs, written in the HTML."""
    rain, flow = figure.axes
    rain.set_ylabel("Rain")
    flow.set_ylabel("mm/day")
    for legend in list(figure.legends):
        legend.remove()


def load_metrics() -> pd.DataFrame:
    tables = [pd.read_csv(TABLES / f"{name}_metrics.csv") for name in EXPERIMENTS]
    return pd.concat(tables).drop_duplicates(["model", "catchment_id"])  # EFAS is in every table


def typical_year(flow: pd.Series) -> tuple[str, str]:
    """Hydrological year with the median total flow, among those with less than 5 % of gaps."""
    year = flow.index.year + (flow.index.month >= 10)
    totals = flow.groupby(year).sum()[flow.groupby(year).count() > 0.95 * 365].sort_values()
    chosen = totals.index[len(totals) // 2]
    return f"{chosen - 1}-10-01", f"{chosen}-09-30"


def catchment_figures(metrics: pd.DataFrame, names: pd.Series) -> None:
    """F6 and F7 for the best, the median and the worst catchment of the hybrid."""
    data = pd.read_parquet(DATASET)
    simulated = pd.read_parquet(TABLES / "exp03_tuned_simulations.parquet")
    ranking = metrics[metrics["model"] == BEST].set_index("catchment_id")["KGE"].sort_values()
    cases = {"best": ranking.index[-1], "median": ranking.index[len(ranking) // 2],
             "worst": ranking.index[0]}
    for case, cid in cases.items():
        observed = data[data["catchment_id"] == cid].loc[TEST[0]:TEST[1]]
        sims = {m: simulated.loc[cid][m] for m in COMPARED}
        name = names[cid].title().replace(" De ", " de ")
        title = f"{name}: hybrid KGE {ranking[cid]:.2f} ({case} of {len(ranking)})"
        start, end = typical_year(observed["q_mm"])
        hydrograph = plots.hydrograph(observed["q_mm"].loc[start:end],
                                      {m: s.loc[start:end] for m, s in sims.items()}, title,
                                      observed["precip_mm"].loc[start:end])
        save(hydrograph, f"F6_hydrograph_{case}")
        if case != "median":
            compact_hydrograph(hydrograph)
            save_for_poster(hydrograph, f"F6_hydrograph_{case}", (4.9, 2.0))
        save(plots.fdc_plot(observed["q_mm"], sims, title), f"F7_fdc_{case}")


def skill_map(metrics: pd.DataFrame) -> None:
    import geopandas as gpd

    shapes = gpd.read_file(next(SHAPES.glob("**/*basin_shapes.shp"))).set_index("gauge_id")
    # 0.003 degrees are 0.1 mm on the poster, and the file goes from 12 MB to a fraction of one.
    shapes["geometry"] = shapes.simplify(0.003)
    skill = metrics[metrics["model"] == BEST].set_index("catchment_id")["KGE"]
    figure = plots.skill_map(shapes, skill)
    save(figure, "F1_map")
    save_for_poster(figure, "F1_map", (4.9, 2.7))


def main() -> None:
    save(diagrams.architecture(), "F2_architecture")
    save(diagrams.hybrid_workflow(), "F3_hybrid")
    metrics = load_metrics()
    names = pd.read_csv("data/catchments.csv", index_col="catchment_id")["name"]
    skill_map(metrics)
    scheme = plots.loco_scheme(TRAIN, TEST, len(names))
    save(scheme, "F4_validation")
    save_for_poster(scheme, "F4_validation", (4.9, 2.0))
    save(plots.metric_boxplot(metrics, "NSE"), "F5_nse")
    boxplot = plots.metric_boxplot(metrics, "KGE")
    save(boxplot, "F5_kge")
    save_for_poster(boxplot, "F5_kge", (4.9, 3.1))
    catchment_figures(metrics, names)
    distance = plots.skill_vs_distance(metrics, BEST)
    save(distance, "F8_distance")
    save_for_poster(distance, "F8_distance", (4.9, 2.6))
    importance = pd.read_csv(IMPORTANCE, index_col="feature")["r2_drop"]
    save(plots.feature_importance(importance), "F9_importance")
    save_for_poster(plots.feature_importance(importance, top=5), "F9_importance", (4.9, 1.6))
    table = plots.metrics_summary_table(metrics).rename(index=plots.model_label)
    table.to_csv(TABLES / "T1_metrics.csv")
    print(table.to_string())


if __name__ == "__main__":
    main()
