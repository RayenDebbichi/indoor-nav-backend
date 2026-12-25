from sqlalchemy import Column, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from app.database.session import Base


class Zone(Base):
    __tablename__ = "zones"

    id = Column(Integer, primary_key=True, index=True)
    floor_id = Column(Integer, ForeignKey("floors.id"), nullable=False)
    name = Column(String, nullable=False)                    # e.g. "Room B12"
    zone_type = Column(String, nullable=False, default="room")  # room, corridor, lobby, other

    floor = relationship("Floor", back_populates="zones")
    reference_points = relationship("ReferencePoint", back_populates="zone", cascade="all, delete-orphan")