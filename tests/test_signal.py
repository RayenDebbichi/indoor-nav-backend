from app.utils.signal import is_valid_rssi, normalize_source_id


def test_mac_formats_become_the_same():
    expected = "AA:BB:CC:DD:EE:01"
    assert normalize_source_id("aa:bb:cc:dd:ee:01") == expected
    assert normalize_source_id("AA-BB-CC-DD-EE-01") == expected
    assert normalize_source_id(" aabbccddee01 ") == expected


def test_names_are_trimmed_and_lowercased():
    assert normalize_source_id("  ESP1 ") == "esp1"


def test_empty_source_is_rejected():
    try:
        normalize_source_id("   ")
        assert False, "should have raised"
    except ValueError:
        pass


def test_rssi_rules():
    assert is_valid_rssi(-55)
    assert is_valid_rssi(-120)
    assert not is_valid_rssi(0)
    assert not is_valid_rssi(10)
    assert not is_valid_rssi(-130)