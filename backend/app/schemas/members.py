from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr

from app.models.case import CaseRole


class CaseMemberCreate(BaseModel):
    email: EmailStr
    role: CaseRole = CaseRole.INVESTIGATOR


class CaseMemberRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    case_id: UUID
    user_id: UUID
    role: CaseRole
    added_at: datetime


class CaseMemberUpdate(BaseModel):
    role: CaseRole
