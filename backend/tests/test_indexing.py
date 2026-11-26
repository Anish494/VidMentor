import uuid

import chromadb
import pytest

from app.core.config import settings
from app.services.indexing import index_video
from app.services.transcript import Transcript, TranscriptSegment
from app.services.vector_store import VectorStore


@pytest.fixture
def store() -> VectorStore:
    return VectorStore(
        client=chromadb.EphemeralClient(),
        collection_name=f"test_{uuid.uuid4().hex}",
    )


def make_transcript(video_id: str, n_segments: int) -> Transcript:
    # Each segment is ~110 characters, so more segments means more chunks.
    segments = [
        TranscriptSegment(
            text=f"segment {i} " + "word " * 20,
            start=i * 5.0,
            duration=5.0,
        )
        for i in range(n_segments)
    ]
    return Transcript(
        video_id=video_id, language="en", is_generated=True, segments=segments
    )


class Fakes:
    """Fake fetch + embed functions that remember how they were used."""

    def __init__(self, n_segments: int = 30) -> None:
        self.n_segments = n_segments
        self.fetch_calls = 0
        self.embedded_texts: list[list[str]] = []

    def fetch(self, video_id: str) -> Transcript:
        self.fetch_calls += 1
        return make_transcript(video_id, self.n_segments)

    def embed(self, texts: list[str]) -> list[list[float]]:
        self.embedded_texts.append(texts)
        return [[1.0, 0.0, 0.0] for _ in texts]


def run(video_id, store, fakes, force=False):
    return index_video(
        video_id,
        force=force,
        store=store,
        embed_fn=fakes.embed,
        fetch_fn=fakes.fetch,
    )


def test_first_index_writes_all_chunks(store):
    fakes = Fakes()
    result = run("vidA", store, fakes)
    assert result.status == "indexed"
    assert result.chunk_count > 1
    assert store.count("vidA") == result.chunk_count
    assert len(fakes.embedded_texts[0]) == result.chunk_count
    assert store.get_embedding_model("vidA") == settings.embedding_model


def test_second_call_is_skipped_without_fetching_or_embedding(store):
    fakes = Fakes()
    run("vidA", store, fakes)
    result = run("vidA", store, fakes)
    assert result.status == "skipped"
    assert fakes.fetch_calls == 1
    assert len(fakes.embedded_texts) == 1


def test_model_change_triggers_reindex(store, monkeypatch):
    fakes = Fakes()
    run("vidA", store, fakes)
    monkeypatch.setattr(settings, "embedding_model", "some-other-model")
    result = run("vidA", store, fakes)
    assert result.status == "reindexed"
    assert len(fakes.embedded_texts) == 2
    assert store.get_embedding_model("vidA") == "some-other-model"


def test_force_reindexes_even_when_nothing_changed(store):
    fakes = Fakes()
    run("vidA", store, fakes)
    result = run("vidA", store, fakes, force=True)
    assert result.status == "reindexed"
    assert len(fakes.embedded_texts) == 2


def test_failed_embedding_leaves_old_index_untouched(store):
    fakes = Fakes()
    first = run("vidA", store, fakes)

    def broken_embed(texts):
        raise RuntimeError("429 rate limit that survived all retries")

    with pytest.raises(RuntimeError):
        index_video(
            "vidA",
            force=True,
            store=store,
            embed_fn=broken_embed,
            fetch_fn=fakes.fetch,
        )

    assert store.is_indexed("vidA")
    assert store.count("vidA") == first.chunk_count


def test_reindex_with_fewer_chunks_leaves_no_stale_chunks(store):
    long_fakes = Fakes(n_segments=30)
    first = run("vidA", store, long_fakes)

    short_fakes = Fakes(n_segments=8)
    second = run("vidA", store, short_fakes, force=True)

    assert second.chunk_count < first.chunk_count
    assert store.count("vidA") == second.chunk_count