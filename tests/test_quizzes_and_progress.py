"""Tests for TC-QZ (on-demand quiz generation & listing) and TC-SUB (submit & progress)."""

from types import SimpleNamespace

from fastapi.testclient import TestClient
from google.genai import errors as genai_errors
import pytest

from app.schemas import GeneratedChoices, GeneratedQuizItem, GeneratedQuizSet
from app.services.quiz_generator import generate_quizzes


def _sample_quiz_dicts(offset: int = 0) -> list[dict]:
    return [
        {
            "source_start_sec": 10 + offset,
            "source_end_sec": 25 + offset,
            "category": "Grammar",
            "question_text": f"Question {offset + 1}: Choose the right tense.",
            "choices_json": {"A": "go", "B": "went", "C": "gone", "D": "going"},
            "correct_answer": "B",
            "explanation": "Past simple is required here.",
        },
        {
            "source_start_sec": 40 + offset,
            "source_end_sec": 60 + offset,
            "category": "Vocabulary",
            "question_text": f"Question {offset + 2}: Best synonym for concise?",
            "choices_json": {"A": "brief", "B": "noisy", "C": "slow", "D": "fragile"},
            "correct_answer": "A",
            "explanation": "Concise means brief and clear.",
        },
    ]


def test_tc_qz_01_generate_quizzes_on_demand_hides_answers(
    client: TestClient,
    make_video,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    video = make_video(title="Quiz Lesson", with_transcript=True)
    monkeypatch.setattr(
        "app.routers.videos.generate_quizzes",
        lambda **_kw: _sample_quiz_dicts(),
    )

    resp = client.post(f"/api/videos/{video.id}/quizzes/generate", json={})
    assert resp.status_code == 200
    items = resp.json()
    assert len(items) == 2
    assert items[0]["source_start_sec"] == 10
    assert items[0]["source_timestamp_label"] == "00:10 - 00:25"
    assert "correct_answer" not in items[0]
    assert "explanation" not in items[0]
    assert "trigger_time_sec" not in items[0]


def test_tc_qz_02_generate_with_clip_range_and_count(
    client: TestClient,
    make_video,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    video = make_video(title="Clip Range Lesson", with_transcript=True)
    captured: dict = {}

    def _fake_generate(**kwargs):
        captured.update(kwargs)
        return _sample_quiz_dicts()[:1]

    monkeypatch.setattr("app.routers.videos.generate_quizzes", _fake_generate)

    resp = client.post(
        f"/api/videos/{video.id}/quizzes/generate",
        json={"num_questions": 3, "start_sec": 30, "end_sec": 120},
    )
    assert resp.status_code == 200
    assert captured["num_questions"] == 3
    assert captured["start_sec"] == 30
    assert captured["end_sec"] == 120


def test_tc_qz_03_invalid_range_rejected_422(client: TestClient, make_video) -> None:
    video = make_video(title="Bad Range", with_transcript=True)
    resp = client.post(
        f"/api/videos/{video.id}/quizzes/generate",
        json={"start_sec": 60, "end_sec": 60},
    )
    assert resp.status_code == 422
    assert resp.json()["detail"] == "end_sec must be greater than start_sec."


def test_tc_qz_04_generate_without_transcript_409(client: TestClient, make_video) -> None:
    video = make_video(title="No Transcript", status="processing", with_transcript=False)
    resp = client.post(f"/api/videos/{video.id}/quizzes/generate", json={})
    assert resp.status_code == 409


def test_tc_qz_05_replace_existing_true_vs_false(
    client: TestClient,
    make_video,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    video = make_video(title="Replace vs Append", with_transcript=True)

    monkeypatch.setattr("app.routers.videos.generate_quizzes", lambda **_kw: _sample_quiz_dicts(0))
    assert client.post(
        f"/api/videos/{video.id}/quizzes/generate",
        json={"replace_existing": True},
    ).status_code == 200
    assert len(client.get(f"/api/videos/{video.id}/quizzes").json()) == 2

    monkeypatch.setattr("app.routers.videos.generate_quizzes", lambda **_kw: _sample_quiz_dicts(5))
    assert client.post(
        f"/api/videos/{video.id}/quizzes/generate",
        json={"replace_existing": True},
    ).status_code == 200
    replaced = client.get(f"/api/videos/{video.id}/quizzes").json()
    assert len(replaced) == 2
    assert replaced[0]["source_start_sec"] == 15

    monkeypatch.setattr("app.routers.videos.generate_quizzes", lambda **_kw: _sample_quiz_dicts(20))
    assert client.post(
        f"/api/videos/{video.id}/quizzes/generate",
        json={"replace_existing": False},
    ).status_code == 200
    appended = client.get(f"/api/videos/{video.id}/quizzes").json()
    assert len(appended) == 4


def test_tc_qz_06_list_quizzes_ordered_and_omits_answers(client: TestClient, make_video) -> None:
    video = make_video(
        title="Ordered Quizzes",
        with_quizzes=list(reversed(_sample_quiz_dicts())),
    )
    resp = client.get(f"/api/videos/{video.id}/quizzes")
    assert resp.status_code == 200
    items = resp.json()
    assert [q["source_start_sec"] for q in items] == [10, 40]
    for item in items:
        assert "correct_answer" not in item
        assert "explanation" not in item


def test_tc_qz_07_fallback_gemini_model_used_on_api_error(
    test_env,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    test_env["settings"].gemini_model = "gemini-primary"
    test_env["settings"].gemini_fallback_model = "gemini-backup"

    tried_models: list[str] = []
    parsed_set = GeneratedQuizSet(
        quizzes=[
            GeneratedQuizItem(
                source_start_sec=10,
                source_end_sec=20,
                category="Comprehension",
                question_text="What is the main topic?",
                choices=GeneratedChoices(A="Grammar", B="Cooking", C="Sports", D="Music"),
                correct_answer="A",
                explanation="The speaker introduces English grammar.",
            )
        ]
    )

    class _FakeModels:
        def generate_content(self, *, model: str, **_kwargs):
            tried_models.append(model)
            if model == "gemini-primary":
                raise genai_errors.APIError(429, {"error": {"message": "Rate limited"}})
            return SimpleNamespace(parsed=parsed_set, text=None)

    class _FakeClient:
        def __init__(self, **_kwargs):
            self.models = _FakeModels()

    monkeypatch.setattr("app.services.quiz_generator.genai.Client", _FakeClient)

    result = generate_quizzes(
        video_title="Fallback Test",
        duration_sec=60.0,
        segments=[{"start": 0.0, "end": 30.0, "text": "Today we study English grammar."}],
        num_questions=1,
    )
    assert tried_models == ["gemini-primary", "gemini-backup"]
    assert len(result) == 1
    assert result[0]["correct_answer"] == "A"


def test_tc_sub_01_and_02_submit_correct_and_wrong_answers(
    client: TestClient,
    make_video,
) -> None:
    video = make_video(title="Grading Lesson", with_quizzes=_sample_quiz_dicts())
    quizzes = client.get(f"/api/videos/{video.id}/quizzes").json()
    q1_id = quizzes[0]["id"]  # correct_answer = "B"

    # TC-SUB-01: lowercase "b" normalized to "B" and graded correct
    r_ok = client.post(
        f"/api/quizzes/{q1_id}/submit",
        json={"user_id": "stu1", "selected_answer": "b"},
    )
    assert r_ok.status_code == 200
    ok_body = r_ok.json()
    assert ok_body["selected_answer"] == "B"
    assert ok_body["is_correct"] is True
    assert ok_body["correct_answer"] == "B"
    assert ok_body["explanation"] == "Past simple is required here."
    assert ok_body["source_timestamp_label"] == "00:10 - 00:25"

    # TC-SUB-02: wrong choice
    r_wrong = client.post(
        f"/api/quizzes/{q1_id}/submit",
        json={"user_id": "stu1", "selected_answer": "A"},
    )
    assert r_wrong.status_code == 200
    assert r_wrong.json()["is_correct"] is False
    assert r_wrong.json()["correct_answer"] == "B"


def test_tc_sub_03_user_id_int_coerced_and_blank_rejected(
    client: TestClient,
    make_video,
) -> None:
    video = make_video(title="User ID Validation", with_quizzes=_sample_quiz_dicts()[:1])
    quiz_id = client.get(f"/api/videos/{video.id}/quizzes").json()[0]["id"]

    r_int = client.post(
        f"/api/quizzes/{quiz_id}/submit",
        json={"user_id": 66010001, "selected_answer": "B"},
    )
    assert r_int.status_code == 200
    assert r_int.json()["user_id"] == "66010001"

    r_blank = client.post(
        f"/api/quizzes/{quiz_id}/submit",
        json={"user_id": "   ", "selected_answer": "B"},
    )
    assert r_blank.status_code == 422


def test_tc_sub_04_nonexistent_quiz_submit_404(client: TestClient) -> None:
    resp = client.post(
        "/api/quizzes/999999/submit",
        json={"user_id": "stu1", "selected_answer": "A"},
    )
    assert resp.status_code == 404


def test_tc_sub_05_student_progress_summary_and_video_filter(
    client: TestClient,
    make_video,
) -> None:
    v1 = make_video(title="Video 1", with_quizzes=_sample_quiz_dicts()[:1])
    v2 = make_video(title="Video 2", with_quizzes=_sample_quiz_dicts()[1:])
    q1 = client.get(f"/api/videos/{v1.id}/quizzes").json()[0]["id"]
    q2 = client.get(f"/api/videos/{v2.id}/quizzes").json()[0]["id"]

    client.post(f"/api/quizzes/{q1}/submit", json={"user_id": "stu1", "selected_answer": "B"})
    client.post(f"/api/quizzes/{q2}/submit", json={"user_id": "stu1", "selected_answer": "D"})

    overall = client.get("/api/users/stu1/progress")
    assert overall.status_code == 200
    body = overall.json()
    assert body["total_attempts"] == 2
    assert body["correct_attempts"] == 1
    assert body["accuracy_percent"] == 50.0
    assert body["answered_quiz_ids"] == sorted([q1, q2])
    assert "source_start_sec" in body["attempts"][0]

    filtered = client.get(f"/api/users/stu1/progress?video_id={v1.id}")
    assert filtered.status_code == 200
    f_body = filtered.json()
    assert f_body["video_id"] == v1.id
    assert f_body["total_attempts"] == 1
    assert f_body["accuracy_percent"] == 100.0
