# Eng hub Backend (FastAPI)

A $0-cost, modular Python + FastAPI backend for **Eng hub**, an English learning web app designed to help KMITL students prepare for the **KMITL English Exit Exam**.

## Features
- **Video Compression (No ZIP / No DB Blobs):** Compresses uploads with FFmpeg to 720p H.264 MP4 (`+faststart`) and stores files behind an abstracted `StorageBackend` (`app/services/storage.py`) ready to swap from local disk to Backblaze B2 / Supabase Storage.
- **Timestamped Speech-to-Text:** Uses `faster-whisper` locally (auto-detects CUDA or CPU) with an optional `STT_PROVIDER=groq` fallback.
- **KMITL Exit Exam Quiz Generation:** Uses the official `google-genai` SDK with Pydantic Structured Output to generate Grammar, Vocabulary, and Listening Comprehension checkpoint questions (~every 3–5 minutes + 1 end-of-video summary).
- **SQLite Default, PostgreSQL Ready:** SQLAlchemy 2.0 ORM driven by `DATABASE_URL`.
- **Smooth Video Seeking:** `GET /api/videos/{video_id}/stream` supports HTTP `Range` (`206 Partial Content`).

---

## Project Structure

```text
eng-hub/
├── app/
│   ├── main.py                  # FastAPI app, CORS, lifespan startup
│   ├── config.py                # Pydantic Settings (.env loader)
│   ├── database.py              # SQLAlchemy 2.0 engine & sessions
│   ├── models.py                # Video, Transcript, Quiz, QuizAttempt models
│   ├── schemas.py               # API & Gemini structured-output schemas
│   ├── routers/
│   │   ├── videos.py            # Upload, list, detail, Range stream, quizzes
│   │   └── quizzes.py           # Submit & grade quiz answers
│   └── services/
│       ├── storage.py           # LocalStorageBackend (swappable to B2/Supabase)
│       ├── video_processor.py   # FFmpeg compression, MP3 extraction, pipeline
│       ├── transcriber.py       # faster-whisper (local) & Groq Whisper API
│       └── quiz_generator.py    # google-genai structured quiz generation
├── requirements.txt
├── .env
├── .env.example
├── .gitignore
└── README.md
```

---

## Prerequisites

1. **Python 3.10+**
2. **FFmpeg & FFprobe** on your system `PATH`

### Verify FFmpeg Installation
```bash
ffmpeg -version
ffprobe -version
```

If FFmpeg is not installed yet:
- **Windows (winget):**
  ```powershell
  winget install Gyan.FFmpeg
  ```
  *(Restart your terminal after installing so `PATH` refreshes.)*
- **Ubuntu / Debian:**
  ```bash
  sudo apt update && sudo apt install -y ffmpeg
  ```
- **macOS (Homebrew):**
  ```bash
  brew install ffmpeg
  ```

---

## Setup & Installation

### Windows (PowerShell)
```powershell
cd eng-hub
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### Linux / macOS
```bash
cd eng-hub
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

> **Note:** You can also use `uv` (`uv venv && uv pip install -r requirements.txt`) for faster installation.

### Environment Variables
Copy `.env.example` to `.env` (already created for local development) and verify your values:
- `GEMINI_API_KEY`: Your Google Gemini API key
- `GEMINI_MODEL`: Default `gemini-3.8-flash`
- `STT_PROVIDER`: `local` (default, uses `faster-whisper`) or `groq` (requires `GROQ_API_KEY`)
- `WHISPER_MODEL`: Default `base` (`tiny`, `base`, `small`, `medium`, `large-v3`)
- `DATABASE_URL`: Default `sqlite:///./eng_hub.db` (switch to `postgresql+psycopg://user:pass@host:5432/eng_hub` when moving to PostgreSQL)

---

## Database Migrations (Alembic)

Alembic is pre-configured to read `DATABASE_URL` from `.env` (supports both SQLite and PostgreSQL):

```bash
# Apply all migrations (run this on a fresh PostgreSQL database)
alembic upgrade head

# Create a new migration after editing app/models.py
alembic revision --autogenerate -m "describe change"
```

---

## Running the Server

```bash
uvicorn app.main:app --reload
```

The API will be available at:
- Base URL: `http://127.0.0.1:8000`
- Interactive Swagger UI: `http://127.0.0.1:8000/docs`
- Health Check: `http://127.0.0.1:8000/health`

---

## Testing via Swagger UI (`/docs`)

1. Open `http://127.0.0.1:8000/docs` in your browser.
2. **Upload a video:**
   - Expand `POST /api/videos/upload` -> **Try it out**.
   - Enter a `title` (e.g., `"Academic Listening: Campus Announcements"`), optional `description`, and attach a short `.mp4` video.
   - Click **Execute** -> returns `202 Accepted` with `video_id` and `status: "processing"`.
3. **Check processing status:**
   - Call `GET /api/videos/{video_id}` until `status` becomes `"ready"` (it will also include `stream_url`).
4. **Stream the compressed video:**
   - Open `http://127.0.0.1:8000/api/videos/{video_id}/stream` in a browser or `<video>` tag to verify smooth seeking (`206 Partial Content`).
5. **Fetch student quizzes (answers hidden):**
   - Call `GET /api/videos/{video_id}/quizzes` -> returns questions ordered by `trigger_time_sec` without `correct_answer` or `explanation`.
6. **Submit an answer:**
   - Call `POST /api/quizzes/{quiz_id}/submit` with:
     ```json
     {
       "user_id": "65010001",
       "selected_answer": "B"
     }
     ```
   - Returns `is_correct`, `correct_answer`, and `explanation`.
