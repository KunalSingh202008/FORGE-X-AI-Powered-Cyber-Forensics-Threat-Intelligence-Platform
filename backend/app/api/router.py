from fastapi import APIRouter

from app.api.cases import router as cases_router
from app.api.auth import router as auth_router
from app.api.evidence import router as evidence_router
from app.api.research import dataset_router, timeline_router
from app.api.reports import router as reports_router
from app.api.members import router as members_router
from app.api.logs import router as logs_router

router = APIRouter()


@router.get("/health", tags=["system"])
def health() -> dict[str, str]:
    """Liveness endpoint; deliberately excludes sensitive configuration."""
    return {"status": "ok", "service": "forge-x-api"}


router.include_router(cases_router)
router.include_router(auth_router)
router.include_router(evidence_router)
router.include_router(dataset_router)
router.include_router(timeline_router)
router.include_router(reports_router)
router.include_router(members_router)
router.include_router(logs_router)

