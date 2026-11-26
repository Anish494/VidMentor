import sys

from app.core.config import settings
from app.core.errors import VidMentorError
from app.services.chunking import chunk_transcript
from app.services.transcript import extract_video_id, fetch_transcript


def format_time(seconds: float) -> str:
    minutes, secs = divmod(int(seconds), 60)
    return f"{minutes:02d}:{secs:02d}"


def main() -> None:
    if len(sys.argv) < 2:
        print("Usage: python -m scripts.try_chunking <url or id> [chunk_size] [chunk_overlap]")
        return

    chunk_size = int(sys.argv[2]) if len(sys.argv) > 2 else settings.chunk_size
    chunk_overlap = int(sys.argv[3]) if len(sys.argv) > 3 else settings.chunk_overlap

    try:
        transcript = fetch_transcript(extract_video_id(sys.argv[1]))
    except VidMentorError as exc:
        print(f"Failed: {exc}")
        return

    chunks = chunk_transcript(transcript, chunk_size, chunk_overlap)
    lengths = [len(chunk.text) for chunk in chunks]

    print(f"Settings : size={chunk_size}, overlap={chunk_overlap}")
    print(f"Segments : {len(transcript.segments)}  ->  Chunks: {len(chunks)}")
    print(f"Chars    : min={min(lengths)}, avg={sum(lengths) // len(lengths)}, max={max(lengths)}")
    print(f"~Tokens  : about {sum(lengths) // len(chunks) // 4} per chunk")
    print()
    for chunk in chunks[:3]:
        print(f"--- chunk {chunk.index}  [{format_time(chunk.start)} -> {format_time(chunk.end)}]")
        print(chunk.text)
        print()


if __name__ == "__main__":
    main()