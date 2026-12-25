from typing import Optional

from sqlalchemy.orm import Session

from app.models.destination import Destination
from app.schemas.destination import DestinationCreate, DestinationUpdate


def get_destinations(db: Session, floor_id: Optional[int] = None):
    query = db.query(Destination)
    if floor_id is not None:
        query = query.filter(Destination.floor_id == floor_id)
    return query.order_by(Destination.name).all()


def get_destination(db: Session, destination_id: int):
    return db.query(Destination).filter(Destination.id == destination_id).first()


def create_destination(db: Session, floor_id: int, data: DestinationCreate):
    destination = Destination(floor_id=floor_id, **data.model_dump())
    db.add(destination)
    db.commit()
    db.refresh(destination)
    return destination


def update_destination(db: Session, destination_id: int, data: DestinationUpdate):
    destination = get_destination(db, destination_id)
    if destination is None:
        return None
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(destination, field, value)
    db.commit()
    db.refresh(destination)
    return destination


def delete_destination(db: Session, destination_id: int):
    destination = get_destination(db, destination_id)
    if destination is None:
        return False
    db.delete(destination)
    db.commit()
    return True