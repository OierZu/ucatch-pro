import pandas as pd
import pytest

from ucatch.core.entities import Catchment, CatchmentDescriptors, Reliability, SimulationResult
from ucatch.core.exceptions import UCatchError
from ucatch.reporting.export import export_run
from ucatch.reporting.simulation_run import SimulationRun


@pytest.fixture
def run() -> SimulationRun:
    index = pd.date_range("2015-01-01", periods=400, freq="D")
    q = pd.Series(range(1, 401), index=index, dtype=float)
    target = Catchment("A", "Río A", CatchmentDescriptors(86.4, 500, 10, 70), pd.DataFrame(index=index), q)
    result = SimulationResult("A", "random_forest", q * 2, metrics={"KGE": 0.5})
    return SimulationRun(target, [result], pd.Series(1.0, index=index), q, Reliability.WARNING,
                         reasons=["Dry catchment"], training_summary="47 catchments")


def test_csv_has_both_units_and_the_reliability_flag(run, tmp_path):
    table = pd.read_csv(export_run(run, tmp_path / "a.csv"), index_col="date")
    assert table["observed_m3s"].iloc[0] == pytest.approx(1.0)  # 1 mm/day over 86.4 km2 = 1 m3/s
    assert table["random_forest_m3s"].iloc[0] == pytest.approx(2.0)
    assert set(table["reliability"]) == {"warning"}


def test_excel_sheets(run, tmp_path):
    sheets = pd.read_excel(export_run(run, tmp_path / "a.xlsx"), sheet_name=None, index_col=0)
    assert list(sheets) == ["Summary", "Metrics", "Daily flows", "Flow duration curve"]
    assert sheets["Summary"].loc["reason_1", "value"] == "Dry catchment"
    assert sheets["Flow duration curve"]["observed"].is_monotonic_decreasing


def test_pdf_and_errors(run, tmp_path):
    assert export_run(run, tmp_path / "a.pdf").read_bytes().startswith(b"%PDF")
    with pytest.raises(UCatchError, match="Unsupported"):
        export_run(run, tmp_path / "a.docx")
    with pytest.raises(UCatchError, match="Could not write"):
        export_run(run, tmp_path / "missing" / "a.csv")
