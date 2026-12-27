"""YouTube URL parsing, caption fetching (with yt-dlp + Whisper fallback), and pipeline."""

import logging
from pathlib import Path
import re
from typing import Any, Optional
import uuid

import httpx

from app.models import Video
from app.services.job_runner import ProgressFn, VideoJobResult, run_video_job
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

    fetched = YouTubeTranscriptApi().fetch(youtube_id, languages=["en", "en-US", "en-GB"])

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
    return full_text, segments, segments[-1]["end"]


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


def process_youtube_pipeline(video_id: int, youtube_id: str) -> None:
    """Background task: fetch YouTube captions (or yt-dlp audio + Whisper fallback)."""
    audio_stem = get_storage().tmp_dir / f"yt_{video_id}_{uuid.uuid4().hex[:12]}"

    def _work(video: Video, set_progress: ProgressFn, cleanup: list[Path]) -> VideoJobResult:
        set_progress(10, "fetching_transcript", 0)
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
            set_progress(85, "transcribing", 0)
        except Exception as caption_exc:
            logger.warning(
                "YouTube captions unavailable for %s (%s); falling back to yt-dlp audio + Whisper.",
                youtube_id,
                caption_exc,
            )
            set_progress(20, "downloading_audio", 0)
            downloaded_audio, yt_duration = _download_youtube_audio(youtube_id, audio_stem)
            cleanup.append(downloaded_audio)
            duration_sec = yt_duration or get_video_duration(downloaded_audio)
            video.duration_sec = duration_sec
            set_progress(35, "transcribing", 0)
            full_text, segments = transcribe_audio(
                downloaded_audio,
                duration_sec=duration_sec,
                on_progress=lambda ratio: set_progress(35 + int(round(ratio * 55)), "transcribing", 5),
            )

        return VideoJobResult(
            full_text=full_text,
            segments=segments,
            duration_sec=duration_sec,
        )

    run_video_job(video_id, "YouTube processing", _work)
