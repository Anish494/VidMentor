import re

from pydantic import BaseModel

from app.services.vector_store import SearchHit


class Source(BaseModel):
    number: int  # the [n] label the model used
    chunk_id: str
    start: float
    end: float
    text: str


def format_time(seconds: float) -> str:
    hours, rest = divmod(int(seconds), 3600)
    minutes, secs = divmod(rest, 60)
    if hours:
        return f"{hours}:{minutes:02d}:{secs:02d}"
    return f"{minutes:02d}:{secs:02d}"


def build_context(hits: list[SearchHit]) -> str:
    """Numbered, time-labelled excerpts for the prompt."""
    blocks = [
        f"[{number}] ({format_time(hit.start)}-{format_time(hit.end)}) {hit.text}"
        for number, hit in enumerate(hits, start=1)
    ]
    return "\n\n".join(blocks)


# Matches [3] and also [1, 3] or [1,2,3]
_CITATION = re.compile(r"\[(\d+(?:\s*,\s*\d+)*)\]")


def parse_citations(answer: str, hits: list[SearchHit]) -> list[Source]:
    """Find [n] citations in the answer and map them to real chunks.

    Each source appears once, in order of first citation. Numbers that don't
    match an excerpt (like [0] or [9]) are ignored.
    """
    sources: list[Source] = []
    seen: set[int] = set()
    for match in _CITATION.finditer(answer):
        for part in match.group(1).split(","):
            number = int(part)
            if number in seen or not 1 <= number <= len(hits):
                continue
            seen.add(number)
            hit = hits[number - 1]
            sources.append(
                Source(
                    number=number,
                    chunk_id=hit.chunk_id,
                    start=hit.start,
                    end=hit.end,
                    text=hit.text,
                )
            )
    return sources