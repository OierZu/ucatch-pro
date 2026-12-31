"""Every score on the poster has to match the committed tables: run this after touching either."""

from __future__ import annotations

import re
from dataclasses import fields
from html import unescape
from pathlib import Path

import pandas as pd
import pytest
from scipy.stats import friedmanchisquare

from ucatch.hydro.continuous_scs import ContinuousSCSParameters

ROOT = Path(__file__).parents[3]
TABLES = ROOT / "reports/tables"
PHYSICAL, HYBRID = "scs_cn_continuous", "hybrid_continuous_rf"


@pytest.fixture(scope="module")
def text() -> str:
    html = (ROOT / "reports/poster/poster.html").read_text(encoding="utf-8")
    html = re.sub(r"<!--.*?-->", "", html, flags=re.DOTALL)
    return re.sub(r"\s+", " ", unescape(re.sub(r"<[^>]+>", "", html)))


@pytest.fixture(scope="module")
def metrics() -> pd.DataFrame:
    tables = [pd.read_csv(TABLES / f"{name}_metrics.csv") for name in ("exp03_tuned", "exp04_svr_ann")]
    return pd.concat(tables).drop_duplicates(["model", "catchment_id"])


def test_no_model_wins(text: str, metrics: pd.DataFrame) -> None:
    kge = metrics.pivot(index="catchment_id", columns="model", values="KGE").drop(columns="efas_v5")
    assert "No model wins" in text
    assert friedmanchisquare(*(kge[model] for model in kge)).pvalue > 0.05
    assert f"We hid {len(kge)} catchments" in text
    assert kge.median().idxmax() == PHYSICAL
    assert len(fields(ContinuousSCSParameters)) == 5
    assert "five parameters gets as far as machine learning" in text


def test_dry_catchments_and_warning(text: str, metrics: pd.DataFrame) -> None:
    hybrid = metrics[metrics["model"] == HYBRID].set_index("catchment_id")
    failed, warned = hybrid["KGE"] < 0, hybrid["reliability"] != "ok"
    # The tables have the simulated runoff ratio and the bias, and from them comes the observed one.
    physical = metrics[metrics["model"] == PHYSICAL].set_index("catchment_id")
    dry = physical["simulated_runoff_ratio"] / (1 + physical["PBIAS"] / 100) < 0.2
    assert f"{(failed & dry).sum()} of {dry.sum()} dry catchments fail" in text
    assert f"only {(failed & ~dry).sum()} of the other {(~dry).sum()}" in text
    assert f"catches {(failed & warned).sum()} of those {failed.sum()}" in text


def test_poster_stays_short(text: str) -> None:
    """People read it standing up, while one of us talks."""
    assert len(text.split()) < 250


def test_nothing_is_left_open() -> None:
    """Text inside class="todo" is printed in yellow."""
    body = (ROOT / "reports/poster/poster.html").read_text(encoding="utf-8").split("<body>")[1]
    assert "todo" not in body


def test_table_of_the_readme(metrics: pd.DataFrame) -> None:
    readme = (ROOT / "README.md").read_text(encoding="utf-8").replace("*", "")
    printed = re.findall(r"^\| .+ \| (0\.\d\d) \| (0\.\d\d) \|$", readme, flags=re.MULTILINE)
    medians = metrics.groupby("model")[["KGE", "NSE"]].median()
    assert sorted(printed) == sorted((f"{m.KGE:.2f}", f"{m.NSE:.2f}") for m in medians.itertuples())
