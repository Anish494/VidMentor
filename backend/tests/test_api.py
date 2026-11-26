import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api import videos
from app.services.answering import Answer, VideoNotReadyError
from app.services.indexing import IndexResult


@pytest.fixture
def client() -> TestClient:
    app = FastAPI()
    app.include_router(videos.router)
    return TestClient(app)


def must_not_be_called(*args, **kwargs):
    raise AssertionError("this should not have been called")


def test_index_accepts_a_youtube_url(client, monkeypatch):
    def fake_index(video_id, force=False):
        return IndexResult(video_id=video_id, status="indexed", chunk_count=3)

    monkeypatch.setattr(videos, "index_video", fake_index)
    response = client.post(
        "/videos/index",
        json={"url": "https://www.youtube.com/watch?v=Gfr50f6ZBvo"},
    )
    assert response.status_code == 200
    assert response.json() == {
        "video_id": "Gfr50f6ZBvo",
        "status": "indexed",
        "chunk_count": 3,
    }


def test_index_rejects_a_bad_url(client, monkeypatch):
    monkeypatch.setattr(videos, "index_video", must_not_be_called)
    response = client.post("/videos/index", json={"url": "hello"})
    assert response.status_code == 400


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