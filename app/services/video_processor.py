"""FFmpeg video compression, audio extraction, and upload background pipeline."""

from collections.abc import Callable
import logging
from pathlib import Path
import shutil
import subprocess
from typing import Optional
import uuid

from app.config import get_settings
from app.models import Video
from app.services.job_runner import ProgressFn, VideoJobResult, run_video_job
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
    result = subprocess.run(cmd, capture_output=True, text=True, check=False)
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
                    on_progress(min(1.0, max(0.0, int(val) / total_us)))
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
    """Extract a lightweight mono 16kHz MP3 audio track (used for Groq upload size limits)."""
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


def process_video_pipeline(video_id: int, raw_upload_path: Path) -> None:
    """Background task: FFmpeg compress -> transcribe -> persist compressed MP4 and transcript."""
    storage = get_storage()
    job_token = uuid.uuid4().hex[:12]
    temp_compressed_path = storage.tmp_dir / f"video_{video_id}_{job_token}.mp4"

    def _work(video: Video, set_progress: ProgressFn, cleanup: list[Path]) -> VideoJobResult:
        cleanup.extend([raw_upload_path, temp_compressed_path])

        try:
            raw_duration = get_video_duration(raw_upload_path)
            video.duration_sec = raw_duration
        except Exception:
            raw_duration = None

        set_progress(5, "compressing", 0)
        compress_video(
            raw_upload_path,
            temp_compressed_path,
            duration_sec=raw_duration,
            on_progress=lambda ratio: set_progress(5 + int(round(ratio * 45)), "compressing", 5),
        )
        duration_sec = get_video_duration(temp_compressed_path)
        video.duration_sec = duration_sec

        # Local Whisper decodes MP4 directly via FFmpeg; only extract MP3 for Groq API uploads.
        audio_input = temp_compressed_path
        if get_settings().stt_provider.lower() == "groq":
            temp_audio_path = storage.tmp_dir / f"audio_{video_id}_{job_token}.mp3"
            cleanup.append(temp_audio_path)
            set_progress(55, "extracting_audio", 0)
            extract_audio(temp_compressed_path, temp_audio_path)
            audio_input = temp_audio_path

        set_progress(60, "transcribing", 0)
        full_text, segments = transcribe_audio(
            audio_input,
            duration_sec=duration_sec,
            on_progress=lambda ratio: set_progress(60 + int(round(ratio * 30)), "transcribing", 4),
        )

        storage_key = storage.save_video(temp_compressed_path, f"video_{video_id}_{job_token}.mp4")
        return VideoJobResult(
            full_text=full_text,
            segments=segments,
            duration_sec=duration_sec,
            video_path=storage_key,
        )

    run_video_job(video_id, "Video processing", _work)
