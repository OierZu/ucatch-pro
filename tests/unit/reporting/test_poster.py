"""Every score on the poster has to match the committed tables: run this after touching either."""

from __future__ import annotations

import re
from html import unescape
from pathlib import Path

import pandas as pd
import pytest
from scipy.stats import friedmanchisquare, spearmanr, wilcoxon

from ucatch.reporting.plots import model_label

ROOT = Path(__file__).parents[3]
TABLES = ROOT / "reports/tables"
PHYSICAL, FOREST, HYBRID = "scs_cn_continuous", "random_forest", "hybrid_continuous_rf"


@pytest.fixture(scope="module")
def html() -> str:
    text = unescape((ROOT / "reports/poster/poster.html").read_text(encoding="utf-8"))
    return text.replace("\u2212", "-").replace("\u00a0", " ")


@pytest.fixture(scope="module")
def text(html: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", html))


@pytest.fixture(scope="module")
def metrics() -> pd.DataFrame:
    tables = [pd.read_csv(TABLES / f"{name}_metrics.csv") for name in ("exp03_tuned", "exp04_svr_ann")]
    return pd.concat(tables).drop_duplicates(["model", "catchment_id"])


@pytest.fixture(scope="module")
def hybrid(metrics: pd.DataFrame) -> pd.DataFrame:
    return metrics[metrics["model"] == HYBRID].set_index("catchment_id")


def scores(metrics: pd.DataFrame, metric: str) -> pd.DataFrame:
    return metrics.pivot(index="catchment_id", columns="model", values=metric)


def test_table_of_medians(html: str, metrics: pd.DataFrame) -> None:
    body = html.split("<tbody>")[1].split("</tbody>")[0]
    printed = [re.findall(r"<td>(.*?)</td>", row) for row in body.split("</tr>") if "<td>" in row]
    medians = metrics.groupby("model")[["KGE", "NSE", "PBIAS", "RMSE"]].median()
    expected = [[model_label(str(name)), f"{m.KGE:.2f}", f"{m.NSE:.2f}", f"{m.PBIAS:.0f}", f"{m.RMSE:.2f}"]
                for name, m in medians.sort_values("KGE", ascending=False).iterrows()]
    assert sorted(printed) == sorted(expected)


def test_comparison_between_models(text: str, metrics: pd.DataFrame) -> None:
    kge, nse = scores(metrics, "KGE").drop(columns="efas_v5"), scores(metrics, "NSE")
    best_learning = kge.drop(columns=PHYSICAL).median().max()
    assert f"{kge[PHYSICAL].median():.2f} vs {best_learning:.2f}" in text
    p = friedmanchisquare(*(kge[m] for m in kge)).pvalue
    assert f"Friedman, p = {p:.2f}" in text
    over_physical = (nse[HYBRID] > nse[PHYSICAL]).sum()
    assert f"{over_physical} of {len(nse)} catchments where our hybrid" in text
    assert f"NSE in {over_physical} catchments" in text
    p = wilcoxon(nse[HYBRID], nse[FOREST]).pvalue
    assert f"wins {(nse[HYBRID] > nse[FOREST]).sum()}, which could be chance (p = {p:.2f})" in text


def test_failures_and_warning(text: str, metrics: pd.DataFrame, hybrid: pd.DataFrame) -> None:
    kge, failed, warned = hybrid["KGE"], hybrid["KGE"] < 0, hybrid["reliability"] != "ok"
    assert f"{(kge > 0.5).sum()} of the {len(kge)} pass a KGE of 0.5" in text
    assert f"{(failed & warned).sum()} of {failed.sum()} failures" in text
    assert (f"flags {warned.sum()} catchments, with a median KGE of {kge[warned].median():.2f} "
            f"against {kge[~warned].median():.2f}") in text
    rho, p = spearmanr(hybrid["distance"], kge)
    assert f"Spearman {rho:.2f}, p = {p:.2f}" in text
    assert hybrid.loc["camelses_9187", "PBIAS"] == pytest.approx(350, abs=10)  # four and a half times

    # The tables have the simulated runoff ratio and the bias, and from them comes the observed one.
    physical = metrics[metrics["model"] == PHYSICAL].set_index("catchment_id")
    dry = physical["simulated_runoff_ratio"] / (1 + physical["PBIAS"] / 100) < 0.2
    assert f"Of the {dry.sum()} catchments where less than 20 %" in text
    assert f"the river, {(failed & dry).sum()} fail. Of the other {(~dry).sum()}, one does" in text
    assert (failed & ~dry).sum() == 1


def test_study_area_and_importance(text: str) -> None:
    catchments = pd.read_csv(ROOT / "data/catchments.csv")
    basins, area = catchments["basin"].value_counts(), catchments["area_km2"]
    assert (f"{len(catchments)} catchments from CAMELS-ES [1, 2], {basins['Duero']} in the Duero and "
            f"{basins['Ebro']} in the Ebro, between {area.min():.0f} and {area.max():,.0f} km²") in text
    drops = pd.read_csv(TABLES / "exp02_soil_moisture_importance.csv")["r2_drop"].sort_values()
    assert f"costs {drops.iloc[-1]:.2f} of R²" in text
    assert drops.iloc[-2] < 0.06


def test_table_of_the_readme(metrics: pd.DataFrame) -> None:
    readme = (ROOT / "README.md").read_text(encoding="utf-8").replace("*", "")
    printed = re.findall(r"^\| .+ \| (0\.\d\d) \| (0\.\d\d) \|$", readme, flags=re.MULTILINE)
    medians = metrics.groupby("model")[["KGE", "NSE"]].median()
    assert sorted(printed) == sorted((f"{m.KGE:.2f}", f"{m.NSE:.2f}") for m in medians.itertuples())
