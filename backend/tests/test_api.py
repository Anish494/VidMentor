import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api import videos
from app.core.errors import TranscriptUnavailableError
from app.services import jobs
from app.services.answering import Answer, VideoNotReadyError
from app.services.indexing import IndexResult

URL = "https://www.youtube.com/watch?v=Gfr50f6ZBvo"


@pytest.fixture
def client() -> TestClient:
    jobs.reset_jobs()
    app = FastAPI()
    app.include_router(videos.router)
    return TestClient(app)


def must_not_be_called(*args, **kwargs):
    raise AssertionError("this should not have been called")


def test_index_starts_a_job_and_status_shows_it_done(client, monkeypatch):
    def fake_index(video_id, force=False):
        return IndexResult(video_id=video_id, status="indexed", chunk_count=3)

    monkeypatch.setattr(jobs, "index_video", fake_index)

    response = client.post("/videos/index", json={"url": URL})
    assert response.status_code == 202
    assert response.json()["state"] == "running"
    assert response.json()["video_id"] == "Gfr50f6ZBvo"

    status = client.get("/videos/Gfr50f6ZBvo/status").json()
    assert status["state"] == "done"
    assert status["result"] == {
        "video_id": "Gfr50f6ZBvo",
        "status": "indexed",
        "chunk_count": 3,
    }


def test_index_rejects_a_bad_url(client, monkeypatch):
    monkeypatch.setattr(jobs, "index_video", must_not_be_called)
    response = client.post("/videos/index", json={"url": "hello"})
    assert response.status_code == 400


def test_a_failed_job_reports_the_error(client, monkeypatch):
    def no_captions(video_id, force=False):
        raise TranscriptUnavailableError("no captions")

    monkeypatch.setattr(jobs, "index_video", no_captions)
    client.post("/videos/index", json={"url": URL})

    status = client.get("/videos/Gfr50f6ZBvo/status").json()
    assert status["state"] == "failed"
    assert status["error"] == "no captions"


def test_status_of_an_unknown_video_is_404(client):
    assert client.get("/videos/Gfr50f6ZBvo/status").status_code == 404


def test_index_does_not_start_a_second_job_while_one_is_running(client, monkeypatch):
    jobs.start_index_job("Gfr50f6ZBvo")  # pretend one is already running
    monkeypatch.setattr(jobs, "index_video", must_not_be_called)

    response = client.post("/videos/index", json={"url": URL})
    assert response.status_code == 202
    assert response.json()["state"] == "running"


def test_ask_returns_the_answer(client, monkeypatch):
    monkeypatch.setattr(
        videos,
        "answer_question",
        lambda video_id, question: Answer(text="An answer.", sources=[]),
    )
    response = client.post("/videos/Gfr50f6ZBvo/ask", json={"question": "What?"})
    assert response.status_code == 200
    assert response.json() == {"text": "An answer.", "sources": []}


def test_ask_about_an_unready_video_is_409(client, monkeypatch):
    def not_ready(video_id, question):
        raise VideoNotReadyError("not ready")

    monkeypatch.setattr(videos, "answer_question", not_ready)
    response = client.post("/videos/Gfr50f6ZBvo/ask", json={"question": "What?"})
    assert response.status_code == 409


def test_ask_rejects_an_empty_question(client, monkeypatch):
    monkeypatch.setattr(videos, "answer_question", must_not_be_called)
    response = client.post("/videos/Gfr50f6ZBvo/ask", json={"question": ""})
    assert response.status_code == 422