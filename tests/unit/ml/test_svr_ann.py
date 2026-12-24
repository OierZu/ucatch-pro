import numpy as np
import pytest

from ucatch.evaluation.metrics import kge
from ucatch.ml.models import ann, svr
from ucatch.ml.models.subsampling import SubsampledRegressor, on_square_root

DYNAMIC, STATIC = ["precip_mm", "tmean_c", "precip_7d"], ["area_km2", "cn_mean"]


@pytest.mark.parametrize("module", [svr, ann])
def test_learns_something_about_an_unseen_catchment(module, synthetic_catchments):
    catchments = list(synthetic_catchments.values())
    model = module.build(DYNAMIC, STATIC, max_samples=3000).fit(catchments[1:])
    flow = model.predict(catchments[0])
    assert (flow >= 0).all()
    assert kge(catchments[0].observed_q_mm, flow) > 0


def test_subsampling_is_capped_and_repeatable():
    class Spy:
        def get_params(self, deep=True):
            return {}

        def fit(self, x, y):
            self.rows = x[:, 0]
            return self

    x = np.arange(100.0)[:, None]
    first, second = (SubsampledRegressor(Spy(), 10).fit(x, x[:, 0]).regressor_.rows for _ in range(2))
    assert len(set(first)) == 10
    np.testing.assert_array_equal(first, second)


def test_square_root_target_never_predicts_negative_flow():
    from sklearn.linear_model import LinearRegression
    x = np.arange(10.0)[:, None]
    model = on_square_root(LinearRegression()).fit(x, np.arange(10.0))
    assert (model.predict(np.array([[-50.0]])) == 0).all()
