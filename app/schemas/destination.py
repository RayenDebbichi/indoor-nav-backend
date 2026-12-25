from typing import Optional

from pydantic import BaseModel, ConfigDict


class DestinationCreate(BaseModel):
    nav_node_id: int
    name: str
    description: Optional[str] = None


class DestinationUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None


class DestinationRead(BaseModel):
    id: int
    floor_id: int
    name: str
    description: Optional[str] = None
    x: float
    y: float

    model_config = ConfigDict(from_attributes=True)