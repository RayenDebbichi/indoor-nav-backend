from typing import List

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.utils.signal import is_valid_rssi, normalize_source_id


class ReadingIn(BaseModel):
    source_id: str
    rssi: float

    @field_validator("source_id")
    @classmethod
    def clean_source_id(cls, value: str) -> str:
        return normalize_source_id(value)

    @field_validator("rssi")
    @classmethod
    def check_rssi(cls, value: float) -> float:
        if not is_valid_rssi(value):
            raise ValueError("rssi must be between -120 and -1 dBm (0 is not a valid reading)")
        return value


class SampleIn(BaseModel):
    readings: List[ReadingIn] = Field(min_length=1)

    @model_validator(mode="after")
    def no_duplicate_sources(self):
        ids = [r.source_id for r in self.readings]
        if len(ids) != len(set(ids)):
            raise ValueError("the same source_id appears twice in one sample")
        return self


class FingerprintIngest(BaseModel):
    reference_point_id: int
    samples: List[SampleIn] = Field(min_length=1)


class FingerprintIngestResult(BaseModel):
    reference_point_id: int
    samples_added: int
    fingerprints_added: int


class FingerprintRead(BaseModel):
    id: int
    reference_point_id: int
    source_id: str
    rssi: float
    sample_index: int

    model_config = ConfigDict(from_attributes=True)