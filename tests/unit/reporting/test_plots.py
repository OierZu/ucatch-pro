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
    table = CV.assign(distance=[1.0, 2.0, 3.0] * 2, reliability=["ok", "ok", "warning"] * 2)
    assert isinstance(plots.skill_vs_distance(table, "rf"), Figure)
    assert isinstance(plots.feature_importance(pd.Series({"cn_mean": 0.3, "precip_7d": 0.5})), Figure)
    assert isinstance(plots.metric_boxplot(CV), Figure)


def test_boxplot_counts_the_catchments_below_the_axis():
    table = CV.assign(KGE=[0.6, 0.7, -3.0, 0.2, 0.3, 0.1])
    texts = [t.get_text() for t in plots.metric_boxplot(table).axes[0].texts]
    assert texts == ["1 below -1"]


def test_validation_scheme_names_every_catchment_once():
    fig = plots.loco_scheme(("1991-10-01", "2010-09-30"), ("2010-10-01", "2020-09-30"), 48)
    labels = [t.get_text() for t in fig.axes[0].get_yticklabels()]
    assert labels.count("Held out") == 1 and labels[-1] == "Catchment 48"


def test_dry_catchments_get_their_own_row():
    kge = pd.Series({"A": 0.6, "B": -0.2, "C": -3.0})
    figure = plots.skill_by_dryness(kge, pd.Series({"A": 0.4, "B": 0.1, "C": 0.05}))
    labels = [t.get_text() for t in figure.axes[0].get_yticklabels()]
    assert labels == ["Others (1)", "Dry (2)"]
