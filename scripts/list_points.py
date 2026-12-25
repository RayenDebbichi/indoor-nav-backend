from app.database.session import SessionLocal
from app.models.reference_point import ReferencePoint

db = SessionLocal()
for rp in db.query(ReferencePoint).order_by(ReferencePoint.floor_id, ReferencePoint.id):
    print(f"floor {rp.floor_id} | zone {rp.zone_id} | point {rp.id} | {rp.label} | ({rp.x}, {rp.y}) | fingerprints: {len(rp.fingerprints)}")
db.close()
