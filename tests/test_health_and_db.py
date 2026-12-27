"""Tests for TC-HLTH (health & startup recovery) and TC-DB (Alembic migrations & storage)."""

import os
from pathlib import Path
import sqlite3
import subprocess
import sys

from fastapi.testclient import TestClient
import pytest

from app.main import app
from app.models import Video
from app.services.storage import LocalStorage, get_storage


def test_tc_hlth_01_health_check(client: TestClient) -> None:
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok", "service": "Eng hub API"}


def test_tc_hlth_02_interrupted_jobs_recovered_on_boot(test_env) -> None:
    SessionLocal = test_env["SessionLocal"]
    db = SessionLocal()
    try:
        stuck = Video(
            title="Stuck Upload",
            status="processing",
            progress_percent=40,
            progress_stage="compressing",
        )
        db.add(stuck)
        db.commit()
        stuck_id = stuck.id
    finally:
        db.close()

    stale_file = get_storage().tmp_dir / "stale_upload.mp4"
    stale_file.write_bytes(b"partial-bytes")
    assert stale_file.exists()

    with TestClient(app) as booted_client:
        assert booted_client.get("/health").status_code == 200

    db = SessionLocal()
    try:
        recovered = db.get(Video, stuck_id)
        assert recovered is not None
        assert recovered.status == "failed"
        assert recovered.progress_stage == "failed"
        assert recovered.error_message
    finally:
        db.close()

    assert not stale_file.exists()


def _run_alembic(db_url: str, *args: str) -> subprocess.CompletedProcess[str]:
    alembic_bin = Path(sys.executable).parent / "alembic"
    env = os.environ.copy()
    env["DATABASE_URL"] = db_url
    return subprocess.run(
        [str(alembic_bin), *args],
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )


def test_tc_db_01_alembic_upgrade_head_on_empty_db(tmp_path: Path) -> None:
    db_file = tmp_path / "fresh_alembic.db"
    result = _run_alembic(f"sqlite:///{db_file}", "upgrade", "head")
    assert result.returncode == 0, result.stderr

    conn = sqlite3.connect(db_file)
    try:
        cols = {row[1] for row in conn.execute("PRAGMA table_info(quizzes)").fetchall()}
        indexes = {row[1] for row in conn.execute("PRAGMA index_list(quizzes)").fetchall()}
    finally:
        conn.close()

    assert "source_start_sec" in cols
    assert "source_end_sec" in cols
    assert "trigger_time_sec" not in cols
    assert "ix_quizzes_source_start_sec" in indexes


def test_tc_db_02_alembic_downgrade_and_reupgrade(tmp_path: Path) -> None:
    db_file = tmp_path / "roundtrip_alembic.db"
    db_url = f"sqlite:///{db_file}"

    assert _run_alembic(db_url, "upgrade", "head").returncode == 0

    conn = sqlite3.connect(db_file)
    try:
        conn.execute(
            "INSERT INTO videos (title, source_type, status, progress_percent, created_at) "
            "VALUES ('Migration Test', 'upload', 'ready', 100, '2026-12-27 00:00:00')"
        )
        conn.execute(
            "INSERT INTO quizzes (video_id, source_start_sec, source_end_sec, category, "
            "question_text, choices_json, correct_answer, explanation) "
            "VALUES (1, 42, 60, 'Grammar', 'Q?', '{\"A\":\"1\",\"B\":\"2\",\"C\":\"3\",\"D\":\"4\"}', 'A', 'Because.')"
        )
        conn.commit()
    finally:
        conn.close()

    down = _run_alembic(db_url, "downgrade", "-1")
    assert down.returncode == 0, down.stderr

    conn = sqlite3.connect(db_file)
    try:
        row = conn.execute("SELECT trigger_time_sec FROM quizzes WHERE id = 1").fetchone()
    finally:
        conn.close()
    assert row == (42,)

    reup = _run_alembic(db_url, "upgrade", "head")
    assert reup.returncode == 0, reup.stderr

    conn = sqlite3.connect(db_file)
    try:
        cols = {row[1] for row in conn.execute("PRAGMA table_info(quizzes)").fetchall()}
    finally:
        conn.close()
    assert "trigger_time_sec" not in cols
    assert "source_start_sec" in cols


def test_tc_db_03_storage_path_traversal_blocked(tmp_path: Path) -> None:
    storage = LocalStorage(tmp_path / "storage")
    with pytest.raises(ValueError, match="Invalid storage key"):
        storage.get_video_path("../../etc/passwd")
