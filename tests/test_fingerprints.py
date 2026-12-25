import pytest


def test_ingest_normalizes_and_stores(client, rp_id):
    body = {
        "reference_point_id": rp_id,
        "samples": [
            {"readings": [{"source_id": "ESP1", "rssi": -55}, {"source_id": "esp2", "rssi": -70.5}]},
            {"readings": [{"source_id": " esp1 ", "rssi": -57}]},
        ],
    }
    r = client.post("/fingerprints", json=body)
    assert r.status_code == 201
    assert r.json()["samples_added"] == 2
    assert r.json()["fingerprints_added"] == 3

    rows = client.get(f"/reference-points/{rp_id}/fingerprints").json()
    assert len(rows) == 3
    assert {row["source_id"] for row in rows} == {"esp1", "esp2"}


def test_missing_beacon_has_no_row(client, rp_id):
    body = {
        "reference_point_id": rp_id,
        "samples": [
            {"readings": [{"source_id": "esp1", "rssi": -55}, {"source_id": "esp2", "rssi": -70}]},
            {"readings": [{"source_id": "esp1", "rssi": -57}]},
        ],
    }
    client.post("/fingerprints", json=body)
    rows = client.get(f"/reference-points/{rp_id}/fingerprints").json()
    second_sample = [row for row in rows if row["sample_index"] == 2]
    assert [row["source_id"] for row in second_sample] == ["esp1"]


def test_second_ingest_continues_numbering(client, rp_id):
    body = {
        "reference_point_id": rp_id,
        "samples": [{"readings": [{"source_id": "esp1", "rssi": -55}]}],
    }
    client.post("/fingerprints", json=body)
    client.post("/fingerprints", json=body)
    rows = client.get(f"/reference-points/{rp_id}/fingerprints").json()
    assert sorted(row["sample_index"] for row in rows) == [1, 2]


@pytest.mark.parametrize(
    "readings",
    [
        [{"source_id": "esp1", "rssi": 0}],
        [{"source_id": "esp1", "rssi": -50}, {"source_id": "ESP1", "rssi": -52}],
        [],
    ],
    ids=["zero_rssi", "duplicate_source", "empty_sample"],
)
def test_invalid_samples_are_rejected(client, rp_id, readings):
    body = {"reference_point_id": rp_id, "samples": [{"readings": readings}]}
    assert client.post("/fingerprints", json=body).status_code == 422


def test_unknown_reference_point(client):
    body = {
        "reference_point_id": 9999,
        "samples": [{"readings": [{"source_id": "esp1", "rssi": -50}]}],
    }
    assert client.post("/fingerprints", json=body).status_code == 404


def test_clear_fingerprints(client, rp_id):
    body = {
        "reference_point_id": rp_id,
        "samples": [{"readings": [{"source_id": "esp1", "rssi": -55}]}],
    }
    client.post("/fingerprints", json=body)
    assert client.delete(f"/reference-points/{rp_id}/fingerprints").status_code == 204
    assert client.get(f"/reference-points/{rp_id}/fingerprints").json() == []