"""Video upload, metadata, streaming, transcript, and on-demand quiz endpoints."""

from pathlib import Path
from typing import Optional
import uuid

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    File,
    Form,
    HTTPException,
    UploadFile,
    status,
)
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.models import Quiz, Transcript, Video
from app.schemas import (
    QuizGenerateRequest,
    QuizStudentOut,
    TranscriptSegment,
    VideoDeleteResponse,
    VideoDetailResponse,
    VideoListItem,
    VideoTranscriptResponse,
    VideoUploadResponse,
    YouTubeImportRequest,
)
from app.services.quiz_generator import format_timestamp_range, generate_quizzes, save_quizzes
from app.services.storage import get_storage
from app.services.video_processor import process_video_pipeline
from app.services.youtube_processor import (
    extract_youtube_id,
    fetch_youtube_title,
    process_youtube_pipeline,
)

router = APIRouter(prefix="/api/videos", tags=["Videos"])

ALLOWED_VIDEO_EXTENSIONS = {".mp4", ".mov", ".mkv", ".avi", ".webm", ".m4v", ".mpeg", ".mpg"}
UPLOAD_CHUNK_SIZE = 1024 * 1024  # 1 MB


def _quiz_to_student_out(q: Quiz) -> QuizStudentOut:
    return QuizStudentOut(
        id=q.id,
        video_id=q.video_id,
        source_start_sec=q.source_start_sec,
        source_end_sec=q.source_end_sec,
        source_timestamp_label=format_timestamp_range(q.source_start_sec, q.source_end_sec),
        category=q.category,
        question_text=q.question_text,
        choices=q.choices_json,
    )


@router.post(
    "/upload",
    response_model=VideoUploadResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
async def upload_video(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(..., description="Video file to upload and process."),
    title: str = Form(..., min_length=1, max_length=255),
    description: Optional[str] = Form(None),
    db: Session = Depends(get_db),
) -> VideoUploadResponse:
    """Upload a video, create a processing record, and kick off the background pipeline."""
    cleaned_title = title.strip()
    if not cleaned_title:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Title cannot be blank or whitespace only.",
        )

    original_name = file.filename or "upload.mp4"
    suffix = Path(original_name).suffix.lower() or ".mp4"
    content_type = (file.content_type or "").lower()

    if suffix not in ALLOWED_VIDEO_EXTENSIONS and not content_type.startswith("video/"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type '{suffix}'. Please upload a valid video file.",
        )

    settings = get_settings()
    max_upload_bytes = settings.max_upload_mb * 1024 * 1024

    storage = get_storage()
    raw_upload_path = storage.tmp_dir / f"raw_{uuid.uuid4().hex}{suffix}"

    total_bytes = 0
    try:
        with raw_upload_path.open("wb") as out_file:
            while True:
                chunk = await file.read(UPLOAD_CHUNK_SIZE)
                if not chunk:
                    break
                total_bytes += len(chunk)
                if total_bytes > max_upload_bytes:
                    raise HTTPException(
                        status_code=status.HTTP_413_CONTENT_TOO_LARGE,
                        detail=f"File exceeds maximum allowed size of {settings.max_upload_mb} MB.",
                    )
                out_file.write(chunk)
    except HTTPException:
        raw_upload_path.unlink(missing_ok=True)
        raise
    except Exception as exc:
        raw_upload_path.unlink(missing_ok=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to save uploaded file: {exc}",
        ) from exc
    finally:
        await file.close()

    if total_bytes == 0:
        raw_upload_path.unlink(missing_ok=True)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty.",
        )

    video = Video(
        title=cleaned_title,
        description=description.strip() if description else None,
        status="processing",
        progress_percent=0,
        progress_stage="queued",
    )
    db.add(video)
    db.commit()
    db.refresh(video)

    background_tasks.add_task(process_video_pipeline, video.id, raw_upload_path)

    return VideoUploadResponse(
        video_id=video.id,
        status=video.status,
        message="Video uploaded. Compression and transcription are running in the background.",
    )


@router.post(
    "/youtube",
    response_model=VideoUploadResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
def import_youtube_video(
    payload: YouTubeImportRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
) -> VideoUploadResponse:
    """Import a YouTube video by URL (embed playback, zero video storage)."""
    try:
        youtube_id = extract_youtube_id(payload.youtube_url)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(exc),
        ) from exc

    cleaned_title = (payload.title or "").strip()
    if not cleaned_title:
        cleaned_title = fetch_youtube_title(youtube_id) or f"YouTube Lesson ({youtube_id})"

    video = Video(
        title=cleaned_title,
        description=payload.description.strip() if payload.description else None,
        source_type="youtube",
        youtube_id=youtube_id,
        status="processing",
        progress_percent=0,
        progress_stage="queued",
    )
    db.add(video)
    db.commit()
    db.refresh(video)

    background_tasks.add_task(process_youtube_pipeline, video.id, youtube_id)

    return VideoUploadResponse(
        video_id=video.id,
        status=video.status,
        message=f"YouTube video ({youtube_id}) queued. Transcript extraction is running in the background.",
    )


@router.get("", response_model=list[VideoListItem])
def list_videos(db: Session = Depends(get_db)) -> list[VideoListItem]:
    """List all videos ordered newest first with status and duration."""
    stmt = select(Video).order_by(Video.created_at.desc(), Video.id.desc())
    videos = db.scalars(stmt).all()
    return [VideoListItem.model_validate(v) for v in videos]


