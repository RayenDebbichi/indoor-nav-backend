from sqlalchemy import Column, Float, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from app.database.session import Base


class NavNode(Base):
    __tablename__ = "nav_nodes"

    id = Column(Integer, primary_key=True, index=True)
    floor_id = Column(Integer, ForeignKey("floors.id"), nullable=False)
    x = Column(Float, nullable=False)
    y = Column(Float, nullable=False)
    node_type = Column(String, nullable=False, default="waypoint")  # intersection, doorway, waypoint, destination
    label = Column(String, nullable=True)

    floor = relationship("Floor", back_populates="nav_nodes")
    edges_out = relationship(
        "NavEdge", foreign_keys="NavEdge.from_node_id",
        back_populates="from_node", cascade="all, delete-orphan",
    )
    edges_in = relationship(
        "NavEdge", foreign_keys="NavEdge.to_node_id",
        back_populates="to_node", cascade="all, delete-orphan",
    )
    destinations = relationship(
        "Destination", back_populates="nav_node", cascade="all, delete-orphan",
    )