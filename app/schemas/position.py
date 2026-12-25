from typing import List

from pydantic import BaseModel, Field

from app.schemas.fingerprint import ReadingIn


class PositionRequest(BaseModel):
    floor_id: int
    readings: List[ReadingIn] = Field(min_length=1)


class PositionResponse(BaseModel):
    floor_id: int
    zone_id: int
    zone_name: str
    x: float
    y: float
    confidence: float
