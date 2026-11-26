from contextlib import contextmanager

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.core.errors import InvalidVideoError, TranscriptUnavailableError
from app.services.answering import Answer, VideoNotReadyError, answer_question
from app.services.indexing import IndexResult, index_video
from app.services.transcript import extract_video_id

router = APIRouter(prefix="/videos", tags=["videos"])


class IndexRequest(BaseModel):
    url: str
    force: bool = False


class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=500)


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


@router.post("/index", response_model=IndexResult)
def index(request: IndexRequest) -> IndexResult:
    with http_errors():
        return index_video(extract_video_id(request.url), force=request.force)


@router.post("/{video_id}/ask", response_model=Answer)
def ask(video_id: str, request: AskRequest) -> Answer:
    with http_errors():
        return answer_question(extract_video_id(video_id), request.question)