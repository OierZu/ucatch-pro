"""Full LOCO+temporal pipeline on synthetic catchments, without GUI."""

from ucatch.hydro.model import SCSCNModel
from ucatch.ml.models import random_forest
from ucatch.ml.validation.splits import loco_temporal
from ucatch.regional.hybrid import PhysicsAsFeatureHybrid
from ucatch.services.experiment_service import run_cross_validation

TRAIN = ("2005-01-01", "2008-12-31")
TEST = ("2009-01-01", "2010-12-31")
DYN = ["precip_mm", "tmean_c", "precip_7d"]
STAT = ["area_km2", "mean_elev_m", "cn_mean"]


def test_loco_runs_for_physical_ml_and_hybrid(synthetic_catchments):
    folds = list(loco_temporal(list(synthetic_catchments), TRAIN, TEST))
    factories = {
        "scs_cn": lambda: SCSCNModel(),
        "rf": lambda: random_forest.build(DYN, STAT),
        "hybrid": lambda: PhysicsAsFeatureHybrid(SCSCNModel(), random_forest.build(DYN, STAT)),
    }
    for factory in factories.values():
        res = run_cross_validation(factory, synthetic_catchments, folds)
        assert len(res) == len(synthetic_catchments)
        assert res["NSE"].notna().all()
