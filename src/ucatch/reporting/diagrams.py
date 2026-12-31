"""Poster diagrams (F2 architecture, F3 hybrid workflow), drawn with matplotlib like the plots."""

from __future__ import annotations

from matplotlib.axes import Axes
from matplotlib.figure import Figure
from matplotlib.patches import FancyBboxPatch

from ucatch.reporting.plots import ALERT_COLOUR, INK, MODEL_STYLE, MUTED

NEUTRAL, NEUTRAL_EDGE = "#f3f4f6", "#b8bcc4"
PHYSICAL, HYBRID = MODEL_STYLE["scs_cn_continuous"][1], MODEL_STYLE["hybrid_continuous_rf"][1]

# Top to bottom, as in the import-linter contract of pyproject.toml. Packages in the same row are
# independent of each other.
LAYERS: list[list[tuple[str, str]]] = [
    [("gui", "Windows and plots (PySide6)")],
    [("services", "Simulate a catchment, run an experiment, build the dataset")],
    [("reporting", "Figures, CSV, Excel, PDF"), ("project", "Project files")],
    [("regional", "Donor catchments, hybrid model, reliability warnings")],
    [("hydro", "SCS-CN, PET"), ("ml", "RF, XGB, SVR, ANN"), ("gis", "Map files"), ("data", "CAMELS-ES")],
    [("evaluation", "KGE, NSE, flow duration curves")],
    [("core", "Shared entities and units")],
]


def _canvas(width: float, height: float) -> tuple[Figure, Axes]:
    """One data unit is one inch, so boxes and text keep their proportions."""
    fig = Figure(figsize=(width, height))
    ax = fig.add_axes((0, 0, 1, 1))
    ax.set(xlim=(0, width), ylim=(0, height))
    ax.axis("off")
    return fig, ax


def _box(ax: Axes, x: float, y: float, w: float, h: float, title: str, detail: str = "",
         colour: str | None = None) -> None:
    """Box with its lower left corner at (x, y). Coloured boxes are models or warnings."""
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.06",
                                lw=1.6 if colour else 1,
                                facecolor=f"{colour}1f" if colour else NEUTRAL,
                                edgecolor=colour or NEUTRAL_EDGE))
    lines = detail.count("\n") + 1 if detail else 0
    centre = y + h / 2
    ax.text(x + w / 2, centre + 0.085 * lines, title, ha="center", va="center", weight="bold",
            fontsize=10, color=INK)
    if detail:
        ax.text(x + w / 2, centre - 0.1, detail, ha="center", va="center", fontsize=8.5, color=INK,
                linespacing=1.25)


def _arrow(ax: Axes, start: tuple[float, float], end: tuple[float, float], colour: str = MUTED) -> None:
    ax.annotate("", xy=end, xytext=start,
                arrowprops={"arrowstyle": "-|>", "color": colour, "lw": 1.4, "shrinkA": 0, "shrinkB": 1})


def architecture() -> Figure:
    """The seven layers of the code (poster F2)."""
    height, gap, left, right = 0.5, 0.12, 0.55, 6.9
    fig, ax = _canvas(7, len(LAYERS) * (height + gap) + 0.1)
    top = len(LAYERS) * (height + gap) + 0.05
    for row, packages in enumerate(LAYERS):
        y = top - (row + 1) * (height + gap) + gap / 2
        width = (right - left - gap * (len(packages) - 1)) / len(packages)
        for column, (name, content) in enumerate(packages):
            _box(ax, left + column * (width + gap), y, width, height, name, content)
    _arrow(ax, (0.38, top - gap), (0.38, gap))
    ax.text(0.2, top / 2, "Imports only go down", rotation=90, ha="center", va="center",
            fontsize=9, color=MUTED)
    return fig


def hybrid_workflow() -> Figure:
    """From the inputs to the flow and its warning (poster F3)."""
    fig, ax = _canvas(7, 3.2)
    width, height, top, bottom = 1.75, 1.05, 2.05, 0.1
    left, middle, right = 0.1, 2.625, 5.15
    _box(ax, left, top, width, height, "Target catchment", "Rain, temperature, PET\nand 6 descriptors")
    _box(ax, left, bottom, width, height, "10 similar catchments", "Parameters calibrated\non 1991-2010")
    _box(ax, middle, top, width, height, "Random Forest", "Trained on the\nother catchments", HYBRID)
    _box(ax, middle, bottom, width, height, "SCS-CN", "Soil store, quick flow\nand baseflow", PHYSICAL)
    _box(ax, right, top, width, height, "Daily streamflow", "mm/day, no local\ncalibration")
    _box(ax, right, bottom, width, height, "Reliability warning",
         "Unlike the training set?\nToo dry?", ALERT_COLOUR)

    upper, lower = top + height / 2, bottom + height / 2
    _arrow(ax, (left + width, upper), (middle, upper))
    _arrow(ax, (left + width, top + 0.12), (middle, bottom + height - 0.12))
    _arrow(ax, (left + width, lower), (middle, lower))
    _arrow(ax, (middle + width, upper), (right, upper))
    _arrow(ax, (middle + width, lower), (right, lower))
    x = middle + width / 2
    _arrow(ax, (x, bottom + height), (x, top), PHYSICAL)
    _arrow(ax, (right + width / 2, bottom + height), (right + width / 2, top), ALERT_COLOUR)
    ax.text(x + 0.1, (bottom + height + top) / 2, "Simulated flow,\none more input", va="center",
            fontsize=9, color=INK)
    return fig
