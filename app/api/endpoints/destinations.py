from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.crud import destination as crud
from app.crud import floor as floor_crud
from app.crud import nav as nav_crud
from app.database.session import get_db
from app.schemas.destination import DestinationCreate, DestinationRead, DestinationUpdate

router = APIRouter(tags=["Destinations"])


@router.get("/destinations", response_model=List[DestinationRead])
def list_destinations(floor_id: Optional[int] = None, db: Session = Depends(get_db)):
    return crud.get_destinations(db, floor_id)


@router.post(
    "/floors/{floor_id}/destinations",
    response_model=DestinationRead,
    status_code=status.HTTP_201_CREATED,
)
def create_destination(floor_id: int, data: DestinationCreate, db: Session = Depends(get_db)):
    if floor_crud.get_floor(db, floor_id) is None:
        raise HTTPException(status_code=404, detail="Floor not found")
    node = nav_crud.get_node(db, data.nav_node_id)
    if node is None:
        raise HTTPException(status_code=404, detail="Node not found")
    if node.floor_id != floor_id:
        raise HTTPException(status_code=422, detail="The node is not on this floor")
    return crud.create_destination(db, floor_id, data)


@router.get("/destinations/{destination_id}", response_model=DestinationRead)
def get_destination(destination_id: int, db: Session = Depends(get_db)):
    destination = crud.get_destination(db, destination_id)
    if destination is None:
        raise HTTPException(status_code=404, detail="Destination not found")
    return destination


@router.patch("/destinations/{destination_id}", response_model=DestinationRead)
def update_destination(destination_id: int, data: DestinationUpdate, db: Session = Depends(get_db)):
    destination = crud.update_destination(db, destination_id, data)
    if destination is None:
        raise HTTPException(status_code=404, detail="Destination not found")
    return destination


@router.delete("/destinations/{destination_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_destination(destination_id: int, db: Session = Depends(get_db)):
    if not crud.delete_destination(db, destination_id):
        raise HTTPException(status_code=404, detail="Destination not found")