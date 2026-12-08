import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from analyst.adapters.telegram import SavedExportReader, UnrecognizedExportInputError
from analyst.domain.channel import (
    AbsentMedia,
    Content,
    MessageObservation,
    Photo,
    Poll,
)
from analyst.ports import SourceObservationProtocol

SAMPLE = (
    Path(__file__).parents[1] / "reference/telegram-signals/ChatExport_2026-11-02_sample"
)
PLUS_SIX = timezone(timedelta(hours=6))


def read_sample(channel_id: int | None = None) -> dict[int, MessageObservation]:
    source: SourceObservationProtocol = SavedExportReader(SAMPLE, channel_id)
    items = tuple(source.observations())
    assert all(isinstance(item, MessageObservation) for item in items)
    return {item.message_id: item for item in items}


@pytest.fixture(scope="module")
def sample() -> dict[int, MessageObservation]:
    return read_sample()


def test_text_and_photo_of_first_message(sample: dict[int, MessageObservation]) -> None:
    item = sample[8700]
    assert item.time == datetime(2026, 1, 5, 20, 21, 32, tzinfo=PLUS_SIX)
    assert item.content.text == "📌 1000PEPE / USDT - 1D\n\nОтложка\n\n#1000pepe_l_25"
    assert item.content.media == Photo("photos/photo_5759@05-01-2026_20-21-32.jpg")
    assert item.reply_to is None


def test_shared_photo_keeps_each_messages_own_time(
    sample: dict[int, MessageObservation],
) -> None:
    first, second = sample[8865], sample[8866]
    assert first.content.media == second.content.media
    assert isinstance(first.content.media, Photo)
    assert first.time == datetime(2026, 4, 11, 20, 52, 53, tzinfo=PLUS_SIX)
    assert second.time == datetime(2026, 4, 11, 20, 53, 14, tzinfo=PLUS_SIX)


def test_replies_in_both_forms(sample: dict[int, MessageObservation]) -> None:
    assert sample[8906].reply_to == 8898
    assert sample[8752].reply_to == 8714
    assert sample[8824].reply_to == 8823


def test_inner_spacing_is_kept(sample: dict[int, MessageObservation]) -> None:
    text = sample[8752].content.text
    assert text is not None
    assert text.startswith("#chz_l_4  - поменял")


def test_tags_dropped_text_kept(sample: dict[int, MessageObservation]) -> None:
    text_9278 = sample[9278].content.text
    assert text_9278 is not None
    assert "• НОВЫХ торговых" in text_9278
    assert sample[9175].content.text == (
        "#link_l_11 - закрыл второй тейк\n\nСделка закрыта ✔\n\n"
        "+1.5 СП (в сделке было 2СП)"
    )


def test_absent_media_and_poll(sample: dict[int, MessageObservation]) -> None:
    assert sample[8787].content == Content(None, AbsentMedia("voice message"))
    assert sample[9281].content.media == AbsentMedia("file")
    assert sample[9281].content.text is not None
    assert sample[9282].content.media == AbsentMedia("video")
    assert sample[9282].content.text is not None
    assert sample[9285].content == Content(
        "Сначала прослушайте аудио-сообщение выше",
        Poll(
            "Нужны новые сделки по альте даже если BTC не выполнил условия выхода из боковика?",
            ("Да", "Нет"),
        ),
    )


def test_joined_block_has_own_time_reply_and_photo(
    sample: dict[int, MessageObservation],
) -> None:
    item = sample[9240]
    assert item.time == datetime(2026, 9, 25, 17, 50, 24, tzinfo=PLUS_SIX)
    assert item.reply_to == 9236
    assert item.content.media == Photo("photos/photo_6196@25-09-2026_17-50-24.jpg")


def test_ids_match_independent_scan_in_order() -> None:
    expected: list[int] = []
    for name in ("messages8.html", "messages9.html"):
        raw = (SAMPLE / name).read_text(encoding="utf-8")
        expected += [
            int(found)
            for found in re.findall(r'class="message default[^"]*" id="message(\d+)"', raw)
        ]
    source: SourceObservationProtocol = SavedExportReader(SAMPLE)
    ids = [item.message_id for item in source.observations()]
    assert ids == expected
    assert ids == sorted(set(ids))
    assert all(message_id > 0 for message_id in ids)


def test_source_from_channel_id_or_title() -> None:
    assert {item.source for item in read_sample(-100123).values()} == {"-100123"}
    assert {item.source for item in read_sample().values()} == {"Traders team by Mozart"}


def test_naive_time_is_rejected() -> None:
    with pytest.raises(ValueError):
        MessageObservation("s", 1, datetime(2026, 1, 1), Content(None, None), None)


PAGE = """<!DOCTYPE html>
<html><head><meta charset="utf-8"/><link href="css/style.css" rel="stylesheet"/></head>
<body><div class="page_wrap"><div class="page_header"><div class="content">
<div class="text bold">
Synthetic channel 
</div></div></div>
<div class="page_body chat_page"><div class="history">
{blocks}
</div></div></div></body></html>
"""


