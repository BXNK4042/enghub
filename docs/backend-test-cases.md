# EngHub Backend — Test Cases

**Test Plan:** [backend-test-plan.md](./backend-test-plan.md)  
**Branch:** `feat/backend`

---

## 1. Health & Startup Recovery

| ID | Priority | Case | Steps / Input | Expected Result |
| --- | --- | --- | --- | --- |
| TC-HLTH-01 | P0 | Health check responds | `GET /health` | `200 OK`, `{"status": "ok", "service": "Eng hub API"}`. |
| TC-HLTH-02 | P1 | Interrupted jobs recovered on boot | Insert a `Video` row with `status="processing"` and a stale file in `storage/tmp/`; trigger FastAPI `lifespan` startup | Row updated to `status="failed"`, `progress_stage="failed"`, non-empty `error_message`; stale temp file deleted. |

---

## 2. Video Upload & Processing (`POST /api/videos/upload`)

| ID | Priority | Case | Steps / Input | Expected Result |
| --- | --- | --- | --- | --- |
| TC-UPL-01 | P1 | Valid MP4 upload queues job | `POST /api/videos/upload` with valid `.mp4` file and `title="Lesson 1"` | `202 Accepted`, returns `video_id`, `status="processing"`; background `process_video_pipeline` runs and sets `status="ready"`, `progress_percent=100`, `video_path` set, `Transcript` row created, temp files deleted. |
| TC-UPL-02 | P2 | Blank / whitespace title rejected | `POST /api/videos/upload` with `title="   "` | `422 Unprocessable Content`, no DB row or temp file left behind. |
| TC-UPL-03 | P2 | Unsupported file type rejected | `POST /api/videos/upload` with `notes.txt` (`text/plain`) | `400 Bad Request`, error mentions unsupported file type. |
| TC-UPL-04 | P2 | Empty file rejected | `POST /api/videos/upload` with 0-byte `.mp4` | `400 Bad Request` (`"Uploaded file is empty."`), temp file deleted. |
| TC-UPL-05 | P2 | Oversize upload rejected | Set `max_upload_mb=1`, upload >1 MB `.mp4` | `413 Content Too Large`, partial temp file deleted. |
| TC-UPL-06 | P1 | Local STT skips MP3 extraction | Run `process_video_pipeline` with `stt_provider="local"` (mocked `compress_video`, `extract_audio`, `transcribe_audio`) | `extract_audio` is **not** called; `transcribe_audio` receives the compressed `.mp4` directly. |
| TC-UPL-07 | P1 | Groq STT extracts MP3 first | Run `process_video_pipeline` with `stt_provider="groq"` | `extract_audio` **is** called once; `transcribe_audio` receives the `.mp3` path; temp `.mp3` deleted in `finally`. |
| TC-UPL-08 | P1 | Pipeline failure rolls back & cleans up | Raise an error inside `transcribe_audio` during `process_video_pipeline` | `Video` row marked `status="failed"`, `progress_stage="failed"`, `error_message` populated; no `Transcript` row created; all temp files unlinked. |

---

## 3. YouTube Import (`POST /api/videos/youtube`)

| ID | Priority | Case | Steps / Input | Expected Result |
| --- | --- | --- | --- | --- |
| TC-YT-01 | P1 | Valid watch URL / `youtu.be` / raw ID | `POST /api/videos/youtube` with `https://youtu.be/dQw4w9WgXcQ` and custom `title` | `202 Accepted`, `source_type="youtube"`, `youtube_id="dQw4w9WgXcQ"`, `status="processing"`. |
| TC-YT-02 | P2 | Invalid YouTube URL rejected | `POST /api/videos/youtube` with `{"youtube_url": "https://example.com/nope"}` | `422 Unprocessable Content`, invalid YouTube URL detail. |
| TC-YT-03 | P1 | Omitted title falls back to oEmbed / default | Omit `title`; mock oEmbed returning `"Intro to English"` (and test oEmbed failure) | Uses oEmbed title when available, otherwise `"YouTube Lesson (<id>)"`. |
| TC-YT-04 | P1 | Captions available path | Mock `_fetch_youtube_captions` returning segments | `Transcript` saved, `status="ready"`, `progress_percent=100`, `_download_youtube_audio` not called. |
| TC-YT-05 | P1 | Captions unavailable → yt-dlp + Whisper fallback | Mock `_fetch_youtube_captions` raising error; mock `_download_youtube_audio` + `transcribe_audio` | Downloads audio, transcribes with Whisper, saves `Transcript`, marks `status="ready"`, deletes downloaded audio temp file. |

---

## 4. Video Listing, Detail, Streaming & Deletion

| ID | Priority | Case | Steps / Input | Expected Result |
| --- | --- | --- | --- | --- |
| TC-VID-01 | P1 | List videos newest first | Create 2 videos; `GET /api/videos` | `200 OK`, newest video first, matches `VideoListItem` schema. |
| TC-VID-02 | P1 | Video detail URLs by source type | `GET /api/videos/{id}` for ready upload vs YouTube video | Upload returns `stream_url="/api/videos/{id}/stream"` and `embed_url=None`; YouTube returns `embed_url="https://www.youtube.com/embed/{yt_id}"` and `stream_url=None`. |
| TC-VID-03 | P2 | Nonexistent video detail | `GET /api/videos/999999` | `404 Not Found`. |
| TC-VID-04 | P0 | Full video stream | `GET /api/videos/{id}/stream` for ready upload | `200 OK`, `Content-Type: video/mp4`, `Accept-Ranges: bytes`, full file body returned. |
| TC-VID-05 | P0 | Partial Range stream (seeking) | `GET /api/videos/{id}/stream` with header `Range: bytes=0-1023` | `206 Partial Content`, `Content-Range: bytes 0-1023/<size>`, `Content-Length: 1024`. |
| TC-VID-06 | P1 | Stream while video not ready | `GET /api/videos/{id}/stream` for `status="processing"` | `409 Conflict`. |
| TC-VID-07 | P1 | Stream when file missing on disk | Delete MP4 file from `storage/videos/`, call `GET /api/videos/{id}/stream` | `404 Not Found`. |
| TC-VID-08 | P1 | Delete video cascades DB & file | `DELETE /api/videos/{id}` on ready video with transcript, quizzes, attempts | `200 OK`, `deleted=True`; `Video`, `Transcript`, `Quiz`, `QuizAttempt` rows removed; stored MP4 unlinked. |

