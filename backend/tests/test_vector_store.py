import uuid

import chromadb
import pytest

from app.services.chunking import Chunk
from app.services.vector_store import VectorStore


@pytest.fixture
def store() -> VectorStore:
    # A unique collection name per test keeps tests isolated from each other.
    return VectorStore(
        client=chromadb.EphemeralClient(),
        collection_name=f"test_{uuid.uuid4().hex}",
    )


def make_chunk(video_id: str, index: int, start: float, end: float) -> Chunk:
    return Chunk(
        chunk_id=f"{video_id}_{index:05d}",
        video_id=video_id,
        index=index,
        text=f"text of chunk {index} from {video_id}",
        start=start,
        end=end,
    )


VECTORS = [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]]


def three_chunks(video_id: str) -> list[Chunk]:
    return [make_chunk(video_id, i, i * 10.0, i * 10.0 + 12.0) for i in range(3)]


def test_nearest_vector_comes_first(store):
    store.add_chunks(three_chunks("vidA"), VECTORS, "fake")
    hits = store.search("vidA", [0.9, 0.1, 0.0], k=3)
    assert hits[0].chunk_id == "vidA_00000"
    assert hits[0].score > 0.99
    assert hits[0].score > hits[1].score > hits[2].score


def test_search_only_returns_the_requested_video(store):
    store.add_chunks(three_chunks("vidA"), VECTORS, "fake")
    store.add_chunks(three_chunks("vidB"), VECTORS, "fake")
    hits = store.search("vidA", [1.0, 0.0, 0.0], k=6)
    assert len(hits) == 3
    assert all(hit.chunk_id.startswith("vidA_") for hit in hits)


def test_adding_the_same_chunks_twice_does_not_duplicate(store):
    store.add_chunks(three_chunks("vidA"), VECTORS, "fake")
    store.add_chunks(three_chunks("vidA"), VECTORS, "fake")
    assert store.count("vidA") == 3


def test_is_indexed_and_delete(store):
    assert not store.is_indexed("vidA")
    store.add_chunks(three_chunks("vidA"), VECTORS, "fake")
    assert store.is_indexed("vidA")
    store.delete_video("vidA")
    assert not store.is_indexed("vidA")


def test_timestamps_survive_a_round_trip(store):
    store.add_chunks(three_chunks("vidA"), VECTORS, "fake")
    hit = store.search("vidA", [0.0, 1.0, 0.0], k=1)[0]
    assert hit.chunk_id == "vidA_00001"
    assert hit.start == 10.0
    assert hit.end == 22.0


def test_mismatched_lengths_are_rejected(store):
    with pytest.raises(ValueError):
        store.add_chunks(three_chunks("vidA"), VECTORS[:2], "fake")

def test_get_embedding_model(store):
    assert store.get_embedding_model("vidA") is None  # not indexed yet
    store.add_chunks(three_chunks("vidA"), VECTORS, "model-x")
    assert store.get_embedding_model("vidA") == "model-x"
    assert store.get_embedding_model("vidB") is None  # a different video