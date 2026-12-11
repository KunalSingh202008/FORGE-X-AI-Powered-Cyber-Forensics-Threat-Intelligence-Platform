from datetime import datetime
from uuid import UUID

from pydantic import AnyHttpUrl, BaseModel, ConfigDict, Field


class DatasetCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    version: str = Field(min_length=1, max_length=80)
    source_url: AnyHttpUrl
    license_name: str | None = Field(default=None, max_length=255)
    sha256: str | None = Field(default=None, pattern=r"^[a-fA-F0-9]{64}$")
    manifest: dict = Field(default_factory=dict)


class DatasetRead(DatasetCreate):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    created_at: datetime


class TimelineCreate(BaseModel):
    timestamp: datetime
    source: str = Field(min_length=1, max_length=120)
    category: str = Field(min_length=1, max_length=120)
    description: str = Field(min_length=1, max_length=5000)
    evidence_id: UUID | None = None
    anomaly_score: float | None = Field(default=None, ge=0, le=1)
    confidence: float | None = Field(default=None, ge=0, le=1)
    attributes: dict = Field(default_factory=dict)


class TimelineRead(TimelineCreate):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    case_id: UUID


class EcapRequest(BaseModel):
    source_scores: dict[str, float] = Field(min_length=1)
    weights: dict[str, float] = Field(default_factory=dict)
    temporal_correlation: float = Field(default=0, ge=0, le=1)
    provenance_confidence: float = Field(default=1, ge=0, le=1)


class EcapResult(BaseModel):
    priority_score: float
    uncertainty: float
    contributors: list[dict[str, float | str]]
    limitation: str
