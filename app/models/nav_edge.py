from sqlalchemy import Boolean, Column, Float, ForeignKey, Integer
from sqlalchemy.orm import relationship

from app.database.session import Base


class NavEdge(Base):
    __tablename__ = "nav_edges"

    id = Column(Integer, primary_key=True, index=True)
    from_node_id = Column(Integer, ForeignKey("nav_nodes.id"), nullable=False)
    to_node_id = Column(Integer, ForeignKey("nav_nodes.id"), nullable=False)
    distance = Column(Float, nullable=False)           # meters, this is the Dijkstra weight
    is_accessible = Column(Boolean, nullable=False, default=True)

    from_node = relationship("NavNode", foreign_keys=[from_node_id], back_populates="edges_out")
    to_node = relationship("NavNode", foreign_keys=[to_node_id], back_populates="edges_in")