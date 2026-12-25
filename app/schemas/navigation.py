from typing import List, Optional

from pydantic import BaseModel


class RouteRequest(BaseModel):
    floor_id: int
    x: float
    y: float
    destination_id: int


class WaypointOut(BaseModel):
    x: float
    y: float
    label: Optional[str] = None


class RouteResponse(BaseModel):
    total_distance: float
    waypoints: List[WaypointOut]