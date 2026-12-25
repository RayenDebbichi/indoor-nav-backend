from app.services.preprocessing import MISSING_RSSI, aggregate_scans, build_vector

SOURCES = ["esp1", "esp2", "esp3"]


def test_median_of_repeated_scans():
    readings = [("esp1", -50), ("ESP1", -60), (" esp1 ", -70), ("esp3", -80)]
    assert aggregate_scans(readings) == {"esp1": -60.0, "esp3": -80.0}


def test_median_ignores_an_outlier():
    readings = [("esp1", -60), ("esp1", -61), ("esp1", -59), ("esp1", -95)]
    assert aggregate_scans(readings)["esp1"] == -60.5


def test_invalid_rssi_is_ignored():
    assert aggregate_scans([("esp1", 0), ("esp2", 10), ("esp3", -130)]) == {}


def test_missing_beacon_gets_floor_value_not_zero():
    vector = build_vector({"esp1": -55.0, "esp3": -80.0}, SOURCES)
    assert vector.tolist() == [-55.0, MISSING_RSSI, -80.0]
    assert 0.0 not in vector


def test_unknown_beacon_is_ignored():
    vector = build_vector({"esp9": -40.0, "esp1": -50.0}, SOURCES)
    assert vector.tolist() == [-50.0, MISSING_RSSI, MISSING_RSSI]
