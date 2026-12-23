"""Student quiz progress and attempt history endpoints."""

from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Quiz, QuizAttempt, Video
from app.schemas import QuizAttemptItem, UserProgressResponse

router = APIRouter(prefix="/api/users", tags=["Users"])


@router.get("/{user_id}/progress", response_model=UserProgressResponse)
def get_user_progress(
    user_id: str,
    video_id: Optional[int] = Query(
        None,
        description="Optional video ID filter to inspect progress for a single lesson.",
    ),
    db: Session = Depends(get_db),
) -> UserProgressResponse:
    """Return a student's quiz attempt history, accuracy, and answered quiz IDs."""
    stmt = (
        select(QuizAttempt, Quiz, Video)
        .join(Quiz, QuizAttempt.quiz_id == Quiz.id)
        .join(Video, Quiz.video_id == Video.id)
        .where(QuizAttempt.user_id == user_id.strip())
        .order_by(QuizAttempt.answered_at.desc(), QuizAttempt.id.desc())
    )
    if video_id is not None:
        stmt = stmt.where(Quiz.video_id == video_id)

    rows = db.execute(stmt).all()

    attempts: list[QuizAttemptItem] = []
    correct_count = 0
    answered_ids: list[int] = []
    seen_quiz_ids: set[int] = set()

    for attempt, quiz, video in rows:
        if attempt.is_correct:
            correct_count += 1
        if quiz.id not in seen_quiz_ids:
            seen_quiz_ids.add(quiz.id)
            answered_ids.append(quiz.id)

        attempts.append(
            QuizAttemptItem(
                attempt_id=attempt.id,
                video_id=video.id,
                video_title=video.title,
                quiz_id=quiz.id,
                category=quiz.category,
                trigger_time_sec=quiz.trigger_time_sec,
                selected_answer=attempt.selected_answer,
                correct_answer=quiz.correct_answer,
                is_correct=attempt.is_correct,
                answered_at=attempt.answered_at,
            )
        )

    total = len(attempts)
    accuracy = round((correct_count / total) * 100.0, 2) if total > 0 else 0.0

    return UserProgressResponse(
        user_id=user_id.strip(),
        video_id=video_id,
        total_attempts=total,
        correct_attempts=correct_count,
        accuracy_percent=accuracy,
        answered_quiz_ids=sorted(answered_ids),
        attempts=attempts,
    )
