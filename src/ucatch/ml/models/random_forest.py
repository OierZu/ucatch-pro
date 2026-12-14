from sklearn.ensemble import RandomForestRegressor

from ucatch.ml.models.base import TabularStreamflowModel


def build(dynamic: list[str], static: list[str], random_state: int = 42) -> TabularStreamflowModel:
    est = RandomForestRegressor(n_estimators=300, min_samples_leaf=5, n_jobs=-1,
                                random_state=random_state)
    return TabularStreamflowModel("random_forest", est, dynamic, static)
