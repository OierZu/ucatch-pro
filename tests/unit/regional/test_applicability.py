import numpy as np
import pandas as pd

from ucatch.core.entities import Reliability
from ucatch.regional.applicability import ApplicabilityDomain


def test_far_catchment_is_flagged():
    rng = np.random.default_rng(0)
    train = pd.DataFrame(rng.normal(0, 1, (30, 3)), columns=["area", "elev", "cn"])
    ad = ApplicabilityDomain().fit(train)
    assert ad.assess(pd.Series({"area": 0.0, "elev": 0.0, "cn": 0.0}))[0] is Reliability.OK
    assert ad.assess(pd.Series({"area": 8.0, "elev": -8.0, "cn": 8.0}))[0] is Reliability.UNRELIABLE
