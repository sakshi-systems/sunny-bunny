from collections.abc import Sequence
from dataclasses import dataclass

from analyst.domain.channel import MessageObservation, Photo

SOURCE = "source"
TIME = "time"
TEXT = "text"
REPLY = "reply"
MEDIA = "media"
PHOTO_SIZE = "photo size"
MISSING_IN_EXPORT = "missing in export"
MISSING_LIVE = "missing live"


@dataclass(frozen=True, slots=True)
class Seen:
    """One message of one side, with the pixel size of its photo if it has one."""

    observation: MessageObservation
    photo_size: tuple[int, int] | None
    edited: bool


@dataclass(frozen=True, slots=True)
class Difference:
    message_id: int
    fields: tuple[str, ...]
    export: Seen | None
    live: Seen | None


@dataclass(frozen=True, slots=True)
class Comparison:
    messages: int
    differences: tuple[Difference, ...]
    edited: int
    # Paired messages (ids on both sides) where either side holds a photo.
    photo_messages: int

    @property
    def same(self) -> bool:
        return not self.differences


def _is_photo(seen: Seen) -> bool:
    return isinstance(seen.observation.content.media, Photo)


def _fields(export: Seen, live: Seen) -> tuple[str, ...]:
    a = export.observation
    b = live.observation
    fields: list[str] = []
    if a.source != b.source:
        fields.append(SOURCE)
    if a.time != b.time:
        fields.append(TIME)
    if a.content.text != b.content.text:
        fields.append(TEXT)
    if a.reply_to != b.reply_to:
        fields.append(REPLY)
    both_photos = _is_photo(export) and _is_photo(live)
    if not both_photos and a.content.media != b.content.media:
        fields.append(MEDIA)
    if both_photos and (
        export.photo_size is None
        or live.photo_size is None
        or export.photo_size != live.photo_size
    ):
        fields.append(PHOTO_SIZE)
    return tuple(fields)


def compare(export: Sequence[Seen], live: Sequence[Seen]) -> Comparison:
    """Pair the two sides by message id and list where they differ."""
    exported = {seen.observation.message_id: seen for seen in export}
    received = {seen.observation.message_id: seen for seen in live}
    ids = sorted(exported.keys() | received.keys())
    differences: list[Difference] = []
    photo_messages = 0
    for message_id in ids:
        left = exported.get(message_id)
        right = received.get(message_id)
        if left is None:
            differences.append(
                Difference(message_id, (MISSING_IN_EXPORT,), None, right)
            )
        elif right is None:
            differences.append(Difference(message_id, (MISSING_LIVE,), left, None))
        else:
            if _is_photo(left) or _is_photo(right):
                photo_messages += 1
            fields = _fields(left, right)
            if fields:
                differences.append(Difference(message_id, fields, left, right))
    return Comparison(
        messages=len(ids),
        differences=tuple(differences),
        edited=sum(1 for seen in live if seen.edited),
        photo_messages=photo_messages,
    )


def _size(size: tuple[int, int] | None) -> str:
    return "unknown" if size is None else f"{size[0]}x{size[1]}"


def _photo_difference(difference: Difference) -> bool:
    export = difference.export
    live = difference.live
    return (
        export is not None
        and live is not None
        and (_is_photo(export) or _is_photo(live))
    )


def statement(comparison: Comparison) -> tuple[str, ...]:
    """The owner's statement of whether live receipt matches the export."""
    messages = comparison.messages
    if comparison.same:
        lines = [f"Same meaning as the export in all {messages} messages."]
    else:
        lines = [
            f"Differs from the export in {len(comparison.differences)} "
            f"of {messages} messages."
        ]
    differences = comparison.differences
    photo_differences = [d for d in differences if _photo_difference(d)]
    collapse = (
        comparison.photo_messages > 0
        and len(photo_differences) == comparison.photo_messages
        and all(d.fields == (PHOTO_SIZE,) for d in photo_differences)
    )
    if collapse:
        first = photo_differences[0]
        assert first.export is not None and first.live is not None
        lines.append(
            f"All {comparison.photo_messages} photo messages differ in pixel size "
            f"alone; the first, message {first.message_id}, is "
            f"{_size(first.export.photo_size)} in the export and "
            f"{_size(first.live.photo_size)} live."
        )
        collapsed = {d.message_id for d in photo_differences}
        differences = tuple(d for d in differences if d.message_id not in collapsed)
    lines.extend(f"Message {d.message_id}: {', '.join(d.fields)}" for d in differences)
    lines.append(
        f"Telegram reports {comparison.edited} messages of the range as edited."
    )
    lines.append(
        "A live start is empty: deals open at the start are read as deals from "
        "before the source, so the marks of the first days are not defects."
    )
    lines.append(
        "Not compared: the arrival path, meaning new, edit and delete updates and "
        "the photo download before the yield, which first runs when the relay is "
        "left on."
    )
    return tuple(lines)
