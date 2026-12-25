import heapq
import math
from dataclasses import dataclass
from typing import Dict, Iterable, List, Optional, Tuple


class NoRouteError(ValueError):
    """Raised when no accessible route exists."""


@dataclass
class NavGraph:
    coords: Dict[int, Tuple[float, float]]
    labels: Dict[int, Optional[str]]
    adjacency: Dict[int, List[Tuple[int, float]]]   # node -> [(neighbor, distance in meters)]


@dataclass
class Waypoint:
    node_id: int
    x: float
    y: float
    label: Optional[str]


@dataclass
class RouteResult:
    total_distance: float
    waypoints: List[Waypoint]


def build_graph(
    nodes: Iterable[Tuple[int, float, float, Optional[str]]],
    edges: Iterable[Tuple[int, int, float, bool]],
) -> NavGraph:
    """nodes: (id, x, y, label)   edges: (from_id, to_id, distance, is_accessible)
    Edges are walkable in both directions. Inaccessible edges are left out."""
    coords, labels = {}, {}
    for node_id, x, y, label in nodes:
        coords[node_id] = (x, y)
        labels[node_id] = label

    adjacency = {node_id: [] for node_id in coords}
    for from_id, to_id, distance, is_accessible in edges:
        if not is_accessible or from_id not in coords or to_id not in coords:
            continue
        adjacency[from_id].append((to_id, distance))
        adjacency[to_id].append((from_id, distance))
    return NavGraph(coords=coords, labels=labels, adjacency=adjacency)


def nearest_node(graph: NavGraph, x: float, y: float) -> int:
    if not graph.coords:
        raise NoRouteError("the floor has no navigation nodes")
    return min(
        graph.coords,
        key=lambda node_id: (math.hypot(graph.coords[node_id][0] - x, graph.coords[node_id][1] - y), node_id),
    )


def dijkstra(graph: NavGraph, start: int, goal: int) -> Tuple[List[int], float]:
    """Shortest path by total distance. Returns (node ids from start to goal, meters)."""
    if start not in graph.coords or goal not in graph.coords:
        raise NoRouteError("unknown start or destination node")

    best = {start: 0.0}
    previous: Dict[int, int] = {}
    visited = set()
    heap = [(0.0, start)]

    while heap:
        distance, node = heapq.heappop(heap)
        if node in visited:
            continue
        visited.add(node)
        if node == goal:
            break
        for neighbor, weight in graph.adjacency.get(node, []):
            candidate = distance + weight
            if candidate < best.get(neighbor, math.inf):
                best[neighbor] = candidate
                previous[neighbor] = node
                heapq.heappush(heap, (candidate, neighbor))

    if goal not in visited:
        raise NoRouteError("no accessible route to the destination")

    path = [goal]
    while path[-1] != start:
        path.append(previous[path[-1]])
    path.reverse()
    return path, best[goal]


def shortest_route(graph: NavGraph, x: float, y: float, goal_node_id: int) -> RouteResult:
    """From a position (x, y): walk to the nearest node, then follow the shortest path."""
    start = nearest_node(graph, x, y)
    path, path_distance = dijkstra(graph, start, goal_node_id)

    sx, sy = graph.coords[start]
    walk_to_start = math.hypot(sx - x, sy - y)

    waypoints = [
        Waypoint(node_id=n, x=graph.coords[n][0], y=graph.coords[n][1], label=graph.labels[n])
        for n in path
    ]
    return RouteResult(total_distance=walk_to_start + path_distance, waypoints=waypoints)
