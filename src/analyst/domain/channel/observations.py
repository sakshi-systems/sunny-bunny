from dataclasses import dataclass
from datetime import datetime
from typing import Literal


@dataclass(frozen=True, slots=True)
class Photo:
    path: str


@dataclass(frozen=True, slots=True)
class AbsentMedia:
    kind: Literal["voice message", "video", "file"]


@dataclass(frozen=True, slots=True)
class Poll:
    question: str
    answers: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class Content:
    text: str | None
    media: Photo | AbsentMedia | Poll | None


@dataclass(frozen=True, slots=True)
class MessageObservation:
    source: str
    message_id: int
    time: datetime
    content: Content
    reply_to: int | None

    def __post_init__(self) -> None:
        if self.time.tzinfo is None or self.time.utcoffset() is None:
            raise ValueError("MessageObservation.time must be timezone-aware")


Observation = MessageObservation
