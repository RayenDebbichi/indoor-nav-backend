from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict

NodeType = Literal["waypoint", "intersection", "doorway", "destination"]


class NavNodeCreate(BaseModel):
    x: float
    y: float
    node_type: NodeType = "waypoint"
    label: Optional[str] = None


class NavNodeUpdate(BaseModel):
    x: Optional[float] = None
    y: Optional[float] = None
    node_type: Optional[NodeType] = None
    label: Optional[str] = None


class NavNodeRead(BaseModel):
    id: int
    floor_id: int
    x: float
    y: float
    node_type: str
    label: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class NavEdgeCreate(BaseModel):
    from_node_id: int
    to_node_id: int
    is_accessible: bool = True
    # distance is not sent: the server computes it from the node coordinates


class NavEdgeRead(BaseModel):
    id: int
    from_node_id: int
    to_node_id: int
    distance: float
    is_accessible: bool

    model_config = ConfigDict(from_attributes=True)