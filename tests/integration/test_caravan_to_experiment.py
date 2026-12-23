"""Raw Caravan files -> processed dataset -> LOCO experiment, on a tiny made-up dataset."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from ucatch.core.exceptions import DataValidationError
from ucatch.data.dataset_builder import load_catchments
from ucatch.data.sources.caravan import CaravanDataset
from ucatch.ml.validation.splits import loco_temporal
from ucatch.services.dataset_service import build_dataset, screen_catchments
from ucatch.services.experiment_service import (
    applicability_by_fold,
    build_model_factories,
    combine_reliability,
    low_runoff_by_fold,
    run_cross_validation,
)

TRAIN = ("2001-01-01", "2002-12-31")
TEST = ("2003-01-01", "2003-12-31")
IDS = [f"toy_{i}" for i in range(6)]


@pytest.fixture(scope="module")
def raw(tmp_path_factory) -> CaravanDataset:
    root: Path = tmp_path_factory.mktemp("caravan")
    (root / "attributes/toy").mkdir(parents=True)
    (root / "timeseries/csv/toy").mkdir(parents=True)
    rng = np.random.default_rng(0)
    n = len(IDS)
    ids = pd.Series(IDS, name="gauge_id")
    pd.DataFrame({"gauge_id": ids, "gauge_name": ids, "gauge_lat": 41.0, "area": 100.0 + rng.random(n)}
                 ).to_csv(root / "attributes/toy/attributes_other_toy.csv", index=False)
    hydroatlas = {c: rng.uniform(10, 25, n) for c in
                  ("for_pc_sse", "crp_pc_sse", "pst_pc_sse", "urb_pc_sse", "cly_pc_sav", "snd_pc_sav")}
    pd.DataFrame({"gauge_id": ids, **hydroatlas, "ele_mt_sav": rng.uniform(300, 900, n),
                  "slp_dg_sav": rng.uniform(20, 90, n)}
                 ).to_csv(root / "attributes/toy/attributes_hydroatlas_toy.csv", index=False)
    idx = pd.date_range("2000-01-01", "2003-12-31", name="date")
    for cid in IDS:
        p = np.where(rng.random(len(idx)) < 0.3, rng.gamma(0.8, 15, len(idx)), 0.0)
        t = 12 + 8 * np.sin(2 * np.pi * (idx.day_of_year - 110) / 365)
        q = 0.3 * pd.Series(p).ewm(alpha=0.3).mean().to_numpy() + 0.1
        df = pd.DataFrame({"total_precipitation_sum": p, "temperature_2m_mean": t,
                           "temperature_2m_min": t - 5, "temperature_2m_max": t + 5,
                           "streamflow": q}, index=idx)
        df.loc["2002-03-01":"2002-03-10", "streamflow"] = np.nan
        df.to_csv(root / f"timeseries/csv/toy/{cid}.csv")
    return CaravanDataset(root)


def test_screening_counts_gaps(raw):
    table = screen_catchments(raw, {"train": TRAIN, "test": TEST})
    assert table["missing_train"].tolist() == pytest.approx([10 / 730] * len(IDS))
    assert (table["missing_test"] == 0).all()
    assert table["runoff_ratio"].between(0.2, 0.6).all()


def test_full_path_from_raw_files_to_metrics(raw, tmp_path):
    path = tmp_path / "toy.parquet"
    build_dataset(raw, IDS, path)
    catchments = load_catchments(path)
    assert set(catchments) == set(IDS)
    static = ["area_km2", "mean_elev_m", "mean_slope_pct", "cn_mean", "forest_frac", "aridity_index"]
    models = ["donor_climatology", "scs_cn_regional", "random_forest", "hybrid_continuous_rf"]
    factories = build_model_factories(models, ["precip_mm", "tmean_c", "pet_mm"], static,
                                      model_params={"random_forest": {"n_estimators": 10}})
    folds = list(loco_temporal(IDS, TRAIN, TEST))
    for name, factory in factories.items():
        sims: dict[str, pd.Series] = {}
        res = run_cross_validation(factory, catchments, folds, warmup_days=365, simulations=sims)
        assert res["model"].unique().tolist() == [name]
        assert res["KGE"].notna().all()
        assert sims[IDS[0]].index[0] == pd.Timestamp(TEST[0])  # warm-up is not scored
    flags = applicability_by_fold(catchments, folds, static[:3])
    dry = low_runoff_by_fold(catchments, folds, warmup_days=365)
    combined = combine_reliability(flags, dry)
    assert set(combined["reliability"]) <= {"ok", "warning", "unreliable"}
    assert (combined.loc[combined["low_runoff"], "reliability"] != "ok").all()


def test_unknown_catchment_is_rejected(raw, tmp_path):
    with pytest.raises(DataValidationError, match="nope"):
        build_dataset(raw, ["nope"], tmp_path / "x.parquet")
