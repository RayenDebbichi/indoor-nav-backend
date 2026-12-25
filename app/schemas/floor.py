from typing import Optional

from pydantic import BaseModel, ConfigDict
from typing import List

from app.schemas.zone import ZoneBrief

class FloorCreate(BaseModel):
    level: int
    name: Optional[str] = None
    width: Optional[float] = None       # meters
    height: Optional[float] = None      # meters
    map_image: Optional[str] = None


class FloorUpdate(BaseModel):
    level: Optional[int] = None
    name: Optional[str] = None
    width: Optional[float] = None
    height: Optional[float] = None
    map_image: Optional[str] = None


class FloorRead(BaseModel):
    id: int
    building_id: int
    level: int
    name: Optional[str] = None
    width: Optional[float] = None
    height: Optional[float] = None
    map_image: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)
    
class FloorMap(BaseModel):
    floor_id: int
    width: Optional[float] = None
    height: Optional[float] = None
    map_image: Optional[str] = None
    zones: List[ZoneBrief] = []