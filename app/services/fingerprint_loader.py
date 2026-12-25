from collections import defaultdict

import numpy as np
from sqlalchemy.orm import Session

from app.models.fingerprint import Fingerprint
from app.models.reference_point import ReferencePoint
from app.services.knn_service import FingerprintSet, SampleSet
from app.services.preprocessing import build_vector


def _collect(db: Session, floor_id: int):
    points = (
        db.query(ReferencePoint)
        .filter(ReferencePoint.floor_id == floor_id)
        .order_by(ReferencePoint.id)
        .all()
    )
    ids = [p.id for p in points]
    rows = (
        db.query(Fingerprint).filter(Fingerprint.reference_point_id.in_(ids)).all()
        if ids else []
    )
    sources = sorted({r.source_id for r in rows})

    # reference point -> sample number -> {source: rssi}
    samples = defaultdict(lambda: defaultdict(dict))
    for r in rows:
        samples[r.reference_point_id][r.sample_index][r.source_id] = r.rssi
    return points, samples, sources


def load_fingerprint_set(db: Session, floor_id: int) -> FingerprintSet:
    """One row per reference point (median of its scans)."""
    points, samples, sources = _collect(db, floor_id)

    vectors, point_ids, positions, zone_ids = [], [], [], []
    for p in points:
        if p.id not in samples:
            continue  # a point without fingerprints cannot be used
        per_scan = np.array([build_vector(s, sources) for s in samples[p.id].values()])
        vectors.append(np.median(per_scan, axis=0))
        point_ids.append(p.id)
        positions.append([p.x, p.y])
        zone_ids.append(p.zone_id)

    return FingerprintSet(
        sources=sources,
        vectors=np.array(vectors, dtype=float).reshape(len(vectors), len(sources)),
        point_ids=point_ids,
        positions=np.array(positions, dtype=float).reshape(len(positions), 2),
        zone_ids=zone_ids,
    )


def load_sample_set(db: Session, floor_id: int) -> SampleSet:
    """One row per scan, labeled with its zone."""
    points, samples, sources = _collect(db, floor_id)

    vectors, zone_ids, point_ids = [], [], []
    for p in points:
        for scan in samples.get(p.id, {}).values():
            vectors.append(build_vector(scan, sources))
            zone_ids.append(p.zone_id)
            point_ids.append(p.id)

    return SampleSet(
        sources=sources,
        vectors=np.array(vectors, dtype=float).reshape(len(vectors), len(sources)),
        zone_ids=zone_ids,
        point_ids=point_ids,
    )