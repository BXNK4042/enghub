# Eng hub Backend — Project Summary & Handoff

> **Target Audience:** Human teammates (Frontend / Backend) & AI Coding Agents
> **Branch:** `backend` (do **not** merge/push directly to `main` without review)
> **Status:** MVP Backend Complete & Verified End-to-End (Ready for Frontend Integration)

---

## 1. Overview & Architecture

**Eng hub** is a $0-cost Python + FastAPI backend built to help KMITL students prepare for the **KMITL English Exit Exam** through interactive video lessons with AI-generated checkpoint quizzes.

- **Web Framework:** FastAPI + Uvicorn (CORS enabled)
- **Database:** SQLAlchemy 2.0 + Alembic migrations (`SQLite` with WAL mode by default; switchable to `PostgreSQL` via `DATABASE_URL`)
- **Video Processing:** FFmpeg via `subprocess` (compresses uploads to 720p H.264 MP4 with `+faststart`; no ZIP, no DB binary blobs)
- **Storage Abstraction:** `app/services/storage.py` (`LocalStorageBackend` saving to `storage/videos/`, swappable to Backblaze B2 / Supabase Storage without changing routes)
- **Speech-to-Text (STT):** `faster-whisper` local model (`base`, thread-safe cache, CUDA with automatic CPU `int8` fallback) + optional `STT_PROVIDER=groq`
- **Quiz Generation:** Official `google-genai` SDK using Pydantic Structured Output (`GeneratedQuizSet`) with automatic retry + model fallback (`gemini-3.8-flash` -> `gemini-3.7-flash` -> `gemini-2.5-flash`)

```mermaid
flowchart LR
    A["POST /api/videos/upload"] --> B["Save raw file to storage/tmp/"]
    B --> C["Create Video row (status=processing)"]
    C --> D["BackgroundTasks Pipeline"]
    D --> E["FFmpeg: 720p H.264 +faststart"]
    E --> F["FFmpeg: Extract 16kHz mono MP3"]
    F --> G["faster-whisper / Groq STT"]
    G --> H["Gemini Structured Output (KMITL Quizzes)"]
    H --> I["Move MP4 to storage/videos/ & DB commit (status=ready)"]
    I --> J["Cleanup tmp raw video & MP3"]
```

---

## 2. Project Structure

```text
eng-hub/
├── app/
│   ├── main.py                      # FastAPI app, CORS, lifespan DB init & interrupted-job recovery
│   ├── config.py                    # Pydantic Settings (.env loader, MAX_UPLOAD_MB, CORS_ORIGINS)
│   ├── database.py                  # SQLAlchemy 2.0 engine (SQLite WAL + FK + busy_timeout / Postgres)
│   ├── models.py                    # ORM: Video, Transcript, Quiz, QuizAttempt
│   ├── schemas.py                   # Pydantic v2 API schemas & Gemini structured-output schemas
│   ├── routers/
│   │   ├── videos.py                # Upload, list, detail, HTTP Range stream, quizzes, transcript, regenerate, delete
│   │   ├── quizzes.py               # Grade & record student quiz submissions
│   │   └── users.py                 # Student progress, accuracy, and attempt history
│   └── services/
│       ├── storage.py               # StorageBackend ABC + LocalStorageBackend
│       ├── video_processor.py       # FFmpeg compression, MP3 extraction, ffprobe duration, pipeline
│       ├── transcriber.py           # FFmpeg PCM decode + faster-whisper (local) & Groq Whisper API
│       └── quiz_generator.py        # google-genai KMITL Exit Exam quiz generator + retry/fallback
├── alembic/
│   ├── env.py                       # Wired dynamically to DATABASE_URL from .env (SQLite batch mode)
│   └── versions/
│       └── ce925f672838_initial_schema.py
├── alembic.ini
├── requirements.txt
├── .env.example                     # Safe template (real .env is gitignored)
├── .gitignore                       # Excludes .env, *.db*, storage/, .venv/, __pycache__/
├── README.md
└── HANDOFF.md                       # This file
```

---

## 3. REST API Reference (For Frontend & AI Agents)

Base URL (local): `http://127.0.0.1:8000` | Swagger UI: `http://127.0.0.1:8000/docs`

