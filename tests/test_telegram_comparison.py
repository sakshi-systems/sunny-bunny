from datetime import datetime, timedelta, timezone

from analyst.adapters.telegram.comparison import Seen, compare, statement
from analyst.domain.channel import (
    AbsentMedia,
    Content,
    MessageObservation,
    Photo,
    Poll,
)

TIME = datetime(2026, 1, 5, 14, 21, 32, tzinfo=timezone.utc)

TAIL = (
    "Telegram reports 0 messages of the range as edited.",
    "A live start is empty: deals open at the start are read as deals from "
    "before the source, so the marks of the first days are not defects.",
    "Not compared: the arrival path, meaning new, edit and delete updates and "
    "the photo download before the yield, which first runs when the relay is "
    "left on.",
)


def seen(
    message_id: int = 1,
    *,
    source: str = "chan",
    time: datetime = TIME,
    text: str | None = "hello",
    media: Photo | AbsentMedia | Poll | None = None,
    reply_to: int | None = None,
    photo_size: tuple[int, int] | None = None,
    edited: bool = False,
) -> Seen:
    return Seen(
        MessageObservation(source, message_id, time, Content(text, media), reply_to),
        photo_size,
        edited,
    )


def photo(
    message_id: int,
    path: str,
    size: tuple[int, int] | None,
    text: str | None = "hello",
) -> Seen:
    return seen(message_id, media=Photo(path), photo_size=size, text=text)


def fields_of(export: Seen, live: Seen) -> tuple[str, ...]:
    comparison = compare([export], [live])
    assert len(comparison.differences) == 1
    return comparison.differences[0].fields


def test_equal_sequences_are_the_same() -> None:
    side = [seen(1), seen(2, text="two")]

    comparison = compare(side, list(side))

    assert comparison.same
    assert comparison.messages == 2
    assert statement(comparison)[0] == "Same meaning as the export in all 2 messages."


def test_the_same_instant_at_another_offset_is_the_same() -> None:
    moscow = timezone(timedelta(hours=3))
    export = seen(1, time=TIME)
    live = seen(1, time=TIME.astimezone(moscow))

    assert compare([export], [live]).same


def test_a_different_instant_names_time() -> None:
    assert fields_of(seen(1), seen(1, time=TIME + timedelta(seconds=1))) == ("time",)


def test_a_differing_text_names_text() -> None:
    assert fields_of(seen(1), seen(1, text="other")) == ("text",)


def test_a_differing_reply_names_reply() -> None:
    assert fields_of(seen(1, reply_to=3), seen(1, reply_to=4)) == ("reply",)


def test_a_differing_source_names_source() -> None:
    assert fields_of(seen(1), seen(1, source="other")) == ("source",)


def test_a_differing_kind_of_media_names_media() -> None:
    export = photo(1, "photos/a.jpg", (10, 10))
    live = seen(1, media=AbsentMedia("file"))

    assert fields_of(export, live) == ("media",)


def test_absent_media_of_another_kind_names_media() -> None:
    export = seen(1, media=AbsentMedia("video"))
    live = seen(1, media=AbsentMedia("file"))

    assert fields_of(export, live) == ("media",)


def test_media_against_none_names_media() -> None:
    assert fields_of(seen(1, media=AbsentMedia("file")), seen(1)) == ("media",)


def test_a_differing_poll_answer_names_media() -> None:
    export = seen(1, media=Poll("Up?", ("yes", "no")))
    live = seen(1, media=Poll("Up?", ("yes", "maybe")))

    assert fields_of(export, live) == ("media",)


def test_an_equal_poll_is_the_same() -> None:
    export = seen(1, media=Poll("Up?", ("yes", "no")))
    live = seen(1, media=Poll("Up?", ("yes", "no")))

    assert compare([export], [live]).same


def test_unequal_photo_sizes_name_photo_size() -> None:
    export = photo(1, "a.jpg", (1280, 720))
    live = photo(1, "b.jpg", (320, 180))

    assert fields_of(export, live) == ("photo size",)


