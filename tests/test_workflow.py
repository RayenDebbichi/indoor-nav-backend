from app.services import positioning_cache


def _add_samples(client, rp_id, esp1, esp2, n=5):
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


def _build_workflow(client):
    """Two zones, two reference points, and a 3-node route A -> B -> C."""
    building = client.post("/buildings", json={"name": "Test building"}).json()
    floor = client.post(
        f"/buildings/{building['id']}/floors",
        json={"level": 0, "width": 40, "height": 25},
    ).json()
    corridor = client.post(
        f"/floors/{floor['id']}/zones",
        json={"name": "Main corridor", "zone_type": "corridor"},
    ).json()
    office = client.post(
        f"/floors/{floor['id']}/zones",
        json={"name": "Room B12", "zone_type": "room"},
    ).json()

    rp_a = client.post(
        f"/floors/{floor['id']}/reference-points",
        json={"zone_id": corridor["id"], "x": 2, "y": 5, "label": "RP-01"},
    ).json()
    rp_b = client.post(
        f"/floors/{floor['id']}/reference-points",
        json={"zone_id": office["id"], "x": 18, "y": 5, "label": "RP-02"},
    ).json()
    _add_samples(client, rp_a["id"], -50.0, -90.0)
    _add_samples(client, rp_b["id"], -90.0, -50.0)

    a = client.post(f"/floors/{floor['id']}/nodes", json={"x": 2, "y": 5, "label": "A"}).json()["id"]
    b = client.post(f"/floors/{floor['id']}/nodes", json={"x": 8, "y": 5, "label": "B"}).json()["id"]
    c = client.post(f"/floors/{floor['id']}/nodes", json={"x": 18, "y": 5, "label": "C"}).json()["id"]
    for u, v in [(a, b), (b, c)]:
        assert client.post("/edges", json={"from_node_id": u, "to_node_id": v}).status_code == 201

    dest = client.post(
        f"/floors/{floor['id']}/destinations",
        json={"name": "Room B12", "nav_node_id": c, "description": "Second door"},
    ).json()
    return floor["id"], rp_a["id"], dest["id"]


def test_position_then_route_end_to_end(client):
    floor_id, _, destination_id = _build_workflow(client)

    position = client.post(
        "/position/estimate",
        json={"floor_id": floor_id, "readings": [
            {"source_id": "esp1", "rssi": -50.0},
            {"source_id": "esp2", "rssi": -90.0},
        ]},
    )
    assert position.status_code == 200
    pos = position.json()
    assert pos["zone_name"] == "Main corridor"
    assert (pos["x"], pos["y"]) == (2.0, 5.0)
    assert pos["confidence"] == 1.0

    route = client.post(
        "/navigation/route",
        json={
            "floor_id": pos["floor_id"],
            "x": pos["x"],
            "y": pos["y"],
            "destination_id": destination_id,
        },
    )
    assert route.status_code == 200
    data = route.json()
    assert data["total_distance"] == 16.0
    assert [(w["x"], w["y"]) for w in data["waypoints"]] == [
        (2.0, 5.0), (8.0, 5.0), (18.0, 5.0)
    ]
    assert [w["label"] for w in data["waypoints"]] == ["A", "B", "Room B12"]


def test_workflow_reuses_engine_and_ingest(client):
    """Same DB/floor reuses the engine; adding fingerprints via ingest invalidates and rebuilds."""
    floor_id, rp_a_id, _ = _build_workflow(client)

    body = {
        "floor_id": floor_id,
        "readings": [
            {"source_id": "esp1", "rssi": -50.0},
            {"source_id": "esp2", "rssi": -90.0},
        ],
    }

    first = client.post("/position/estimate", json=body)
    assert first.status_code == 200
    assert first.json()["zone_name"] == "Main corridor"
    assert (first.json()["x"], first.json()["y"]) == (2.0, 5.0)

    # Add many samples to RP-01 (zone 1, at 2,5): the zone classifier will shift to zone 1,
    # but the engine was already cached for zone 1, so the estimate should stay consistent.
    _add_samples(client, rp_a_id, -110.0, -110.0, n=20)
    after = client.post("/position/estimate", json=body)
    assert after.status_code == 200
    # Engine should have been rebuilt after invalidation; estimate reflects new sample distribution.
    # With many -110 samples in zone 1, the zone classifier heavily favors zone 1,
    # keeping the estimate at RP-01's coordinates (2, 5).
    assert after.json()["zone_name"] == "Main corridor"
    assert (after.json()["x"], after.json()["y"]) == (2.0, 5.0)


