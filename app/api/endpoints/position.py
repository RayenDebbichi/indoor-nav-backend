from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.crud import floor as floor_crud
from app.crud import zone as zone_crud
from app.database.session import get_db
from app.schemas.position import PositionRequest, PositionResponse
from app.services.positioning_cache import get_positioning_engine

router = APIRouter(prefix="/position", tags=["Position"])


@router.post("/estimate", response_model=PositionResponse)
def estimate_position(
    data: PositionRequest,
    db: Annotated[Session, Depends(get_db)],
):
    if floor_crud.get_floor(db, data.floor_id) is None:
        raise HTTPException(status_code=404, detail="Floor not found")

    engine = get_positioning_engine(db, data.floor_id)
    if engine is None:
        raise HTTPException(status_code=409, detail="No fingerprints stored for this floor yet")

    try:
        result = engine.estimate([(r.source_id, r.rssi) for r in data.readings])
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error))

    zone = zone_crud.get_zone(db, result.zone_id)
    return PositionResponse(
        floor_id=data.floor_id,
        zone_id=result.zone_id,
        zone_name=zone.name,
        x=round(result.x, 2),
        y=round(result.y, 2),
        confidence=round(result.confidence, 2),
    )
