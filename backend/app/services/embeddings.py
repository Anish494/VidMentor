import logging
import time

from langchain_google_genai import GoogleGenerativeAIEmbeddings
from tenacity import (
    retry,
    retry_if_exception,
    stop_after_attempt,
    wait_random_exponential,
)

from app.core.config import settings

logger = logging.getLogger(__name__)


def get_embeddings() -> GoogleGenerativeAIEmbeddings:
    return GoogleGenerativeAIEmbeddings(
        model=settings.embedding_model,
        google_api_key=settings.google_api_key,
    )


def _is_temporary_error(exc: BaseException) -> bool:
    """True for errors worth retrying: rate limit (429) or overloaded (503)."""
    text = str(exc).upper()
    return any(
        marker in text
        for marker in ("429", "503", "RESOURCE_EXHAUSTED", "UNAVAILABLE", "OVERLOADED")
    )


@retry(
    retry=retry_if_exception(_is_temporary_error),
    wait=wait_random_exponential(multiplier=2, max=60),
    stop=stop_after_attempt(6),
    reraise=True,
)
def _embed_one_batch(embeddings, texts: list[str]) -> list[list[float]]:
    return embeddings.embed_documents(texts)


def embed_documents_batched(
    texts: list[str],
    batch_size: int = 40,
    pause_seconds: float = 20.0,
    embeddings=None,
) -> list[list[float]]:
    """Embed many texts in paced batches. Returns vectors in the same order as texts."""
    if embeddings is None:
        embeddings = get_embeddings()

    vectors: list[list[float]] = []
    total_batches = (len(texts) + batch_size - 1) // batch_size

    for batch_number, start in enumerate(range(0, len(texts), batch_size), start=1):
        batch = texts[start : start + batch_size]
        logger.info("Embedding batch %d/%d (%d texts)", batch_number, total_batches, len(batch))
        vectors.extend(_embed_one_batch(embeddings, batch))

        if batch_number < total_batches:  # no need to sleep after the last batch
            time.sleep(pause_seconds)

    return vectors