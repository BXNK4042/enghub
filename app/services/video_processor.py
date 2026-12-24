"""FFmpeg video compression, audio extraction, and background processing pipeline."""

from collections.abc import Callable
import logging
from pathlib import Path
import shutil
import subprocess
from typing import Optional
import uuid

from app.database import SessionLocal
from app.models import Quiz, Transcript, Video
from app.services.quiz_generator import generate_quizzes
from app.services.storage import get_storage
from app.services.transcriber import transcribe_audio

logger = logging.getLogger(__name__)


def _require_binary(name: str) -> str:
    path = shutil.which(name)
    if not path:
        raise RuntimeError(
            f"Required binary '{name}' was not found on PATH. "
            "Please install FFmpeg and ensure both ffmpeg and ffprobe are available."
        )
    return path


def _run_subprocess(cmd: list[str], step_name: str) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        stderr_tail = (result.stderr or "").strip()[-1000:]
        raise RuntimeError(f"{step_name} failed (exit {result.returncode}): {stderr_tail}")
    return result


def compress_video(
    input_path: Path,
    output_path: Path,
    duration_sec: Optional[float] = None,
    on_progress: Optional[Callable[[float], None]] = None,
) -> Path:
    """Compress an uploaded video to 720p H.264 MP4 with faststart and live progress callbacks."""
    ffmpeg_bin = _require_binary("ffmpeg")
    cmd = [
        ffmpeg_bin,
        "-y",
        "-nostats",
        "-loglevel",
        "error",
        "-i",
        str(input_path),
        "-c:v",
        "libx264",
        "-crf",
        "27",
        "-preset",
        "fast",
        "-vf",
        "scale=-2:720",
        "-c:a",
        "aac",
        "-b:a",
        "128k",
        "-movflags",
        "+faststart",
        "-progress",
        "pipe:1",
        str(output_path),
    ]
    logger.info("Compressing video '%s' -> '%s'...", input_path.name, output_path.name)

    proc = subprocess.Popen(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
    )

    error_lines: list[str] = []
    total_us = (duration_sec * 1_000_000.0) if (duration_sec and duration_sec > 0) else 0.0

    assert proc.stdout is not None
    for raw_line in proc.stdout:
        line = raw_line.strip()
        if not line:
            continue
        if line.startswith("out_time_us=") or line.startswith("out_time_ms="):
            if on_progress and total_us > 0:
                val = line.split("=", 1)[1].strip()
                if val.isdigit():
                    ratio = min(1.0, max(0.0, int(val) / total_us))
                    on_progress(ratio)
        elif line == "progress=end":
            if on_progress:
                on_progress(1.0)
        elif "=" not in line:
            error_lines.append(line)

    returncode = proc.wait()
    if returncode != 0:
        tail = "\n".join(error_lines)[-1000:]
        raise RuntimeError(f"FFmpeg video compression failed (exit {returncode}): {tail}")
    return output_path


def extract_audio(input_path: Path, output_mp3_path: Path) -> Path:
    """Extract a lightweight mono 16kHz MP3 audio track for Whisper transcription."""
    ffmpeg_bin = _require_binary("ffmpeg")
    cmd = [
        ffmpeg_bin,
        "-y",
        "-i",
        str(input_path),
        "-vn",
        "-ac",
        "1",
        "-ar",
        "16000",
        "-c:a",
        "libmp3lame",
        "-b:a",
        "64k",
        str(output_mp3_path),
    ]
    logger.info("Extracting audio '%s' -> '%s'...", input_path.name, output_mp3_path.name)
    _run_subprocess(cmd, "FFmpeg audio extraction")
    return output_mp3_path


def get_video_duration(video_path: Path) -> float:
    """Read video duration in seconds using ffprobe."""
    ffprobe_bin = _require_binary("ffprobe")
    cmd = [
        ffprobe_bin,
        "-v",
        "error",
        "-show_entries",
        "format=duration",
        "-of",
        "default=noprint_wrappers=1:nokey=1",
        str(video_path),
    ]
    result = _run_subprocess(cmd, "FFprobe duration inspection")
    raw_value = result.stdout.strip()
    try:
        return round(float(raw_value), 2)
    except ValueError as exc:
        raise RuntimeError(f"Could not parse video duration from ffprobe output: '{raw_value}'") from exc


def _safe_unlink(path: Path | None) -> None:
    if path and path.exists():
        try:
            path.unlink()
        except OSError as exc:
            logger.warning("Failed to remove temporary file '%s': %s", path, exc)


def _update_video_progress(
    db,
    video: Video,
    percent: int,
    stage: str,
    last_reported: list[int],
    min_step: int = 0,
) -> None:
    clamped = max(0, min(100, int(percent)))
    if min_step > 0 and clamped - last_reported[0] < min_step and clamped < 100:
        return
    last_reported[0] = clamped
    video.progress_percent = clamped
    video.progress_stage = stage
    db.commit()


