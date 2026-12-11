from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.case import CaseMember, CaseRole
from app.models.identity import User
from app.schemas.members import CaseMemberCreate, CaseMemberRead, CaseMemberUpdate
from app.services.access import current_user, require_case_role
from app.services.audit import record_audit

router = APIRouter(prefix="/cases/{case_id}/members", tags=["case members"])


def require_owner(db: Session, case_id: UUID, user: User) -> None:
    membership = require_case_role(db, case_id, user.id)
    if membership.role != CaseRole.OWNER:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only case owners can manage members.")


@router.get("", response_model=list[CaseMemberRead])
def list_members(case_id: UUID, db: Session = Depends(get_db), user: User = Depends(current_user)) -> list[CaseMember]:
    require_case_role(db, case_id, user.id)
    return list(db.scalars(select(CaseMember).where(CaseMember.case_id == case_id).order_by(CaseMember.added_at)))


@router.post("", response_model=CaseMemberRead, status_code=status.HTTP_201_CREATED)
def add_member(case_id: UUID, payload: CaseMemberCreate, db: Session = Depends(get_db), user: User = Depends(current_user)) -> CaseMember:
    require_owner(db, case_id, user)
    invitee = db.scalar(select(User).where(User.email == payload.email.lower()))
    if invitee is None:
        raise HTTPException(status_code=404, detail="User is not registered.")
    existing = db.scalar(select(CaseMember).where(CaseMember.case_id == case_id, CaseMember.user_id == invitee.id))
    if existing is not None:
        raise HTTPException(status_code=409, detail="User is already a case member.")
    member = CaseMember(case_id=case_id, user_id=invitee.id, role=payload.role)
    db.add(member)
    record_audit(db, "case.member_added", user.id, case_id, user_id=str(invitee.id), role=payload.role.value)
    db.commit()
    db.refresh(member)
    return member


@router.patch("/{member_id}", response_model=CaseMemberRead)
def update_member(case_id: UUID, member_id: UUID, payload: CaseMemberUpdate, db: Session = Depends(get_db), user: User = Depends(current_user)) -> CaseMember:
    require_owner(db, case_id, user)
    member = db.get(CaseMember, member_id)
    if member is None or member.case_id != case_id:
        raise HTTPException(status_code=404, detail="Case member not found.")
    if member.role == CaseRole.OWNER and payload.role != CaseRole.OWNER:
        raise HTTPException(status_code=422, detail="Transfer ownership before changing the owner role.")
    member.role = payload.role
    record_audit(db, "case.member_role_updated", user.id, case_id, member_id=str(member.id), role=payload.role.value)
    db.commit(); db.refresh(member)
    return member


@router.delete("/{member_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_member(case_id: UUID, member_id: UUID, db: Session = Depends(get_db), user: User = Depends(current_user)) -> None:
    require_owner(db, case_id, user)
    member = db.get(CaseMember, member_id)
    if member is None or member.case_id != case_id:
        raise HTTPException(status_code=404, detail="Case member not found.")
    if member.role == CaseRole.OWNER:
        raise HTTPException(status_code=422, detail="Case ownership must be transferred before removal.")
    db.delete(member)
    record_audit(db, "case.member_removed", user.id, case_id, member_id=str(member_id))
    db.commit()
