"""Tests for TC-UPL-06..08 and TC-YT-04..05 (background ingestion pipelines)."""

from pathlib import Path

import pytest
from sqlalchemy import select

from app.models import Transcript, Video
from app.services.storage import get_storage
from app.services.video_processor import process_video_pipeline
from app.services.youtube_processor import process_youtube_pipeline


def _seed_processing_video(test_env, source_type: str = "upload", youtube_id: str | None = None) -> int:
    db = test_env["SessionLocal"]()
    try:
        video = Video(
            title="Pipeline Test",
            source_type=source_type,
            youtube_id=youtube_id,
            status="processing",
        )
        db.add(video)
        db.commit()
        db.refresh(video)
        return video.id
    finally:
        db.close()


def test_tc_upl_06_local_stt_skips_mp3_extraction(
    test_env,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    test_env["settings"].stt_provider = "local"
    video_id = _seed_processing_video(test_env)
    raw_path = get_storage().tmp_dir / "raw_local.mp4"
    raw_path.write_bytes(b"raw-video")

    extract_called = False
    transcribe_inputs: list[Path] = []

    def _fake_compress(inp: Path, out: Path, **_kwargs) -> Path:
        out.write_bytes(b"compressed-mp4")
        return out

    def _fake_extract(*_args, **_kwargs) -> Path:
        nonlocal extract_called
        extract_called = True
        raise AssertionError("extract_audio must not be called for local Whisper")

    def _fake_transcribe(audio_path: Path, **_kwargs):
        transcribe_inputs.append(audio_path)
        return "Hello world.", [{"start": 0.0, "end": 5.0, "text": "Hello world."}]

    monkeypatch.setattr("app.services.video_processor.get_video_duration", lambda _p: 42.0)
    monkeypatch.setattr("app.services.video_processor.compress_video", _fake_compress)
    monkeypatch.setattr("app.services.video_processor.extract_audio", _fake_extract)
    monkeypatch.setattr("app.services.video_processor.transcribe_audio", _fake_transcribe)

    process_video_pipeline(video_id, raw_path)

    assert not extract_called
    assert len(transcribe_inputs) == 1
    assert transcribe_inputs[0].suffix == ".mp4"
    assert not raw_path.exists()

    db = test_env["SessionLocal"]()
    try:
        video = db.get(Video, video_id)
        assert video is not None
        assert video.status == "ready"
        assert video.progress_percent == 100
        assert video.video_path is not None
        assert get_storage().get_video_path(video.video_path).exists()
        assert db.scalar(select(Transcript).where(Transcript.video_id == video_id)) is not None
    finally:
        db.close()


def test_tc_upl_07_groq_stt_extracts_mp3_first(
    test_env,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    test_env["settings"].stt_provider = "groq"
    video_id = _seed_processing_video(test_env)
    raw_path = get_storage().tmp_dir / "raw_groq.mp4"
    raw_path.write_bytes(b"raw-video")

    transcribe_inputs: list[Path] = []

    def _fake_compress(_inp: Path, out: Path, **_kwargs) -> Path:
        out.write_bytes(b"compressed-mp4")
        return out

    def _fake_extract(_inp: Path, out: Path) -> Path:
        out.write_bytes(b"extracted-mp3")
        return out

    def _fake_transcribe(audio_path: Path, **_kwargs):
        transcribe_inputs.append(audio_path)
        return "Groq transcript.", [{"start": 0.0, "end": 4.0, "text": "Groq transcript."}]

    monkeypatch.setattr("app.services.video_processor.get_video_duration", lambda _p: 30.0)
    monkeypatch.setattr("app.services.video_processor.compress_video", _fake_compress)
    monkeypatch.setattr("app.services.video_processor.extract_audio", _fake_extract)
    monkeypatch.setattr("app.services.video_processor.transcribe_audio", _fake_transcribe)

    process_video_pipeline(video_id, raw_path)

    assert len(transcribe_inputs) == 1
    assert transcribe_inputs[0].suffix == ".mp3"
    assert not transcribe_inputs[0].exists()  # temp MP3 cleaned up


def test_tc_upl_08_pipeline_failure_rolls_back_and_cleans_up(
    test_env,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    video_id = _seed_processing_video(test_env)
    raw_path = get_storage().tmp_dir / "raw_fail.mp4"
    raw_path.write_bytes(b"raw-video")

    def _fake_compress(_inp: Path, out: Path, **_kwargs) -> Path:
        out.write_bytes(b"compressed-mp4")
        return out

    def _fail_transcribe(*_args, **_kwargs):
        raise RuntimeError("Whisper crashed")

    monkeypatch.setattr("app.services.video_processor.get_video_duration", lambda _p: 20.0)
    monkeypatch.setattr("app.services.video_processor.compress_video", _fake_compress)
    monkeypatch.setattr("app.services.video_processor.transcribe_audio", _fail_transcribe)

    process_video_pipeline(video_id, raw_path)

    db = test_env["SessionLocal"]()
    try:
        video = db.get(Video, video_id)
        assert video is not None
        assert video.status == "failed"
        assert video.progress_stage == "failed"
        assert "Whisper crashed" in (video.error_message or "")
        assert db.scalar(select(Transcript).where(Transcript.video_id == video_id)) is None
    finally:
        db.close()

    assert list(get_storage().tmp_dir.iterdir()) == []


def test_tc_yt_04_captions_available_skips_yt_dlp(
    test_env,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    video_id = _seed_processing_video(test_env, source_type="youtube", youtube_id="dQw4w9WgXcQ")
    download_called = False

    monkeypatch.setattr(
        "app.services.youtube_processor._fetch_youtube_captions",
        lambda _yt: ("Caption text.", [{"start": 0.0, "end": 10.0, "text": "Caption text."}], 10.0),
    )

    def _fail_if_called(*_args, **_kwargs):
        nonlocal download_called
        download_called = True
        raise AssertionError("_download_youtube_audio should not be called")

    monkeypatch.setattr("app.services.youtube_processor._download_youtube_audio", _fail_if_called)

    process_youtube_pipeline(video_id, "dQw4w9WgXcQ")

    assert not download_called
    db = test_env["SessionLocal"]()
    try:
        video = db.get(Video, video_id)
        assert video is not None
        assert video.status == "ready"
        assert video.progress_percent == 100
        transcript = db.scalar(select(Transcript).where(Transcript.video_id == video_id))
        assert transcript is not None
        assert transcript.full_text == "Caption text."
    finally:
        db.close()


def test_tc_yt_05_captions_unavailable_falls_back_to_yt_dlp_and_whisper(
    test_env,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    video_id = _seed_processing_video(test_env, source_type="youtube", youtube_id="dQw4w9WgXcQ")
    downloaded_file = get_storage().tmp_dir / "yt_fallback.m4a"

    def _no_captions(_yt: str):
        raise RuntimeError("No captions")

    def _fake_download(_yt: str, _stem: Path):
        downloaded_file.write_bytes(b"audio-bytes")
        return downloaded_file, 55.0

    monkeypatch.setattr("app.services.youtube_processor._fetch_youtube_captions", _no_captions)
    monkeypatch.setattr("app.services.youtube_processor._download_youtube_audio", _fake_download)
    monkeypatch.setattr(
        "app.services.youtube_processor.transcribe_audio",
        lambda _p, **_kw: ("Whisper text.", [{"start": 0.0, "end": 55.0, "text": "Whisper text."}]),
    )

    process_youtube_pipeline(video_id, "dQw4w9WgXcQ")

    assert not downloaded_file.exists()
    db = test_env["SessionLocal"]()
    try:
        video = db.get(Video, video_id)
        assert video is not None
        assert video.status == "ready"
        assert video.duration_sec == 55.0
        transcript = db.scalar(select(Transcript).where(Transcript.video_id == video_id))
        assert transcript is not None
        assert transcript.full_text == "Whisper text."
    finally:
        db.close()
