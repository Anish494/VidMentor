import logging
from typing import Callable, Literal

from pydantic import BaseModel

from app.core.config import settings
from app.services.chunking import chunk_transcript
from app.services.embeddings import embed_documents_batched
from app.services.transcript import Transcript, fetch_transcript
from app.services.vector_store import VectorStore

logger = logging.getLogger(__name__)


class IndexResult(BaseModel):
    video_id: str
    status: Literal["indexed", "reindexed", "skipped"]
    chunk_count: int


def index_video(
    video_id: str,
    force: bool = False,
    store: VectorStore | None = None,
    embed_fn: Callable[[list[str]], list[list[float]]] | None = None,
    fetch_fn: Callable[[str], Transcript] | None = None,
) -> IndexResult:
    """Make sure a video is indexed with the current embedding model."""
    if store is None:
        store = VectorStore()
    if embed_fn is None:
        embed_fn = embed_documents_batched
    if fetch_fn is None:
        fetch_fn = fetch_transcript

    already_indexed = store.is_indexed(video_id)

    if already_indexed and not force:
        stored_model = store.get_embedding_model(video_id)
        if stored_model == settings.embedding_model:
            logger.info("%s already indexed with %s, skipping", video_id, stored_model)
            return IndexResult(
                video_id=video_id,
                status="skipped",
                chunk_count=store.count(video_id),
            )
        logger.info(
            "%s was indexed with %s but current model is %s, re-indexing",
            video_id,
            stored_model,
            settings.embedding_model,
        )

    transcript = fetch_fn(video_id)
    chunks = chunk_transcript(transcript, settings.chunk_size, settings.chunk_overlap)

    # Embed everything BEFORE touching the store, so a failure leaves it unchanged.
    vectors = embed_fn([chunk.text for chunk in chunks])

    if already_indexed:
        store.delete_video(video_id)
    store.add_chunks(chunks, vectors, settings.embedding_model)

    return IndexResult(
        video_id=video_id,
        status="reindexed" if already_indexed else "indexed",
        chunk_count=len(chunks),
    )