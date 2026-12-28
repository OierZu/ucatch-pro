"""Draws the banner of the README, docs/images/banner.svg.

Usage: python scripts/make_banner.py

The curves are real: a year of Villaverde de Arcayos, measured and simulated by the hybrid model,
which never saw that gauge. Needs the outputs of scripts/run_experiment.py for exp03_tuned.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
from matplotlib import rc_context
from matplotlib.figure import Figure
from matplotlib.patches import FancyBboxPatch

DATASET = Path("data/processed/dataset_v1.parquet")
SIMULATIONS = Path("reports/tables/exp03_tuned_simulations.parquet")
OUTPUT = Path("docs/images/banner.svg")
CATCHMENT, YEAR = "camelses_2104", ("2012-11-01", "2013-07-15")
WIDTH, HEIGHT = 12.8, 4.2  # inches, and also the units of the drawing
NAVY, SKY, WHITE = "#12304f", "#5aa9f8", "#ffffff"


def banner(observed: pd.Series, simulated: pd.Series) -> Figure:
    fig = Figure(figsize=(WIDTH, HEIGHT), facecolor="none")
    ax = fig.add_axes((0, 0, 1, 1))
    ax.set(xlim=(0, WIDTH), ylim=(0, HEIGHT))
    ax.axis("off")
    card = FancyBboxPatch((0, 0), WIDTH, HEIGHT, boxstyle="round,pad=0,rounding_size=0.2", fc=NAVY, lw=0)
    ax.add_patch(card)

    x = [WIDTH * i / (len(observed) - 1) for i in range(len(observed))]
    scale = 1.95 / max(observed.max(), simulated.max())
    base = 0.12
    area = ax.fill_between(x, 0, base + scale * simulated.to_numpy(), color=SKY, alpha=0.35, lw=0)
    lines = [*ax.plot(x, base + scale * simulated.to_numpy(), color=SKY, lw=2),
             *ax.plot(x, base + scale * observed.to_numpy(), color=WHITE, lw=1.6)]
    for artist in (area, *lines):
        artist.set_clip_path(card)

    ax.text(0.6, 3.38, "U-CATCH PRO", color=WHITE, fontsize=50, weight="bold", va="center")
    ax.text(0.63, 2.68, "Streamflow for rivers that nobody measures", color="#cfe3fb", fontsize=21,
            va="center")
    for y, colour, label in ((3.55, WHITE, "measured"), (3.2, SKY, "simulated without the gauge")):
        ax.plot([8.75, 9.15], [y, y], color=colour, lw=3, solid_capstyle="round")
        ax.text(9.3, y, label, color=WHITE, fontsize=14, va="center")
    return fig


def main() -> None:
    data = pd.read_parquet(DATASET)
    observed = data.loc[data["catchment_id"] == CATCHMENT, "q_mm"].loc[YEAR[0]:YEAR[1]]
    simulated = pd.read_parquet(SIMULATIONS).loc[CATCHMENT]["hybrid_continuous_rf"].loc[YEAR[0]:YEAR[1]]
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with rc_context({"svg.hashsalt": "banner"}):  # same input, same file
        banner(observed, simulated).savefig(OUTPUT, metadata={"Date": None})
    print(OUTPUT)


if __name__ == "__main__":
    main()
