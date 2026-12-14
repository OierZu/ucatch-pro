import pandas as pd
from matplotlib.figure import Figure

from ucatch.reporting import plots

CV = pd.DataFrame({
    "catchment_id": ["A", "B", "C", "A", "B", "C"],
    "model": ["rf"] * 3 + ["scs_cn"] * 3,
    "NSE": [0.6, 0.7, 0.5, 0.2, 0.3, 0.1], "KGE": [0.6, 0.7, 0.5, 0.2, 0.3, 0.1],
    "PBIAS": [1.0, -2.0, 3.0, 10.0, 12.0, 8.0], "RMSE": [1.0] * 6, "MAE": [0.5] * 6, "R2": [0.6] * 6,
})


def test_summary_table_has_one_row_per_model():
    table = plots.metrics_summary_table(CV)
    assert list(table.index) == ["rf", "scs_cn"]
    assert table.loc["rf", "KGE"].startswith("0.60")


def test_poster_figures_build_without_qt():
    dist = pd.Series({"A": 1.0, "B": 2.0, "C": 3.0})
    assert isinstance(plots.skill_vs_distance(CV, dist, (2.5, 3.5)), Figure)
    assert isinstance(plots.feature_importance(pd.Series({"cn_mean": 0.3, "precip_7d": 0.5})), Figure)
    assert isinstance(plots.metric_boxplot(CV), Figure)
