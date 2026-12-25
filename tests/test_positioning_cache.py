from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import app.models  # noqa: F401
from app.database.session import Base
from app.models.building import Building
from app.models.fingerprint import Fingerprint
from app.models.floor import Floor
from app.models.reference_point import ReferencePoint
from app.models.zone import Zone
from app.services.positioning_cache import (
    get_positioning_engine,
    invalidate_all,
    invalidate_floor,
)


def _new_db():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    db = sessionmaker(bind=engine, autocommit=False, autoflush=False)()
    building = Building(name="Test building")
    db.add(building)
    db.commit()
    return engine, db, building.id


def _seed_floor(db, building_id, level=0, floor=None):
    if floor is None:
        floor = Floor(building_id=building_id, level=level)
        db.add(floor)
        db.flush()
    zone = Zone(floor_id=floor.id, name=f"Zone {level}")
    db.add(zone)
    db.flush()
    rp = ReferencePoint(floor_id=floor.id, zone_id=zone.id, x=2.0, y=5.0, label=f"P{level}")
    db.add(rp)
    db.flush()
    for index, rssi in enumerate([-55.0, -57.0], start=1):
        db.add(
            Fingerprint(
                reference_point_id=rp.id,
                source_id="esp1",
                rssi=rssi,
                sample_index=index,
            )
        )
    db.commit()
    return floor.id


def test_cache_reuses_engine_for_same_db_and_floor():
    engine, db, building_id = _new_db()
    try:
        floor_id = _seed_floor(db, building_id)
        first = get_positioning_engine(db, floor_id)
        assert first is not None

        other = sessionmaker(bind=engine, autocommit=False, autoflush=False)()
        try:
            assert get_positioning_engine(other, floor_id) is first
        finally:
            other.close()
    finally:
        db.close()
        engine.dispose()


def test_different_databases_do_not_share_cache():
    e1, db1, b1 = _new_db()
    e2, db2, b2 = _new_db()
    try:
        f1, f2 = _seed_floor(db1, b1), _seed_floor(db2, b2)
        assert f1 == f2 == 1
        assert get_positioning_engine(db1, f1) is not get_positioning_engine(db2, f2)
    finally:
        db1.close()
        db2.close()
        e1.dispose()
        e2.dispose()


def test_invalidate_floor_only_drops_that_floor():
    engine, db, building_id = _new_db()
    try:
        f1, f2 = _seed_floor(db, building_id, 0), _seed_floor(db, building_id, 1)
        old1 = get_positioning_engine(db, f1)
        old2 = get_positioning_engine(db, f2)

        invalidate_floor(db, f1)
        assert get_positioning_engine(db, f1) is not old1
        assert get_positioning_engine(db, f2) is old2
    finally:
        db.close()
        engine.dispose()


def test_invalidate_all_drops_every_floor():
    engine, db, building_id = _new_db()
    try:
        f1, f2 = _seed_floor(db, building_id, 0), _seed_floor(db, building_id, 1)
        old1 = get_positioning_engine(db, f1)
        old2 = get_positioning_engine(db, f2)

        invalidate_all(db)
        assert get_positioning_engine(db, f1) is not old1
        assert get_positioning_engine(db, f2) is not old2
    finally:
        db.close()
        engine.dispose()


def test_empty_floor_is_not_cached():
    engine, db, building_id = _new_db()
    try:
        floor = Floor(building_id=building_id, level=0)
        db.add(floor)
        db.commit()

        assert get_positioning_engine(db, floor.id) is None
        _seed_floor(db, building_id, floor=floor)
        assert get_positioning_engine(db, floor.id) is not None
    finally:
        db.close()
        engine.dispose()
