from typing import Any

import chromadb
from chromadb.config import Settings as ChromaSettings
from pydantic import BaseModel

from app.core.config import settings
from app.services.chunking import Chunk


class SearchHit(BaseModel):
    chunk_id: str
    text: str
    start: float
    end: float
    score: float  # cosine similarity: higher means more similar


class VectorStore:
    def __init__(self, client: Any = None, collection_name: str | None = None) -> None:
        if client is None:
            client = chromadb.PersistentClient(
                path=str(settings.chroma_dir),
                settings=ChromaSettings(anonymized_telemetry=False),
            )
        self._collection = client.get_or_create_collection(
            name=collection_name or settings.collection_name,
            embedding_function=None,
            configuration={"hnsw": {"space": "cosine"}},
        )

    def add_chunks(
        self,
        chunks: list[Chunk],
        vectors: list[list[float]],
        embedding_model: str,
    ) -> None:
        if len(chunks) != len(vectors):
            raise ValueError("chunks and vectors must have the same length")
        if not chunks:
            return
        self._collection.upsert(
            ids=[chunk.chunk_id for chunk in chunks],
            embeddings=vectors,
            documents=[chunk.text for chunk in chunks],
            metadatas=[
                {
                    "video_id": chunk.video_id,
                    "chunk_index": chunk.index,
                    "start": chunk.start,
                    "end": chunk.end,
                    "embedding_model": embedding_model,
                }
                for chunk in chunks
            ],
        )

    def count(self, video_id: str | None = None) -> int:
        if video_id is None:
            return self._collection.count()
        found = self._collection.get(where={"video_id": video_id}, include=[])
        return len(found["ids"])

    def is_indexed(self, video_id: str) -> bool:
        found = self._collection.get(where={"video_id": video_id}, limit=1, include=[])
        return len(found["ids"]) > 0

    def get_embedding_model(self, video_id: str) -> str | None:
        """Which embedding model indexed this video? None if the video isn't indexed."""
        found = self._collection.get(
            where={"video_id": video_id}, limit=1, include=["metadatas"]
        )
        if not found["ids"]:
            return None
        return found["metadatas"][0].get("embedding_model")

    def delete_video(self, video_id: str) -> None:
        self._collection.delete(where={"video_id": video_id})

    def search(
        self, video_id: str, query_vector: list[float], k: int = 4
    ) -> list[SearchHit]:
        result = self._collection.query(
            query_embeddings=[query_vector],
            n_results=k,
            where={"video_id": video_id},
            include=["documents", "metadatas", "distances"],
        )
        return [
            SearchHit(
                chunk_id=chunk_id,
                text=text,
                start=meta["start"],
                end=meta["end"],
                score=1.0 - distance,
            )
            for chunk_id, text, meta, distance in zip(
                result["ids"][0],
                result["documents"][0],
                result["metadatas"][0],
                result["distances"][0],
            )
        ]