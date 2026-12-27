"""Shared pytest fixtures for isolated SQLite DB, local storage, and FastAPI TestClient."""

from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker

from app.config import Settings, get_settings
import app.database as db_module
from app.database import Base, get_db
import app.main as main_module
from app.main import app
from app.models import Quiz, Transcript, Video
import app.services.job_runner as job_runner_module


@pytest.fixture()
def test_env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """Provide an isolated SQLite DB, temp storage dir, and patched settings per test."""
    db_file = tmp_path / "test_eng_hub.db"
    storage_dir = tmp_path / "storage"
    database_url = f"sqlite:///{db_file}"

    engine = create_engine(
        database_url,
        connect_args={"check_same_thread": False},
        future=True,
    )

    @event.listens_for(engine, "connect")
    def _enable_fk(dbapi_conn, _record) -> None:
        cursor = dbapi_conn.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(bind=engine)
    TestSessionLocal = sessionmaker(
        bind=engine,
        autoflush=False,
        autocommit=False,
        expire_on_commit=False,
        class_=Session,
    )

    settings = Settings(
        database_url=database_url,
        storage_dir=str(storage_dir),
        gemini_api_key="test-gemini-key",
        gemini_model="gemini-primary",
        gemini_fallback_model="",
        stt_provider="local",
        max_upload_mb=10,
    )

    def _get_test_settings() -> Settings:
        return settings

    get_settings.cache_clear()
    monkeypatch.setattr("app.config.get_settings", _get_test_settings)
    monkeypatch.setattr("app.routers.videos.get_settings", _get_test_settings)
    monkeypatch.setattr("app.services.storage.get_settings", _get_test_settings)
    monkeypatch.setattr("app.services.quiz_generator.get_settings", _get_test_settings)
    monkeypatch.setattr("app.services.video_processor.get_settings", _get_test_settings)
    monkeypatch.setattr("app.services.transcriber.get_settings", _get_test_settings)

    monkeypatch.setattr(db_module, "SessionLocal", TestSessionLocal)
    monkeypatch.setattr(main_module, "SessionLocal", TestSessionLocal)
    monkeypatch.setattr(job_runner_module, "SessionLocal", TestSessionLocal)

    def _override_get_db():
        db = TestSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _override_get_db

    yield {
        "engine": engine,
        "SessionLocal": TestSessionLocal,
        "settings": settings,
        "storage_dir": storage_dir,
        "db_file": db_file,
    }

    app.dependency_overrides.clear()
    engine.dispose()
    get_settings.cache_clear()


@pytest.fixture()
def db_session(test_env) -> Session:
    db = test_env["SessionLocal"]()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture()
def client(test_env) -> TestClient:
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture()
def make_video(db_session: Session, test_env):
    """Factory helper to seed a Video (plus optional MP4 file, transcript, and quizzes)."""

    def _create(
        *,
        title: str = "Sample English Lesson",
        source_type: str = "upload",
        youtube_id: str | None = None,
        status: str = "ready",
        duration_sec: float = 120.0,
        with_file_bytes: bytes | None = None,
        with_transcript: bool = False,
        with_quizzes: list[dict[str, Any]] | None = None,
    ) -> Video:
        video_path = None
        if with_file_bytes is not None:
            videos_dir = test_env["storage_dir"] / "videos"
            videos_dir.mkdir(parents=True, exist_ok=True)
            filename = f"seed_{title.lower().replace(' ', '_')}.mp4"
            (videos_dir / filename).write_bytes(with_file_bytes)
            video_path = f"videos/{filename}"

        video = Video(
            title=title,
            source_type=source_type,
            youtube_id=youtube_id,
            video_path=video_path,
            duration_sec=duration_sec,
            status=status,
            progress_percent=100 if status == "ready" else 0,
            progress_stage="completed" if status == "ready" else "queued",
        )
        db_session.add(video)
        db_session.commit()
        db_session.refresh(video)

        if with_transcript:
            transcript = Transcript(
                video_id=video.id,
                full_text="Hello class. Today we practice academic English and grammar.",
                segments_json=[
                    {"start": 0.0, "end": 25.0, "text": "Hello class. Today we practice academic English."},
                    {"start": 25.0, "end": 65.0, "text": "Let us review conditional clauses and grammar."},
                    {"start": 65.0, "end": 120.0, "text": "Finally, remember these vocabulary collocations."},
                ],
            )
            db_session.add(transcript)
            db_session.commit()

        if with_quizzes:
            for item in with_quizzes:
                db_session.add(Quiz(video_id=video.id, **item))
            db_session.commit()

        return video

    return _create
