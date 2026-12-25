from sqlalchemy.orm import Session

from app.models.zone import Zone
from app.schemas.zone import ZoneCreate, ZoneUpdate
from app.services.positioning_cache import invalidate_floor


def get_zones_by_floor(db: Session, floor_id: int):
    return db.query(Zone).filter(Zone.floor_id == floor_id).order_by(Zone.id).all()


def get_zone(db: Session, zone_id: int):
    return db.query(Zone).filter(Zone.id == zone_id).first()


def create_zone(db: Session, floor_id: int, data: ZoneCreate):
    zone = Zone(floor_id=floor_id, **data.model_dump())
    db.add(zone)
    db.commit()
    db.refresh(zone)
    return zone


def update_zone(db: Session, zone_id: int, data: ZoneUpdate):
    zone = get_zone(db, zone_id)
    if zone is None:
        return None
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(zone, field, value)
    db.commit()
    db.refresh(zone)
    return zone


def delete_zone(db: Session, zone_id: int):
    zone = get_zone(db, zone_id)
    if zone is None:
        return False
    floor_id = zone.floor_id
    db.delete(zone)
    db.commit()
    invalidate_floor(db, floor_id)
    return True