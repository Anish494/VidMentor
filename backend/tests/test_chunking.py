import pytest

from app.services.chunking import chunk_transcript
from app.services.transcript import Transcript, TranscriptSegment


def make_transcript(n_segments: int = 100) -> Transcript:
    segments = [
        TranscriptSegment(
            text=" ".join(f"w{i}_{k}" for k in range(5)),
            start=float(i * 2),
            duration=2.0,
        )
        for i in range(n_segments)
    ]
    return Transcript(
        video_id="abc123DEF45", language="en", is_generated=False, segments=segments
    )


def test_empty_transcript_gives_no_chunks():
    transcript = Transcript(
        video_id="abc123DEF45", language="en", is_generated=False, segments=[]
    )
    assert chunk_transcript(transcript, 200, 50) == []


def test_chunks_respect_size_limit():
    chunks = chunk_transcript(make_transcript(), chunk_size=200, chunk_overlap=50)
    assert all(len(chunk.text) <= 200 for chunk in chunks)


def test_every_segment_appears_in_some_chunk():
    transcript = make_transcript()
    chunks = chunk_transcript(transcript, chunk_size=200, chunk_overlap=50)
    for segment in transcript.segments:
        assert any(segment.text in chunk.text for chunk in chunks)


def test_timestamps_are_sane():
    transcript = make_transcript()
    chunks = chunk_transcript(transcript, chunk_size=200, chunk_overlap=50)
    assert chunks[0].start == 0.0
    assert chunks[-1].end == 200.0
    assert all(chunk.start <= chunk.end for chunk in chunks)
    starts = [chunk.start for chunk in chunks]
    assert starts == sorted(starts)


def test_overlap_repeats_content_between_neighbours():
    chunks = chunk_transcript(make_transcript(), chunk_size=200, chunk_overlap=60)
    for earlier, later in zip(chunks, chunks[1:]):
        assert later.start < earlier.end


def test_zero_overlap_means_chunks_touch_exactly():
    chunks = chunk_transcript(make_transcript(), chunk_size=200, chunk_overlap=0)
    for earlier, later in zip(chunks, chunks[1:]):
        assert later.start == earlier.end


def test_chunk_ids_are_unique_and_ordered():
    chunks = chunk_transcript(make_transcript(), chunk_size=200, chunk_overlap=50)
    ids = [chunk.chunk_id for chunk in chunks]
    assert len(ids) == len(set(ids))
    assert ids[0] == "abc123DEF45_00000"


def test_overlap_not_smaller_than_size_is_rejected():
    with pytest.raises(ValueError):
        chunk_transcript(make_transcript(), chunk_size=100, chunk_overlap=100)