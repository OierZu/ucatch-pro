"""Export results to CSV / Excel / PDF."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.figure import Figure


def to_csv(df: pd.DataFrame, path: Path) -> Path:
    df.to_csv(path, index=True)
    return path


def to_excel(sheets: dict[str, pd.DataFrame], path: Path) -> Path:
    with pd.ExcelWriter(path, engine="openpyxl") as writer:
        for name, df in sheets.items():
            df.to_excel(writer, sheet_name=name[:31])
    return path


def figures_to_pdf(figures: list[Figure], path: Path) -> Path:
    with PdfPages(path) as pdf:
        for fig in figures:
            pdf.savefig(fig)
    return path
