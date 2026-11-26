import re

from pydantic import BaseModel
from youtube_transcript_api import (
    CouldNotRetrieveTranscript,
    NoTranscriptFound,
    TranscriptsDisabled,
    VideoUnavailable,
    YouTubeTranscriptApi,
)

from app.core.config import settings
from app.core.errors import InvalidVideoError, TranscriptUnavailableError


class TranscriptSegment(BaseModel):
    text: str
    start: float
    duration: float


class Transcript(BaseModel):
    video_id: str
    language: str
    is_generated: bool
    segments: list[TranscriptSegment]

    @property
    def duration_seconds(self) -> float:
        if not self.segments:
            return 0.0
        last = self.segments[-1]
        return last.start + last.duration


_VIDEO_ID = re.compile(r"^[A-Za-z0-9_-]{11}$")
_URL_PATTERNS = [
    re.compile(r"[?&]v=([A-Za-z0-9_-]{11})"),
    re.compile(r"youtu\.be/([A-Za-z0-9_-]{11})"),
    re.compile(r"youtube\.com/(?:embed|shorts|live)/([A-Za-z0-9_-]{11})"),
]


def extract_video_id(url_or_id: str) -> str:
    candidate = url_or_id.strip()
    if _VIDEO_ID.match(candidate):
        return candidate
    for pattern in _URL_PATTERNS:
        match = pattern.search(candidate)
        if match:
            return match.group(1)
    raise InvalidVideoError(f"Could not find a YouTube video ID in: {url_or_id!r}")


def _pick_transcript(available):
    try:
        # prefers manual captions over auto-generated, in our language order
        return available.find_transcript(settings.transcript_languages)
    except NoTranscriptFound:
        # none of our preferred languages exist: take whatever is available
        return next(iter(available), None)


def fetch_transcript(video_id: str) -> Transcript:
    api = YouTubeTranscriptApi()
    try:
        available = api.list(video_id)
        chosen = _pick_transcript(available)
        if chosen is None:
            raise TranscriptUnavailableError("No captions found for this video.")
        fetched = chosen.fetch()
    except TranscriptsDisabled as exc:
        raise TranscriptUnavailableError("The owner disabled captions for this video.") from exc
    except VideoUnavailable as exc:
        raise TranscriptUnavailableError(
            "This video is unavailable (private, deleted, or wrong ID)."
        ) from exc
    except CouldNotRetrieveTranscript as exc:
        raise TranscriptUnavailableError(
            f"Could not retrieve captions ({type(exc).__name__})."
        ) from exc

    segments = [
        TranscriptSegment(
            text=snippet.text.replace("\n", " ").strip(),
            start=snippet.start,
            duration=snippet.duration,
        )
        for snippet in fetched
        if snippet.text.strip()
    ]
    if not segments:
        raise TranscriptUnavailableError("The captions for this video were empty.")

    return Transcript(
        video_id=video_id,
        language=chosen.language_code,
        is_generated=chosen.is_generated,
        segments=segments,
    )