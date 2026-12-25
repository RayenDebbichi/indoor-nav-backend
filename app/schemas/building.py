from typing import Optional

from pydantic import BaseModel, ConfigDict


class BuildingCreate(BaseModel):
    name: str
    address: Optional[str] = None


class BuildingUpdate(BaseModel):
    name: Optional[str] = None
    address: Optional[str] = None


class BuildingRead(BaseModel):
    id: int
    name: str
    address: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)