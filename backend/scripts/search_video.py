import sys

from app.services.embeddings import get_embeddings
from app.services.vector_store import VectorStore


def format_time(seconds: float) -> str:
    hours, rest = divmod(int(seconds), 3600)
    minutes, secs = divmod(rest, 60)
    if hours:
        return f"{hours}:{minutes:02d}:{secs:02d}"
    return f"{minutes:02d}:{secs:02d}"


def main() -> None:
    if len(sys.argv) < 3:
        print('Usage: python -m scripts.search_video <video id> "<question>" [k]')
        return

    video_id = sys.argv[1]
    question = sys.argv[2]
    k = int(sys.argv[3]) if len(sys.argv) > 3 else 4

    store = VectorStore()
    if not store.is_indexed(video_id):
        print(f"{video_id} is not indexed. Run: python -m scripts.index_video {video_id}")
        return

    query_vector = get_embeddings().embed_query(question)
    hits = store.search(video_id, query_vector, k=k)

    print(f"Question: {question}")
    print()
    for rank, hit in enumerate(hits, start=1):
        link = f"https://www.youtube.com/watch?v={video_id}&t={int(hit.start)}s"
        snippet = hit.text[:300].replace("\n", " ")
        print(f"#{rank}  score={hit.score:.3f}  [{format_time(hit.start)} -> {format_time(hit.end)}]")
        print(f"    {link}")
        print(f"    {snippet}...")
        print()


if __name__ == "__main__":
    main()