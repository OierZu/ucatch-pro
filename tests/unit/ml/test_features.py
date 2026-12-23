import pandas as pd
import pytest

from ucatch.ml.features import derive_features


@pytest.fixture
def forcing() -> pd.DataFrame:
    idx = pd.date_range("2001-01-01", periods=5)
    return pd.DataFrame({"precip_mm": [1.0, 2, 3, 4, 5], "tmean_c": [0.0, 10, 20, 30, 40]}, index=idx)


def test_rainfall_is_summed_and_other_forcings_averaged(forcing):
    out = derive_features(forcing, ["precip_mm", "precip_3d", "tmean_c_2d"])
    assert out["precip_3d"].tolist() == [1, 3, 6, 9, 12]
    assert out["tmean_c_2d"].tolist() == [0, 5, 15, 25, 35]


def test_features_never_look_ahead(forcing):
    names = ["precip_3d", "tmean_c_2d"]
    whole = derive_features(forcing, names)
    pd.testing.assert_frame_equal(whole.iloc[:3], derive_features(forcing.iloc[:3], names))


def test_unknown_feature_is_rejected(forcing):
    for name in ("snow_7d", "whatever"):
        with pytest.raises(ValueError, match=name):
            derive_features(forcing, [name])
