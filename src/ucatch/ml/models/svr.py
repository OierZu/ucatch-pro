from sklearn.svm import SVR

from ucatch.ml.models.base import TabularStreamflowModel


def build(dynamic: list[str], static: list[str], **_: object) -> TabularStreamflowModel:
    # SVR scales O(n^2): subsample above ~50k rows.
    return TabularStreamflowModel("svr", SVR(C=10.0, epsilon=0.1), dynamic, static)
