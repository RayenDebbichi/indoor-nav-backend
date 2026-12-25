def add_samples(client, rp_id, esp1, esp2, n=5):
    body = {
        "reference_point_id": rp_id,
        "samples": [
            {"readings": [
                {"source_id": "esp1", "rssi": esp1},
                {"source_id": "esp2", "rssi": esp2},
            ]}
            for _ in range(n)
        ],
    }
    assert client.post("/fingerprints", json=body).status_code == 201


def make_floor(client):
    building = client.post("/buildings", json={"name": "Test building"}).json()
    floor = client.post(
        f"/buildings/{building['id']}/floors",
        json={"level": 0, "width": 40, "height": 25},
    ).json()
    zone = client.post(
        f"/floors/{floor['id']}/zones",
        json={"name": "Main corridor", "zone_type": "corridor"},
    ).json()
    return building["id"], floor["id"], zone["id"]


def make_point(client, floor_id, zone_id, x, y, esp1=-50.0, esp2=-90.0):
    rp = client.post(
        f"/floors/{floor_id}/reference-points",
        json={"zone_id": zone_id, "x": x, "y": y},
    ).json()
    add_samples(client, rp["id"], esp1, esp2)
    return rp["id"]


def estimate(client, floor_id, esp1=-50.0, esp2=-90.0):
    return client.post(
        "/position/estimate",
        json={"floor_id": floor_id, "readings": [
            {"source_id": "esp1", "rssi": esp1},
            {"source_id": "esp2", "rssi": esp2},
        ]},
    )


def test_ingest_invalidates_cached_engine(client):
    _, floor_id, zone_id = make_floor(client)
    rp_near = make_point(client, floor_id, zone_id, 2.0, 5.0, -50.0, -90.0)
    make_point(client, floor_id, zone_id, 20.0, 5.0, -90.0, -50.0)

    before = estimate(client, floor_id)
    assert before.status_code == 200
    assert before.json()["x"] < 4

    add_samples(client, rp_near, -110.0, -110.0, n=20)
    after = estimate(client, floor_id)
    assert after.status_code == 200
    assert after.json()["x"] > 8


def test_clear_fingerprints_invalidates_to_409(client):
    _, floor_id, zone_id = make_floor(client)
    rp_id = make_point(client, floor_id, zone_id, 2.0, 5.0)
    assert estimate(client, floor_id).status_code == 200

    assert client.delete(f"/reference-points/{rp_id}/fingerprints").status_code == 204
    assert estimate(client, floor_id).status_code == 409


def test_update_reference_point_invalidates_cache(client):
    _, floor_id, zone_id = make_floor(client)
    rp_id = make_point(client, floor_id, zone_id, 2.0, 5.0)
    assert estimate(client, floor_id).json()["x"] < 4

    assert client.patch(f"/reference-points/{rp_id}", json={"x": 30.0}).status_code == 200
    assert estimate(client, floor_id).json()["x"] > 26


def test_delete_zone_invalidates_cache(client):
    _, floor_id, zone_id = make_floor(client)
    make_point(client, floor_id, zone_id, 2.0, 5.0)
    assert estimate(client, floor_id).status_code == 200

    assert client.delete(f"/zones/{zone_id}").status_code == 204
    assert estimate(client, floor_id).status_code == 409


def test_delete_building_invalidates_reused_floor_id(client):
    building_id, floor_id, zone_id = make_floor(client)
    make_point(client, floor_id, zone_id, 2.0, 5.0)
    assert estimate(client, floor_id).status_code == 200

    assert client.delete(f"/buildings/{building_id}").status_code == 204
    other = client.post("/buildings", json={"name": "Fresh building"}).json()
    fresh_floor = client.post(
        f"/buildings/{other['id']}/floors",
        json={"level": 0, "width": 40, "height": 25},
    ).json()
    assert fresh_floor["id"] == floor_id  # SQLite reuses the id
    assert estimate(client, fresh_floor["id"]).status_code == 409
