import logging
import sys

from app.core.errors import VidMentorError
from app.services.answering import answer_question
from app.services.rag import format_time
from app.services.transcript import extract_video_id


def main() -> None:
    show = "--show" in sys.argv
    if len(sys.argv) < 3:
        print('Usage: python -m scripts.ask_video <url or id> "<question>"')
        return

    logging.basicConfig(level=logging.INFO, format="%(message)s")

    try:
        video_id = extract_video_id(sys.argv[1])
        answer = answer_question(video_id, sys.argv[2])
    except VidMentorError as exc:
        print(f"Failed: {exc}")
        return

    print()
    print(answer.text)

    if answer.sources:
        print("\nSources:")
        for source in answer.sources:
            link = f"https://www.youtube.com/watch?v={video_id}&t={int(source.start)}s"
            print(
                f"  [{source.number}] {format_time(source.start)}-"
                f"{format_time(source.end)}  {link}"
            )
            if show:
                print(f"      {source.text}\n")


if __name__ == "__main__":
    main()
