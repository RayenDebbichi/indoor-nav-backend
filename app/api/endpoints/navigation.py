from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.crud import destination as destination_crud
from app.crud import floor as floor_crud
from app.database.session import get_db
from app.schemas.navigation import RouteRequest, RouteResponse, WaypointOut
from app.services.graph_loader import load_graph
from app.services.navigation_service import NoRouteError, shortest_route

router = APIRouter(prefix="/navigation", tags=["Navigation"])


@router.post("/route", response_model=RouteResponse)
def calculate_route(data: RouteRequest, db: Session = Depends(get_db)):
    if floor_crud.get_floor(db, data.floor_id) is None:
        raise HTTPException(status_code=404, detail="Floor not found")

    destination = destination_crud.get_destination(db, data.destination_id)
    if destination is None:
        raise HTTPException(status_code=404, detail="Destination not found")
    if destination.floor_id != data.floor_id:
        raise HTTPException(status_code=422, detail="The destination is not on this floor")

    graph = load_graph(db, data.floor_id)
    try:
        route = shortest_route(graph, data.x, data.y, destination.nav_node_id)
    except NoRouteError as error:
        raise HTTPException(status_code=409, detail=str(error))

    waypoints = [WaypointOut(x=w.x, y=w.y, label=w.label) for w in route.waypoints]
    waypoints[-1].label = destination.name  # the last stop is called by the destination's name
    return RouteResponse(total_distance=round(route.total_distance, 2), waypoints=waypoints)