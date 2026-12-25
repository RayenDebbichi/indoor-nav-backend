from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.crud import floor as floor_crud
from app.crud import nav as crud
from app.database.session import get_db
from app.schemas.nav import (
    NavEdgeCreate, NavEdgeRead, NavNodeCreate, NavNodeRead, NavNodeUpdate,
)

router = APIRouter(tags=["Navigation graph"])


@router.get("/floors/{floor_id}/nodes", response_model=List[NavNodeRead])
def list_nodes(floor_id: int, db: Session = Depends(get_db)):
    if floor_crud.get_floor(db, floor_id) is None:
        raise HTTPException(status_code=404, detail="Floor not found")
    return crud.get_nodes_by_floor(db, floor_id)


@router.post(
    "/floors/{floor_id}/nodes",
    response_model=NavNodeRead,
    status_code=status.HTTP_201_CREATED,
)
def create_node(floor_id: int, data: NavNodeCreate, db: Session = Depends(get_db)):
    if floor_crud.get_floor(db, floor_id) is None:
        raise HTTPException(status_code=404, detail="Floor not found")
    return crud.create_node(db, floor_id, data)


@router.patch("/nodes/{node_id}", response_model=NavNodeRead)
def update_node(node_id: int, data: NavNodeUpdate, db: Session = Depends(get_db)):
    node = crud.update_node(db, node_id, data)
    if node is None:
        raise HTTPException(status_code=404, detail="Node not found")
    return node


@router.delete("/nodes/{node_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_node(node_id: int, db: Session = Depends(get_db)):
    if not crud.delete_node(db, node_id):
        raise HTTPException(status_code=404, detail="Node not found")


@router.get("/floors/{floor_id}/edges", response_model=List[NavEdgeRead])
def list_edges(floor_id: int, db: Session = Depends(get_db)):
    if floor_crud.get_floor(db, floor_id) is None:
        raise HTTPException(status_code=404, detail="Floor not found")
    return crud.get_edges_by_floor(db, floor_id)


@router.post("/edges", response_model=NavEdgeRead, status_code=status.HTTP_201_CREATED)
def create_edge(data: NavEdgeCreate, db: Session = Depends(get_db)):
    a = crud.get_node(db, data.from_node_id)
    b = crud.get_node(db, data.to_node_id)
    if a is None or b is None:
        raise HTTPException(status_code=404, detail="Node not found")
    if a.id == b.id:
        raise HTTPException(status_code=422, detail="An edge needs two different nodes")
    if a.floor_id != b.floor_id:
        raise HTTPException(status_code=422, detail="Both nodes must be on the same floor")
    return crud.create_edge(db, data)


@router.delete("/edges/{edge_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_edge(edge_id: int, db: Session = Depends(get_db)):
    if not crud.delete_edge(db, edge_id):
        raise HTTPException(status_code=404, detail="Edge not found")