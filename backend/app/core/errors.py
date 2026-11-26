class VidMentorError(Exception):
    """Base class for expected, user-facing errors in this app."""


class InvalidVideoError(VidMentorError):
    """The given URL or ID is not a valid YouTube video."""


class TranscriptUnavailableError(VidMentorError):
    """Captions could not be retrieved for this video."""