@router.get("/{video_id}", response_model=VideoDetailResponse)
def get_video(video_id: int, db: Session = Depends(get_db)) -> VideoDetailResponse:
    """Return metadata, processing status, and stream URL for a specific video."""
    video = db.get(Video, video_id)
    if not video:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Video {video_id} not found.",
        )

    stream_url = (
        f"/api/videos/{video.id}/stream"
        if video.source_type == "upload" and video.status == "ready" and video.video_path
        else None
    )
    embed_url = (
        f"https://www.youtube.com/embed/{video.youtube_id}"
        if video.source_type == "youtube" and video.youtube_id
        else None
    )
    return VideoDetailResponse(
        id=video.id,
        title=video.title,
        description=video.description,
        source_type=video.source_type,
        youtube_id=video.youtube_id,
        embed_url=embed_url,
        duration_sec=video.duration_sec,
        status=video.status,
        progress_percent=video.progress_percent,
        progress_stage=video.progress_stage,
        error_message=video.error_message,
        stream_url=stream_url,
        created_at=video.created_at,
    )


@router.get("/{video_id}/stream")
def stream_video(video_id: int, db: Session = Depends(get_db)) -> FileResponse:
    """Stream the compressed MP4 with built-in HTTP Range (206 Partial Content) support."""
    video = db.get(Video, video_id)
    if not video:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Video {video_id} not found.",
        )

    if video.status != "ready" or not video.video_path:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Video {video_id} is not ready for streaming (current status: '{video.status}').",
        )

    file_path = get_storage().get_video_path(video.video_path)
    if not file_path.exists() or not file_path.is_file() or file_path.stat().st_size == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Compressed video file is missing or empty.",
        )

    return FileResponse(file_path, media_type="video/mp4")


@router.get("/{video_id}/quizzes", response_model=list[QuizStudentOut])
def list_video_quizzes(
    video_id: int,
    db: Session = Depends(get_db),
) -> list[QuizStudentOut]:
    """Return quizzes for a video ordered by source_start_sec without answers or explanations."""
    video = db.get(Video, video_id)
    if not video:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Video {video_id} not found.",
        )

    stmt = (
        select(Quiz)
        .where(Quiz.video_id == video_id)
        .order_by(Quiz.source_start_sec.asc(), Quiz.id.asc())
    )
    quizzes = db.scalars(stmt).all()
    return [_quiz_to_student_out(q) for q in quizzes]


@router.post("/{video_id}/quizzes/generate", response_model=list[QuizStudentOut])
def generate_video_quizzes_on_demand(
    video_id: int,
    payload: QuizGenerateRequest = QuizGenerateRequest(),
    db: Session = Depends(get_db),
) -> list[QuizStudentOut]:
    """On-demand quiz generator triggered by the frontend 'Generate Quiz' button."""
    if (
        payload.start_sec is not None
        and payload.end_sec is not None
        and payload.end_sec <= payload.start_sec
    ):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="end_sec must be greater than start_sec.",
        )

    video = db.get(Video, video_id)
    if not video:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Video {video_id} not found.",
        )

    transcript = db.scalar(select(Transcript).where(Transcript.video_id == video_id))
    if not transcript or not transcript.segments_json:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Video {video_id} has no transcript ready yet (status: '{video.status}').",
        )

    duration_sec = video.duration_sec or float(transcript.segments_json[-1].get("end", 60.0))
    quiz_dicts = generate_quizzes(
        video_title=video.title,
        duration_sec=duration_sec,
        segments=transcript.segments_json,
        num_questions=payload.num_questions,
        start_sec=payload.start_sec,
        end_sec=payload.end_sec,
    )

    created = save_quizzes(
        db,
        video.id,
        quiz_dicts,
        replace_existing=payload.replace_existing,
    )
    return [_quiz_to_student_out(q) for q in created]


@router.get("/{video_id}/transcript", response_model=VideoTranscriptResponse)
def get_video_transcript(
    video_id: int,
    db: Session = Depends(get_db),
) -> VideoTranscriptResponse:
    """Return the full English transcript and timestamped segments for a video."""
    video = db.get(Video, video_id)
    if not video:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Video {video_id} not found.",
        )

    transcript = db.scalar(select(Transcript).where(Transcript.video_id == video_id))
    if not transcript:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Transcript for video {video_id} is not available yet (status: '{video.status}').",
        )

    segments = [
        TranscriptSegment(
            start=float(seg.get("start", 0.0)),
            end=float(seg.get("end", 0.0)),
            text=str(seg.get("text", "")),
        )
        for seg in (transcript.segments_json or [])
    ]

    return VideoTranscriptResponse(
        video_id=video.id,
        title=video.title,
        full_text=transcript.full_text,
        segments=segments,
    )


@router.delete("/{video_id}", response_model=VideoDeleteResponse)
def delete_video(
    video_id: int,
    db: Session = Depends(get_db),
) -> VideoDeleteResponse:
    """Delete a video record (plus its transcript/quizzes/attempts) and its stored MP4 file."""
    video = db.get(Video, video_id)
    if not video:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Video {video_id} not found.",
        )

    storage_key = video.video_path
    db.delete(video)
    db.commit()

    if storage_key:
        get_storage().delete_video(storage_key)

    return VideoDeleteResponse(
        video_id=video_id,
        deleted=True,
        message=f"Video {video_id} and associated data deleted successfully.",
    )
