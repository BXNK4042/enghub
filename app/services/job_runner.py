"""Shared background job runner for video and YouTube ingestion pipelines."""

from collections.abc import Callable
from dataclasses import dataclass
import logging
from pathlib import Path
from typing import Any, Optional

from app.database import SessionLocal
from app.models import Transcript, Video
from app.services.storage import get_storage

logger = logging.getLogger(__name__)

ProgressFn = Callable[[int, str, int], None]


@dataclass
class VideoJobResult:
    full_text: str
    segments: list[dict[str, Any]]
    duration_sec: float
    video_path: Optional[str] = None


def _safe_unlink(path: Path) -> None:
    if path.exists():
        try:
            path.unlink()
        except OSError as exc:
            logger.warning("Failed to remove temporary file '%s': %s", path, exc)


def run_video_job(
    video_id: int,
    label: str,
    work: Callable[[Video, ProgressFn, list[Path]], VideoJobResult],
) -> None:
    """Run a background ingestion job with shared DB, progress, error, and temp-file handling."""
    cleanup_paths: list[Path] = []
    saved_storage_key: Optional[str] = None
    last_reported = -1

    db = SessionLocal()
    try:
        video = db.get(Video, video_id)
        if not video:
            logger.error("Video ID %d not found in database; aborting %s.", video_id, label)
            return

        def set_progress(percent: int, stage: str, min_step: int = 0) -> None:
            nonlocal last_reported
            clamped = max(0, min(100, int(percent)))
            if min_step > 0 and clamped - last_reported < min_step and clamped < 100:
                return
            last_reported = clamped
            video.progress_percent = clamped
            video.progress_stage = stage
            db.commit()

        result = work(video, set_progress, cleanup_paths)
        saved_storage_key = result.video_path

        set_progress(95, "saving", 0)
        db.add(
            Transcript(
                video_id=video.id,
                full_text=result.full_text,
                segments_json=result.segments,
            )
        )
        if result.video_path is not None:
            video.video_path = result.video_path
        video.duration_sec = result.duration_sec
        video.status = "ready"
        video.progress_percent = 100
        video.progress_stage = "completed"
        video.error_message = None
        db.commit()
        logger.info("%s succeeded for video ID %d (%.1fs).", label, video.id, result.duration_sec)
    except Exception as exc:
        logger.exception("%s failed for video ID %d: %s", label, video_id, exc)
        db.rollback()
        if saved_storage_key:
            try:
                get_storage().delete_video(saved_storage_key)
            except OSError as cleanup_exc:
                logger.warning("Failed to remove stored video '%s': %s", saved_storage_key, cleanup_exc)
        video = db.get(Video, video_id)
        if video:
            video.status = "failed"
            video.progress_stage = "failed"
            video.error_message = str(exc)[:2000]
            db.commit()
    finally:
        db.close()
        for path in cleanup_paths:
            _safe_unlink(path)
