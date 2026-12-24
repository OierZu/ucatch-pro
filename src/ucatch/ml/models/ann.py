"""Neural network: a small multilayer perceptron from scikit-learn, so TensorFlow is not needed."""

from sklearn.neural_network import MLPRegressor

from ucatch.ml.models.base import TabularStreamflowModel
from ucatch.ml.models.subsampling import SubsampledRegressor, on_square_root


def build(dynamic: list[str], static: list[str], random_state: int = 42, max_samples: int = 60000,
          sqrt_target: bool = True, **params: object) -> TabularStreamflowModel:
    defaults = {"hidden_layer_sizes": (64, 32), "alpha": 1.0, "batch_size": 512, "max_iter": 200,
                "early_stopping": True, "n_iter_no_change": 5}
    est = MLPRegressor(**{**defaults, **params}, random_state=random_state)
    est = SubsampledRegressor(on_square_root(est) if sqrt_target else est, max_samples, random_state)
    return TabularStreamflowModel("ann", est, dynamic, static)
