"""YouTube URL parsing, caption fetching (with yt-dlp + Whisper fallback), and quiz pipeline."""

import logging
from pathlib import Path
import re
from typing import Any, Optional
import uuid

import httpx

from app.database import SessionLocal
from app.models import Quiz, Transcript, Video
from app.services.quiz_generator import generate_quizzes
from app.services.storage import get_storage
from app.services.transcriber import transcribe_audio
from app.services.video_processor import get_video_duration

logger = logging.getLogger(__name__)

_YOUTUBE_ID_PATTERNS = (
    re.compile(r"(?:v=|/v/|/embed/|/shorts/|youtu\.be/)([A-Za-z0-9_-]{11})"),
    re.compile(r"^([A-Za-z0-9_-]{11})$"),
)


def extract_youtube_id(url_or_id: str) -> str:
    """Extract the 11-character YouTube video ID from a URL or raw ID."""
    raw = url_or_id.strip()
    for pattern in _YOUTUBE_ID_PATTERNS:
        match = pattern.search(raw)
        if match:
            return match.group(1)
    raise ValueError(
        "Invalid YouTube URL or video ID. Expected a youtube.com/watch?v=... or youtu.be/... link."
    )


def fetch_youtube_title(youtube_id: str) -> Optional[str]:
    """Fetch video title via YouTube's public oEmbed endpoint (no API key required)."""
    url = f"https://www.youtube.com/oembed?url=https://www.youtube.com/watch?v={youtube_id}&format=json"
    try:
        with httpx.Client(timeout=10.0) as client:
            resp = client.get(url)
            if resp.status_code == 200:
                title = str(resp.json().get("title", "")).strip()
                if title:
                    return title[:255]
    except Exception as exc:
        logger.debug("YouTube oEmbed lookup failed for %s: %s", youtube_id, exc)
    return None


def _fetch_youtube_captions(youtube_id: str) -> tuple[str, list[dict[str, Any]], float]:
    """Fetch timestamped English captions directly from YouTube (instant, handles long videos)."""
    from youtube_transcript_api import YouTubeTranscriptApi

    api = YouTubeTranscriptApi()
    fetched = api.fetch(youtube_id, languages=["en", "en-US", "en-GB"])

    segments: list[dict[str, Any]] = []
    for snippet in fetched:
        text = re.sub(r"\s+", " ", str(snippet.text)).strip()
        if not text:
            continue
        start = round(float(snippet.start), 2)
        end = round(start + max(0.1, float(snippet.duration)), 2)
        segments.append({"start": start, "end": end, "text": text})

    if not segments:
        raise RuntimeError("YouTube captions were empty.")

    full_text = " ".join(seg["text"] for seg in segments)
    duration_sec = segments[-1]["end"]
    return full_text, segments, duration_sec


def _download_youtube_audio(youtube_id: str, output_stem: Path) -> tuple[Path, Optional[float]]:
    """Fallback: download audio-only track via yt-dlp when a YouTube video has no captions."""
    import yt_dlp

    url = f"https://www.youtube.com/watch?v={youtube_id}"
    ydl_opts = {
        "format": "bestaudio/best",
        "outtmpl": f"{output_stem}.%(ext)s",
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
    }
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=True)
        duration = float(info["duration"]) if info and info.get("duration") else None

    matches = list(output_stem.parent.glob(f"{output_stem.name}.*"))
    if not matches:
        raise RuntimeError("yt-dlp did not produce an audio file.")
    return matches[0], duration


def _set_progress(db, video: Video, percent: int, stage: str) -> None:
    video.progress_percent = max(0, min(100, int(percent)))
    video.progress_stage = stage
    db.commit()


def process_youtube_pipeline(
    video_id: int,
    youtube_id: str,
    auto_generate_quizzes: bool = False,
) -> None:
    """Background task: fetch YouTube captions (or audio+Whisper fallback) -> Gemini quizzes."""
    storage = get_storage()
    job_token = uuid.uuid4().hex[:12]
    audio_stem = storage.tmp_dir / f"yt_{video_id}_{job_token}"
    downloaded_audio: Optional[Path] = None

    db = SessionLocal()
    try:
        video = db.get(Video, video_id)
        if not video:
            logger.error("Video ID %d not found in database; aborting YouTube pipeline.", video_id)
            return

        _set_progress(db, video, 10, "fetching_transcript")

        full_text: str
        segments: list[dict[str, Any]]
        duration_sec: float

        try:
            full_text, segments, duration_sec = _fetch_youtube_captions(youtube_id)
            logger.info(
                "Fetched YouTube captions for video ID %d (%s): %d segments, %.1fs.",
                video_id,
                youtube_id,
                len(segments),
                duration_sec,
            )
            video.duration_sec = duration_sec
            _set_progress(db, video, 70, "transcribing")
        except Exception as caption_exc:
            logger.warning(
                "YouTube captions unavailable for %s (%s); falling back to yt-dlp audio + Whisper.",
                youtube_id,
                caption_exc,
            )
            _set_progress(db, video, 20, "downloading_audio")
            downloaded_audio, yt_duration = _download_youtube_audio(youtube_id, audio_stem)
            duration_sec = yt_duration or get_video_duration(downloaded_audio)
            video.duration_sec = duration_sec
            _set_progress(db, video, 35, "transcribing")

            last_pct = [35]

            def _on_whisper_progress(ratio: float) -> None:
                pct = 35 + int(round(ratio * 40))
                if pct - last_pct[0] >= 5:
                    last_pct[0] = pct
                    _set_progress(db, video, pct, "transcribing")

            full_text, segments = transcribe_audio(
                downloaded_audio,
                duration_sec=duration_sec,
                on_progress=_on_whisper_progress,
            )

        quiz_dicts: list[dict[str, Any]] = []
        if auto_generate_quizzes:
            _set_progress(db, video, 80, "generating_quizzes")
            quiz_dicts = generate_quizzes(
                video_title=video.title,
                duration_sec=duration_sec,
                segments=segments,
            )

        _set_progress(db, video, 95, "saving")
        db.add(
            Transcript(
                video_id=video.id,
                full_text=full_text,
                segments_json=segments,
            )
        )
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

        video.duration_sec = duration_sec
        video.status = "ready"
        video.progress_percent = 100
        video.progress_stage = "completed"
        video.error_message = None
        db.commit()
        logger.info(
            "YouTube video ID %d (%s) ready (%.1fs, %d quizzes).",
            video.id,
            youtube_id,
            duration_sec,
            len(quiz_dicts),
        )

    except Exception as exc:
        logger.exception("YouTube processing failed for video ID %d: %s", video_id, exc)
        db.rollback()
        video = db.get(Video, video_id)
        if video:
            video.status = "failed"
            video.progress_stage = "failed"
            video.error_message = str(exc)[:2000]
            db.commit()
    finally:
        db.close()
        if downloaded_audio and downloaded_audio.exists():
            try:
                downloaded_audio.unlink()
            except OSError:
                pass
