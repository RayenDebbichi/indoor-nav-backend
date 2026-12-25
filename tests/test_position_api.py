import numpy as np


def create_floor(client):
    building = client.post("/buildings", json={"name": "Test building"}).json()
    return client.post(
        f"/buildings/{building['id']}/floors",
        json={"level": 0, "width": 40, "height": 25},
    ).json()["id"]


def add_point_with_scans(client, floor_id, zone_id, x, y, centre, seed):
    """Creates a reference point and stores 10 noisy scans around `centre` (esp1, esp2)."""
    rp = client.post(
        f"/floors/{floor_id}/reference-points",
        json={"zone_id": zone_id, "x": x, "y": y},
    ).json()
    rng = np.random.default_rng(seed)
    samples = []
    for _ in range(10):
        e1, e2 = np.round(rng.normal(centre, 1.5), 1)
        samples.append({"readings": [{"source_id": "esp1", "rssi": float(e1)},
                                     {"source_id": "esp2", "rssi": float(e2)}]})
    response = client.post("/fingerprints", json={"reference_point_id": rp["id"], "samples": samples})
    assert response.status_code == 201


def populated_floor(client):
    floor_id = create_floor(client)
    lobby = client.post(f"/floors/{floor_id}/zones", json={"name": "Lobby", "zone_type": "lobby"}).json()
    lab = client.post(f"/floors/{floor_id}/zones", json={"name": "Lab"}).json()
    add_point_with_scans(client, floor_id, lobby["id"], 2, 5, [-50.0, -80.0], seed=1)
    add_point_with_scans(client, floor_id, lab["id"], 20, 5, [-80.0, -50.0], seed=2)
    return floor_id, lobby, lab


def test_estimate_returns_the_contract_fields(client):
    floor_id, lobby, lab = populated_floor(client)
    body = {"floor_id": floor_id, "readings": [{"source_id": "ESP1", "rssi": -51}, {"source_id": "esp2", "rssi": -79}]}
    r = client.post("/position/estimate", json=body)
    assert r.status_code == 200
    data = r.json()
    assert set(data) == {"floor_id", "zone_id", "zone_name", "x", "y", "confidence"}
    assert data["zone_id"] == lobby["id"]
    assert data["zone_name"] == "Lobby"
    assert abs(data["x"] - 2) < 0.5 and abs(data["y"] - 5) < 0.5
    assert 0.0 <= data["confidence"] <= 1.0


def test_estimate_other_zone(client):
    floor_id, lobby, lab = populated_floor(client)
    body = {"floor_id": floor_id, "readings": [{"source_id": "esp1", "rssi": -79}, {"source_id": "esp2", "rssi": -51}]}
    assert client.post("/position/estimate", json=body).json()["zone_name"] == "Lab"


def test_unknown_floor_is_404(client):
    body = {"floor_id": 9999, "readings": [{"source_id": "esp1", "rssi": -50}]}
    assert client.post("/position/estimate", json=body).status_code == 404


def test_floor_without_fingerprints_is_409(client):
    floor_id = create_floor(client)
    body = {"floor_id": floor_id, "readings": [{"source_id": "esp1", "rssi": -50}]}
    assert client.post("/position/estimate", json=body).status_code == 409


def test_zero_rssi_is_422(client):
    floor_id, _, _ = populated_floor(client)
    body = {"floor_id": floor_id, "readings": [{"source_id": "esp1", "rssi": 0}]}
    assert client.post("/position/estimate", json=body).status_code == 422


def test_unknown_beacons_are_422(client):
    floor_id, _, _ = populated_floor(client)
    body = {"floor_id": floor_id, "readings": [{"source_id": "esp9", "rssi": -50}]}
    r = client.post("/position/estimate", json=body)
    assert r.status_code == 422
    assert "known beacon" in r.json()["detail"]