| Method | Endpoint | Purpose | Key Request / Response Notes |
|---|---|---|---|
| `GET` | `/health` | Health check | Returns `{"status": "ok", "service": "Eng hub API"}` |
| `POST` | `/api/videos/upload` | Upload video & start AI pipeline | `multipart/form-data`: `file`, `title`, `description?`. Returns `202` with `video_id`, `status: "processing"`. Rejects blank title (`422`), empty/invalid file (`400`), oversized file (`413`). |
| `POST` | `/api/videos/youtube` | Import YouTube link (zero video storage) | JSON body: `{"youtube_url": "https://youtu.be/...", "title"?: "...", "description"?: "..."}`. Ideal for long videos (30–120+ min) with instant seeking via YouTube IFrame Player (`embed_url` / `youtube_id`). Fetches YouTube captions first, falls back to `yt-dlp` audio + Whisper. |
| `GET` | `/api/videos` | List all videos | Ordered newest first. Includes `id`, `title`, `description`, `duration_sec`, `status`, `progress_percent` (0–100), `progress_stage`, `created_at`. |
| `GET` | `/api/videos/{video_id}` | Video details & status | Returns metadata, live `progress_percent` & `progress_stage` (`queued` -> `compressing` -> `extracting_audio` -> `transcribing` -> `generating_quizzes` -> `saving` -> `completed`), `error_message`, and `stream_url`. |
| `GET` | `/api/videos/{video_id}/stream` | Stream compressed `.mp4` | Supports HTTP `Range` (`206 Partial Content`, `Accept-Ranges: bytes`) for smooth seeking in HTML5 `<video>`. |
| `GET` | `/api/videos/{video_id}/quizzes` | Fetch quizzes for a video | Ordered by `source_start_sec` ASC. Includes `source_start_sec`, `source_end_sec`, and `source_timestamp_label` (e.g. `"02:15 - 02:45"`) for clickable jump-back buttons. **Omits `correct_answer` and `explanation`**. |
| `POST` | `/api/videos/{video_id}/quizzes/generate` | **Frontend "Generate Quiz" button** | JSON body: `{"num_questions": 5, "start_sec"?: 0, "end_sec"?: 300, "replace_existing": true}`. Generates comprehension/grammar/vocabulary questions on demand with exact source timestamps so students can click to rewatch that clip segment. |
| `POST` | `/api/quizzes/{quiz_id}/submit` | Submit & grade answer | JSON body: `{"user_id": "67200324", "selected_answer": "A"}`. Saves to `quiz_attempts` and returns `is_correct`, `correct_answer`, `explanation`, `source_start_sec`, `source_end_sec`, `source_timestamp_label`, `answered_at`. |
| `GET` | `/api/videos/{video_id}/transcript` | Fetch English transcript | Returns `full_text` and timestamped `segments: [{start, end, text}]` for subtitles or study review. |
| `POST` | `/api/videos/{video_id}/regenerate-quizzes` | Regenerate quizzes | Re-runs Gemini on the saved transcript without re-uploading/re-compressing. Replaces old quizzes for that video. |
| `DELETE` | `/api/videos/{video_id}` | Delete video & file | Cascades delete to transcript/quizzes/attempts and deletes the `.mp4` from `storage/videos/`. |
| `GET` | `/api/users/{user_id}/progress` | Student score & history | Optional query `?video_id=<id>`. Returns `total_attempts`, `correct_attempts`, `accuracy_percent`, `answered_quiz_ids`, and `attempts[]`. |

### Frontend Video Player Checkpoint Flow
1. Call `GET /api/videos/{id}` -> wait/check `status === "ready"` -> set `<video src="http://127.0.0.1:8000/api/videos/{id}/stream">`.
2. Call `GET /api/videos/{id}/quizzes` and `GET /api/users/{user_id}/progress?video_id={id}`.
3. On `<video>` `timeupdate`, when `currentTime >= quiz.trigger_time_sec` and `quiz.id` is not in `answered_quiz_ids`:
   - Pause the video and open the quiz modal.
   - Submit the student's choice to `POST /api/quizzes/{quiz.id}/submit`.
   - Display `is_correct`, `correct_answer`, and `explanation`, add `quiz.id` to `answered_quiz_ids`, then resume playback.

---

