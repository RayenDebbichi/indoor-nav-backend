from typing import Optional

from pydantic import BaseModel, ConfigDict


class ReferencePointCreate(BaseModel):
    zone_id: int
    x: float
    y: float
    label: Optional[str] = None


class ReferencePointUpdate(BaseModel):
    x: Optional[float] = None
    y: Optional[float] = None
    label: Optional[str] = None


class ReferencePointRead(BaseModel):
    id: int
    floor_id: int
    zone_id: int
    x: float
    y: float
    label: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)