def message(
    message_id: int,
    *,
    time: str = "01.02.2026 10:11:12 UTC+00:00",
    reply: str | None = None,
    media: str | None = None,
    text: str | None = None,
    extra: str = "",
) -> str:
    parts = [f'<div class="pull_right date details" title="{time}">10:11</div>']
    if reply is not None:
        parts.append(f'<div class="reply_to details">In reply to <a href="{reply}">this message</a></div>')
    if media is not None:
        parts.append(f'<div class="media_wrap clearfix">{media}</div>')
    if text is not None:
        parts.append(f'<div class="text">\n{text}\n   </div>')
    parts.append(extra)
    body = "\n".join(parts)
    return (
        f'<div class="message default clearfix" id="message{message_id}">'
        f'<div class="body">{body}</div></div>'
    )


def write_page(root: Path, name: str, *blocks: str) -> None:
    (root / name).write_text(PAGE.format(blocks="\n".join(blocks)), encoding="utf-8")


def read(root: Path) -> tuple[MessageObservation, ...]:
    source: SourceObservationProtocol = SavedExportReader(root)
    return tuple(source.observations())


def test_pages_are_read_in_numeric_order(tmp_path: Path) -> None:
    write_page(tmp_path, "messages10.html", message(30, text="c"))
    write_page(tmp_path, "messages9.html", message(10, text="a"), message(20, text="b"))
    (tmp_path / "notes.html").write_text("ignored", encoding="utf-8")
    assert [item.message_id for item in read(tmp_path)] == [10, 20, 30]


def test_negative_offset_applies_to_hours_and_minutes(tmp_path: Path) -> None:
    write_page(tmp_path, "messages.html", message(1, time="01.02.2026 10:11:12 UTC-03:30"))
    (item,) = read(tmp_path)
    assert item.time.utcoffset() == -timedelta(hours=3, minutes=30)


def test_entities_decode(tmp_path: Path) -> None:
    write_page(tmp_path, "messages.html", message(1, text="a &lt;b&gt; &amp; c &#x41;"))
    (item,) = read(tmp_path)
    assert item.content.text == "a <b> & c A"


def test_void_image_does_not_shift_blocks(tmp_path: Path) -> None:
    photo = '<a class="photo_wrap" href="photos/p.jpg"><img class="photo" src="t.jpg"/></a>'
    write_page(
        tmp_path,
        "messages.html",
        message(1, media=photo, text="one"),
        message(2, reply="#go_to_message1", text="two<br>lines"),
    )
    first, second = read(tmp_path)
    assert first.content == Content("one", Photo("photos/p.jpg"))
    assert second.content == Content("two\nlines", None)
    assert second.reply_to == 1


def test_empty_root_names_the_root(tmp_path: Path) -> None:
    with pytest.raises(UnrecognizedExportInputError, match=re.escape(str(tmp_path))):
        read(tmp_path)


def test_missing_title_names_the_page(tmp_path: Path) -> None:
    (tmp_path / "messages.html").write_text(
        '<div class="history"></div>', encoding="utf-8"
    )
    with pytest.raises(UnrecognizedExportInputError, match="messages.html"):
        read(tmp_path)


def test_identity_is_the_title_every_observation_carries() -> None:
    reader = SavedExportReader(SAMPLE)
    assert reader.identity == "Traders team by Mozart"
    assert all(item.source == reader.identity for item in reader.observations())


def test_identity_is_the_configured_channel() -> None:
    assert SavedExportReader(SAMPLE, 12345).identity == "12345"


def test_identity_without_a_title_fails_like_the_observations(tmp_path: Path) -> None:
    (tmp_path / "messages.html").write_text(
        '<div class="history"></div>', encoding="utf-8"
    )
    reader = SavedExportReader(tmp_path)
    with pytest.raises(UnrecognizedExportInputError, match="messages.html") as identity:
        reader.identity
    with pytest.raises(UnrecognizedExportInputError) as observed:
        reader.observations()
    assert str(identity.value) == str(observed.value)


VOICE = (
    '<div class="media clearfix pull_left media_voice_message"><div class="body">'
    '<div class="description">{description}</div></div></div>'
)


@pytest.mark.parametrize(
    "block",
    [
        '<div class="message service" id="message77"><div class="body details">odd</div></div>',
        message(78, extra='<div class="mystery">?</div>'),
        message(79, media='<div class="media_unknown"></div>'),
        message(
            80,
            media=VOICE.format(description='<a href="x">Not included</a>'),
        ),
        message(81, time="soon"),
        message(82, time="31.02.2026 10:11:12 UTC+00:00"),
        message(83, reply="https://example.com/#go_to_message5", text="x"),
    ],
)
def test_unrecognized_input_names_page_and_block(tmp_path: Path, block: str) -> None:
    write_page(tmp_path, "messages9.html", block)
    block_id = re.search(r'id="(message\d+)"', block)
    assert block_id is not None
    with pytest.raises(UnrecognizedExportInputError) as caught:
        read(tmp_path)
    assert "messages9.html" in str(caught.value)
    assert block_id.group(1) in str(caught.value)