def process_video_pipeline(
    video_id: int,
    raw_upload_path: Path,
    auto_generate_quizzes: bool = False,
) -> None:
    """Background task: FFmpeg compress -> extract MP3 -> transcribe -> generate Gemini quizzes."""
    storage = get_storage()
    job_token = uuid.uuid4().hex[:12]
    temp_compressed_path = storage.tmp_dir / f"video_{video_id}_{job_token}.mp4"
    temp_audio_path = storage.tmp_dir / f"audio_{video_id}_{job_token}.mp3"

    storage_key: str | None = None
    last_reported = [-1]
    db = SessionLocal()
    try:
        video = db.get(Video, video_id)
        if not video:
            logger.error("Video ID %d not found in database; aborting pipeline.", video_id)
            return

        # 0. Inspect raw video duration upfront so progress & duration are visible immediately
        try:
            raw_duration = get_video_duration(raw_upload_path)
            video.duration_sec = raw_duration
        except Exception:
            raw_duration = None

        _update_video_progress(db, video, 5, "compressing", last_reported)

        # 1. Compress video to 720p H.264 MP4 (progress: 5% -> 50%)
        def _on_compress_progress(ratio: float) -> None:
            pct = 5 + int(round(ratio * 45))
            _update_video_progress(db, video, pct, "compressing", last_reported, min_step=5)

        compress_video(
            raw_upload_path,
            temp_compressed_path,
            duration_sec=raw_duration,
            on_progress=_on_compress_progress,
        )
        duration_sec = get_video_duration(temp_compressed_path)
        video.duration_sec = duration_sec

        # 2. Extract lightweight MP3 audio for transcription (progress: 55%)
        _update_video_progress(db, video, 55, "extracting_audio", last_reported)
        extract_audio(temp_compressed_path, temp_audio_path)

        # 3. Transcribe English audio with timestamps (progress: 60% -> 80%)
        _update_video_progress(db, video, 60, "transcribing", last_reported)

        def _on_transcribe_progress(ratio: float) -> None:
            pct = 60 + int(round(ratio * 20))
            _update_video_progress(db, video, pct, "transcribing", last_reported, min_step=4)

        full_text, segments = transcribe_audio(
            temp_audio_path,
            duration_sec=duration_sec,
            on_progress=_on_transcribe_progress,
        )

        # 4. Optionally generate quizzes upfront (default False: frontend button triggers on demand)
        quiz_dicts: list[dict] = []
        if auto_generate_quizzes:
            _update_video_progress(db, video, 85, "generating_quizzes", last_reported)
            quiz_dicts = generate_quizzes(
                video_title=video.title,
                duration_sec=duration_sec,
                segments=segments,
            )

        # 5. Persist compressed MP4 only after processing succeeds (progress: 95%)
        _update_video_progress(db, video, 95, "saving", last_reported)
        final_filename = f"video_{video_id}_{job_token}.mp4"
        storage_key = storage.save_video(temp_compressed_path, final_filename)

        # 6. Save transcript, optional quizzes, and mark video ready (progress: 100%)
        transcript = Transcript(
            video_id=video.id,
            full_text=full_text,
            segments_json=segments,
        )
        db.add(transcript)

        for quiz_data in quiz_dicts:
            db.add(
                Quiz(
                    video_id=video.id,
                    trigger_time_sec=quiz_data["trigger_time_sec"],
                    source_start_sec=quiz_data["source_start_sec"],
                    source_end_sec=quiz_data["source_end_sec"],
                    category=quiz_data["category"],
                    question_text=quiz_data["question_text"],
                    choices_json=quiz_data["choices_json"],
                    correct_answer=quiz_data["correct_answer"],
                    explanation=quiz_data["explanation"],
                )
            )

        video.video_path = storage_key
        video.duration_sec = duration_sec
        video.status = "ready"
        video.progress_percent = 100
        video.progress_stage = "completed"
        video.error_message = None
        db.commit()
        logger.info(
            "Video ID %d processed successfully (%.1fs, %d quizzes).",
            video.id,
            duration_sec,
            len(quiz_dicts),
        )

    except Exception as exc:
        logger.exception("Video processing failed for video ID %d: %s", video_id, exc)
        db.rollback()
        if storage_key:
            try:
                storage.delete_video(storage_key)
            except OSError as cleanup_exc:
                logger.warning("Failed to remove stored video '%s': %s", storage_key, cleanup_exc)
        video = db.get(Video, video_id)
        if video:
            video.status = "failed"
            video.progress_stage = "failed"
            video.error_message = str(exc)[:2000]
            db.commit()
    finally:
        db.close()
        _safe_unlink(raw_upload_path)
        _safe_unlink(temp_compressed_path)
        _safe_unlink(temp_audio_path)
