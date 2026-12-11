import secrets
from pathlib import Path
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.database.session import get_db
from app.models.evidence import EvidenceItem, EvidenceStatus
from app.models.identity import User
from app.schemas.evidence import EvidenceRead, IntegrityResult
from app.services.access import current_user, require_case_role
from app.services.audit import record_audit
from app.services.forensics import preserve_upload, sanitize_filename, sha256_file, static_metadata

router = APIRouter(prefix="/cases/{case_id}/evidence", tags=["evidence"])


def evidence_path(storage_name: str) -> Path:
    return get_settings().evidence_root / storage_name


@router.post("", response_model=EvidenceRead, status_code=status.HTTP_201_CREATED)
async def upload_evidence(
    case_id: UUID,
    file: UploadFile = File(...),
    source: str | None = Form(default=None),
    description: str | None = Form(default=None),
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
) -> EvidenceItem:
    require_case_role(db, case_id, user.id, write=True)
    filename = sanitize_filename(file.filename)
    storage_name = f"{case_id.hex}_{secrets.token_hex(16)}_{filename}"
    destination = evidence_path(storage_name)
    digest, size = await preserve_upload(file, destination, get_settings().max_upload_bytes)
    item = EvidenceItem(
        case_id=case_id, original_filename=filename, storage_name=storage_name, sha256=digest,
        size_bytes=size, mime_type=file.content_type or "application/octet-stream", source=source, description=description,
    )
    db.add(item)
    record_audit(db, "evidence.registered", user.id, case_id, filename=filename, sha256=digest, size_bytes=size)
    db.commit()
    db.refresh(item)
    return item


@router.get("", response_model=list[EvidenceRead])
def list_evidence(case_id: UUID, db: Session = Depends(get_db), user: User = Depends(current_user)) -> list[EvidenceItem]:
    require_case_role(db, case_id, user.id)
    return list(db.scalars(select(EvidenceItem).where(EvidenceItem.case_id == case_id).order_by(EvidenceItem.uploaded_at.desc())))


@router.post("/{evidence_id}/verify", response_model=IntegrityResult)
def verify_evidence(case_id: UUID, evidence_id: UUID, db: Session = Depends(get_db), user: User = Depends(current_user)) -> IntegrityResult:
    require_case_role(db, case_id, user.id)
    item = db.get(EvidenceItem, evidence_id)
    if item is None or item.case_id != case_id:
        raise HTTPException(status_code=404, detail="Evidence item not found.")
    computed = sha256_file(evidence_path(item.storage_name))
    verified = computed == item.sha256
    item.status = EvidenceStatus.REGISTERED if verified else EvidenceStatus.INTEGRITY_FAILED
    record_audit(db, "evidence.integrity_verified", user.id, case_id, evidence_id=str(item.id), verified=verified)
    db.commit()
    return IntegrityResult(evidence_id=item.id, expected_sha256=item.sha256, computed_sha256=computed, verified=verified)


@router.post("/{evidence_id}/analyze", response_model=EvidenceRead)
def analyze_evidence(case_id: UUID, evidence_id: UUID, db: Session = Depends(get_db), user: User = Depends(current_user)) -> EvidenceItem:
    require_case_role(db, case_id, user.id, write=True)
    item = db.get(EvidenceItem, evidence_id)
    if item is None or item.case_id != case_id:
        raise HTTPException(status_code=404, detail="Evidence item not found.")
    item.metadata_json = static_metadata(evidence_path(item.storage_name), item.original_filename)
    item.status = EvidenceStatus.ANALYZED
    record_audit(db, "evidence.static_analyzed", user.id, case_id, evidence_id=str(item.id))
    db.commit()
    db.refresh(item)
    return item
