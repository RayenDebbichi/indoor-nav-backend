from sqlalchemy.orm import Session

from app.models.reference_point import ReferencePoint
from app.schemas.reference_point import ReferencePointCreate, ReferencePointUpdate
from app.services.positioning_cache import invalidate_floor


def get_reference_points_by_floor(db: Session, floor_id: int):
    return (
        db.query(ReferencePoint)
        .filter(ReferencePoint.floor_id == floor_id)
        .order_by(ReferencePoint.id)
        .all()
    )


def get_reference_point(db: Session, rp_id: int):
    return db.query(ReferencePoint).filter(ReferencePoint.id == rp_id).first()


def create_reference_point(db: Session, floor_id: int, data: ReferencePointCreate):
    rp = ReferencePoint(floor_id=floor_id, **data.model_dump())
    db.add(rp)
    db.commit()
    db.refresh(rp)
    return rp


def update_reference_point(db: Session, rp_id: int, data: ReferencePointUpdate):
    rp = get_reference_point(db, rp_id)
    if rp is None:
        return None
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(rp, field, value)
    db.commit()
    db.refresh(rp)
    invalidate_floor(db, rp.floor_id)
    return rp


def delete_reference_point(db: Session, rp_id: int):
    rp = get_reference_point(db, rp_id)
    if rp is None:
        return False
    floor_id = rp.floor_id
    db.delete(rp)
    db.commit()
    invalidate_floor(db, floor_id)
    return True