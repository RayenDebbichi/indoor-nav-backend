from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.crud import floor as floor_crud
from app.crud import zone as crud
from app.database.session import get_db
from app.schemas.zone import ZoneCreate, ZoneRead, ZoneUpdate

router = APIRouter(tags=["Zones"])


@router.get("/floors/{floor_id}/zones", response_model=List[ZoneRead])
def list_zones(floor_id: int, db: Session = Depends(get_db)):
    if floor_crud.get_floor(db, floor_id) is None:
        raise HTTPException(status_code=404, detail="Floor not found")
    return crud.get_zones_by_floor(db, floor_id)


@router.post(
    "/floors/{floor_id}/zones",
    response_model=ZoneRead,
    status_code=status.HTTP_201_CREATED,
)
def create_zone(floor_id: int, data: ZoneCreate, db: Session = Depends(get_db)):
    if floor_crud.get_floor(db, floor_id) is None:
        raise HTTPException(status_code=404, detail="Floor not found")
    return crud.create_zone(db, floor_id, data)


@router.get("/zones/{zone_id}", response_model=ZoneRead)
def get_zone(zone_id: int, db: Session = Depends(get_db)):
    zone = crud.get_zone(db, zone_id)
    if zone is None:
        raise HTTPException(status_code=404, detail="Zone not found")
    return zone


@router.patch("/zones/{zone_id}", response_model=ZoneRead)
def update_zone(zone_id: int, data: ZoneUpdate, db: Session = Depends(get_db)):
    zone = crud.update_zone(db, zone_id, data)
    if zone is None:
        raise HTTPException(status_code=404, detail="Zone not found")
    return zone


@router.delete("/zones/{zone_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_zone(zone_id: int, db: Session = Depends(get_db)):
    if not crud.delete_zone(db, zone_id):
        raise HTTPException(status_code=404, detail="Zone not found")