from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict

ZoneType = Literal["room", "corridor", "lobby", "other"]


class ZoneCreate(BaseModel):
    name: str
    zone_type: ZoneType = "room"


class ZoneUpdate(BaseModel):
    name: Optional[str] = None
    zone_type: Optional[ZoneType] = None


class ZoneRead(BaseModel):
    id: int
    floor_id: int
    name: str
    zone_type: str

    model_config = ConfigDict(from_attributes=True)
    
    
class ZoneBrief(BaseModel):
    id: int
    name: str
    zone_type: str

    model_config = ConfigDict(from_attributes=True)