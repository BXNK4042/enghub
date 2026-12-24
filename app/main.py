"""FastAPI application entrypoint for Eng hub."""

from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from sqlalchemy import update

from app.config import get_settings
from app.database import SessionLocal, init_db
from app.models import Video
from app.routers import quizzes, users, videos
from app.services.storage import get_storage

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
)

logger = logging.getLogger(__name__)
settings = get_settings()


def _recover_interrupted_jobs() -> None:
    """Mark leftover 'processing' rows as failed and clear stale temp files after restart."""
    db = SessionLocal()
    try:
        result = db.execute(
            update(Video)
            .where(Video.status == "processing")
            .values(
                status="failed",
                progress_stage="failed",
                error_message="Processing was interrupted by a server restart. Please upload again.",
            )
        )
        if result.rowcount:
            db.commit()
            logger.warning("Recovered %d interrupted video job(s) on startup.", result.rowcount)
    finally:
        db.close()

    storage = get_storage()
    for stale_file in storage.tmp_dir.iterdir():
        if stale_file.is_file():
            try:
                stale_file.unlink()
            except OSError:
                pass


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize database tables, local storage directories, and recover stale jobs."""
    init_db()
    get_storage()
    _recover_interrupted_jobs()
    yield


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description=(
        "Backend API for Eng hub — an English learning platform helping KMITL students "
        "prepare for the KMITL English Exit Exam with interactive video checkpoint quizzes."
    ),
    lifespan=lifespan,
)

allow_origins = settings.cors_origin_list
app.add_middleware(
    CORSMiddleware,
    allow_origins=allow_origins,
    allow_credentials=(allow_origins != ["*"]),
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(videos.router)
app.include_router(quizzes.router)
app.include_router(users.router)


@app.get("/health", tags=["Health"])
def health_check() -> dict[str, str]:
    return {"status": "ok", "service": settings.app_name}
