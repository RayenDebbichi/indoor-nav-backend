def create_floor(client, name="Test building"):
    building = client.post("/buildings", json={"name": name}).json()
    return client.post(
        f"/buildings/{building['id']}/floors",
        json={"level": 0, "width": 40, "height": 25},
    ).json()["id"]


def add_node(client, floor_id, x, y, label):
    return client.post(f"/floors/{floor_id}/nodes", json={"x": x, "y": y, "label": label}).json()["id"]


def add_edge(client, a, b, accessible=True):
    response = client.post("/edges", json={"from_node_id": a, "to_node_id": b, "is_accessible": accessible})
    assert response.status_code == 201


def build_floor(client, ab_accessible=True):
    """A(0,0) B(4,0) C(4,3) D(0,4); destination 'Room C' at node C; E is isolated."""
    floor_id = create_floor(client)
    a = add_node(client, floor_id, 0, 0, "A")
    b = add_node(client, floor_id, 4, 0, "B")
    c = add_node(client, floor_id, 4, 3, "C")
    d = add_node(client, floor_id, 0, 4, "D")
    e = add_node(client, floor_id, 20, 20, "E")
    add_edge(client, a, b, ab_accessible)
    add_edge(client, b, c)
    add_edge(client, a, d)
    add_edge(client, d, c)
    room_c = client.post(f"/floors/{floor_id}/destinations", json={"nav_node_id": c, "name": "Room C"}).json()["id"]
    room_e = client.post(f"/floors/{floor_id}/destinations", json={"nav_node_id": e, "name": "Room E"}).json()["id"]
    return floor_id, room_c, room_e


def route(client, floor_id, destination_id, x=0.0, y=1.0):
    return client.post(
        "/navigation/route",
        json={"floor_id": floor_id, "x": x, "y": y, "destination_id": destination_id},
    )


def test_route_matches_the_contract(client):
    floor_id, room_c, _ = build_floor(client)
    r = route(client, floor_id, room_c)
    assert r.status_code == 200
    data = r.json()
    assert set(data) == {"total_distance", "waypoints"}
    assert data["total_distance"] == 8.0   # 1 m to node A + A-B 4 m + B-C 3 m
    assert [w["label"] for w in data["waypoints"]] == ["A", "B", "Room C"]
    assert set(data["waypoints"][0]) == {"x", "y", "label"}


def test_inaccessible_edge_changes_the_route(client):
    floor_id, room_c, _ = build_floor(client, ab_accessible=False)
    labels = [w["label"] for w in route(client, floor_id, room_c).json()["waypoints"]]
    assert labels == ["A", "D", "Room C"]


def test_unknown_floor_is_404(client):
    assert route(client, 9999, 1).status_code == 404


def test_unknown_destination_is_404(client):
    floor_id, _, _ = build_floor(client)
    assert route(client, floor_id, 9999).status_code == 404


def test_destination_on_another_floor_is_422(client):
    floor_id, room_c, _ = build_floor(client)
    other_floor = create_floor(client, name="Other building")
    assert route(client, other_floor, room_c).status_code == 422


def test_unreachable_destination_is_409(client):
    floor_id, _, room_e = build_floor(client)
    r = route(client, floor_id, room_e)
    assert r.status_code == 409
    assert "route" in r.json()["detail"]