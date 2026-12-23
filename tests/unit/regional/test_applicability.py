import numpy as np
import pandas as pd

from ucatch.core.entities import Reliability
from ucatch.regional.applicability import ApplicabilityDomain, LowRunoffAlert, worst


def test_far_catchment_is_flagged():
    rng = np.random.default_rng(0)
    train = pd.DataFrame(rng.normal(0, 1, (30, 3)), columns=["area", "elev", "cn"])
    ad = ApplicabilityDomain().fit(train)
    assert ad.assess(pd.Series({"area": 0.0, "elev": 0.0, "cn": 0.0}))[0] is Reliability.OK
    assert ad.assess(pd.Series({"area": 8.0, "elev": -8.0, "cn": 8.0}))[0] is Reliability.UNRELIABLE


def test_low_runoff_alert_flags_only_the_driest():
    alert = LowRunoffAlert(quantile=0.5).fit(pd.Series([0.1, 0.2, 0.3, 0.4, 0.5]))
    assert alert.assess(0.05) is Reliability.WARNING
    assert alert.assess(0.45) is Reliability.OK


def test_worst_flag_wins():
    assert worst(Reliability.OK, Reliability.WARNING) is Reliability.WARNING
    assert worst(Reliability.UNRELIABLE, Reliability.WARNING) is Reliability.UNRELIABLE
