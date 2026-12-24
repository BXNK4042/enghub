"""Gemini LLM quiz generator styled after the KMITL English Exit Exam."""

import logging
import time
from typing import Any

from google import genai
from google.genai import errors as genai_errors
from google.genai import types

from app.config import get_settings
from app.schemas import GeneratedQuizSet

logger = logging.getLogger(__name__)


def _format_timestamp(seconds: float) -> str:
    total = max(0, int(round(seconds)))
    minutes, secs = divmod(total, 60)
    return f"{minutes:02d}:{secs:02d}"


def _build_transcript_prompt_block(segments: list[dict[str, Any]]) -> str:
    lines: list[str] = []
    for seg in segments:
        start = float(seg.get("start", 0.0))
        end = float(seg.get("end", start))
        text = str(seg.get("text", "")).strip()
        if not text:
            continue
        lines.append(
            f"[{_format_timestamp(start)} - {_format_timestamp(end)}] "
            f"(end_sec={int(round(end))}) {text}"
        )
    return "\n".join(lines)


def _compute_question_targets(duration_sec: float) -> tuple[int, int]:
    """Return `(mid_video_count, total_count)` targeting 1 question per ~3-5 min + 1 end summary (capped for long videos)."""
    if duration_sec < 60:
        return 0, 1
    if duration_sec < 180:
        return 1, 2
    mid_count = min(15, max(1, round(duration_sec / 240.0)))  # ~1 every 4 min, max 15 mid + 1 summary
    return mid_count, mid_count + 1


def generate_quizzes(
    video_title: str,
    duration_sec: float,
    segments: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Generate structured KMITL English Exit Exam checkpoint quizzes via Gemini."""
    settings = get_settings()
    if not settings.gemini_api_key:
        raise ValueError("GEMINI_API_KEY is not configured in .env.")

    if not segments:
        logger.warning("Transcript has no segments; skipping quiz generation.")
        return []

    mid_count, total_count = _compute_question_targets(duration_sec)
    transcript_block = _build_transcript_prompt_block(segments)
    max_sec = max(1, int(round(duration_sec)))

    prompt = f"""You are an expert English instructor preparing university students at KMITL
(King Mongkut's Institute of Technology Ladkrabang) for the KMITL English Exit Exam.

Analyze the following timestamped transcript from the English lesson video titled "{video_title}"
(total duration: {max_sec} seconds / {_format_timestamp(duration_sec)}).

Your task:
Generate exactly {total_count} multiple-choice questions ({mid_count} mid-video checkpoint question(s)
spaced roughly every 3 to 5 minutes across the lesson, plus 1 comprehensive summary question near the end of the video).

Requirements for EVERY question:
1. Style & Difficulty: Match the KMITL English Exit Exam (university-level academic & practical English).
   Balance categories across "Grammar", "Vocabulary", and "Comprehension" where appropriate.
2. Timestamp Alignment: Set `trigger_time_sec` to an integer timestamp (in seconds, between 1 and {max_sec})
   aligned closely to the `end_sec` of the transcript segment where the concept is taught.
   The final summary question should trigger near the end of the video (within the last 10% of duration).
3. Choices: Provide 4 plausible, distinct options labeled A, B, C, and D with exactly one correct answer.
4. Explanation: Provide a clear, concise explanation of why the correct choice is right (and briefly why distractors are wrong when helpful).
5. Ordering: Return the quizzes sorted in ascending order of `trigger_time_sec`.

Timestamped Transcript:
{transcript_block}
"""

    client = genai.Client(
        api_key=settings.gemini_api_key,
        http_options=types.HttpOptions(
            timeout=30000,
            retry_options=types.HttpRetryOptions(attempts=1),
        ),
    )

    fallback_models = [
        "gemini-3.6-flash",
        "gemini-3.5-flash-lite",
        "gemini-3.7-flash",
        "gemini-3.5-flash",
    ]
    candidate_models: list[str] = [settings.gemini_model]
    for fallback in fallback_models:
        if fallback not in candidate_models:
            candidate_models.append(fallback)

    response = None
    last_exc: Exception | None = None

    for model_name in candidate_models:
        logger.info(
            "Requesting %d KMITL Exit Exam quiz questions from Gemini (%s)...",
            total_count,
            model_name,
        )
        max_attempts = 2
        for attempt in range(max_attempts):
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json",
                        response_schema=GeneratedQuizSet,
                        temperature=0.4,
                    ),
                )
                break
            except genai_errors.APIError as exc:
                last_exc = exc
                # Fail fast to next fallback model on quota (429), deprecated (404), or timeout (504)
                if exc.code in (404, 429, 504):
                    logger.warning(
                        "Gemini model '%s' returned %s; switching immediately to next fallback model...",
                        model_name,
                        exc.code,
                    )
                    break
                if exc.code in (500, 502, 503):
                    if attempt + 1 < max_attempts:
                        logger.warning(
                            "Gemini model '%s' returned %s; retrying once in 2s...",
                            model_name,
                            exc.code,
                        )
                        time.sleep(2)
                        continue
                    logger.warning(
                        "Gemini model '%s' remained unavailable (%s); trying next fallback model...",
                        model_name,
                        exc.code,
                    )
                    break
                raise
        if response is not None:
            break

    if response is None:
        raise last_exc or RuntimeError("Gemini quiz generation failed without a response.")

    parsed: GeneratedQuizSet
    if isinstance(response.parsed, GeneratedQuizSet):
        parsed = response.parsed
    elif response.text:
        parsed = GeneratedQuizSet.model_validate_json(response.text)
    else:
        raise RuntimeError("Gemini returned an empty response for quiz generation.")

    quizzes: list[dict[str, Any]] = []
    for item in parsed.quizzes:
        clamped_time = max(0, min(int(item.trigger_time_sec), max_sec))
        quizzes.append(
            {
                "trigger_time_sec": clamped_time,
                "category": item.category,
                "question_text": item.question_text.strip(),
                "choices_json": {
                    "A": item.choices.A.strip(),
                    "B": item.choices.B.strip(),
                    "C": item.choices.C.strip(),
                    "D": item.choices.D.strip(),
                },
                "correct_answer": item.correct_answer,
                "explanation": item.explanation.strip(),
            }
        )

    quizzes.sort(key=lambda q: q["trigger_time_sec"])
    return quizzes
