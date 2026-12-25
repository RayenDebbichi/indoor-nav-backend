from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.fingerprint import Fingerprint
from app.models.reference_point import ReferencePoint
from app.services.positioning_cache import invalidate_floor


def _floor_id_for(db: Session, reference_point_id: int):
    return (
        db.query(ReferencePoint.floor_id)
        .filter(ReferencePoint.id == reference_point_id)
        .scalar()
    )


def add_samples(db: Session, reference_point_id: int, samples) -> int:
    """Store the samples and return how many fingerprint rows were created."""
    last = (
        db.query(func.max(Fingerprint.sample_index))
        .filter(Fingerprint.reference_point_id == reference_point_id)
        .scalar()
    ) or 0
    rows = []
    for index, sample in enumerate(samples, start=last + 1):
        for reading in sample.readings:
            rows.append(
                Fingerprint(
                    reference_point_id=reference_point_id,
                    source_id=reading.source_id,
                    rssi=reading.rssi,
                    sample_index=index,
                )
            )
    floor_id = _floor_id_for(db, reference_point_id)
    db.add_all(rows)
    db.commit()
    invalidate_floor(db, floor_id)
    return len(rows)


def get_fingerprints(db: Session, reference_point_id: int):
    return (
        db.query(Fingerprint)
        .filter(Fingerprint.reference_point_id == reference_point_id)
        .order_by(Fingerprint.sample_index, Fingerprint.source_id)
        .all()
    )


def delete_fingerprints(db: Session, reference_point_id: int) -> int:
    floor_id = _floor_id_for(db, reference_point_id)
    count = (
        db.query(Fingerprint)
        .filter(Fingerprint.reference_point_id == reference_point_id)
        .delete(synchronize_session=False)
    )
    db.commit()
    invalidate_floor(db, floor_id)
    return count