---

## 5. Transcripts (`GET /api/videos/{id}/transcript`)

| ID | Priority | Case | Steps / Input | Expected Result |
| --- | --- | --- | --- | --- |
| TC-TRN-01 | P0 | Fetch ready transcript | `GET /api/videos/{id}/transcript` | `200 OK`, returns `video_id`, `title`, `full_text`, and ordered `segments` (`start`, `end`, `text`). |
| TC-TRN-02 | P2 | Transcript not ready / missing | `GET /api/videos/{id}/transcript` before transcription finishes (or invalid `id`) | `404 Not Found`. |

---

## 6. On-Demand Quiz Generation & Listing

| ID | Priority | Case | Steps / Input | Expected Result |
| --- | --- | --- | --- | --- |
| TC-QZ-01 | P0 | Generate quizzes on demand | `POST /api/videos/{id}/quizzes/generate` with `{}` (mocked Gemini) | `200 OK`, persists quizzes with `source_start_sec`/`source_end_sec`, returns `QuizStudentOut[]` ordered by `source_start_sec` **without** `correct_answer` or `explanation`. |
| TC-QZ-02 | P1 | Generate with clip range & count | `POST /api/videos/{id}/quizzes/generate` with `{"num_questions": 3, "start_sec": 30, "end_sec": 120}` | Only overlapping transcript segments sent to Gemini; timestamps clamped within `0..duration_sec`. |
| TC-QZ-03 | P2 | Invalid range rejected | `POST /api/videos/{id}/quizzes/generate` with `{"start_sec": 60, "end_sec": 60}` | `422 Unprocessable Content` (`"end_sec must be greater than start_sec."`). |
| TC-QZ-04 | P1 | Generate without transcript rejected | `POST /api/videos/{id}/quizzes/generate` on `status="processing"` video | `409 Conflict`. |
| TC-QZ-05 | P1 | `replace_existing` true vs false | Generate twice: first `replace_existing=true`, then `replace_existing=false` | `true` deletes prior quizzes before saving new ones; `false` appends new quizzes to existing ones. |
| TC-QZ-06 | P0 | List quizzes hides answers | `GET /api/videos/{id}/quizzes` | `200 OK`, ordered by `source_start_sec`, response JSON contains `source_timestamp_label` and **no** `correct_answer` or `explanation` keys. |
| TC-QZ-07 | P1 | Fallback Gemini model used on APIError | Configure `gemini_fallback_model`, mock primary model raising `APIError` | Automatically retries once on `gemini_fallback_model` and returns generated quizzes. |

---

## 7. Quiz Submission & Student Progress

| ID | Priority | Case | Steps / Input | Expected Result |
| --- | --- | --- | --- | --- |
| TC-SUB-01 | P0 | Submit correct answer | `POST /api/quizzes/{id}/submit` with `{"user_id": "stu1", "selected_answer": "b"}` (correct is `"B"`) | `200 OK`, normalizes `"b"` → `"B"`, `is_correct=True`, reveals `correct_answer`, `explanation`, and `source_timestamp_label`; `QuizAttempt` saved. |
| TC-SUB-02 | P0 | Submit wrong answer | `POST /api/quizzes/{id}/submit` with wrong choice | `200 OK`, `is_correct=False`, reveals `correct_answer` and `explanation`. |
| TC-SUB-03 | P2 | Integer `user_id` coerced; empty rejected | Submit `user_id: 66010001` (valid) and `user_id: "   "` (invalid) | Integer coerced to `"66010001"` (`200 OK`); blank string returns `422 Unprocessable Content`. |
| TC-SUB-04 | P2 | Nonexistent quiz submission | `POST /api/quizzes/999999/submit` | `404 Not Found`. |
| TC-SUB-05 | P1 | Student progress summary & filter | Submit 2 attempts (1 correct, 1 wrong) across 2 videos; `GET /api/users/stu1/progress` and `?video_id=<v1>` | Returns accurate `total_attempts`, `correct_attempts`, `accuracy_percent=50.0`, sorted unique `answered_quiz_ids`, `source_start_sec` on each item, and filters cleanly by `video_id`. |

---

## 8. Database Migrations & Storage Security

| ID | Priority | Case | Steps / Input | Expected Result |
| --- | --- | --- | --- | --- |
| TC-DB-01 | P0 | Clean upgrade to head | Run `.venv/bin/alembic upgrade head` on empty DB | Reaches `4f8b2e19c3d0`; `quizzes` has indexed `source_start_sec` and no `trigger_time_sec` column. |
| TC-DB-02 | P1 | Downgrade & re-upgrade `4f8b2e19c3d0` | Run `alembic downgrade -1` then `alembic upgrade head` | Restores `trigger_time_sec` populated from `source_start_sec` on downgrade, cleanly drops it again on upgrade. |
| TC-DB-03 | P2 | Storage path traversal blocked | Call `LocalStorage.get_video_path("../../etc/passwd")` | Raises `ValueError("Invalid storage key.")`. |
