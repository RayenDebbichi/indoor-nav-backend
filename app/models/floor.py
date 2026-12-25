from sqlalchemy import Column, Float, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from app.database.session import Base


class Floor(Base):
    __tablename__ = "floors"

    id = Column(Integer, primary_key=True, index=True)
    building_id = Column(Integer, ForeignKey("buildings.id"), nullable=False)
    level = Column(Integer, nullable=False)          # 0 = ground floor, 1 = first floor...
    name = Column(String, nullable=True)             # e.g. "Ground floor"
    width = Column(Float, nullable=True)             # map width in meters
    height = Column(Float, nullable=True)            # map height in meters
    map_image = Column(String, nullable=True)        # path or URL of the map image
    zones = relationship("Zone", back_populates="floor", cascade="all, delete-orphan")
    reference_points = relationship("ReferencePoint", back_populates="floor", cascade="all, delete-orphan")
    nav_nodes = relationship("NavNode", back_populates="floor", cascade="all, delete-orphan")
    building = relationship("Building", back_populates="floors")
    destinations = relationship("Destination", back_populates="floor", cascade="all, delete-orphan")