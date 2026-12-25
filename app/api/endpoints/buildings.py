from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.crud import building as crud
from app.database.session import get_db
from app.schemas.building import BuildingCreate, BuildingRead, BuildingUpdate

router = APIRouter(prefix="/buildings", tags=["Buildings"])


@router.get("", response_model=List[BuildingRead])
def list_buildings(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    return crud.get_buildings(db, skip=skip, limit=limit)


@router.post("", response_model=BuildingRead, status_code=status.HTTP_201_CREATED)
def create_building(data: BuildingCreate, db: Session = Depends(get_db)):
    return crud.create_building(db, data)


@router.get("/{building_id}", response_model=BuildingRead)
def get_building(building_id: int, db: Session = Depends(get_db)):
    building = crud.get_building(db, building_id)
    if building is None:
        raise HTTPException(status_code=404, detail="Building not found")
    return building


@router.patch("/{building_id}", response_model=BuildingRead)
def update_building(building_id: int, data: BuildingUpdate, db: Session = Depends(get_db)):
    building = crud.update_building(db, building_id, data)
    if building is None:
        raise HTTPException(status_code=404, detail="Building not found")
    return building


@router.delete("/{building_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_building(building_id: int, db: Session = Depends(get_db)):
    if not crud.delete_building(db, building_id):
        raise HTTPException(status_code=404, detail="Building not found")