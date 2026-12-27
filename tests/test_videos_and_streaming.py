"""Tests for TC-UPL (upload validation), TC-YT (YouTube import API), TC-VID (CRUD/stream), TC-TRN."""

from pathlib import Path

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Quiz, QuizAttempt, Transcript, Video
from app.services.storage import get_storage


def test_tc_upl_01_valid_mp4_upload_queues_job(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    called: list[tuple[int, Path]] = []

    def _fake_pipeline(video_id: int, raw_path: Path) -> None:
        called.append((video_id, raw_path))
        raw_path.unlink(missing_ok=True)

    monkeypatch.setattr("app.routers.videos.process_video_pipeline", _fake_pipeline)

    resp = client.post(
        "/api/videos/upload",
        data={"title": "Lesson 1", "description": "Intro"},
        files={"file": ("lesson1.mp4", b"fake-mp4-data", "video/mp4")},
    )
    assert resp.status_code == 202
    body = resp.json()
    assert body["status"] == "processing"
    assert len(called) == 1
    assert called[0][0] == body["video_id"]


def test_tc_upl_02_blank_title_rejected(client: TestClient, db_session: Session) -> None:
    resp = client.post(
        "/api/videos/upload",
        data={"title": "   "},
        files={"file": ("lesson.mp4", b"abc", "video/mp4")},
    )
    assert resp.status_code == 422
    assert db_session.scalars(select(Video)).all() == []


def test_tc_upl_03_unsupported_file_type_rejected(client: TestClient) -> None:
    resp = client.post(
        "/api/videos/upload",
        data={"title": "Notes"},
        files={"file": ("notes.txt", b"hello", "text/plain")},
    )
    assert resp.status_code == 400
    assert "Unsupported file type" in resp.json()["detail"]


def test_tc_upl_04_empty_file_rejected(client: TestClient) -> None:
    resp = client.post(
        "/api/videos/upload",
        data={"title": "Empty"},
        files={"file": ("empty.mp4", b"", "video/mp4")},
    )
    assert resp.status_code == 400
    assert resp.json()["detail"] == "Uploaded file is empty."
    assert list(get_storage().tmp_dir.iterdir()) == []


def test_tc_upl_05_oversize_upload_rejected(client: TestClient, test_env) -> None:
    test_env["settings"].max_upload_mb = 1
    oversize_payload = b"x" * (1024 * 1024 + 10)
    resp = client.post(
        "/api/videos/upload",
        data={"title": "Too Big"},
        files={"file": ("big.mp4", oversize_payload, "video/mp4")},
    )
    assert resp.status_code == 413
    assert list(get_storage().tmp_dir.iterdir()) == []


def test_tc_yt_01_valid_youtube_import_queues_job(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    called: list[tuple[int, str]] = []
    monkeypatch.setattr(
        "app.routers.videos.process_youtube_pipeline",
        lambda vid, yt_id: called.append((vid, yt_id)),
    )

    resp = client.post(
        "/api/videos/youtube",
        json={"youtube_url": "https://youtu.be/dQw4w9WgXcQ", "title": "Custom YT"},
    )
    assert resp.status_code == 202
    vid = resp.json()["video_id"]
    assert called == [(vid, "dQw4w9WgXcQ")]

    detail = client.get(f"/api/videos/{vid}").json()
    assert detail["source_type"] == "youtube"
    assert detail["youtube_id"] == "dQw4w9WgXcQ"
    assert detail["embed_url"] == "https://www.youtube.com/embed/dQw4w9WgXcQ"
    assert detail["stream_url"] is None


def test_tc_yt_02_invalid_youtube_url_rejected(client: TestClient) -> None:
    resp = client.post(
        "/api/videos/youtube",
        json={"youtube_url": "https://example.com/nope"},
    )
    assert resp.status_code == 422


def test_tc_yt_03_omitted_title_uses_oembed_or_default(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr("app.routers.videos.process_youtube_pipeline", lambda _v, _y: None)

    monkeypatch.setattr("app.routers.videos.fetch_youtube_title", lambda _yt: "Intro to English")
    r1 = client.post("/api/videos/youtube", json={"youtube_url": "dQw4w9WgXcQ"})
    assert r1.status_code == 202
    assert client.get(f"/api/videos/{r1.json()['video_id']}").json()["title"] == "Intro to English"

    monkeypatch.setattr("app.routers.videos.fetch_youtube_title", lambda _yt: None)
    r2 = client.post("/api/videos/youtube", json={"youtube_url": "dQw4w9WgXcQ"})
    assert r2.status_code == 202
    assert client.get(f"/api/videos/{r2.json()['video_id']}").json()["title"] == "YouTube Lesson (dQw4w9WgXcQ)"


def test_tc_vid_01_list_videos_newest_first(client: TestClient, make_video) -> None:
    v1 = make_video(title="First")
    v2 = make_video(title="Second")
    resp = client.get("/api/videos")
    assert resp.status_code == 200
    ids = [item["id"] for item in resp.json()]
    assert ids == [v2.id, v1.id]


def test_tc_vid_02_video_detail_urls_by_source_type(client: TestClient, make_video) -> None:
    upload = make_video(title="Upload", source_type="upload", with_file_bytes=b"mp4-bytes")
    yt = make_video(title="YouTube", source_type="youtube", youtube_id="abcdefghijk")

    u_body = client.get(f"/api/videos/{upload.id}").json()
    assert u_body["stream_url"] == f"/api/videos/{upload.id}/stream"
    assert u_body["embed_url"] is None

    y_body = client.get(f"/api/videos/{yt.id}").json()
    assert y_body["embed_url"] == "https://www.youtube.com/embed/abcdefghijk"
    assert y_body["stream_url"] is None


def test_tc_vid_03_nonexistent_video_detail_404(client: TestClient) -> None:
    assert client.get("/api/videos/999999").status_code == 404


def test_tc_vid_04_full_video_stream(client: TestClient, make_video) -> None:
    payload = b"0123456789" * 300
    video = make_video(title="Stream Full", with_file_bytes=payload)

    resp = client.get(f"/api/videos/{video.id}/stream")
    assert resp.status_code == 200
    assert resp.headers["content-type"] == "video/mp4"
    assert resp.headers.get("accept-ranges") == "bytes"
    assert resp.content == payload


def test_tc_vid_05_partial_range_stream_206(client: TestClient, make_video) -> None:
    payload = bytes(range(256)) * 10  # 2560 bytes
    video = make_video(title="Stream Range", with_file_bytes=payload)

    resp = client.get(f"/api/videos/{video.id}/stream", headers={"Range": "bytes=0-1023"})
    assert resp.status_code == 206
    assert resp.headers["content-range"] == f"bytes 0-1023/{len(payload)}"
    assert resp.headers["content-length"] == "1024"
    assert resp.content == payload[:1024]


def test_tc_vid_06_stream_not_ready_409(client: TestClient, make_video) -> None:
    video = make_video(title="Processing", status="processing")
    assert client.get(f"/api/videos/{video.id}/stream").status_code == 409


def test_tc_vid_07_stream_missing_file_404(client: TestClient, make_video) -> None:
    video = make_video(title="Missing File", with_file_bytes=b"hello")
    file_path = get_storage().get_video_path(video.video_path)
    file_path.unlink()
    assert client.get(f"/api/videos/{video.id}/stream").status_code == 404


def test_tc_vid_08_delete_video_cascades_db_and_file(
    client: TestClient,
    db_session: Session,
    make_video,
) -> None:
    video = make_video(
        title="Delete Me",
        with_file_bytes=b"video-data",
        with_transcript=True,
        with_quizzes=[
            {
                "source_start_sec": 5,
                "source_end_sec": 20,
                "category": "Grammar",
                "question_text": "Which verb fits?",
                "choices_json": {"A": "is", "B": "are", "C": "be", "D": "am"},
                "correct_answer": "A",
                "explanation": "Singular subject takes 'is'.",
            }
        ],
    )
    quiz = db_session.scalar(select(Quiz).where(Quiz.video_id == video.id))
    assert quiz is not None
    db_session.add(
        QuizAttempt(user_id="stu1", quiz_id=quiz.id, selected_answer="A", is_correct=True)
    )
    db_session.commit()

    video_id = video.id
    stored_file = get_storage().get_video_path(video.video_path)
    assert stored_file.exists()

    resp = client.delete(f"/api/videos/{video_id}")
    assert resp.status_code == 200
    assert resp.json()["deleted"] is True

    db_session.expire_all()
    assert db_session.get(Video, video_id) is None
    assert db_session.scalars(select(Transcript)).all() == []
    assert db_session.scalars(select(Quiz)).all() == []
    assert db_session.scalars(select(QuizAttempt)).all() == []
    assert not stored_file.exists()


def test_tc_trn_01_fetch_ready_transcript(client: TestClient, make_video) -> None:
    video = make_video(title="With Transcript", with_transcript=True)
    resp = client.get(f"/api/videos/{video.id}/transcript")
    assert resp.status_code == 200
    body = resp.json()
    assert body["video_id"] == video.id
    assert body["title"] == "With Transcript"
    assert len(body["segments"]) == 3


def test_tc_trn_02_transcript_missing_or_not_ready_404(client: TestClient, make_video) -> None:
    video = make_video(title="No Transcript", status="processing", with_transcript=False)
    assert client.get(f"/api/videos/{video.id}/transcript").status_code == 404
    assert client.get("/api/videos/999999/transcript").status_code == 404
