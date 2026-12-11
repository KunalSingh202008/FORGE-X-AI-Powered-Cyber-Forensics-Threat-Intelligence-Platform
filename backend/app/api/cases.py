from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.case import Case, CaseMember, CaseRole, CaseStatus
from app.models.identity import User
from app.schemas.case import CaseCreate, CaseRead, CaseUpdate
from app.services.access import current_user, require_case_role
from app.services.audit import record_audit

router = APIRouter(prefix="/cases", tags=["cases"])


@router.post("", response_model=CaseRead, status_code=status.HTTP_201_CREATED)
def create_case(payload: CaseCreate, db: Session = Depends(get_db), user: User = Depends(current_user)) -> Case:
    record = Case(**payload.model_dump())
    db.add(record)
    try:
        db.flush()
        db.add(CaseMember(case_id=record.id, user_id=user.id, role=CaseRole.OWNER))
        record_audit(db, "case.created", user.id, record.id, reference=record.reference)
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="A case with this reference already exists.") from exc
    db.refresh(record)
    return record


@router.get("", response_model=list[CaseRead])
def list_cases(include_archived: bool = False, db: Session = Depends(get_db), user: User = Depends(current_user)) -> list[Case]:
    query = select(Case).join(CaseMember).where(CaseMember.user_id == user.id).order_by(Case.created_at.desc())
    if not include_archived:
        query = query.where(Case.status != CaseStatus.ARCHIVED)
    return list(db.scalars(query))


@router.get("/{case_id}", response_model=CaseRead)
def get_case(case_id: UUID, db: Session = Depends(get_db), user: User = Depends(current_user)) -> Case:
    record = db.get(Case, case_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Case not found.")
    require_case_role(db, case_id, user.id)
    return record


@router.patch("/{case_id}", response_model=CaseRead)
def update_case(case_id: UUID, payload: CaseUpdate, db: Session = Depends(get_db), user: User = Depends(current_user)) -> Case:
    record = db.get(Case, case_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Case not found.")
    require_case_role(db, case_id, user.id, write=True)
    for name, value in payload.model_dump(exclude_unset=True).items():
        setattr(record, name, value)
    record_audit(db, "case.updated", user.id, record.id, changed=list(payload.model_dump(exclude_unset=True)))
    db.commit()
    db.refresh(record)
    return record
