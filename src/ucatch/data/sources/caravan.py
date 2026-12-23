"""Reader for datasets distributed in Caravan format (Caravan, CAMELS-ES, ...).

Expected layout under the dataset root (extra folders and files are ignored):

    attributes/**/attributes_caravan_<name>.csv
    attributes/**/attributes_hydroatlas_<name>.csv
    attributes/**/attributes_other_<name>.csv
    attributes/**/<other attribute tables>.csv   (CAMELS-ES spells some "atributes_...")
    timeseries/csv/<name>/<gauge_id>.csv
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from ucatch.core.exceptions import DataValidationError

ID_COL = "gauge_id"

TIMESERIES_COLUMNS = {
    "total_precipitation_sum": "precip_mm",
    "temperature_2m_mean": "tmean_c",
    "temperature_2m_min": "tmin_c",
    "temperature_2m_max": "tmax_c",
    "streamflow": "q_mm",
}
EFAS_COLUMN = "dis_efas5"  # only in CAMELS-ES: streamflow simulated by EFASv5


class CaravanDataset:
    """Read-only access to one Caravan-format dataset. Streamflow is already in mm/day."""

    def __init__(self, root: Path) -> None:
        self.root = Path(root)
        self._series_paths = {p.stem: p for p in self.root.glob("**/timeseries/csv/**/*.csv")}
        if not self._series_paths:
            raise DataValidationError(f"No Caravan time series (timeseries/csv) under {self.root}")

    @property
    def gauge_ids(self) -> list[str]:
        return sorted(self._series_paths)

    def attributes(self) -> pd.DataFrame:
        """All attribute tables joined on gauge_id; a column repeated across tables is kept once."""
        paths = sorted(self.root.glob("**/attributes/**/at*ributes_*.csv"))
        if not paths:
            raise DataValidationError(f"No attribute tables under {self.root}")
        joined: pd.DataFrame | None = None
        for path in paths:
            table = pd.read_csv(path, dtype={ID_COL: str})
            if ID_COL not in table.columns:
                raise DataValidationError(f"{path.name}: missing column '{ID_COL}'")
            table = table.set_index(ID_COL)
            joined = table if joined is None else joined.join(
                table[table.columns.difference(joined.columns)], how="outer")
        return joined.sort_index()

    def timeseries(self, gauge_id: str) -> pd.DataFrame:
        """Daily series with U-CATCH names: precip_mm, tmean_c, tmin_c, tmax_c, q_mm [, q_efas_mm]."""
        if gauge_id not in self._series_paths:
            raise DataValidationError(f"Unknown gauge: {gauge_id}")
        path = self._series_paths[gauge_id]
        df = pd.read_csv(path, parse_dates=["date"], index_col="date")
        missing = set(TIMESERIES_COLUMNS) - set(df.columns)
        if missing:
            raise DataValidationError(f"{path.name}: missing columns {sorted(missing)}")
        names = TIMESERIES_COLUMNS | ({EFAS_COLUMN: "q_efas_mm"} if EFAS_COLUMN in df.columns else {})
        df = df[list(names)].rename(columns=names).sort_index()
        if df.index.has_duplicates:
            raise DataValidationError(f"{path.name}: duplicated dates")
        return df.asfreq("D")
