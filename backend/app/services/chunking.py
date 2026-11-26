from pydantic import BaseModel

from app.services.transcript import Transcript, TranscriptSegment


class Chunk(BaseModel):
    chunk_id: str
    video_id: str
    index: int
    text: str
    start: float
    end: float


def _make_chunk(video_id: str, index: int, window: list[TranscriptSegment]) -> Chunk:
    return Chunk(
        chunk_id=f"{video_id}_{index:05d}",
        video_id=video_id,
        index=index,
        text=" ".join(segment.text for segment in window),
        start=window[0].start,
        end=window[-1].start + window[-1].duration,
    )


def chunk_transcript(
    transcript: Transcript, chunk_size: int, chunk_overlap: int
) -> list[Chunk]:
    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive")
    if not 0 <= chunk_overlap < chunk_size:
        raise ValueError("chunk_overlap must be >= 0 and smaller than chunk_size")

    segments = transcript.segments
    total = len(segments)
    chunks: list[Chunk] = []
    i = 0

    while i < total:
        # Grow the window segments[i:j] until adding one more would exceed chunk_size.
        size = 0
        j = i
        while j < total:
            added = len(segments[j].text) + (1 if j > i else 0)
            if size + added > chunk_size and j > i:
                break
            size += added
            j += 1

        chunks.append(_make_chunk(transcript.video_id, len(chunks), segments[i:j]))

        if j >= total:
            break

        # Start the next chunk a few segments back, repeating ~chunk_overlap characters.
        next_i = j
        overlap = 0
        while (
            next_i - 1 > i
            and overlap + len(segments[next_i - 1].text) + 1 <= chunk_overlap
        ):
            next_i -= 1
            overlap += len(segments[next_i].text) + 1
        i = next_i

    return chunks