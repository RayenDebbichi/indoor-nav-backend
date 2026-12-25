from collections import defaultdict

import numpy as np

from app.database.session import SessionLocal
from app.models.fingerprint import Fingerprint
from app.models.reference_point import ReferencePoint

SOURCES = ["esp1", "esp2", "esp3"]
MISSING = -100.0  # value used for a beacon that was not heard (never 0)

db = SessionLocal()
medians = {}

for rp in db.query(ReferencePoint).order_by(ReferencePoint.id).all():
    rows = db.query(Fingerprint).filter(Fingerprint.reference_point_id == rp.id).all()
    if not rows:
        continue

    samples = defaultdict(dict)
    for r in rows:
        samples[r.sample_index][r.source_id] = r.rssi

    matrix = np.array([[s.get(src, MISSING) for src in SOURCES] for s in samples.values()])
    median = np.median(matrix, axis=0)
    std = matrix.std(axis=0)

    print(f"\n{rp.label} (point {rp.id}) at ({rp.x}, {rp.y}) - {len(samples)} samples")
    for i, src in enumerate(SOURCES):
        heard = sum(1 for s in samples.values() if src in s)
        print(f"  {src}: heard {heard}/{len(samples)}   median {median[i]:6.1f}   std {std[i]:4.1f}")
    medians[rp.label] = median

print("\nDistance between locations (dB, Euclidean on the 3 medians):")
labels = list(medians)
for i, a in enumerate(labels):
    for b in labels[i + 1:]:
        d = float(np.linalg.norm(medians[a] - medians[b]))
        note = "  <- hard to tell apart" if d < 5 else ""
        print(f"  {a} <-> {b}: {d:5.1f}{note}")

db.close()