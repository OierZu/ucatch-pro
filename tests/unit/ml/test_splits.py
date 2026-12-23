import pytest

from ucatch.core.exceptions import DataLeakageError
from ucatch.ml.validation.splits import leave_one_catchment_out, loco_temporal


def test_loco_never_trains_on_test_catchment():
    ids = ["A", "B", "C", "D"]
    folds = list(leave_one_catchment_out(ids))
    assert len(folds) == len(ids)
    for f in folds:
        assert f.test_catchment not in f.train_catchments


def test_nested_catchments_leave_the_training_set():
    folds = {f.test_catchment: f for f in leave_one_catchment_out(["A", "B", "C"], {"A": {"B"}})}
    assert folds["A"].train_catchments == ("C",)
    assert folds["C"].train_catchments == ("A", "B")


def test_overlapping_periods_raise():
    with pytest.raises(DataLeakageError):
        list(loco_temporal(["A", "B"], ("2000-01-01", "2010-12-31"), ("2010-01-01", "2015-12-31")))
