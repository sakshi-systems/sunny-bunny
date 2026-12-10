"""Channel-independent source observations — contract §1 (OBS-1…OBS-7).

One observation is one revision of one message as the source shows it (OBS-1): identity, original
time, relationships, text and media references, and no interpretation — a photo is a reference, never a
read level. An edit is a later observation under the same id (OBS-2); a delete is a tombstone without
content (OBS-3). Times are aware UTC (OBS-5). The intake port hands these to the engine in original
order (OBS-4); the engine and the profiles read them and nothing else.
"""

from datetime import datetime, timezone
from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, field_validator, model_validator

from analyst.domain.signals.values import SourceName

ObservationKind = Literal["message", "edit", "delete"]
ObservationSource = SourceName
MediaKind = Literal[
    "photo",
    "voice",
    "file",
    "video",
    "poll",
    "audio",
    "call",
    "contact",
    "game",
    "invoice",
    "giveaway",
    "location",
    "venue",
    "live_location",
    "other",
]

# Observation-level markers. ``time_interpolated`` is the contract's (OBS-5, O6). The other three name what
# a source cannot show: the time of an edit it only marks (OBS-2), a media file the export references but
# does not hold (OBS-6), and the origin of a forward the Bot API withholds (O28). They state a fact about
# the source; they change nothing.
EDIT_TIME_UNKNOWN = "edit_time_unknown"
PHOTO_FILE_MISSING = "photo_file_missing"
TIME_INTERPOLATED = "time_interpolated"
FORWARD_ORIGIN_HIDDEN = "forward_origin_hidden"


class MediaReference(BaseModel):
    """A reference to media attached to an observation (OBS-6).

    ``path`` is the reference as the source gives it — an export-relative path for the saved export, a
    Bot API ``file_id`` for the live source — and ``None`` when the source names the media but gives no
    file (``media_photo`` without a download, a poll).
    """

    model_config = ConfigDict(frozen=True)

    kind: MediaKind
    path: str | None = None


class SourceObservation(BaseModel):
    """One revision of one message as the source shows it (OBS-1).

    ``sent_at`` is the original send time; ``observed_at`` is the time the revision was observed — the
    send time for a message, the edit or delete time otherwise (OBS-1, OBS-4). ``edited`` with
    ``edited_at`` unset is an edit whose time the source does not show; it must carry
    ``edit_time_unknown`` (OBS-2). ``context_only`` marks an observation supplied before a requested
    window to rebuild deal context, not as part of the window.
    """

    model_config = ConfigDict(frozen=True)

    source: ObservationSource
    id: int
    kind: ObservationKind = "message"
    sent_at: datetime
    observed_at: datetime
    reply_to: int | None = None
    text: str = ""
    media: tuple[MediaReference, ...] = ()
    forwarded: bool = False
    edited: bool = False
    edited_at: datetime | None = None
    joined: bool = False
    context_only: bool = False
    markers: tuple[str, ...] = ()

    @field_validator("sent_at", "observed_at", "edited_at")
    @classmethod
    def times_are_aware_utc(cls, value: datetime | None) -> datetime | None:
        if value is None:
            return None
        if value.tzinfo is None:
            raise ValueError("observation times must be timezone-aware")
        return value.astimezone(timezone.utc)

    @model_validator(mode="after")
    def revisions_and_tombstones_are_honest(self) -> Self:
        if self.edited and self.edited_at is None and EDIT_TIME_UNKNOWN not in self.markers:
            raise ValueError(f"an edit whose time is unknown carries the marker {EDIT_TIME_UNKNOWN!r}")
        if self.kind == "delete" and (self.text or self.media):
            raise ValueError("a tombstone carries no content (OBS-3)")
        return self

    @property
    def voice(self) -> bool:
        """The observation carries a voice message (O11, OBS-6)."""
        return any(reference.kind == "voice" for reference in self.media)

    @property
    def photos(self) -> tuple[MediaReference, ...]:
        """The photo references of the observation in the source's order; several when the source shows an album (OBS-6)."""
        return tuple(reference for reference in self.media if reference.kind == "photo")
