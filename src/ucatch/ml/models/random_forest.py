from sklearn.ensemble import RandomForestRegressor

from ucatch.ml.models.base import TabularStreamflowModel


def build(dynamic: list[str], static: list[str], random_state: int = 42,
          **params: object) -> TabularStreamflowModel:
    defaults = {"n_estimators": 300, "min_samples_leaf": 5, "n_jobs": -1}
    est = RandomForestRegressor(**{**defaults, **params}, random_state=random_state)
    return TabularStreamflowModel("random_forest", est, dynamic, static)
