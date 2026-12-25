import math

import pytest

from app.services.navigation_service import (
    NoRouteError, build_graph, dijkstra, nearest_node, shortest_route,
)

# A(0,0)  B(4,0)  C(4,3)  D(0,4)  E(20,20, isolated)
NODES = [
    (1, 0.0, 0.0, "A"),
    (2, 4.0, 0.0, "B"),
    (3, 4.0, 3.0, "C"),
    (4, 0.0, 4.0, "D"),
    (5, 20.0, 20.0, "E"),
]
COORDS = {n[0]: (n[1], n[2]) for n in NODES}


def edge(a, b, accessible=True):
    distance = math.hypot(COORDS[a][0] - COORDS[b][0], COORDS[a][1] - COORDS[b][1])
    return (a, b, distance, accessible)


def graph(**kwargs):
    ab_accessible = kwargs.get("ab_accessible", True)
    edges = [edge(1, 2, ab_accessible), edge(2, 3), edge(1, 4), edge(4, 3)]
    return build_graph(NODES, edges)


def test_picks_the_shortest_path():
    path, distance = dijkstra(graph(), 1, 3)
    assert path == [1, 2, 3]          # A-B-C = 7 m, shorter than A-D-C = 8.12 m
    assert distance == pytest.approx(7.0)


def test_edges_work_in_both_directions():
    path, _ = dijkstra(graph(), 3, 1)
    assert path == [3, 2, 1]


def test_inaccessible_edge_is_never_used():
    path, distance = dijkstra(graph(ab_accessible=False), 1, 3)
    assert path == [1, 4, 3]
    assert distance == pytest.approx(4.0 + math.hypot(4.0, 1.0))


def test_disconnected_node_has_no_route():
    with pytest.raises(NoRouteError):
        dijkstra(graph(), 1, 5)


def test_unknown_destination_has_no_route():
    with pytest.raises(NoRouteError):
        dijkstra(graph(), 1, 999)


def test_nearest_node():
    assert nearest_node(graph(), 3.8, 0.4) == 2


def test_route_from_a_position_includes_the_walk_to_the_first_node():
    result = shortest_route(graph(), 0.0, 1.0, goal_node_id=3)
    assert [w.label for w in result.waypoints] == ["A", "B", "C"]
    assert result.total_distance == pytest.approx(1.0 + 7.0)


def test_already_at_the_destination():
    result = shortest_route(graph(), 4.0, 2.5, goal_node_id=3)
    assert [w.label for w in result.waypoints] == ["C"]
    assert result.total_distance == pytest.approx(0.5)


def test_empty_graph_has_no_route():
    with pytest.raises(NoRouteError):
        shortest_route(build_graph([], []), 0.0, 0.0, goal_node_id=1)
