import logging
import sys
import time

from app.core.errors import VidMentorError
from app.services.indexing import index_video
from app.services.transcript import extract_video_id


def main() -> None:
    args = [arg for arg in sys.argv[1:] if not arg.startswith("--")]
    force = "--force" in sys.argv

    if not args:
        print("Usage: python -m scripts.index_video <url or id> [--force]")
        return

    logging.basicConfig(level=logging.INFO, format="%(message)s")

    try:
        video_id = extract_video_id(args[0])
        started = time.time()
        result = index_video(video_id, force=force)
    except VidMentorError as exc:
        print(f"Failed: {exc}")
        return

    elapsed = time.time() - started
    print()
    print(f"Video   : {result.video_id}")
    print(f"Status  : {result.status}")
    print(f"Chunks  : {result.chunk_count}")
    print(f"Elapsed : {elapsed:.1f} seconds")


if __name__ == "__main__":
    main()