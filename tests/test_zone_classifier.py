import numpy as np
import pytest

from app.services.knn_service import SampleSet, ZoneClassifier


def make_samples():
    rng = np.random.default_rng(0)
    zone1 = rng.normal([-50.0, -80.0], 1.5, size=(20, 2))   # zone 1 hears esp1 strong
    zone2 = rng.normal([-80.0, -50.0], 1.5, size=(20, 2))   # zone 2 hears esp2 strong
    return SampleSet(
        sources=["esp1", "esp2"],
        vectors=np.vstack([zone1, zone2]),
        zone_ids=[1] * 20 + [2] * 20,
        point_ids=[10] * 20 + [20] * 20,
    )


def test_clear_signals_pick_the_right_zone():
    model = ZoneClassifier(k=5).fit(make_samples())
    a = model.estimate(np.array([-51.0, -79.0]))
    b = model.estimate(np.array([-79.0, -51.0]))
    assert (a.zone_id, b.zone_id) == (1, 2)
    assert a.confidence > 0.9 and b.confidence > 0.9


def test_ambiguous_signal_has_lower_confidence():
    model = ZoneClassifier(k=5).fit(make_samples())
    clear = model.estimate(np.array([-51.0, -79.0]))
    unclear = model.estimate(np.array([-65.0, -65.0]))
    assert unclear.confidence < clear.confidence


def test_ranking_is_sorted_and_sums_to_one():
    model = ZoneClassifier(k=5).fit(make_samples())
    result = model.estimate(np.array([-60.0, -70.0]))
    probabilities = [p for _, p in result.ranking]
    assert probabilities == sorted(probabilities, reverse=True)
    assert sum(probabilities) == pytest.approx(1.0)
    assert result.zone_id == result.ranking[0][0]


def test_k_larger_than_samples_does_not_crash():
    model = ZoneClassifier(k=500).fit(make_samples())
    assert model.estimate(np.array([-50.0, -80.0])).zone_id == 1


def test_estimate_before_fit_raises():
    with pytest.raises(RuntimeError):
        ZoneClassifier().estimate(np.array([-50.0, -80.0]))
