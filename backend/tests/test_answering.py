import uuid

import chromadb
import pytest

from app.core.config import settings
from app.services.answering import Turn, VideoNotReadyError, answer_question
from app.services.chunking import Chunk
from app.services.vector_store import VectorStore


@pytest.fixture
def store() -> VectorStore:
    return VectorStore(
        client=chromadb.EphemeralClient(),
        collection_name=f"test_{uuid.uuid4().hex}",
    )


def add_one_chunk(store: VectorStore, model: str) -> None:
    chunk = Chunk(
        chunk_id="vidA_00000",
        video_id="vidA",
        index=0,
        text="alphafold predicts protein structures",
        start=10.0,
        end=20.0,
    )
    store.add_chunks([chunk], [[1.0, 0.0, 0.0]], model)


def fake_embed(question: str) -> list[float]:
    return [1.0, 0.0, 0.0]


def must_not_be_called(*args):
    raise AssertionError("this should not have been called")


def test_answer_has_text_and_cited_sources(store):
    add_one_chunk(store, settings.embedding_model)
    result = answer_question(
        "vidA",
        "What is AlphaFold?",
        llm_fn=lambda system, user: "It predicts protein structures [1].",
        store=store,
        embed_query_fn=fake_embed,
    )
    assert result.text == "It predicts protein structures [1]."
    assert [s.chunk_id for s in result.sources] == ["vidA_00000"]


def test_prompt_contains_question_and_excerpt(store):
    add_one_chunk(store, settings.embedding_model)
    seen = {}

    def spy_llm(system, user):
        seen["user"] = user
        return "ok"

    answer_question(
        "vidA", "What is AlphaFold?", llm_fn=spy_llm,
        store=store, embed_query_fn=fake_embed,
    )
    assert "What is AlphaFold?" in seen["user"]
    assert "[1] (00:10-00:20) alphafold predicts" in seen["user"]


def test_unindexed_video_fails_before_any_api_call(store):
    with pytest.raises(VideoNotReadyError):
        answer_question(
            "vidA", "anything", llm_fn=must_not_be_called,
            store=store, embed_query_fn=must_not_be_called,
        )


def test_different_embedding_model_fails_before_any_api_call(store):
    add_one_chunk(store, "some-old-model")
    with pytest.raises(VideoNotReadyError):
        answer_question(
            "vidA", "anything", llm_fn=must_not_be_called,
            store=store, embed_query_fn=must_not_be_called,
        )


ALPHAFOLD_TURN = Turn(
    question="What is AlphaFold?",
    answer="It predicts protein structures [1].",
)


def test_follow_up_is_rewritten_before_searching(store):
    add_one_chunk(store, settings.embedding_model)
    embedded = []
    seen = {}

    def spy_embed(text):
        embedded.append(text)
        return [1.0, 0.0, 0.0]

    def spy_llm(system, user):
        seen["user"] = user
        return "ok"

    answer_question(
        "vidA",
        "Why is that important?",
        history=[ALPHAFOLD_TURN],
        llm_fn=spy_llm,
        rewrite_fn=lambda system, user: "Why is protein structure prediction important?",
        store=store,
        embed_query_fn=spy_embed,
    )
    assert embedded == ["Why is protein structure prediction important?"]
    assert "Question: Why is protein structure prediction important?" in seen["user"]


def test_rewrite_prompt_has_the_chat_without_citation_numbers(store):
    add_one_chunk(store, settings.embedding_model)
    seen = {}

    def spy_rewrite(system, user):
        seen["user"] = user
        return "Why is that important?"

    answer_question(
        "vidA",
        "Why is that important?",
        history=[ALPHAFOLD_TURN],
        llm_fn=lambda system, user: "ok",
        rewrite_fn=spy_rewrite,
        store=store,
        embed_query_fn=fake_embed,
    )
    assert "What is AlphaFold?" in seen["user"]
    assert "Latest question: Why is that important?" in seen["user"]
    assert "[1]" not in seen["user"]


def test_blank_rewrite_falls_back_to_the_original_question(store):
    add_one_chunk(store, settings.embedding_model)
    embedded = []

    def spy_embed(text):
        embedded.append(text)
        return [1.0, 0.0, 0.0]

    answer_question(
        "vidA",
        "Why is that important?",
        history=[ALPHAFOLD_TURN],
        llm_fn=lambda system, user: "ok",
        rewrite_fn=lambda system, user: "   ",
        store=store,
        embed_query_fn=spy_embed,
    )
    assert embedded == ["Why is that important?"]


def test_no_history_means_no_rewrite_call(store):
    add_one_chunk(store, settings.embedding_model)
    answer_question(
        "vidA",
        "What is AlphaFold?",
        llm_fn=lambda system, user: "ok",
        rewrite_fn=must_not_be_called,
        store=store,
        embed_query_fn=fake_embed,
    )


def test_unready_video_fails_before_the_rewrite_call(store):
    with pytest.raises(VideoNotReadyError):
        answer_question(
            "vidA", "Why?", history=[ALPHAFOLD_TURN],
            llm_fn=must_not_be_called, rewrite_fn=must_not_be_called,
            store=store, embed_query_fn=must_not_be_called,
        )