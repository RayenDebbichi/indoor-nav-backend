import math

from app.database.session import SessionLocal
from app.services.fingerprint_loader import load_fingerprint_set, load_sample_set
from app.services.positioning_service import PositioningEngine

FLOOR_ID = 6  # change if your floor has another id

db = SessionLocal()
fp = load_fingerprint_set(db, FLOOR_ID)
samples = load_sample_set(db, FLOOR_ID)
db.close()

engine = PositioningEngine(fp, samples)
for i, pid in enumerate(fp.point_ids):
    readings = [(s, float(v)) for s, v in zip(fp.sources, fp.vectors[i]) if v > -100]
    try:
        r = engine.estimate(readings)
    except ValueError as error:
        print(f"point {pid}: skipped ({error})")
        continue
    rx, ry = fp.positions[i]
    error_m = math.hypot(r.x - rx, r.y - ry)
    print(f"point {pid}: real ({rx:.1f}, {ry:.1f}) -> ({r.x:.1f}, {r.y:.1f}) error {error_m:.1f} m | zone {r.zone_id} conf {r.confidence:.2f} via {r.method}")