## 4. Database Schema & Migrations

Tables managed by SQLAlchemy 2.0 ([app/models.py](app/models.py)) and Alembic ([alembic/versions/ce925f672838_initial_schema.py](alembic/versions/ce925f672838_initial_schema.py)):

- **`videos`**: `id`, `title`, `description`, `video_path`, `duration_sec`, `status` (`processing` | `ready` | `failed`), `error_message`, `created_at`
- **`transcripts`**: `id`, `video_id` (unique FK -> `videos.id` CASCADE), `full_text`, `segments_json` (JSON)
- **`quizzes`**: `id`, `video_id` (FK -> `videos.id` CASCADE), `trigger_time_sec`, `category` (`Grammar` | `Vocabulary` | `Comprehension`), `question_text`, `choices_json` (JSON), `correct_answer`, `explanation`
- **`quiz_attempts`**: `id`, `user_id`, `quiz_id` (FK -> `quizzes.id` CASCADE), `selected_answer`, `is_correct`, `answered_at`

### Migration Commands
```bash
# On a fresh database (SQLite or PostgreSQL)
alembic upgrade head

# After modifying app/models.py
alembic revision --autogenerate -m "describe change"
alembic upgrade head
```

---

## 5. Local Setup & Running

### Prerequisites
- Python 3.10+ (tested on 3.12)
- FFmpeg & FFprobe on `PATH` (`winget install Gyan.FFmpeg` on Windows, `apt install ffmpeg` on Linux)

### Install & Run
```powershell
git clone -b backend https://github.com/BXNK4042/enghub.git
cd enghub
cp .env.example .env   # Fill in GEMINI_API_KEY

# Create venv & install (uv or pip)
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# Apply migrations & start server
alembic upgrade head
uvicorn app.main:app --reload
```

---

## 6. Key Fixes & Hardening Completed Today

1. **PyAV / `faster-whisper` compatibility fix:** Decoded `.mp3` to 16kHz mono float32 PCM via FFmpeg directly in `transcriber.py` (bypassing `av>=19` removing `metadata_errors`) and pinned `av<17.0.0`.
2. **Whisper concurrency & GPU resilience:** Added `threading.Lock()` around model loading to prevent duplicate VRAM loads on simultaneous uploads, plus automatic `CUDA -> CPU (int8)` fallback.
3. **Gemini 503 resilience:** Added exponential backoff retries + automatic model fallback chain (`GEMINI_MODEL` -> `gemini-3.7-flash` -> `gemini-2.5-flash`).
4. **Orphaned file prevention:** Moved `storage.save_video()` to run after Whisper & Gemini succeed, with cleanup on DB rollback.
5. **Startup recovery:** `_recover_interrupted_jobs()` marks leftover `processing` rows as `failed` and clears `storage/tmp/` after crashes/restarts.
6. **SQLite concurrency & validation:** Enabled `PRAGMA journal_mode=WAL`, `PRAGMA busy_timeout=5000`, `MAX_UPLOAD_MB` upload cap (`413`), and blank-title rejection (`422`).
7. **Verified End-to-End:** Tested real video upload -> 720p compression -> Whisper transcription -> Gemini KMITL quiz generation -> Range `206` streaming -> grading -> transcript -> progress -> delete -> Alembic `check`.

---

## 7. Next Steps (Pending Team Decisions)

1. **Authentication & Authorization (Pending team alignment):**
   - Protect admin routes (`POST /api/videos/upload`, `DELETE /api/videos/{id}`, `POST /api/videos/{id}/regenerate-quizzes`) with JWT / Admin role or API key.
   - Derive `user_id` from authenticated student JWT instead of trusting `user_id` in request bodies.
2. **Frontend Integration:**
   - Connect video player + checkpoint quiz modal + transcript viewer + student progress dashboard to the endpoints above.
3. **Production Deployment Checklist:**
   - Rotate `GEMINI_API_KEY` directly on the production host.
   - Point `DATABASE_URL` to PostgreSQL and run `alembic upgrade head`.
   - Implement a `StorageBackend` subclass in `app/services/storage.py` for Backblaze B2 or Supabase Storage if scaling beyond single-server disk.
   - Restrict `CORS_ORIGINS` in `.env` to the exact frontend domain.
