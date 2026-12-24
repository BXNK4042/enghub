"""Pydantic v2 request, response, and LLM structured-output schemas."""

from datetime import datetime
from typing import Literal, Optional, Union

from pydantic import BaseModel, ConfigDict, Field, field_validator

QuizCategory = Literal["Grammar", "Vocabulary", "Comprehension"]
AnswerChoice = Literal["A", "B", "C", "D"]


# ---------------------------------------------------------------------------
# Video Schemas
# ---------------------------------------------------------------------------


class VideoUploadResponse(BaseModel):
    video_id: int
    status: str
    message: str


class YouTubeImportRequest(BaseModel):
    youtube_url: str = Field(..., min_length=5, description="YouTube video URL or 11-char video ID.")
    title: Optional[str] = Field(None, max_length=255, description="Optional custom title (auto-fetched if omitted).")
    description: Optional[str] = Field(None, description="Optional lesson description.")
    auto_generate_quizzes: bool = Field(
        False,
        description="If false (default), only fetch transcript so the frontend 'Generate Quiz' button creates quizzes on demand.",
    )


class VideoListItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: Optional[str] = None
    source_type: str = "upload"
    youtube_id: Optional[str] = None
    duration_sec: Optional[float] = None
    status: str
    progress_percent: int = 0
    progress_stage: Optional[str] = None
    created_at: datetime


class VideoDetailResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: Optional[str] = None
    source_type: str = "upload"
    youtube_id: Optional[str] = None
    embed_url: Optional[str] = None
    duration_sec: Optional[float] = None
    status: str
    progress_percent: int = 0
    progress_stage: Optional[str] = None
    error_message: Optional[str] = None
    stream_url: Optional[str] = None
    created_at: datetime


# ---------------------------------------------------------------------------
# Quiz Schemas (Public / Student-facing)
# ---------------------------------------------------------------------------


class QuizGenerateRequest(BaseModel):
    num_questions: int = Field(
        5,
        ge=1,
        le=20,
        description="Number of comprehension/grammar/vocabulary questions to generate (1-20).",
    )
    start_sec: Optional[int] = Field(
        None,
        ge=0,
        description="Optional start timestamp (seconds) to focus questions on a specific clip range.",
    )
    end_sec: Optional[int] = Field(
        None,
        ge=1,
        description="Optional end timestamp (seconds) to focus questions on a specific clip range.",
    )
    replace_existing: bool = Field(
        True,
        description="If true, replace previous quizzes for this video; if false, append new questions.",
    )


class QuizStudentOut(BaseModel):
    """Quiz payload returned to students (intentionally omits correct_answer & explanation)."""

    id: int
    video_id: int
    trigger_time_sec: int
    source_start_sec: int
    source_end_sec: int
    source_timestamp_label: str
    category: QuizCategory
    question_text: str
    choices: dict[str, str]


class QuizSubmitRequest(BaseModel):
    user_id: Union[str, int] = Field(..., description="Student identifier (string or integer).")
    selected_answer: AnswerChoice = Field(..., description="Selected choice: A, B, C, or D.")

    @field_validator("user_id", mode="before")
    @classmethod
    def _coerce_user_id(cls, value: Union[str, int]) -> str:
        text = str(value).strip()
        if not text:
            raise ValueError("user_id cannot be empty.")
        return text

    @field_validator("selected_answer", mode="before")
    @classmethod
    def _normalize_choice(cls, value: str) -> str:
        if isinstance(value, str):
            return value.strip().upper()
        return value


class QuizSubmitResponse(BaseModel):
    attempt_id: int
    quiz_id: int
    user_id: str
    selected_answer: AnswerChoice
    is_correct: bool
    correct_answer: AnswerChoice
    explanation: str
    source_start_sec: int
    source_end_sec: int
    source_timestamp_label: str
    answered_at: datetime


# ---------------------------------------------------------------------------
# Transcript, Deletion & Student Progress Schemas
# ---------------------------------------------------------------------------


class TranscriptSegment(BaseModel):
    start: float
    end: float
    text: str


class VideoTranscriptResponse(BaseModel):
    video_id: int
    title: str
    full_text: str
    segments: list[TranscriptSegment]


class VideoDeleteResponse(BaseModel):
    video_id: int
    deleted: bool
    message: str


class QuizAttemptItem(BaseModel):
    attempt_id: int
    video_id: int
    video_title: str
    quiz_id: int
    category: QuizCategory
    trigger_time_sec: int
    selected_answer: AnswerChoice
    correct_answer: AnswerChoice
    is_correct: bool
    answered_at: datetime


class UserProgressResponse(BaseModel):
    user_id: str
    video_id: Optional[int] = None
    total_attempts: int
    correct_attempts: int
    accuracy_percent: float
    answered_quiz_ids: list[int]
    attempts: list[QuizAttemptItem]


# ---------------------------------------------------------------------------
# Gemini Structured Output Schemas
# ---------------------------------------------------------------------------


class GeneratedChoices(BaseModel):
    A: str = Field(..., description="Option A text")
    B: str = Field(..., description="Option B text")
    C: str = Field(..., description="Option C text")
    D: str = Field(..., description="Option D text")


class GeneratedQuizItem(BaseModel):
    source_start_sec: int = Field(
        ...,
        ge=0,
        description="Start timestamp in seconds where this concept begins in the video (so students can jump back to rewatch).",
    )
    source_end_sec: int = Field(
        ...,
        ge=0,
        description="End timestamp in seconds where this concept finishes in the video.",
    )
    category: QuizCategory = Field(
        ...,
        description="Question category: Grammar, Vocabulary, or Comprehension.",
    )
    question_text: str = Field(..., min_length=5, description="The multiple-choice question prompt.")
    choices: GeneratedChoices = Field(..., description="Four answer choices labeled A, B, C, and D.")
    correct_answer: AnswerChoice = Field(..., description="The single correct option: A, B, C, or D.")
    explanation: str = Field(
        ...,
        min_length=5,
        description="Clear, educational explanation of why the answer is correct.",
    )


class GeneratedQuizSet(BaseModel):
    quizzes: list[GeneratedQuizItem] = Field(
        ...,
        description="Ordered list of mid-video checkpoint questions and an end-of-video summary question.",
    )
