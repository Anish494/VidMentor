import sys

from app.core.errors import VidMentorError
from app.services.transcript import extract_video_id, fetch_transcript


def format_time(seconds: float) -> str:
    minutes, secs = divmod(int(seconds), 60)
    return f"{minutes:02d}:{secs:02d}"


def main() -> None:
    if len(sys.argv) < 2:
        print("Usage: python -m scripts.try_transcript <youtube url or video id>")
        return

    try:
        video_id = extract_video_id(sys.argv[1])
        transcript = fetch_transcript(video_id)
    except VidMentorError as exc:
        print(f"Failed: {exc}")
        return

    print(f"Video ID : {transcript.video_id}")
    print(f"Language : {transcript.language} (auto-generated: {transcript.is_generated})")
    print(f"Segments : {len(transcript.segments)}")
    print(f"Length   : {format_time(transcript.duration_seconds)}")
    print()
    for segment in transcript.segments[:5]:
        print(f"[{format_time(segment.start)}] {segment.text}")


if __name__ == "__main__":
    main()