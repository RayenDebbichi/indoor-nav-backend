from sqlalchemy.orm import Session

from app.models.building import Building
from app.schemas.building import BuildingCreate, BuildingUpdate
from app.services.positioning_cache import invalidate_all


def get_buildings(db: Session, skip: int = 0, limit: int = 100):
    return db.query(Building).offset(skip).limit(limit).all()


def get_building(db: Session, building_id: int):
    return db.query(Building).filter(Building.id == building_id).first()


def create_building(db: Session, data: BuildingCreate):
    building = Building(**data.model_dump())
    db.add(building)
    db.commit()
    db.refresh(building)  # reloads the object so it has its new id
    return building


def update_building(db: Session, building_id: int, data: BuildingUpdate):
    building = get_building(db, building_id)
    if building is None:
        return None
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(building, field, value)
    db.commit()
    db.refresh(building)
    return building


def delete_building(db: Session, building_id: int):
    building = get_building(db, building_id)
    if building is None:
        return False
    db.delete(building)
    db.commit()
    invalidate_all(db)
    return True