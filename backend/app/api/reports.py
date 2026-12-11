import io
import json
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.case import Case
from app.models.evidence import AuditLog, EvidenceItem
from app.models.identity import User
from app.models.research import TimelineEvent
from app.services.access import current_user, require_case_role

router = APIRouter(prefix="/cases/{case_id}", tags=["reports", "audit"])


def report_payload(db: Session, case_id: UUID) -> dict:
    case = db.get(Case, case_id)
    if case is None:
        raise HTTPException(status_code=404, detail="Case not found.")
    evidence = list(db.scalars(select(EvidenceItem).where(EvidenceItem.case_id == case_id)))
    events = list(db.scalars(select(TimelineEvent).where(TimelineEvent.case_id == case_id).order_by(TimelineEvent.timestamp)))
    return {
        "case": {"id": str(case.id), "reference": case.reference, "title": case.title, "status": case.status.value, "description": case.description},
        "evidence_inventory": [{"id": str(item.id), "filename": item.original_filename, "sha256": item.sha256, "size_bytes": item.size_bytes, "integrity_status": item.status.value, "metadata": item.metadata_json} for item in evidence],
        "timeline": [{"timestamp": event.timestamp.isoformat(), "source": event.source, "category": event.category, "description": event.description, "anomaly_score": event.anomaly_score, "confidence": event.confidence} for event in events],
        "limitations": ["Observations and file metadata are factual only within recorded acquisition limits.", "Any model scores are investigative leads, not determinations of maliciousness, attribution, or guilt."],
    }


@router.get("/report.json")
def export_json_report(case_id: UUID, db: Session = Depends(get_db), user: User = Depends(current_user)) -> Response:
    require_case_role(db, case_id, user.id)
    return Response(content=json.dumps(report_payload(db, case_id), indent=2, default=str), media_type="application/json", headers={"Content-Disposition": f'attachment; filename="forge-x-{case_id}.json"'})


@router.get("/report.pdf")
def export_pdf_report(case_id: UUID, db: Session = Depends(get_db), user: User = Depends(current_user)) -> Response:
    require_case_role(db, case_id, user.id)
    try:
        from reportlab.lib.pagesizes import letter
        from reportlab.pdfgen import canvas
    except ImportError as exc:
        raise HTTPException(status_code=503, detail="PDF export dependency is not installed.") from exc
    report = report_payload(db, case_id)
    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=letter)
    y = 760
    for line in ["FORGE-X Investigation Report", f"Case: {report['case']['reference']} — {report['case']['title']}", "", "Evidence inventory:"] + [f"• {item['filename']} | SHA-256: {item['sha256']} | {item['integrity_status']}" for item in report["evidence_inventory"]] + ["", "Limitations:"] + [f"• {item}" for item in report["limitations"]]:
        pdf.drawString(48, y, line[:125])
        y -= 16
        if y < 52:
            pdf.showPage(); y = 760
    pdf.save()
    return Response(content=buffer.getvalue(), media_type="application/pdf", headers={"Content-Disposition": f'attachment; filename="forge-x-{case_id}.pdf"'})


@router.get("/audit")
def list_audit(case_id: UUID, db: Session = Depends(get_db), user: User = Depends(current_user)) -> list[dict]:
    require_case_role(db, case_id, user.id)
    rows = db.scalars(select(AuditLog).where(AuditLog.case_id == case_id).order_by(AuditLog.created_at.desc()))
    return [{"id": str(item.id), "action": item.action, "detail": item.detail, "created_at": item.created_at} for item in rows]
