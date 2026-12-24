"""Figure builders WITHOUT Qt: they return matplotlib.figure.Figure.

The same function feeds the GUI canvas and the poster figures (scripts/make_figures.py).
"""

from __future__ import annotations

import pandas as pd
from matplotlib.axes import Axes
from matplotlib.dates import ConciseDateFormatter
from matplotlib.figure import Figure

from ucatch.evaluation.fdc import flow_duration_curve

# A model keeps its colour in every figure, whatever else is plotted next to it.
MODEL_STYLE = {
    "scs_cn_continuous": ("SCS-CN", "#257de0"),
    "random_forest": ("Random Forest", "#f47230"),
    "hybrid_continuous_rf": ("Hybrid SCS-CN + RF", "#00b894"),
    "xgboost": ("XGBoost", "#f2a600"),
    "hybrid_continuous_xgb": ("Hybrid SCS-CN + XGB", "#ee7fac"),
}
INK, MUTED, GRID = "#191919", "#666666", "#e3e3e3"


def model_label(name: str) -> str:
    return MODEL_STYLE.get(name, (name, None))[0]


def _style(name: str) -> dict[str, object]:
    label, color = MODEL_STYLE.get(name, (name, None))
    return {"label": label} | ({"color": color} if color else {})


def _clean(ax: Axes) -> None:
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", color=GRID, lw=0.8)
    ax.set_axisbelow(True)


def hydrograph(obs: pd.Series | None, sims: dict[str, pd.Series],
               title: str = "", precip: pd.Series | None = None, log: bool = False) -> Figure:
    """Daily flows, with the rainfall in its own panel on top when it is given."""
    fig = Figure(figsize=(10, 5), layout="constrained")
    if precip is not None:
        rain, ax = fig.subplots(2, 1, sharex=True, height_ratios=[1, 3.5])
        rain.fill_between(precip.index, precip.to_numpy(), step="mid", color=MUTED, lw=0)
        rain.set_ylim(bottom=0)
        rain.invert_yaxis()
        rain.set_ylabel("Rain (mm)")
        rain.spines[["bottom", "right"]].set_visible(False)
        rain.tick_params(axis="x", length=0)
    else:
        ax = fig.add_subplot()
    if obs is not None:
        ax.plot(obs.index, obs.to_numpy(), color=INK, lw=1.4, label="Observed")
    for name, s in sims.items():
        ax.plot(s.index, s.to_numpy(), lw=1.3, alpha=0.9, **_style(name))
    ax.set_ylabel("Streamflow (mm/day)")
    ax.margins(x=0.01)
    ax.xaxis.set_major_formatter(ConciseDateFormatter(ax.xaxis.get_major_locator()))
    if log:
        ax.set_yscale("log")
    else:
        ax.set_ylim(bottom=0)
    _clean(ax)
    if title:
        fig.suptitle(title, color=INK, fontsize=11)
    fig.align_ylabels()
    fig.legend(*ax.get_legend_handles_labels(), loc="outside lower center", ncols=6, frameon=False)
    return fig


def fdc_plot(obs: pd.Series | None, sims: dict[str, pd.Series], title: str = "") -> Figure:
    """Flow duration curves on a log axis. Days with zero flow cannot be drawn there and are left out."""
    fig = Figure(figsize=(7, 5), layout="constrained")
    ax = fig.add_subplot()
    curves = [(s, {"lw": 1.8} | _style(name)) for name, s in sims.items()]
    if obs is not None:
        curves.insert(0, (obs, {"lw": 2.0, "color": INK, "label": "Observed"}))
    for series, style in curves:
        f = flow_duration_curve(series)
        f = f[f["q"] > 0]
        ax.plot(f["exceedance_pct"], f["q"], **style)
    ax.set_yscale("log")
    ax.set_xlim(0, 100)
    ax.set_xlabel("Exceedance probability (%)")
    ax.set_ylabel("Streamflow (mm/day)")
    _clean(ax)
    if title:
        ax.set_title(title, color=INK, fontsize=11)
    ax.legend(frameon=False)
    return fig


