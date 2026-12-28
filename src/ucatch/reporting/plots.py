"""Figure builders WITHOUT Qt: they return matplotlib.figure.Figure.

The same function feeds the GUI canvas and the poster figures (scripts/make_figures.py).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import numpy as np
import pandas as pd
from matplotlib.axes import Axes
from matplotlib.dates import ConciseDateFormatter
from matplotlib.figure import Figure
from matplotlib.patches import Patch

from ucatch.evaluation.fdc import flow_duration_curve

if TYPE_CHECKING:
    from geopandas import GeoDataFrame

# A model keeps its colour in every figure, whatever else is plotted next to it.
MODEL_STYLE = {
    "scs_cn_continuous": ("SCS-CN", "#257de0"),
    "random_forest": ("Random Forest", "#f47230"),
    "hybrid_continuous_rf": ("Hybrid SCS-CN + RF", "#00b894"),
    "xgboost": ("XGBoost", "#f2a600"),
    "hybrid_continuous_xgb": ("Hybrid SCS-CN + XGB", "#ee7fac"),
    "svr": ("SVR", "#008a17"),
    "ann": ("Neural network", "#6a4ce2"),
    "efas_v5": ("EFASv5 (reference)", "#9a9a9a"),
}
FEATURE_LABELS = {
    "q_scscn": "SCS-CN flow", "precip_mm": "Rain today", "tmean_c": "Temperature", "pet_mm": "PET",
    "tmean_c_30d": "Temperature, 30 days", "pet_mm_30d": "PET, 30 days",
    **{f"precip_{n}d": f"Rain, {n} days" for n in (3, 7, 30, 90, 365)},
    "area_km2": "Area", "mean_elev_m": "Elevation", "mean_slope_pct": "Slope", "cn_mean": "Curve number",
    "forest_frac": "Forest fraction", "aridity_index": "Aridity index",
}
INK, MUTED, GRID = "#191919", "#666666", "#e3e3e3"
OK_COLOUR, ALERT_COLOUR = "#0072B2", "#D55E00"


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
    boxes = ax.boxplot([groups[m] for m in models], orientation="horizontal", patch_artist=True,
                       tick_labels=[model_label(m) for m in models], widths=0.55,
                       medianprops={"color": INK, "lw": 2}, flierprops={"markersize": 4})
    for box, m in zip(boxes["boxes"], models, strict=True):
        box.set(facecolor=MODEL_STYLE.get(m, (m, "white"))[1], alpha=0.55)
    lowest = min(g.min() for g in groups.values())
    if lowest < floor:
        ax.set_xlim(floor, 1.0)
        for y, m in enumerate(models, start=1):
            if hidden := int((groups[m] < floor).sum()):
                ax.text(floor + 0.02, y + 0.28, f"{hidden} below {floor:g}", fontsize=8, color=MUTED)
    ax.spines[["top", "right"]].set_visible(False)
    ax.set_xlabel(f"{metric} in held-out catchments (n = {len(groups[models[0]])})")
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
    for mask, colour, label in ((~flagged, OK_COLOUR, "No warning"), (flagged, ALERT_COLOUR, "Warning")):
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


def skill_by_dryness(kge: pd.Series, runoff_ratio: pd.Series, dry_below: float = 0.2,
                     floor: float = -1.0) -> Figure:
    """One dot per held-out catchment, dry ones apart, with the failures (KGE below 0) in orange.

    Values below `floor` are drawn on it as triangles. The vertical scatter has no meaning.
    """
    fig = Figure(figsize=(6, 3), layout="constrained")
    ax = fig.add_subplot()
    dry = runoff_ratio.loc[kge.index] < dry_below
    groups = [(kge[~dry], "The other"), (kge[dry], "Dry")]
    for y, (values, _) in enumerate(groups):
        values = values.sort_values()
        heights = y + 0.13 * (np.arange(len(values)) % 3 - 1)
        for failed, colour in ((False, OK_COLOUR), (True, ALERT_COLOUR)):
            for below, marker in ((False, "o"), (True, "v")):
                chosen = ((values < 0) == failed) & ((values < floor) == below)
                ax.scatter(values[chosen].clip(lower=floor), heights[chosen], color=colour, marker=marker,
                           s=34, edgecolor="white", lw=0.6, zorder=3)
    ax.axvline(0, color=MUTED, lw=1, ls="--", zorder=1)
    ax.set_yticks(range(len(groups)), [f"{label} {len(values)}" for values, label in groups])
    ax.set_ylim(-0.5, len(groups) - 0.5)
    ax.set_xlim(floor - 0.08, 1)
    ax.tick_params(axis="y", length=0)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.set_xlabel("KGE of the hybrid model")
    return fig


def feature_importance(importances: pd.Series, top: int = 10) -> Figure:
    """Horizontal bar chart of the top features, e.g. sklearn permutation importance (poster F9)."""
    data = importances.sort_values().tail(top)
    fig = Figure(figsize=(5, 4), layout="constrained")
    ax = fig.add_subplot()
    ax.barh([FEATURE_LABELS.get(f, f) for f in data.index], data.to_numpy(), color=OK_COLOUR, height=0.6)
    ax.set_xlabel("Drop in R2 when the feature is shuffled")
    ax.spines[["top", "right"]].set_visible(False)
    return fig


def skill_map(boundaries: GeoDataFrame, skill: pd.Series, metric: str = "KGE") -> Figure:
    """Held-out catchments coloured by their skill (poster F1).

    `boundaries` is indexed by catchment_id, in degrees. Those without a value in `skill` are drawn
    in grey, as background. Skill below 0 has its own colour because it means failure.
    """
    fig = Figure(figsize=(9, 4.6), layout="constrained")
    ax = fig.add_subplot()
    shapes = boundaries.join(skill.rename("skill"))
    # Largest first, so that a nested catchment stays visible on top of the one that contains it.
    shapes = shapes.loc[shapes.to_crs("EPSG:3035").area.sort_values(ascending=False).index]
    shapes[shapes["skill"].isna()].plot(ax=ax, color="#ececec", edgecolor="white", lw=0.3)
    shapes[shapes["skill"] < 0].plot(ax=ax, color=ALERT_COLOUR, edgecolor="white", lw=0.4)
    shapes[shapes["skill"] >= 0].plot(ax=ax, column="skill", cmap="Blues", vmin=-0.2, vmax=0.9,
                                      edgecolor="white", lw=0.4, legend=True,
                                      legend_kwds={"label": metric, "shrink": 0.8,
                                                   "boundaries": [0, 0.2, 0.4, 0.6, 0.8, 0.9],
                                                   "ticks": [0, 0.2, 0.4, 0.6, 0.8]})
    west, south, east, north = shapes[shapes["skill"].notna()].total_bounds
    ax.set_xlim(west - 0.4, east + 0.4)
    ax.set_ylim(south - 0.9, north + 0.4)  # room for the legend
    ax.set_xlabel("Longitude (degrees)")
    ax.set_ylabel("Latitude (degrees)")
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(handles=[Patch(color=ALERT_COLOUR, label=f"{metric} below 0"),
                       Patch(color="#ececec", label="CAMELS-ES, not used")],
              loc="lower left", ncols=2, edgecolor="none", framealpha=0.9)
    return fig


def catchment_map(boundaries: GeoDataFrame, values: pd.Series, label: str, selected: str | None = None,
                  extra: GeoDataFrame | None = None) -> Figure:
    """Catchments coloured by any quantity; the ones without a value stay grey.

    `selected` gets a thick outline and `extra` (the boundary of the user's project) a dashed one.
    """
    fig = Figure(figsize=(9, 5), layout="constrained")
    ax = fig.add_subplot()
    shapes = boundaries.join(values.rename("value"))
    # Largest first, so that a nested catchment stays visible on top of the one that contains it.
    shapes = shapes.loc[shapes.to_crs("EPSG:3035").area.sort_values(ascending=False).index]
    shapes[shapes["value"].isna()].plot(ax=ax, color="#ececec", edgecolor="white", lw=0.3)
    shapes[shapes["value"].notna()].plot(ax=ax, column="value", cmap="Blues", edgecolor=MUTED, lw=0.4,
                                         legend=True, legend_kwds={"label": label, "shrink": 0.8})
    frame = [shapes[shapes["value"].notna()]]
    if selected in shapes.index:
        shapes.loc[[selected]].boundary.plot(ax=ax, color=ALERT_COLOUR, lw=2)
        frame.append(shapes.loc[[selected]])
    if extra is not None:
        extra.to_crs(boundaries.crs).boundary.plot(ax=ax, color=INK, lw=1.8, ls="--")
        frame.append(extra.to_crs(boundaries.crs))
    boxes = np.array([part.total_bounds for part in frame])
    ax.set_xlim(boxes[:, 0].min() - 0.3, boxes[:, 2].max() + 0.3)
    ax.set_ylim(boxes[:, 1].min() - 0.3, boxes[:, 3].max() + 0.3)
    ax.set_xlabel("Longitude (degrees)")
    ax.set_ylabel("Latitude (degrees)")
    ax.spines[["top", "right"]].set_visible(False)
    return fig


def donor_weights(donors: pd.DataFrame) -> Figure:
    """Weight of each donor catchment, most similar on top. Columns: name, weight."""
    data = donors.sort_values("weight")
    fig = Figure(figsize=(7, 4), layout="constrained")
    ax = fig.add_subplot()
    bars = ax.barh(data["name"], 100 * data["weight"], color=OK_COLOUR, height=0.6)
    ax.bar_label(bars, fmt="%.0f %%", padding=3, color=INK)
    ax.set_xlabel("Weight in the transferred hydrograph (%)")
    ax.spines[["top", "right"]].set_visible(False)
    return fig


def loco_scheme(train_period: tuple[str, str], test_period: tuple[str, str],
                n_catchments: int, shown: int = 6) -> Figure:
    """Which data each fold uses: unseen catchment and unseen period (poster F4)."""
    fig = Figure(figsize=(7, 3.2), layout="constrained")
    ax = fig.add_subplot()
    start, middle, end = (pd.Timestamp(d).year + pd.Timestamp(d).day_of_year / 365
                          for d in (train_period[0], test_period[0], test_period[1]))
    held_out = shown // 2
    for row in range(shown):
        target = row == held_out
        ax.barh(row, middle - start, left=start, height=0.75, color="#ececec" if target else OK_COLOUR)
        ax.barh(row, end - middle, left=middle, height=0.75, color=ALERT_COLOUR if target else "#ececec",
                edgecolor="white")
    labels = [f"Catchment {i + 1}" for i in range(shown - 1)] + [f"Catchment {n_catchments}"]
    labels[held_out], labels[-2] = "Held out", "..."
    ax.set_yticks(range(shown), labels)
    ax.invert_yaxis()
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.tick_params(axis="y", length=0)
    ax.set_xlabel(f"Hydrological year (repeated {n_catchments} times)")
    fig.legend(handles=[Patch(color=OK_COLOUR, label="Training"), Patch(color=ALERT_COLOUR, label="Test"),
                        Patch(color="#ececec", label="Not used")],
               loc="outside upper center", ncols=3, frameon=False)
    return fig
