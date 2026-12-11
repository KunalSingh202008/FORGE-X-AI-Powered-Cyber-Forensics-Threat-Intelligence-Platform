from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import router
from app.core.config import get_settings
from app.database.session import Base, engine
import app.models  # noqa: F401  # register ORM mappings before metadata initialization


@asynccontextmanager
async def lifespan(_: FastAPI):
    # Phase 1 initializes only schemas owned by this service. Alembic will replace
    # this bootstrap path before production deployment.
    get_settings().evidence_root.mkdir(parents=True, exist_ok=True)
    if get_settings().auto_create_schema:
        Base.metadata.create_all(bind=engine)
    yield


settings = get_settings()
app = FastAPI(
    title="FORGE-X API",
    version="0.1.0",
    description="Local-first cyber-forensics and threat-intelligence service.",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)
app.include_router(router, prefix="/api/v1")

