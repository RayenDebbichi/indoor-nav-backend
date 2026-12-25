import pytest

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import app.models  # noqa: F401
from app.database.session import Base, get_db
from app.services.graph_loader import load_graph


def _new_db():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    db = sessionmaker(bind=engine, autocommit=False, autoflush=False)()
    return engine, db


def test_load_graph_empty_floor():
    """A floor with no nodes returns an empty graph."""
    engine, db = _new_db()
    try:
        graph = load_graph(db, floor_id=0)
        assert graph is not None
        assert len(graph.coords) == 0
        assert len(graph.adjacency) == 0
    finally:
        db.close()
        engine.dispose()


def test_load_graph_with_nodes_and_edges():
    """A floor with nodes and edges builds a correct graph."""
    engine, db = _new_db()
    try:
        # Add two nodes on floor 0
        n1 = app.models.NavNode(floor_id=0, x=2.0, y=5.0, label="A", node_type="waypoint")
        db.add(n1)
        db.flush()
        n2 = app.models.NavNode(floor_id=0, x=8.0, y=5.0, label="B", node_type="intersection")
        db.add(n2)
        db.flush()

        # Compute distance
        dist = ((n2.x - n1.x) ** 2 + (n2.y - n1.y) ** 2) ** 0.5

        # Add accessible edge between them
        e1 = app.models.NavEdge(from_node_id=n1.id, to_node_id=n2.id, distance=dist, is_accessible=True)
        db.add(e1)

        # Add reverse edge (build_graph treats edges as bidirectional, but we add both for completeness)
        e2 = app.models.NavEdge(from_node_id=n2.id, to_node_id=n1.id, distance=dist, is_accessible=True)
        db.add(e2)

        db.commit()

        graph = load_graph(db, floor_id=0)
        assert len(graph.coords) == 2
        assert n1.id in graph.coords and n2.id in graph.coords
        # Graph is bidirectional: n1 -> n2 and n2 -> n1
        # Adjacency format: (neighbor_id, distance)
        adj_n1 = graph.adjacency[n1.id]
        adj_n2 = graph.adjacency[n2.id]
        assert n2.id in [a[0] for a in adj_n1]
        assert n1.id in [a[0] for a in adj_n2]
        # Check distance
        dists_n1 = [a[1] for a in adj_n1]
        dists_n2 = [a[1] for a in adj_n2]
        assert pytest.approx(dist) in dists_n1
        assert pytest.approx(dist) in dists_n2
    finally:
        db.close()
        engine.dispose()


def test_load_graph_isolation_per_floor():
    """Two different floor IDs produce independent graphs."""
    e1, db1 = _new_db()
    e2, db2 = _new_db()
    try:
        # Floor 0 has a node
        n0 = app.models.NavNode(floor_id=0, x=1.0, y=1.0, label="A", node_type="waypoint")
        db1.add(n0)
        db1.commit()

        # Floor 1 has a different node
        n1 = app.models.NavNode(floor_id=1, x=10.0, y=10.0, label="B", node_type="waypoint")
        db2.add(n1)
        db2.commit()

        g0 = load_graph(db1, floor_id=0)
        g1 = load_graph(db2, floor_id=1)

        assert len(g0.coords) == 1
        assert len(g1.coords) == 1
        assert 1 in g0.coords and g0.coords[1] == (1.0, 1.0)
        assert 1 in g1.coords and g1.coords[1] == (10.0, 10.0)
    finally:
        db1.close()
        db2.close()
        e1.dispose()
        e2.dispose()


def test_load_graph_inaccessible_edge_excluded():
    """An edge with is_accessible=False is excluded from the graph."""
    engine, db = _new_db()
    try:
        n1 = app.models.NavNode(floor_id=0, x=2.0, y=5.0, label="A", node_type="waypoint")
        db.add(n1)
        db.flush()
        n2 = app.models.NavNode(floor_id=0, x=8.0, y=5.0, label="B", node_type="intersection")
        db.add(n2)
        db.flush()

        dist = ((n2.x - n1.x) ** 2 + (n2.y - n1.y) ** 2) ** 0.5

        # Add inaccessible edge
        e1 = app.models.NavEdge(from_node_id=n1.id, to_node_id=n2.id, distance=dist, is_accessible=False)
        db.add(e1)

        db.commit()

        graph = load_graph(db, floor_id=0)
        assert len(graph.coords) == 2
        # Inaccessible edge should not appear in adjacency
        assert n2.id not in graph.adjacency[n1.id]
        assert n1.id not in graph.adjacency[n2.id]
    finally:
        db.close()
        engine.dispose()
