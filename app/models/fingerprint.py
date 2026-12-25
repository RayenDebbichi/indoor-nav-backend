from sqlalchemy import Column, Float, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from app.database.session import Base


class Fingerprint(Base):
    __tablename__ = "fingerprints"

    id = Column(Integer, primary_key=True, index=True)
    reference_point_id = Column(Integer, ForeignKey("reference_points.id"), nullable=False)
    source_id = Column(String, nullable=False)   # "esp1" now, a BSSID or BLE MAC later
    rssi = Column(Float, nullable=False)         # dBm, e.g. -65.0
    sample_index = Column(Integer, nullable=False, default=1)  # 1, 2, 3... repeated scans

    reference_point = relationship("ReferencePoint", back_populates="fingerprints")