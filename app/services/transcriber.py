"""Speech-to-Text service supporting local faster-whisper and optional Groq Whisper API."""

from collections.abc import Callable
import logging
from pathlib import Path
import shutil
import subprocess
import threading
from typing import Any, Optional

import httpx
import numpy as np

from app.config import get_settings

logger = logging.getLogger(__name__)

_model_lock = threading.Lock()
_model_cache: dict[tuple[str, str, str], Any] = {}


def _detect_whisper_device() -> tuple[str, str]:
    """Auto-detect CUDA availability for faster-whisper, falling back to CPU int8."""
    try:
        import ctranslate2

        if ctranslate2.get_cuda_device_count() > 0:
            logger.info("CUDA GPU detected for faster-whisper (float16).")
            return "cuda", "float16"
    except Exception:
        pass

    logger.info("Using CPU for faster-whisper (int8).")
    return "cpu", "int8"


def _load_whisper_model(model_size: str, device: str, compute_type: str):
    """Thread-safe lazy loader so concurrent uploads share a single Whisper model instance."""
    key = (model_size, device, compute_type)
    with _model_lock:
        if key not in _model_cache:
            from faster_whisper import WhisperModel

            logger.info(
                "Loading faster-whisper model '%s' on %s (%s)...",
                model_size,
                device,
                compute_type,
            )
            _model_cache[key] = WhisperModel(
                model_size,
                device=device,
                compute_type=compute_type,
            )
        return _model_cache[key]


def _decode_audio_pcm(audio_path: Path, sample_rate: int = 16000) -> np.ndarray:
    """Decode audio to 16kHz mono float32 PCM via FFmpeg (avoids PyAV version incompatibilities)."""
    ffmpeg_bin = shutil.which("ffmpeg")
    if not ffmpeg_bin:
        raise RuntimeError("FFmpeg not found on PATH while decoding audio for transcription.")

    cmd = [
        ffmpeg_bin,
        "-nostdin",
        "-threads",
        "0",
        "-i",
        str(audio_path),
        "-f",
        "f32le",
        "-ac",
        "1",
        "-acodec",
        "pcm_f32le",
        "-ar",
        str(sample_rate),
        "-",
    ]
    result = subprocess.run(cmd, capture_output=True, check=False)
    if result.returncode != 0:
        err = result.stderr.decode("utf-8", errors="replace")[-500:]
        raise RuntimeError(f"FFmpeg audio decode failed (exit {result.returncode}): {err}")

    return np.frombuffer(result.stdout, dtype=np.float32).copy()


def _run_whisper_transcribe(
    audio_array: np.ndarray,
    model_size: str,
    device: str,
    compute_type: str,
    duration_sec: Optional[float] = None,
    on_progress: Optional[Callable[[float], None]] = None,
) -> tuple[str, list[dict[str, Any]]]:
    model = _load_whisper_model(model_size, device, compute_type)
    raw_segments, _info = model.transcribe(
        audio_array,
        language="en",
        vad_filter=False,
        condition_on_previous_text=False,
    )

    total_duration = duration_sec if (duration_sec and duration_sec > 0) else (len(audio_array) / 16000.0)
    segments: list[dict[str, Any]] = []
    for seg in raw_segments:
        text = seg.text.strip()
        if not text:
            continue
        end_sec = round(float(seg.end), 2)
        segments.append(
            {
                "start": round(float(seg.start), 2),
                "end": end_sec,
                "text": text,
            }
        )
        if on_progress and total_duration > 0:
            on_progress(min(1.0, max(0.0, end_sec / total_duration)))

    full_text = " ".join(item["text"] for item in segments)
    return full_text, segments


def _transcribe_local(
    audio_path: Path,
    model_size: str,
    duration_sec: Optional[float] = None,
    on_progress: Optional[Callable[[float], None]] = None,
) -> tuple[str, list[dict[str, Any]]]:
    audio_array = _decode_audio_pcm(audio_path)
    device, compute_type = _detect_whisper_device()

    try:
        return _run_whisper_transcribe(
            audio_array,
            model_size,
            device,
            compute_type,
            duration_sec=duration_sec,
            on_progress=on_progress,
        )
    except Exception as exc:
        if device == "cuda":
            logger.warning(
                "CUDA transcription failed (%s); falling back to CPU (int8).",
                exc,
            )
            return _run_whisper_transcribe(
                audio_array,
                model_size,
                "cpu",
                "int8",
                duration_sec=duration_sec,
                on_progress=on_progress,
            )
        raise


def _transcribe_groq(
    audio_path: Path,
    api_key: str,
    model_name: str,
) -> tuple[str, list[dict[str, Any]]]:
    if not api_key:
        raise ValueError("GROQ_API_KEY must be set when STT_PROVIDER=groq.")

    url = "https://api.groq.com/openai/v1/audio/transcriptions"
    headers = {"Authorization": f"Bearer {api_key}"}

    with audio_path.open("rb") as audio_file:
        files = {"file": (audio_path.name, audio_file, "audio/mpeg")}
        data = {
            "model": model_name,
            "language": "en",
            "response_format": "verbose_json",
            "timestamp_granularities[]": "segment",
        }
        with httpx.Client(timeout=300.0) as client:
            response = client.post(url, headers=headers, files=files, data=data)
            response.raise_for_status()
            payload = response.json()

    segments: list[dict[str, Any]] = []
    for seg in payload.get("segments", []):
        text = str(seg.get("text", "")).strip()
        if not text:
            continue
        segments.append(
            {
                "start": round(float(seg.get("start", 0.0)), 2),
                "end": round(float(seg.get("end", 0.0)), 2),
                "text": text,
            }
        )

    full_text = str(payload.get("text", "")).strip() or " ".join(s["text"] for s in segments)
    return full_text, segments


def transcribe_audio(
    audio_path: Path,
    duration_sec: Optional[float] = None,
    on_progress: Optional[Callable[[float], None]] = None,
) -> tuple[str, list[dict[str, Any]]]:
    """Transcribe an English audio file into `(full_text, timestamped_segments)`."""
    settings = get_settings()
    provider = settings.stt_provider.lower()

    if provider == "groq":
        logger.info(
            "Transcribing '%s' using Groq Whisper API (%s).",
            audio_path.name,
            settings.groq_whisper_model,
        )
        result = _transcribe_groq(
            audio_path=audio_path,
            api_key=settings.groq_api_key,
            model_name=settings.groq_whisper_model,
        )
        if on_progress:
            on_progress(1.0)
        return result

    logger.info(
        "Transcribing '%s' locally with faster-whisper (%s).",
        audio_path.name,
        settings.whisper_model,
    )
    return _transcribe_local(
        audio_path=audio_path,
        model_size=settings.whisper_model,
        duration_sec=duration_sec,
        on_progress=on_progress,
    )
