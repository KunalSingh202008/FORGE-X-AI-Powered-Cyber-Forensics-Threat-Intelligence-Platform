from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.models.evidence import EvidenceStatus


class EvidenceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    case_id: UUID
    original_filename: str
    sha256: str
    size_bytes: int
    mime_type: str
    source: str | None
    description: str | None
    status: EvidenceStatus
    metadata_json: dict
    uploaded_at: datetime


class IntegrityResult(BaseModel):
    evidence_id: UUID
    expected_sha256: str
    computed_sha256: str
    verified: bool

