from uuid import UUID

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.case import CaseMember, CaseRole
from app.models.identity import User
from app.services.security import token_subject

bearer = HTTPBearer(auto_error=False)


def current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer), db: Session = Depends(get_db)
) -> User:
    if credentials is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication is required.")
    user = db.get(User, UUID(token_subject(credentials.credentials)))
    if user is None or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Account is unavailable.")
    return user


def require_case_role(db: Session, case_id: UUID, user_id: UUID, write: bool = False) -> CaseMember:
    membership = db.scalar(select(CaseMember).where(CaseMember.case_id == case_id, CaseMember.user_id == user_id))
    if membership is None or (write and membership.role == CaseRole.VIEWER):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You do not have access to this case.")
    return membership
