"""Draws the banner of the README and the hydrograph on top of the poster.

Usage: python scripts/make_banner.py

The curves are real: a year of Villaverde de Arcayos, measured and simulated by the hybrid model,
which never saw that gauge. Needs the outputs of scripts/run_experiment.py for exp03_tuned.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
from matplotlib import rc_context
from matplotlib.artist import Artist
from matplotlib.axes import Axes
from matplotlib.figure import Figure
from matplotlib.patches import FancyBboxPatch

DATASET = Path("data/processed/dataset_v1.parquet")
SIMULATIONS = Path("reports/tables/exp03_tuned_simulations.parquet")
BANNER = Path("docs/images/banner.svg")
POSTER = Path("reports/poster/figures/hydrograph.svg")
CATCHMENT, YEAR = "camelses_2104", ("2012-11-01", "2013-07-15")
WIDTH, HEIGHT = 12.8, 4.2  # inches, and also the units of the drawing
NAVY, SKY, WHITE = "#12304f", "#5aa9f8", "#ffffff"


def canvas(width: float, height: float) -> tuple[Figure, Axes]:
    fig = Figure(figsize=(width, height), facecolor="none")
    ax = fig.add_axes((0, 0, 1, 1))
    ax.set(xlim=(0, width), ylim=(0, height))
    ax.axis("off")
    return fig, ax


def draw_curves(ax: Axes, observed: pd.Series, simulated: pd.Series, width: float,
                height: float) -> list[Artist]:
    """Both flows from edge to edge, `height` being the highest peak."""
    x = [width * i / (len(observed) - 1) for i in range(len(observed))]
    base = 0.12
    scale = (height - base) / max(observed.max(), simulated.max())
    return [ax.fill_between(x, 0, base + scale * simulated.to_numpy(), color=SKY, alpha=0.35, lw=0),
            *ax.plot(x, base + scale * simulated.to_numpy(), color=SKY, lw=2),
            *ax.plot(x, base + scale * observed.to_numpy(), color=WHITE, lw=1.6)]


def banner(observed: pd.Series, simulated: pd.Series) -> Figure:
    fig, ax = canvas(WIDTH, HEIGHT)
    card = FancyBboxPatch((0, 0), WIDTH, HEIGHT, boxstyle="round,pad=0,rounding_size=0.2", fc=NAVY, lw=0)
    ax.add_patch(card)
    for artist in draw_curves(ax, observed, simulated, WIDTH, 2.07):
        artist.set_clip_path(card)

    ax.text(0.6, 3.38, "U-CATCH PRO", color=WHITE, fontsize=50, weight="bold", va="center")
    ax.text(0.63, 2.68, "Streamflow for rivers that nobody measures", color="#cfe3fb", fontsize=21,
            va="center")
    for y, colour, label in ((3.55, WHITE, "measured"), (3.2, SKY, "simulated without the gauge")):
        ax.plot([8.75, 9.15], [y, y], color=colour, lw=3, solid_capstyle="round")
        ax.text(9.3, y, label, color=WHITE, fontsize=14, va="center")
    return fig


def poster_hydrograph(observed: pd.Series, simulated: pd.Series) -> Figure:
    """Only the curves: the poster writes the text in HTML."""
    fig, ax = canvas(12, 1.3)
    draw_curves(ax, observed, simulated, 12, 1.25)
    return fig


def main() -> None:
    data = pd.read_parquet(DATASET)
    observed = data.loc[data["catchment_id"] == CATCHMENT, "q_mm"].loc[YEAR[0]:YEAR[1]]
    simulated = pd.read_parquet(SIMULATIONS).loc[CATCHMENT]["hybrid_continuous_rf"].loc[YEAR[0]:YEAR[1]]
    for draw, path in ((banner, BANNER), (poster_hydrograph, POSTER)):
        path.parent.mkdir(parents=True, exist_ok=True)
        with rc_context({"svg.hashsalt": path.stem}):  # same input, same file
            draw(observed, simulated).savefig(path, metadata={"Date": None})
        print(path)


if __name__ == "__main__":
    main()
