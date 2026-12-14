"""Figure builders WITHOUT Qt: they return matplotlib.figure.Figure.

The same function feeds the GUI canvas and the poster figures (scripts/make_figures.py).
"""

from __future__ import annotations

import pandas as pd
from matplotlib.figure import Figure

from ucatch.evaluation.fdc import flow_duration_curve


def hydrograph(obs: pd.Series | None, sims: dict[str, pd.Series],
               title: str = "", precip: pd.Series | None = None) -> Figure:
    fig = Figure(figsize=(10, 4), layout="constrained")
    ax = fig.add_subplot()
    if obs is not None:
        ax.plot(obs.index, obs.to_numpy(), color="black", lw=1.2, label="Observed")
    for name, s in sims.items():
        ax.plot(s.index, s.to_numpy(), lw=1.0, label=name)
    ax.set_ylabel("Streamflow (mm/day)")
    ax.set_title(title)
    if precip is not None:
        ax2 = ax.twinx()
        ax2.bar(precip.index, precip.to_numpy(), color="tab:blue", alpha=0.3, width=1.0)
        ax2.invert_yaxis()
        ax2.set_ylabel("Precipitation (mm)")
    ax.legend(loc="upper right", frameon=False)
    return fig


def fdc_plot(obs: pd.Series | None, sims: dict[str, pd.Series]) -> Figure:
    fig = Figure(figsize=(5, 4), layout="constrained")
    ax = fig.add_subplot()
    if obs is not None:
        f = flow_duration_curve(obs)
        ax.plot(f["exceedance_pct"], f["q"], color="black", label="Observed")
    for name, s in sims.items():
        f = flow_duration_curve(s)
        ax.plot(f["exceedance_pct"], f["q"], label=name)
    ax.set_yscale("log")
    ax.set_xlabel("Exceedance probability (%)")
    ax.set_ylabel("Streamflow (mm/day)")
    ax.legend(frameon=False)
    return fig


def metric_boxplot(cv_results: pd.DataFrame, metric: str = "KGE") -> Figure:
    """Distribution of the LOCO metric per model: the key poster figure."""
    fig = Figure(figsize=(6, 4), layout="constrained")
    ax = fig.add_subplot()
    models = sorted(cv_results["model"].unique())
    ax.boxplot([cv_results.loc[cv_results["model"] == m, metric] for m in models],
               tick_labels=models)
    ax.set_ylabel(f"{metric} (Leave-One-Catchment-Out)")
    return fig
