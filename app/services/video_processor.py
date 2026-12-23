"""FFmpeg video compression, audio extraction, and background processing pipeline."""

import logging
from pathlib import Path
import shutil
import subprocess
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


def compress_video(input_path: Path, output_path: Path) -> Path:
    """Compress an uploaded video to 720p H.264 MP4 with faststart for smooth web streaming."""
    ffmpeg_bin = _require_binary("ffmpeg")
    cmd = [
        ffmpeg_bin,
        "-y",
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
        str(output_path),
    ]
    logger.info("Compressing video '%s' -> '%s'...", input_path.name, output_path.name)
    _run_subprocess(cmd, "FFmpeg video compression")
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


def process_video_pipeline(video_id: int, raw_upload_path: Path) -> None:
    """Background task: FFmpeg compress -> extract MP3 -> transcribe -> generate Gemini quizzes."""
    storage = get_storage()
    job_token = uuid.uuid4().hex[:12]
    temp_compressed_path = storage.tmp_dir / f"video_{video_id}_{job_token}.mp4"
    temp_audio_path = storage.tmp_dir / f"audio_{video_id}_{job_token}.mp3"

    storage_key: str | None = None
    db = SessionLocal()
    try:
        video = db.get(Video, video_id)
        if not video:
            logger.error("Video ID %d not found in database; aborting pipeline.", video_id)
            return

        # 1. Compress video to 720p H.264 MP4
        compress_video(raw_upload_path, temp_compressed_path)
        duration_sec = get_video_duration(temp_compressed_path)

        # 2. Extract lightweight MP3 audio for transcription
        extract_audio(temp_compressed_path, temp_audio_path)

        # 3. Transcribe English audio with timestamps
        full_text, segments = transcribe_audio(temp_audio_path)

        # 4. Generate KMITL English Exit Exam checkpoint quizzes via Gemini
        quiz_dicts = generate_quizzes(
            video_title=video.title,
            duration_sec=duration_sec,
            segments=segments,
        )

        # 5. Persist compressed MP4 only after AI pipeline succeeds (prevents orphaned files)
        final_filename = f"video_{video_id}_{job_token}.mp4"
        storage_key = storage.save_video(temp_compressed_path, final_filename)

        # 6. Save transcript, quizzes, and mark video ready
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
            video.error_message = str(exc)[:2000]
            db.commit()
    finally:
        db.close()
        _safe_unlink(raw_upload_path)
        _safe_unlink(temp_compressed_path)
        _safe_unlink(temp_audio_path)
