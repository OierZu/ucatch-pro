from sklearn.svm import SVR

from ucatch.ml.models.base import TabularStreamflowModel
from ucatch.ml.models.subsampling import SubsampledRegressor, on_square_root


def build(dynamic: list[str], static: list[str], random_state: int = 42, max_samples: int = 8000,
          sqrt_target: bool = True, **params: object) -> TabularStreamflowModel:
    # Training time grows with the square of the rows, hence max_samples.
    est = SVR(**{"C": 10.0, "epsilon": 0.1, **params})
    est = SubsampledRegressor(on_square_root(est) if sqrt_target else est, max_samples, random_state)
    return TabularStreamflowModel("svr", est, dynamic, static)
