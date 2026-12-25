from sqlalchemy import Column, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from app.database.session import Base


class Destination(Base):
    __tablename__ = "destinations"

    id = Column(Integer, primary_key=True, index=True)
    floor_id = Column(Integer, ForeignKey("floors.id"), nullable=False)
    nav_node_id = Column(Integer, ForeignKey("nav_nodes.id"), nullable=False)
    name = Column(String, nullable=False)          # e.g. "Room B12"
    description = Column(String, nullable=True)

    floor = relationship("Floor", back_populates="destinations")
    nav_node = relationship("NavNode", back_populates="destinations")

    @property
    def x(self):
        return self.nav_node.x

    @property
    def y(self):
        return self.nav_node.y