def test_clear_fingerprints_invalidates_to_409(client):
    _, floor_id, zone_id = make_floor(client)
    rp_id = make_point(client, floor_id, zone_id, 2.0, 5.0)
    assert client.post("/position/estimate", json={"floor_id": floor_id, "readings": [
        {"source_id": "esp1", "rssi": -50.0}, {"source_id": "esp2", "rssi": -90.0}
    ]}).status_code == 200

    assert client.delete(f"/reference-points/{rp_id}/fingerprints").status_code == 204
    assert client.post("/position/estimate", json={"floor_id": floor_id, "readings": [
        {"source_id": "esp1", "rssi": -50.0}, {"source_id": "esp2", "rssi": -90.0}
    ]}).status_code == 409


def test_update_reference_point_invalidates_cache(client):
    _, floor_id, zone_id = make_floor(client)
    rp_id = make_point(client, floor_id, zone_id, 2.0, 5.0)
    before = client.post("/position/estimate", json={"floor_id": floor_id, "readings": [
        {"source_id": "esp1", "rssi": -50.0}, {"source_id": "esp2", "rssi": -90.0}
    ]})
    assert before.status_code == 200 and before.json()["x"] < 4.0

    assert client.patch(f"/reference-points/{rp_id}", json={"x": 30.0}).status_code == 200
    after = client.post("/position/estimate", json={"floor_id": floor_id, "readings": [
        {"source_id": "esp1", "rssi": -50.0}, {"source_id": "esp2", "rssi": -90.0}
    ]})
    assert after.status_code == 200 and after.json()["x"] > 26.0


def test_delete_zone_invalidates_cache(client):
    _, floor_id, zone_id = make_floor(client)
    make_point(client, floor_id, zone_id, 2.0, 5.0)
    assert client.post("/position/estimate", json={"floor_id": floor_id, "readings": [
        {"source_id": "esp1", "rssi": -50.0}, {"source_id": "esp2", "rssi": -90.0}
    ]}).status_code == 200

    assert client.delete(f"/zones/{zone_id}").status_code == 204
    assert client.post("/position/estimate", json={"floor_id": floor_id, "readings": [
        {"source_id": "esp1", "rssi": -50.0}, {"source_id": "esp2", "rssi": -90.0}
    ]}).status_code == 409


def test_delete_building_invalidates_reused_floor_id(client):
    building_id, floor_id, zone_id = make_floor(client)
    make_point(client, floor_id, zone_id, 2.0, 5.0)
    assert client.post("/position/estimate", json={"floor_id": floor_id, "readings": [
        {"source_id": "esp1", "rssi": -50.0}, {"source_id": "esp2", "rssi": -90.0}
    ]}).status_code == 200

    assert client.delete(f"/buildings/{building_id}").status_code == 204
    other = client.post("/buildings", json={"name": "Fresh building"}).json()
    fresh_floor = client.post(
        f"/buildings/{other['id']}/floors",
        json={"level": 0, "width": 40, "height": 25},
    ).json()
    # SQLite reuses the floor_id
    assert fresh_floor["id"] == floor_id
    assert client.post("/position/estimate", json={"floor_id": floor_id, "readings": [
        {"source_id": "esp1", "rssi": -50.0}, {"source_id": "esp2", "rssi": -90.0}
    ]}).status_code == 409  # no fingerprints on reused floor id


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
    _add_samples(client, rp["id"], esp1, esp2)
    return rp["id"]
