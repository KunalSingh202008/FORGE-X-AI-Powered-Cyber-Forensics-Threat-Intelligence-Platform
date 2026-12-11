from uuid import UUID

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.identity import User
from app.models.logs import LogEvent
from app.models.research import TimelineEvent
from app.services.access import current_user, require_case_role
from app.services.audit import record_audit
from app.services.logs import normalized_rows

router = APIRouter(prefix="/cases/{case_id}/logs", tags=["log analysis"])
MAX_LOG_BYTES = 100 * 1024 * 1024


@router.post("/ingest")
async def ingest_logs(case_id: UUID, file: UploadFile = File(...), db: Session = Depends(get_db), user: User = Depends(current_user)) -> dict[str, int]:
    require_case_role(db, case_id, user.id, write=True)
    content = await file.read(MAX_LOG_BYTES + 1)
    await file.close()
    if len(content) > MAX_LOG_BYTES:
        raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail="Log file exceeds 100 MiB limit.")
    inserted = 0
    for row in normalized_rows(content, file.filename or "events.csv"):
        event = LogEvent(case_id=case_id, **row)
        db.add(event)
        db.add(TimelineEvent(case_id=case_id, timestamp=row["occurred_at"], source="log", category=row["event_type"], description=row["summary"], attributes={"actor": row["actor"], "target": row["target"], "outcome": row["outcome"]}))
        inserted += 1
    record_audit(db, "logs.ingested", user.id, case_id, filename=file.filename, normalized_events=inserted)
    db.commit()
    return {"normalized_events": inserted, "discarded_events": 0}


@router.get("")
def list_logs(case_id: UUID, event_type: str | None = None, actor: str | None = None, limit: int = 200, db: Session = Depends(get_db), user: User = Depends(current_user)) -> list[dict]:
    require_case_role(db, case_id, user.id)
    query = select(LogEvent).where(LogEvent.case_id == case_id).order_by(LogEvent.occurred_at.desc()).limit(min(max(limit, 1), 1000))
    if event_type: query = query.where(LogEvent.event_type == event_type)
    if actor: query = query.where(LogEvent.actor == actor)
    return [{"id": str(item.id), "occurred_at": item.occurred_at, "event_type": item.event_type, "actor": item.actor, "target": item.target, "outcome": item.outcome, "summary": item.summary, "anomaly_score": item.anomaly_score} for item in db.scalars(query)]
