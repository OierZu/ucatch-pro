from xgboost import XGBRegressor

from ucatch.ml.models.base import TabularStreamflowModel


def build(dynamic: list[str], static: list[str], random_state: int = 42,
          **params: object) -> TabularStreamflowModel:
    defaults = {"n_estimators": 500, "max_depth": 6, "learning_rate": 0.05, "subsample": 0.8,
                "colsample_bytree": 0.8}
    est = XGBRegressor(**{**defaults, **params}, random_state=random_state)
    return TabularStreamflowModel("xgboost", est, dynamic, static)
