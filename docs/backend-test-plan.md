# EngHub Backend — Test Plan

**Branch:** `feat/backend`  
**Stack:** FastAPI, SQLAlchemy 2.0, Alembic, SQLite (PostgreSQL-compatible), FFmpeg, faster-whisper / Groq Whisper, Google Gemini  
**Companion doc:** [backend-test-cases.md](./backend-test-cases.md)

---

## 1. Objective

Verify that every API route, background ingestion pipeline, database migration, and error path on `feat/backend` works reliably after the backend simplification (`062686b`), with zero regressions in video ingestion, transcript extraction, on-demand quiz generation, grading, and progress tracking.

---

## 2. Scope

### In Scope
- **Health & Lifecycle:** `GET /health`, startup recovery of interrupted `processing` jobs, stale `storage/tmp/` cleanup.
- **Video Upload & Streaming:** `POST /api/videos/upload`, `GET /api/videos`, `GET /api/videos/{id}`, `GET /api/videos/{id}/stream` (including HTTP `Range` / `206 Partial Content`), `DELETE /api/videos/{id}`.
- **YouTube Import:** `POST /api/videos/youtube` (URL/ID parsing, oEmbed title lookup, YouTube captions path, `yt-dlp` + Whisper fallback).
- **Transcripts:** `GET /api/videos/{id}/transcript`.
- **On-Demand Quizzes:** `POST /api/videos/{id}/quizzes/generate`, `GET /api/videos/{id}/quizzes` (must hide `correct_answer` and `explanation`).
- **Quiz Grading & Progress:** `POST /api/quizzes/{id}/submit`, `GET /api/users/{user_id}/progress`.
- **Database & Storage:** Alembic migrations (`ce925f672838` → `4f8b2e19c3d0`), cascade deletes, `LocalStorage` path-traversal guards.

### Out of Scope
- Frontend UI rendering (`feat/home-page`).
- Live third-party SLA/load testing against YouTube, Groq, or Gemini (mocked in automated tests; 1 manual smoke test per provider).

---

## 3. Test Environment & Prerequisites

| Item | Requirement |
| --- | --- |
| Python | `.venv` created from `requirements.txt` (+ `pytest` for automated execution) |
| Database | Isolated temporary SQLite file per test run (`DATABASE_URL=sqlite:///...`) migrated via `alembic upgrade head` |
| Storage | Isolated temporary `STORAGE_DIR` per test run |
| Binaries | `ffmpeg` and `ffprobe` on `PATH` for upload compression tests |
| External APIs | Mock `google.genai.Client`, `youtube_transcript_api`, `yt_dlp`, and `httpx` in automated tests; use real `.env` keys only for manual smoke checks |

---

## 4. Test Strategy

| Layer | Focus | Tooling |
| --- | --- | --- |
| **Unit** | URL/ID parsing (`extract_youtube_id`), timestamp formatting (`format_timestamp_range`), segment range filtering, `LocalStorage` path validation, Pydantic validators | `pytest` |
| **API Integration** | All FastAPI routes via `TestClient(app)` against a migrated SQLite DB, checking status codes, response schemas, and DB side effects | `pytest` + `fastapi.testclient.TestClient` |
| **Pipeline / Job Runner** | `run_video_job` success, progress clamping, rollback + `status="failed"` on error, temp file cleanup, local Whisper direct-MP4 vs Groq MP3 branch | `pytest` + monkeypatched `compress_video` / `transcribe_audio` / `_fetch_youtube_captions` |
| **Migration** | Fresh `alembic upgrade head`, `alembic downgrade -1`, re-upgrade `4f8b2e19c3d0` (verify `trigger_time_sec` dropped and `source_start_sec` indexed) | `.venv/bin/alembic` |
| **Manual Smoke** | 1 real YouTube import + 1 real Gemini `POST /quizzes/generate` + 1 real browser video seek (`206`) | `uvicorn` + Swagger UI (`/docs`) |

---

## 5. Priority & Risk Matrix

| Priority | Area | Key Risk |
| --- | --- | --- |
| **P0 (Blocker)** | Migrations (`4f8b2e19c3d0`), `POST /quizzes/generate`, `GET /quizzes`, `POST /quizzes/{id}/submit`, `GET /videos/{id}/stream` | Broken schema, leaked answers to students, broken video seek |
| **P1 (High)** | `POST /videos/upload`, `POST /videos/youtube`, `run_video_job` failure recovery, `GET /users/{id}/progress`, `DELETE /videos/{id}` | Orphaned files/rows, stuck `processing` jobs, inaccurate progress math |
| **P2 (Medium)** | Edge-case validators (`end_sec <= start_sec`, empty file, oversize `413`, invalid YouTube URL, path traversal) | Poor error messages or unhandled 500s |

---

## 6. Entry & Exit Criteria

- **Entry:** `.venv` installed, `alembic upgrade head` succeeds on a clean SQLite DB, `python3 -m py_compile` passes with 0 errors.
- **Exit:** 100% of P0 and P1 test cases in [backend-test-cases.md](./backend-test-cases.md) pass; 0 unhandled `500` errors on invalid inputs; all temporary files cleaned up after both success and failure runs.
