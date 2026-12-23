"""Export results to CSV / Excel / PDF."""

from __future__ import annotations

import textwrap
from pathlib import Path

import pandas as pd
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.figure import Figure

from ucatch.core.exceptions import UCatchError
from ucatch.reporting import plots
from ucatch.reporting.simulation_run import SimulationRun

A4_LANDSCAPE = (11.7, 8.3)


def to_csv(df: pd.DataFrame, path: Path) -> Path:
    df.to_csv(path, index=True)
    return path


def to_excel(sheets: dict[str, pd.DataFrame], path: Path) -> Path:
    with pd.ExcelWriter(path, engine="openpyxl") as writer:
        for name, df in sheets.items():
            df.to_excel(writer, sheet_name=name[:31])
            sheet = writer.sheets[name[:31]]
            sheet.freeze_panes = "B2"
            for column in sheet.columns:
                width = max(len(str(cell.value or "")) for cell in column[:50])
                sheet.column_dimensions[column[0].column_letter].width = min(width + 2, 60)
    return path


def figures_to_pdf(figures: list[Figure], path: Path) -> Path:
    with PdfPages(path) as pdf:
        for fig in figures:
            pdf.savefig(fig)
    return path


def export_run(run: SimulationRun, path: Path) -> Path:
    """Write one simulation in the format given by the file extension.

    csv: daily series. xlsx: summary, metrics, daily series and flow duration curve. pdf: a report
    with the figures. The reliability flag is in all of them, so a result never travels without it.
    """
    try:
        match path.suffix.lower():
            case ".csv":
                return to_csv(run.daily_table(), path)
            case ".xlsx":
                daily = run.daily_table()
                daily.index = daily.index.date  # plain dates, without 00:00:00
                return to_excel({"Summary": run.summary_table(), "Metrics": run.metrics_table(),
                                 "Daily flows": daily.rename_axis("date"),
                                 "Flow duration curve": run.fdc_table()}, path)
            case ".pdf":
                return figures_to_pdf(_report_pages(run), path)
    except OSError as exc:  # typically the file is open in Excel
        raise UCatchError(f"Could not write {path.name}: {exc.strerror or exc}") from exc
    raise UCatchError(f"Unsupported format '{path.suffix}'. Use .csv, .xlsx or .pdf")


def _report_pages(run: SimulationRun) -> list[Figure]:
    pages = [_summary_page(run),
             plots.hydrograph(run.observed_q_mm, run.simulated, f"{run.target.name}: daily streamflow",
                              run.precip_mm),
             plots.fdc_plot(run.observed_q_mm, run.simulated, f"{run.target.name}: flow duration curve")]
    for page in pages:
        page.set_size_inches(A4_LANDSCAPE)
    return pages


def _summary_page(run: SimulationRun) -> Figure:
    fig = Figure(figsize=A4_LANDSCAPE)
    fig.text(0.06, 0.92, f"U-CATCH PRO: {run.target.name}", fontsize=18, weight="bold", color=plots.INK)
    index = run.precip_mm.index
    d = run.target.descriptors
    lines = [f"Simulated as ungauged, {index[0]:%Y-%m-%d} to {index[-1]:%Y-%m-%d}. "
             f"Trained on {run.training_summary}.",
             f"Area {d.area_km2:.1f} km², mean elevation {d.mean_elev_m:.0f} m, slope "
             f"{d.mean_slope_pct:.1f} %, CN {d.cn_mean:.1f}, forest {d.forest_frac:.0%}"
             + (f", aridity {d.aridity_index:.2f}." if d.aridity_index is not None else "."),
             "", f"Reliability: {run.reliability.value.upper()}", *run.reasons, *run.notes]
    wrapped = "\n".join(textwrap.fill(line, 120) for line in lines)
    fig.text(0.06, 0.88, wrapped, fontsize=10.5, va="top", linespacing=1.5, color=plots.INK)

    metrics = run.metrics_table()
    height = 0.05 * (len(metrics) + 1)
    top = 0.82 - 0.028 * (wrapped.count("\n") + 1)
    ax = fig.add_axes((0.06, top - height, 0.88, height))
    ax.axis("off")
    cells = [[plots.model_label(name), *(f"{v:.2f}" for v in row)]
             for name, row in zip(metrics.index, metrics.to_numpy(float), strict=True)]
    first = 0.24
    table = ax.table(cellText=cells, colLabels=["Model", *metrics.columns], cellLoc="center",
                     colWidths=[first, *[(1 - first) / metrics.shape[1]] * metrics.shape[1]],
                     bbox=(0, 0, 1, 1))
    table.auto_set_font_size(False)
    table.set_fontsize(9)
    for (row, _), cell in table.get_celld().items():
        cell.set_edgecolor(plots.GRID)
        if row == 0:
            cell.set_text_props(weight="bold")
    return fig
