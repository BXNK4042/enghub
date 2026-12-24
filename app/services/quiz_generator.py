"""Gemini LLM quiz generator styled after the KMITL English Exit Exam."""

import logging
import time
from typing import Any, Optional

from google import genai
from google.genai import errors as genai_errors
from google.genai import types

from app.config import get_settings
from app.schemas import GeneratedQuizSet

logger = logging.getLogger(__name__)


def format_timestamp(seconds: float) -> str:
    """Format seconds as MM:SS (or H:MM:SS for videos >= 1 hour)."""
    total = max(0, int(round(seconds)))
    hours, rem = divmod(total, 3600)
    minutes, secs = divmod(rem, 60)
    if hours > 0:
        return f"{hours}:{minutes:02d}:{secs:02d}"
    return f"{minutes:02d}:{secs:02d}"


def format_timestamp_range(start_sec: int, end_sec: int) -> str:
    """Format a clickable clip range label like '02:15 - 02:45'."""
    s = max(0, int(start_sec))
    e = max(s, int(end_sec))
    if e == s:
        return format_timestamp(s)
    return f"{format_timestamp(s)} - {format_timestamp(e)}"


def _build_transcript_prompt_block(segments: list[dict[str, Any]]) -> str:
    lines: list[str] = []
    for seg in segments:
        start = float(seg.get("start", 0.0))
        end = float(seg.get("end", start))
        text = str(seg.get("text", "")).strip()
        if not text:
            continue
        lines.append(
            f"[{format_timestamp(start)} - {format_timestamp(end)}] "
            f"(start_sec={int(round(start))}, end_sec={int(round(end))}) {text}"
        )
    return "\n".join(lines)


def _filter_segments_by_range(
    segments: list[dict[str, Any]],
    start_sec: Optional[int],
    end_sec: Optional[int],
) -> list[dict[str, Any]]:
    if start_sec is None and end_sec is None:
        return segments

    lo = float(start_sec) if start_sec is not None else 0.0
    hi = float(end_sec) if end_sec is not None else float("inf")
    filtered = [
        seg
        for seg in segments
        if float(seg.get("end", seg.get("start", 0.0))) >= lo
        and float(seg.get("start", 0.0)) <= hi
    ]
    return filtered or segments


def generate_quizzes(
    video_title: str,
    duration_sec: float,
    segments: list[dict[str, Any]],
    num_questions: int = 5,
    start_sec: Optional[int] = None,
    end_sec: Optional[int] = None,
) -> list[dict[str, Any]]:
    """Generate on-demand KMITL English Exit Exam quizzes with clickable source clip timestamps."""
    settings = get_settings()
    if not settings.gemini_api_key:
        raise ValueError("GEMINI_API_KEY is not configured in .env.")

    if not segments:
        logger.warning("Transcript has no segments; skipping quiz generation.")
        return []

    target_segments = _filter_segments_by_range(segments, start_sec, end_sec)
    total_count = max(1, min(20, int(num_questions)))
    transcript_block = _build_transcript_prompt_block(target_segments)
    max_sec = max(1, int(round(duration_sec)))

    range_instruction = ""
    if start_sec is not None or end_sec is not None:
        lo_label = format_timestamp(start_sec or 0)
        hi_label = format_timestamp(end_sec if end_sec is not None else max_sec)
        range_instruction = f"Focus ONLY on the video clip range from {lo_label} to {hi_label}."

    prompt = f"""You are an expert English instructor preparing university students at KMITL
(King Mongkut's Institute of Technology Ladkrabang) for the KMITL English Exit Exam.

Analyze the following timestamped transcript from the English lesson video titled "{video_title}"
(total duration: {max_sec} seconds / {format_timestamp(duration_sec)}).
{range_instruction}

Your task:
Generate exactly {total_count} multiple-choice questions to test whether the student truly understood
the video content, English grammar, and academic vocabulary taught in this video.

Requirements for EVERY question:
1. Style & Difficulty: Match the KMITL English Exit Exam (university-level academic & practical English).
   Balance categories across "Comprehension", "Vocabulary", and "Grammar".
2. Exact Source Clip Timestamps (for Rewatch Button):
   - Set `source_start_sec` to the exact integer `start_sec` where the relevant explanation begins in the transcript.
   - Set `source_end_sec` to the integer `end_sec` where that explanation finishes (`source_end_sec >= source_start_sec`, within 0..{max_sec}).
   - Students will click this timestamp button to jump back and rewatch that exact part of the video.
3. Choices: Provide 4 plausible, distinct options labeled A, B, C, and D with exactly one correct answer.
4. Explanation: Provide a clear, concise explanation of why the correct choice is right (and briefly why distractors are wrong when helpful).
5. Ordering: Return the quizzes sorted in ascending order of `source_start_sec`.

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
        src_start = max(0, min(int(item.source_start_sec), max_sec))
        src_end = max(src_start, min(int(item.source_end_sec), max_sec))
        quizzes.append(
            {
                "trigger_time_sec": src_start,
                "source_start_sec": src_start,
                "source_end_sec": src_end,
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

    quizzes.sort(key=lambda q: (q["source_start_sec"], q["source_end_sec"]))
    return quizzes
