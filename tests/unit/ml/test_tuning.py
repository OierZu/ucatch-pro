from ucatch.ml.models import random_forest
from ucatch.ml.tuning import TunedTabularModel

DYNAMIC = ["precip_mm", "tmean_c", "precip_7d"]


def build(dynamic, **params):
    return random_forest.build(dynamic, ["area_km2", "cn_mean"], n_estimators=10, **params)


def tuned(**options):
    return TunedTabularModel("random_forest", build, {"min_samples_leaf": [5, 5000]}, DYNAMIC,
                             n_splits=3, day_step=3, n_jobs=1, **options)


def test_picks_the_sensible_candidate_and_refits(synthetic_catchments):
    catchments = list(synthetic_catchments.values())
    model = tuned().fit(catchments[1:])
    assert model.best_params == {"min_samples_leaf": 5}
    assert len(model.search_results) == 2
    assert len(model.predict(catchments[0])) == len(catchments[0].forcing)


def test_a_candidate_is_never_scored_on_its_own_group(synthetic_catchments, monkeypatch):
    seen = []

    def spy(factory, params, train, validation):
        seen.append(({c.catchment_id for c in train}, {c.catchment_id for c in validation}))
        return [0.0] * len(validation)

    monkeypatch.setattr("ucatch.ml.tuning._validation_scores", spy)
    tuned(groups={"C0": "river", "C1": "river"}).fit(list(synthetic_catchments.values()))
    for train, validation in seen:
        assert not train & validation
        assert ("C0" in train) == ("C1" in train)
