from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.crud import building as building_crud
from app.crud import floor as crud
from app.crud import zone as zone_crud
from app.database.session import get_db
from app.schemas.floor import FloorCreate, FloorMap, FloorRead, FloorUpdate
router = APIRouter(tags=["Floors"])


@router.get("/buildings/{building_id}/floors", response_model=List[FloorRead])
def list_floors(building_id: int, db: Session = Depends(get_db)):
    if building_crud.get_building(db, building_id) is None:
        raise HTTPException(status_code=404, detail="Building not found")
    return crud.get_floors_by_building(db, building_id)


@router.post(
    "/buildings/{building_id}/floors",
    response_model=FloorRead,
    status_code=status.HTTP_201_CREATED,
)
def create_floor(building_id: int, data: FloorCreate, db: Session = Depends(get_db)):
    if building_crud.get_building(db, building_id) is None:
        raise HTTPException(status_code=404, detail="Building not found")
    return crud.create_floor(db, building_id, data)


@router.get("/floors/{floor_id}", response_model=FloorRead)
def get_floor(floor_id: int, db: Session = Depends(get_db)):
    floor = crud.get_floor(db, floor_id)
    if floor is None:
        raise HTTPException(status_code=404, detail="Floor not found")
    return floor


@router.patch("/floors/{floor_id}", response_model=FloorRead)
def update_floor(floor_id: int, data: FloorUpdate, db: Session = Depends(get_db)):
    floor = crud.update_floor(db, floor_id, data)
    if floor is None:
        raise HTTPException(status_code=404, detail="Floor not found")
    return floor


@router.delete("/floors/{floor_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_floor(floor_id: int, db: Session = Depends(get_db)):
    if not crud.delete_floor(db, floor_id):
        raise HTTPException(status_code=404, detail="Floor not found")
    
    
@router.get("/floors/{floor_id}/map", response_model=FloorMap)
def get_floor_map(floor_id: int, db: Session = Depends(get_db)):
    floor = crud.get_floor(db, floor_id)
    if floor is None:
        raise HTTPException(status_code=404, detail="Floor not found")
    return FloorMap(
        floor_id=floor.id,
        width=floor.width,
        height=floor.height,
        map_image=floor.map_image,
        zones=zone_crud.get_zones_by_floor(db, floor_id),
    )