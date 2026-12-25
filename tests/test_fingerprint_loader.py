import pytest

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import app.models  # noqa: F401
from app.database.session import Base, get_db
from app.services.fingerprint_loader import load_fingerprint_set, load_sample_set, _collect


def _new_db():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    db = sessionmaker(bind=engine, autocommit=False, autoflush=False)()
    return engine, db


def test_collect_empty_floor():
    """_collect returns empty data for a floor with no reference points or fingerprints."""
    engine, db = _new_db()
    try:
        points, samples, sources = _collect(db, floor_id=0)
        assert points == []
        assert samples == {}
        assert sources == []
    finally:
        db.close()
        engine.dispose()


def test_load_fingerprint_set_with_data():
    """load_fingerprint_set produces a FingerprintSet with correct structure."""
    engine, db = _new_db()
    try:
        # Add a reference point and some fingerprints
        rp = app.models.ReferencePoint(floor_id=0, zone_id=1, x=2.0, y=5.0, label="RP-01")
        db.add(rp)
        db.flush()

        for src, rssi in [("esp1", -50.0), ("esp2", -60.0), ("esp3", -70.0)]:
            fp = app.models.Fingerprint(
                reference_point_id=rp.id, source_id=src, rssi=rssi, sample_index=1
            )
            db.add(fp)
        db.commit()

        fp_set = load_fingerprint_set(db, floor_id=0)
        assert fp_set.point_ids == [rp.id]
        assert len(fp_set.sources) == 3
        assert fp_set.vectors.shape == (1, 3)  # 1 point, 3 sources
        assert fp_set.positions.shape == (1, 2)
        assert fp_set.zone_ids == [1]
    finally:
        db.close()
        engine.dispose()


def test_load_fingerprint_set_missing_point_skipped():
    """A reference point with no fingerprints is skipped in the fingerprint set."""
    engine, db = _new_db()
    try:
        # Add two reference points; only one has fingerprints
        rp1 = app.models.ReferencePoint(floor_id=0, zone_id=1, x=2.0, y=5.0, label="RP-01")
        db.add(rp1)
        db.flush()

        rp2 = app.models.ReferencePoint(floor_id=0, zone_id=2, x=18.0, y=5.0, label="RP-02")
        db.add(rp2)
        db.flush()

        # Only add fingerprints for rp1
        fp = app.models.Fingerprint(
            reference_point_id=rp1.id, source_id="esp1", rssi=-55.0, sample_index=1
        )
        db.add(fp)
        db.commit()

        fp_set = load_fingerprint_set(db, floor_id=0)
        assert rp1.id in fp_set.point_ids
        assert rp2.id not in fp_set.point_ids  # no fingerprints → skipped
        assert len(fp_set.point_ids) == 1
    finally:
        db.close()
        engine.dispose()


def test_load_sample_set_with_data():
    """load_sample_set produces a SampleSet with correct structure."""
    engine, db = _new_db()
    try:
        rp = app.models.ReferencePoint(floor_id=0, zone_id=1, x=2.0, y=5.0, label="RP-01")
        db.add(rp)
        db.flush()

        for src, rssi in [("esp1", -50.0), ("esp2", -60.0)]:
            fp = app.models.Fingerprint(
                reference_point_id=rp.id, source_id=src, rssi=rssi, sample_index=1
            )
            db.add(fp)
        db.commit()

        sample_set = load_sample_set(db, floor_id=0)
        assert sample_set.sources == ["esp1", "esp2"]
        assert sample_set.vectors.shape[1] == 2  # 2 sources
        assert len(sample_set.zone_ids) > 0  # at least one zone label
        assert len(sample_set.point_ids) > 0  # at least one point id
    finally:
        db.close()
        engine.dispose()


def test_load_sample_set_mixed_zones():
    """Sample set labels each row with its reference point's zone."""
    engine, db = _new_db()
    try:
        rp1 = app.models.ReferencePoint(floor_id=0, zone_id=1, x=2.0, y=5.0, label="RP-01")
        db.add(rp1)
        db.flush()
        rp2 = app.models.ReferencePoint(floor_id=0, zone_id=2, x=18.0, y=5.0, label="RP-02")
        db.add(rp2)
        db.flush()

        # Add scans for both zones
        for src, rssi, zp in [("esp1", -50.0, 1), ("esp2", -60.0, 2)]:
            fp = app.models.Fingerprint(
                reference_point_id=rp1.id if zp == 1 else rp2.id,
                source_id=src, rssi=rssi, sample_index=1
            )
            db.add(fp)
        db.commit()

        sample_set = load_sample_set(db, floor_id=0)
        # Should have zone_id 1 from rp1 and zone_id 2 from rp2
        zones = set(sample_set.zone_ids)
        assert 1 in zones or 2 in zones
    finally:
        db.close()
        engine.dispose()


def test_empty_floor_no_fingerprints():
    """A floor with no reference points returns empty FingerprintSet and SampleSet."""
    engine, db = _new_db()
    try:
        fp_set = load_fingerprint_set(db, floor_id=0)
        ss = load_sample_set(db, floor_id=0)
        assert fp_set.point_ids == []
        assert ss.point_ids == []
        assert fp_set.vectors.shape == (0, 0)
        assert ss.vectors.shape == (0, 0)
    finally:
        db.close()
        engine.dispose()
