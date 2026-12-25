from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.crud import floor as floor_crud
from app.crud import reference_point as crud
from app.crud import zone as zone_crud
from app.database.session import get_db
from app.schemas.reference_point import (
    ReferencePointCreate, ReferencePointRead, ReferencePointUpdate,
)

router = APIRouter(tags=["Reference points"])


def check_inside_floor(floor, x, y):
    """Raise 422 if (x, y) is negative or outside the floor size (when known)."""
    if x is not None and (x < 0 or (floor.width is not None and x > floor.width)):
        raise HTTPException(status_code=422, detail="x is outside the floor")
    if y is not None and (y < 0 or (floor.height is not None and y > floor.height)):
        raise HTTPException(status_code=422, detail="y is outside the floor")


@router.get("/floors/{floor_id}/reference-points", response_model=List[ReferencePointRead])
def list_reference_points(floor_id: int, db: Session = Depends(get_db)):
    if floor_crud.get_floor(db, floor_id) is None:
        raise HTTPException(status_code=404, detail="Floor not found")
    return crud.get_reference_points_by_floor(db, floor_id)


@router.post(
    "/floors/{floor_id}/reference-points",
    response_model=ReferencePointRead,
    status_code=status.HTTP_201_CREATED,
)
def create_reference_point(floor_id: int, data: ReferencePointCreate, db: Session = Depends(get_db)):
    floor = floor_crud.get_floor(db, floor_id)
    if floor is None:
        raise HTTPException(status_code=404, detail="Floor not found")
    zone = zone_crud.get_zone(db, data.zone_id)
    if zone is None:
        raise HTTPException(status_code=404, detail="Zone not found")
    if zone.floor_id != floor_id:
        raise HTTPException(status_code=422, detail="The zone is not on this floor")
    check_inside_floor(floor, data.x, data.y)
    return crud.create_reference_point(db, floor_id, data)


@router.get("/reference-points/{rp_id}", response_model=ReferencePointRead)
def get_reference_point(rp_id: int, db: Session = Depends(get_db)):
    rp = crud.get_reference_point(db, rp_id)
    if rp is None:
        raise HTTPException(status_code=404, detail="Reference point not found")
    return rp


@router.patch("/reference-points/{rp_id}", response_model=ReferencePointRead)
def update_reference_point(rp_id: int, data: ReferencePointUpdate, db: Session = Depends(get_db)):
    rp = crud.get_reference_point(db, rp_id)
    if rp is None:
        raise HTTPException(status_code=404, detail="Reference point not found")
    check_inside_floor(floor_crud.get_floor(db, rp.floor_id), data.x, data.y)
    return crud.update_reference_point(db, rp_id, data)


@router.delete("/reference-points/{rp_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_reference_point(rp_id: int, db: Session = Depends(get_db)):
    if not crud.delete_reference_point(db, rp_id):
        raise HTTPException(status_code=404, detail="Reference point not found")