def metric_boxplot(cv_results: pd.DataFrame, metric: str = "KGE", floor: float = -1.0) -> Figure:
    """Distribution of the LOCO metric per model, best median on top: the key poster figure.

    The axis stops at `floor`; catchments below it are counted next to the box instead of
    squeezing the rest of the figure.
    """
    groups = {m: g[metric].dropna() for m, g in cv_results.groupby("model")}
    models = sorted(groups, key=lambda m: groups[m].median())
    fig = Figure(figsize=(7, 0.5 * len(models) + 1.2), layout="constrained")
    ax = fig.add_subplot()
    ax.boxplot([groups[m] for m in models], orientation="horizontal", tick_labels=models)
    lowest = min(g.min() for g in groups.values())
    if lowest < floor:
        ax.set_xlim(floor, 1.0)
        for y, m in enumerate(models, start=1):
            if hidden := int((groups[m] < floor).sum()):
                ax.text(floor + 0.02, y + 0.28, f"{hidden} below {floor:g}", fontsize=8, color="dimgrey")
    ax.set_xlabel(f"{metric} (Leave-One-Catchment-Out)")
    return fig


def metrics_summary_table(cv_results: pd.DataFrame,
                          metrics: tuple[str, ...] = ("NSE", "KGE", "PBIAS", "RMSE", "MAE", "R2"),
                          ) -> pd.DataFrame:
    """Median [IQR] per model across held-out catchments (poster table T1)."""
    def fmt(s: pd.Series) -> str:
        q1, med, q3 = s.quantile([0.25, 0.5, 0.75])
        return f"{med:.2f} [{q1:.2f}, {q3:.2f}]"

    return cv_results.groupby("model")[list(metrics)].agg(fmt)


def skill_vs_distance(cv_results: pd.DataFrame, model: str, metric: str = "KGE",
                      floor: float = -1.0) -> Figure:
    """Skill of each held-out catchment against its distance to the training set (poster F8).

    cv_results is the table written by scripts/run_experiment.py. The steps are the median of each
    third of the catchments by distance. Values below `floor` are drawn on it as triangles.
    """
    data = cv_results[cv_results["model"] == model]
    fig = Figure(figsize=(6, 4), layout="constrained")
    ax = fig.add_subplot()
    flagged = data["reliability"] != "ok"
    for mask, colour, label in ((~flagged, "#0072B2", "No warning"), (flagged, "#D55E00", "Warning")):
        for below, marker in ((False, "o"), (True, "v")):
            part = data[mask & ((data[metric] < floor) == below)]
            ax.scatter(part["distance"], part[metric].clip(lower=floor), color=colour, marker=marker,
                       s=28, label=None if below else label, zorder=3)
    for i, (_, third) in enumerate(data.groupby(pd.qcut(data["distance"], 3), observed=True)):
        ax.hlines(third[metric].median(), third["distance"].min(), third["distance"].max(),
                  color="black", lw=2, label="Median of each third" if i == 0 else None)
    ax.axhline(0, color="lightgrey", lw=0.8, zorder=0)
    ax.set_xlabel("Mahalanobis distance to training catchments")
    ax.set_ylabel(f"{metric} (LOCO)")
    fig.legend(loc="outside upper center", ncols=3, frameon=False)
    return fig


def feature_importance(importances: pd.Series, top: int = 10) -> Figure:
    """Horizontal bar chart of the top features, e.g. sklearn permutation importance (poster F9)."""
    data = importances.sort_values().tail(top)
    fig = Figure(figsize=(5, 4), layout="constrained")
    ax = fig.add_subplot()
    ax.barh(data.index, data.to_numpy())
    ax.set_xlabel("Permutation importance")
    return fig
