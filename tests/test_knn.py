import numpy as np
import pytest

from app.services.knn_service import FingerprintSet, knn_estimate


def make_set():
    # A at (0, 0) hears esp1 strong; B at (10, 0) hears esp2 strong; C at (5, 8) hears both weakly
    return FingerprintSet(
        sources=["esp1", "esp2"],
        vectors=np.array([[-50.0, -80.0], [-80.0, -50.0], [-95.0, -95.0]]),
        point_ids=[1, 2, 3],
        positions=np.array([[0.0, 0.0], [10.0, 0.0], [5.0, 8.0]]),
        zone_ids=[1, 1, 2],
    )


def test_exact_match_returns_that_point():
    result = knn_estimate(make_set(), np.array([-50.0, -80.0]), k=3)
    assert result.neighbor_ids[0] == 1
    assert result.x == pytest.approx(0.0, abs=0.01)
    assert result.y == pytest.approx(0.0, abs=0.01)


def test_halfway_in_signal_space_is_halfway_in_position():
    result = knn_estimate(make_set(), np.array([-65.0, -65.0]), k=2)
    assert set(result.neighbor_ids) == {1, 2}
    assert result.x == pytest.approx(5.0)
    assert result.y == pytest.approx(0.0)


def test_k_larger_than_points_is_capped():
    result = knn_estimate(make_set(), np.array([-60.0, -60.0]), k=50)
    assert len(result.neighbor_ids) == 3


def test_empty_set_raises():
    empty = FingerprintSet([], np.empty((0, 0)), [], np.empty((0, 2)), [])
    with pytest.raises(ValueError):
        knn_estimate(empty, np.array([]), k=3)