"""Quiz submission and grading endpoints."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Quiz, QuizAttempt
from app.schemas import QuizSubmitRequest, QuizSubmitResponse
from app.services.quiz_generator import format_timestamp_range

router = APIRouter(prefix="/api/quizzes", tags=["Quizzes"])


@router.post("/{quiz_id}/submit", response_model=QuizSubmitResponse)
def submit_quiz_answer(
    quiz_id: int,
    payload: QuizSubmitRequest,
    db: Session = Depends(get_db),
) -> QuizSubmitResponse:
    """Grade a student's answer, record the attempt, and reveal the correct answer + explanation."""
    quiz = db.get(Quiz, quiz_id)
    if not quiz:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Quiz {quiz_id} not found.",
        )

    is_correct = payload.selected_answer == quiz.correct_answer

    attempt = QuizAttempt(
        user_id=str(payload.user_id),
        quiz_id=quiz.id,
        selected_answer=payload.selected_answer,
        is_correct=is_correct,
    )
    db.add(attempt)
    db.commit()
    db.refresh(attempt)

    return QuizSubmitResponse(
        attempt_id=attempt.id,
        quiz_id=quiz.id,
        user_id=attempt.user_id,
        selected_answer=attempt.selected_answer,
        is_correct=attempt.is_correct,
        correct_answer=quiz.correct_answer,
        explanation=quiz.explanation,
        source_start_sec=quiz.source_start_sec,
        source_end_sec=quiz.source_end_sec,
        source_timestamp_label=format_timestamp_range(quiz.source_start_sec, quiz.source_end_sec),
        answered_at=attempt.answered_at,
    )
