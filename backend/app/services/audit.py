from uuid import UUID

from sqlalchemy.orm import Session

from app.models.evidence import AuditLog


def record_audit(db: Session, action: str, actor_id: UUID | None, case_id: UUID | None = None, **detail: object) -> None:
    db.add(AuditLog(action=action, actor_id=actor_id, case_id=case_id, detail=detail))
