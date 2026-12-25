import numpy as np
import pytest

from app.services.knn_service import FingerprintSet, SampleSet
from app.services.positioning_service import PositioningEngine

# zone 1: points A (0, 0) and B (4, 0)   zone 2: points C (20, 0) and D (24, 0)
CENTERS = {
    10: ([-50.0, -80.0], (0.0, 0.0), 1),
    11: ([-52.0, -78.0], (4.0, 0.0), 1),
    20: ([-80.0, -50.0], (20.0, 0.0), 2),
    21: ([-78.0, -52.0], (24.0, 0.0), 2),
}


def make_engine():
    rng = np.random.default_rng(1)
    ids = list(CENTERS)
    fp_set = FingerprintSet(
        sources=["esp1", "esp2"],
        vectors=np.array([CENTERS[i][0] for i in ids]),
        point_ids=ids,
        positions=np.array([CENTERS[i][1] for i in ids]),
        zone_ids=[CENTERS[i][2] for i in ids],
    )
    vectors, zones, points = [], [], []
    for i in ids:
        for _ in range(10):
            vectors.append(rng.normal(CENTERS[i][0], 1.0))
            zones.append(CENTERS[i][2])
            points.append(i)
    sample_set = SampleSet(["esp1", "esp2"], np.array(vectors), zones, points)
    return PositioningEngine(fp_set, sample_set)


def test_confident_reading_stays_inside_its_zone():
    result = make_engine().estimate([("esp1", -51.0), ("esp2", -79.0)])
    assert result.zone_id == 1
    assert result.method == "zone"
    assert 0.0 <= result.x <= 4.0


def test_other_zone():
    result = make_engine().estimate([("esp1", -79.0), ("esp2", -51.0)])
    assert result.zone_id == 2
    assert 20.0 <= result.x <= 24.0


def test_repeated_scans_are_aggregated():
    readings = [("esp1", -51.0), ("esp1", -50.0), ("esp1", -52.0), ("esp2", -79.0), ("esp2", -80.0)]
    assert make_engine().estimate(readings).zone_id == 1


def test_ambiguous_reading_does_not_claim_high_confidence():
    result = make_engine().estimate([("esp1", -65.0), ("esp2", -65.0)])
    assert result.confidence < 0.7
    assert result.method in ("neighbor_zones", "global")


def test_unknown_beacons_are_rejected():
    with pytest.raises(ValueError):
        make_engine().estimate([("esp9", -50.0)])


def test_invalid_rssi_only_is_rejected():
    with pytest.raises(ValueError):
        make_engine().estimate([("esp1", 0.0)])
