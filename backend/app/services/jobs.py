import logging
import threading
from typing import Literal

from pydantic import BaseModel

from app.core.errors import VidMentorError
from app.services.indexing import IndexResult, index_video

logger = logging.getLogger(__name__)


class IndexJob(BaseModel):
    video_id: str
    state: Literal["running", "done", "failed"]
    result: IndexResult | None = None
    error: str | None = None


_jobs: dict[str, IndexJob] = {}
_lock = threading.Lock()


def start_index_job(video_id: str) -> tuple[IndexJob, bool]:
    """Register a job. Returns (job, created); created is False if one is already running."""
    with _lock:
        existing = _jobs.get(video_id)
        if existing is not None and existing.state == "running":
            return existing.model_copy(), False
        job = IndexJob(video_id=video_id, state="running")
        _jobs[video_id] = job
        return job.model_copy(), True


def run_index_job(video_id: str, force: bool = False) -> None:
    """Do the indexing and record the outcome. Never raises."""
    try:
        result = index_video(video_id, force=force)
        outcome = IndexJob(video_id=video_id, state="done", result=result)
    except VidMentorError as exc:
        outcome = IndexJob(video_id=video_id, state="failed", error=str(exc))
    except Exception:
        logger.exception("Indexing %s crashed", video_id)
        outcome = IndexJob(
            video_id=video_id, state="failed", error="Unexpected error while indexing."
        )
    with _lock:
        _jobs[video_id] = outcome


def get_job(video_id: str) -> IndexJob | None:
    with _lock:
        job = _jobs.get(video_id)
        return job.model_copy() if job else None


def reset_jobs() -> None:
    """For tests."""
    with _lock:
        _jobs.clear()