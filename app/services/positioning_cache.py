import threading
import logging
from typing import Optional
from weakref import WeakKeyDictionary

from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from app.services.fingerprint_loader import load_fingerprint_set, load_sample_set
from app.services.positioning_service import PositioningEngine

logger = logging.getLogger("indoor-nav.positioning_cache")

_lock = threading.Lock()
_cache: "WeakKeyDictionary[Engine, dict[int, PositioningEngine]]" = WeakKeyDictionary()


def _floors_for(db: Session) -> dict[int, PositioningEngine]:
    # Key by the DB engine so each in-memory test database gets its own cache.
    return _cache.setdefault(db.get_bind(), {})


def get_positioning_engine(db: Session, floor_id: int) -> Optional[PositioningEngine]:
    """Return the cached PositioningEngine for this DB and floor, or None if the floor has no fingerprints."""
    with _lock:
        floors = _floors_for(db)
        if floor_id in floors:
            logger.debug("positioning cache hit: floor=%s", floor_id)
            return floors[floor_id]

        logger.debug("positioning cache miss: floor=%s", floor_id)
        fp_set = load_fingerprint_set(db, floor_id)
        if not fp_set.point_ids:
            logger.debug("positioning cache: floor %s has no fingerprints, returning None", floor_id)
            return None  # do not cache an empty floor; later ingest must rebuild it
        sample_set = load_sample_set(db, floor_id)
        engine = PositioningEngine(fp_set, sample_set)
        floors[floor_id] = engine
        logger.debug("positioning cache: built new engine for floor=%s", floor_id)
        return engine


def invalidate_floor(db: Session, floor_id: int) -> None:
    """Drop the cached engine for one floor on this DB."""
    with _lock:
        floors = _cache.get(db.get_bind())
        if floors is not None:
            floors.pop(floor_id, None)
            logger.info("positioning cache invalidated: floor=%s", floor_id)


def invalidate_all(db: Session) -> None:
    """Drop all cached engines on this DB (used for cascading deletes)."""
    with _lock:
        _cache.pop(db.get_bind(), None)
        logger.info("positioning cache invalidated: all floors")
