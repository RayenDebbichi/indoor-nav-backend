from sqlalchemy.orm import Session

from app.models.floor import Floor
from app.schemas.floor import FloorCreate, FloorUpdate
from app.services.positioning_cache import invalidate_floor


def get_floors_by_building(db: Session, building_id: int):
    return (
        db.query(Floor)
        .filter(Floor.building_id == building_id)
        .order_by(Floor.level)
        .all()
    )


def get_floor(db: Session, floor_id: int):
    return db.query(Floor).filter(Floor.id == floor_id).first()


def create_floor(db: Session, building_id: int, data: FloorCreate):
    floor = Floor(building_id=building_id, **data.model_dump())
    db.add(floor)
    db.commit()
    db.refresh(floor)
    return floor


def update_floor(db: Session, floor_id: int, data: FloorUpdate):
    floor = get_floor(db, floor_id)
    if floor is None:
        return None
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(floor, field, value)
    db.commit()
    db.refresh(floor)
    return floor


def delete_floor(db: Session, floor_id: int):
    floor = get_floor(db, floor_id)
    if floor is None:
        return False
    db.delete(floor)
    db.commit()
    invalidate_floor(db, floor_id)
    return True