from sqlalchemy import Column, Float, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from app.database.session import Base


class ReferencePoint(Base):
    __tablename__ = "reference_points"

    id = Column(Integer, primary_key=True, index=True)
    floor_id = Column(Integer, ForeignKey("floors.id"), nullable=False)
    zone_id = Column(Integer, ForeignKey("zones.id"), nullable=False)
    x = Column(Float, nullable=False)    # meters from the map origin
    y = Column(Float, nullable=False)
    label = Column(String, nullable=True)  # e.g. "RP-01"

    floor = relationship("Floor", back_populates="reference_points")
    zone = relationship("Zone", back_populates="reference_points")
    fingerprints = relationship("Fingerprint", back_populates="reference_point", cascade="all, delete-orphan")