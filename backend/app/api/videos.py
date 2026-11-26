from contextlib import contextmanager

from fastapi import APIRouter, BackgroundTasks, HTTPException
from pydantic import BaseModel, Field

from app.core.errors import InvalidVideoError, TranscriptUnavailableError
from app.services import jobs
from app.services.answering import Answer,  Turn ,VideoNotReadyError, answer_question
from app.services.jobs import IndexJob
from app.services.transcript import extract_video_id

router = APIRouter(prefix="/videos", tags=["videos"])


class IndexRequest(BaseModel):
    url: str
    force: bool = False

class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=500)
    history: list[Turn] = Field(default_factory=list, max_length=6)


@contextmanager
def http_errors():
    """Turn our expected errors into HTTP responses."""
    try:
        yield
    except InvalidVideoError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except VideoNotReadyError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except TranscriptUnavailableError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/index", response_model=IndexJob, status_code=202)
def index(request: IndexRequest, background_tasks: BackgroundTasks) -> IndexJob:
    with http_errors():
        video_id = extract_video_id(request.url)
    job, created = jobs.start_index_job(video_id)
    if created:
        background_tasks.add_task(jobs.run_index_job, video_id, request.force)
    return job


@router.get("/{video_id}/status", response_model=IndexJob)
def status(video_id: str) -> IndexJob:
    with http_errors():
        video_id = extract_video_id(video_id)
    job = jobs.get_job(video_id)
    if job is None:
        raise HTTPException(status_code=404, detail="No indexing job for this video.")
    return job


@router.post("/{video_id}/ask", response_model=Answer)
def ask(video_id: str, request: AskRequest) -> Answer:
    with http_errors():
        return answer_question(
            extract_video_id(video_id), request.question, history=request.history
        )