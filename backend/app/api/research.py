from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.research import Dataset, TimelineEvent
from app.schemas.research import DatasetCreate, DatasetRead, EcapRequest, EcapResult, TimelineCreate, TimelineRead
from app.services.access import current_user, require_case_role
from app.services.audit import record_audit
from app.models.identity import User

dataset_router = APIRouter(prefix="/datasets", tags=["datasets"])
timeline_router = APIRouter(prefix="/cases/{case_id}/timeline", tags=["timeline"])


@dataset_router.post("", response_model=DatasetRead, status_code=status.HTTP_201_CREATED)
def register_dataset(payload: DatasetCreate, db: Session = Depends(get_db), user: User = Depends(current_user)) -> Dataset:
    dataset = Dataset(**payload.model_dump(mode="json"))
    db.add(dataset)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Dataset name already registered.") from exc
    db.refresh(dataset)
    record_audit(db, "dataset.registered", user.id, dataset_id=str(dataset.id), name=dataset.name)
    db.commit()
    return dataset


@dataset_router.get("", response_model=list[DatasetRead])
def list_datasets(db: Session = Depends(get_db), _: User = Depends(current_user)) -> list[Dataset]:
    return list(db.scalars(select(Dataset).order_by(Dataset.created_at.desc())))


@timeline_router.post("", response_model=TimelineRead, status_code=status.HTTP_201_CREATED)
def create_timeline_event(case_id: UUID, payload: TimelineCreate, db: Session = Depends(get_db), user: User = Depends(current_user)) -> TimelineEvent:
    require_case_role(db, case_id, user.id, write=True)
    event = TimelineEvent(case_id=case_id, **payload.model_dump())
    db.add(event)
    record_audit(db, "timeline.event_created", user.id, case_id, event_source=event.source)
    db.commit()
    db.refresh(event)
    return event


@timeline_router.get("", response_model=list[TimelineRead])
def list_timeline(case_id: UUID, db: Session = Depends(get_db), user: User = Depends(current_user)) -> list[TimelineEvent]:
    require_case_role(db, case_id, user.id)
    return list(db.scalars(select(TimelineEvent).where(TimelineEvent.case_id == case_id).order_by(TimelineEvent.timestamp)))


@timeline_router.post("/ecap", response_model=EcapResult)
def score_ecap(case_id: UUID, payload: EcapRequest, db: Session = Depends(get_db), user: User = Depends(current_user)) -> EcapResult:
    require_case_role(db, case_id, user.id)
    weighted: list[tuple[str, float, float]] = []
    for source, score in payload.source_scores.items():
        if not 0 <= score <= 1:
            raise HTTPException(status_code=422, detail=f"Score for {source} must be within 0..1.")
        weight = payload.weights.get(source, 1.0)
        if weight < 0:
            raise HTTPException(status_code=422, detail="ECAP weights cannot be negative.")
        weighted.append((source, score, weight))
    denominator = sum(item[2] for item in weighted) or 1
    source_score = sum(score * weight for _, score, weight in weighted) / denominator
    priority = min(1.0, source_score * 0.7 + payload.temporal_correlation * 0.2 + payload.provenance_confidence * 0.1)
    uncertainty = max(0.0, min(1.0, 1 - payload.provenance_confidence + (1 / (len(weighted) + 1))))
    return EcapResult(priority_score=priority, uncertainty=uncertainty, contributors=[{"source": name, "score": score, "weight": weight} for name, score, weight in weighted], limitation="Experimental prioritization only; it does not establish causation, attribution, or maliciousness.")
