import math

from sqlalchemy.orm import Session

from app.models.nav_edge import NavEdge
from app.models.nav_node import NavNode
from app.schemas.nav import NavEdgeCreate, NavNodeCreate, NavNodeUpdate


def get_nodes_by_floor(db: Session, floor_id: int):
    return db.query(NavNode).filter(NavNode.floor_id == floor_id).order_by(NavNode.id).all()


def get_node(db: Session, node_id: int):
    return db.query(NavNode).filter(NavNode.id == node_id).first()


def create_node(db: Session, floor_id: int, data: NavNodeCreate):
    node = NavNode(floor_id=floor_id, **data.model_dump())
    db.add(node)
    db.commit()
    db.refresh(node)
    return node


def update_node(db: Session, node_id: int, data: NavNodeUpdate):
    node = get_node(db, node_id)
    if node is None:
        return None
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(node, field, value)
    db.commit()
    db.refresh(node)
    return node


def delete_node(db: Session, node_id: int):
    node = get_node(db, node_id)
    if node is None:
        return False
    db.query(NavEdge).filter(
        (NavEdge.from_node_id == node_id) | (NavEdge.to_node_id == node_id)
    ).delete(synchronize_session=False)
    db.delete(node)
    db.commit()
    return True


def get_edges_by_floor(db: Session, floor_id: int):
    ids = [n.id for n in get_nodes_by_floor(db, floor_id)]
    if not ids:
        return []
    return db.query(NavEdge).filter(NavEdge.from_node_id.in_(ids)).order_by(NavEdge.id).all()


def create_edge(db: Session, data: NavEdgeCreate):
    a = get_node(db, data.from_node_id)
    b = get_node(db, data.to_node_id)
    distance = math.hypot(b.x - a.x, b.y - a.y)
    edge = NavEdge(
        from_node_id=a.id,
        to_node_id=b.id,
        distance=distance,
        is_accessible=data.is_accessible,
    )
    db.add(edge)
    db.commit()
    db.refresh(edge)
    return edge


def get_edge(db: Session, edge_id: int):
    return db.query(NavEdge).filter(NavEdge.id == edge_id).first()


def delete_edge(db: Session, edge_id: int):
    edge = get_edge(db, edge_id)
    if edge is None:
        return False
    db.delete(edge)
    db.commit()
    return True
def update_node(db: Session, node_id: int, data: NavNodeUpdate):
    node = get_node(db, node_id)
    if node is None:
        return None
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(node, field, value)
    for edge in node.edges_out + node.edges_in:
        edge.distance = math.hypot(
            edge.to_node.x - edge.from_node.x,
            edge.to_node.y - edge.from_node.y,
        )
    db.commit()
    db.refresh(node)
    return node