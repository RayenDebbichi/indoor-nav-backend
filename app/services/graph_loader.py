from sqlalchemy.orm import Session

from app.models.nav_edge import NavEdge
from app.models.nav_node import NavNode
from app.services.navigation_service import NavGraph, build_graph


def load_graph(db: Session, floor_id: int) -> NavGraph:
    """Reads one floor's nodes and edges and builds the routing graph."""
    nodes = db.query(NavNode).filter(NavNode.floor_id == floor_id).all()
    ids = [n.id for n in nodes]
    edges = (
        db.query(NavEdge).filter(NavEdge.from_node_id.in_(ids)).all()
        if ids else []
    )
    return build_graph(
        [(n.id, n.x, n.y, n.label) for n in nodes],
        [(e.from_node_id, e.to_node_id, e.distance, e.is_accessible) for e in edges],
    )