def test_an_unknown_photo_size_names_photo_size() -> None:
    assert fields_of(photo(1, "a", (10, 10)), photo(1, "b", None)) == ("photo size",)
    assert fields_of(photo(1, "a", None), photo(1, "b", None)) == ("photo size",)


def test_photos_with_different_paths_and_equal_sizes_are_the_same() -> None:
    export = photo(1, "export/photos/a.jpg", (1280, 720))
    live = photo(1, "/tmp/live/b.jpg", (1280, 720))

    assert compare([export], [live]).same


def test_fields_come_in_the_closed_order() -> None:
    export = seen(1, text="a", reply_to=1, source="x")
    live = seen(
        1,
        text="b",
        reply_to=2,
        source="y",
        time=TIME + timedelta(hours=1),
        media=AbsentMedia("file"),
    )

    assert fields_of(export, live) == ("source", "time", "text", "reply", "media")


def test_a_message_only_in_the_export_is_missing_live() -> None:
    comparison = compare([seen(1), seen(2)], [seen(1)])

    assert comparison.messages == 2
    assert [(d.message_id, d.fields) for d in comparison.differences] == [
        (2, ("missing live",))
    ]
    assert comparison.differences[0].live is None


def test_a_message_only_live_is_missing_in_export() -> None:
    comparison = compare([seen(1)], [seen(1), seen(2)])

    assert comparison.messages == 2
    assert [(d.message_id, d.fields) for d in comparison.differences] == [
        (2, ("missing in export",))
    ]
    assert comparison.differences[0].export is None


def test_edited_counts_the_live_side_only() -> None:
    export = [seen(1, edited=True), seen(2)]
    live = [seen(1, edited=True), seen(2, edited=True), seen(3)]

    assert compare(export, live).edited == 2


def test_the_statement_has_its_five_parts_in_order_on_a_difference() -> None:
    export = [seen(1), seen(2, text="a"), seen(3)]
    live = [seen(1), seen(2, text="b"), seen(4)]

    lines = statement(compare(export, live))

    assert lines == (
        "Differs from the export in 3 of 4 messages.",
        "Message 2: text",
        "Message 3: missing live",
        "Message 4: missing in export",
        *TAIL,
    )


def test_a_systematic_photo_size_difference_is_one_cause_line() -> None:
    export = [photo(5, "a", (1280, 720)), photo(3, "b", (800, 600)), seen(7)]
    live = [
        photo(5, "x", (320, 180)),
        photo(3, "y", (240, 180)),
        seen(7, text="changed"),
    ]

    lines = statement(compare(export, live))

    assert lines == (
        "Differs from the export in 3 of 3 messages.",
        "All 2 photo messages differ in pixel size alone; the first, message 3, "
        "is 800x600 in the export and 240x180 live.",
        "Message 7: text",
        *TAIL,
    )


def test_the_cause_line_says_unknown_for_a_missing_size() -> None:
    export = [photo(1, "a", None)]
    live = [photo(1, "b", (320, 180))]

    lines = statement(compare(export, live))

    assert lines[1] == (
        "All 1 photo messages differ in pixel size alone; the first, message 1, "
        "is unknown in the export and 320x180 live."
    )


def test_one_agreeing_photo_message_gives_per_message_lines() -> None:
    export = [photo(1, "a", (1280, 720)), photo(2, "b", (1280, 720))]
    live = [photo(1, "x", (320, 180)), photo(2, "y", (1280, 720))]

    lines = statement(compare(export, live))

    assert lines == (
        "Differs from the export in 1 of 2 messages.",
        "Message 1: photo size",
        *TAIL,
    )


def test_a_photo_message_also_differing_in_text_gives_per_message_lines() -> None:
    export = [photo(1, "a", (1280, 720)), photo(2, "b", (1280, 720), text="one")]
    live = [photo(1, "x", (320, 180)), photo(2, "y", (320, 180), text="two")]

    lines = statement(compare(export, live))

    assert lines == (
        "Differs from the export in 2 of 2 messages.",
        "Message 1: photo size",
        "Message 2: text, photo size",
        *TAIL,
    )
