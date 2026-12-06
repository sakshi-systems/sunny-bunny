from collections.abc import Callable
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from analyst.adapters.telegram import ExportObservationSource, ExportReadError
from analyst.domain.channel import SourceObservation
from analyst.ports import SourceObservationProtocol, SourceReadError

FIXTURE_EXPORT = Path(__file__).parent / "fixtures" / "telegram_export"
ALMATY = timezone(timedelta(hours=6))

# The fixture's message ids in export order: the date separator and the pinned row are not observations.
EXPORT_ORDER = [8700, 8701, 8702, 8703, 8704, 8787, 8801, 8828, 8999, 8906, 8940, 9175, 9278]
JOINED = {8703, 8704, 8801, 8999, 8940}


@pytest.fixture(scope="module")
def observations() -> list[SourceObservation]:
    return list(ExportObservationSource(FIXTURE_EXPORT).observe())


@pytest.fixture(scope="module")
def by_id(observations: list[SourceObservation]) -> Callable[[int], SourceObservation]:
    index = {observation.message_id: observation for observation in observations}

    def lookup(message_id: int) -> SourceObservation:
        return index[message_id]

    return lookup


def test_reader_satisfies_the_source_port() -> None:
    assert isinstance(ExportObservationSource(FIXTURE_EXPORT), SourceObservationProtocol)


def test_messages_keep_export_order_and_skip_service_rows(observations: list[SourceObservation]) -> None:
    assert [observation.message_id for observation in observations] == EXPORT_ORDER


def test_times_stay_in_their_original_zone_and_never_go_backwards(observations: list[SourceObservation]) -> None:
    times = [observation.time for observation in observations]

    assert all(time.utcoffset() == timedelta(hours=6) for time in times)
    assert times == sorted(times)
    assert times[0] == datetime(2026, 1, 5, 20, 21, 32, tzinfo=ALMATY)
    assert times[0].isoformat() == "2026-01-05T20:21:32+06:00"
    assert times[-1].isoformat() == "2026-10-08T17:06:19+06:00"


def test_every_observation_comes_from_the_export_without_revision_markers(
    observations: list[SourceObservation],
) -> None:
    assert {observation.source for observation in observations} == {"export"}
    assert all(not observation.edited and not observation.deleted for observation in observations)


def test_first_message_keeps_its_text_lines_photo_and_time(by_id: Callable[[int], SourceObservation]) -> None:
    first = by_id(8700)

    assert first.text == "📌 1000PEPE / USDT - 1D\n\nОтложка\n\n#1000pepe_l_25"
    assert first.photo == "photos/photo_5759@05-01-2026_20-21-32.jpg"
    assert first.media == "photo"
    assert first.joined is False
    assert first.reply_to is None
    assert first.time == datetime(2026, 1, 5, 20, 21, 32, tzinfo=ALMATY)


def test_markup_is_dropped_and_entities_are_unescaped(by_id: Callable[[int], SourceObservation]) -> None:
    assert by_id(8702).text == "#btc_l_22 - по 97000$ закрыл 2/3 позы\n\nНа остаток тейк на 103890$\n\nСтоп в БУ"
    assert '"выиграть время"' in (by_id(8828).text or "")
    assert "(как написали где-то в новостях)" in (by_id(8801).text or "")
    assert "• НОВЫХ торговых идей" in (by_id(9278).text or "")
    assert by_id(9175).text == "#link_l_11 - закрыл второй тейк\n\nСделка закрыта ✔\n\n+1.5 СП (в сделке было 2СП)"
    assert "<" not in "".join(observation.text or "" for observation in (by_id(8700), by_id(8702), by_id(9278)))
    assert "&quot;" not in (by_id(8828).text or "")


def test_reply_targets_come_from_the_link_on_the_same_or_an_earlier_page(
    by_id: Callable[[int], SourceObservation],
) -> None:
    assert by_id(8700).reply_to is None
    assert by_id(8701).reply_to == 8700
    assert by_id(8702).reply_to == 8682
    assert by_id(8703).reply_to == 8702
    assert by_id(8906).reply_to == 8898
    assert by_id(9175).reply_to == 9071


def test_joined_is_read_from_the_export_class(observations: list[SourceObservation]) -> None:
    assert {observation.message_id for observation in observations if observation.joined} == JOINED


def test_voice_and_empty_text_messages_carry_no_text(by_id: Callable[[int], SourceObservation]) -> None:
    voice = by_id(8787)
    assert voice.text is None
    assert voice.photo is None
    assert voice.media == "voice"

    photo_only = by_id(8999)
    assert photo_only.text is None
    assert photo_only.photo == "photos/photo_5999@23-03-2026_19-30-00.jpg"
    assert photo_only.media == "photo"


def test_observe_reads_the_export_again_on_each_call() -> None:
    reader = ExportObservationSource(FIXTURE_EXPORT)

    assert list(reader.observe()) == list(reader.observe())


def _page(*blocks: str) -> str:
    return (
        "<!DOCTYPE html>\n<html><head><title>Exported Data</title></head><body>\n"
        '<div class="page_wrap"><div class="page_body chat_page"><div class="history">\n'
        + "\n".join(blocks)
        + "\n</div></div></div></body></html>\n"
    )


def _message(
    message_id: int,
    *,
    element_id: str | None = None,
    title: str | None = "05.01.2026 20:21:32 UTC+06:00",
    joined: bool = False,
    text: str | None = "Отложка",
    extra: str = "",
) -> str:
    classes = "message default clearfix joined" if joined else "message default clearfix"
    id_attribute = f' id="{element_id if element_id is not None else f"message{message_id}"}"'
    date = "" if title is None else f'<div class="pull_right date details" title="{title}">20:21</div>'
    text_div = "" if text is None else f'<div class="text">\n{text}\n       </div>'
    return f'<div class="{classes}"{id_attribute}>\n<div class="body">\n{date}\n{extra}{text_div}\n</div>\n</div>\n'


def _service(row_id: int, body: str) -> str:
    return f'<div class="message service" id="message{row_id}">\n<div class="body details">\n{body}\n</div>\n</div>\n'


def _write(tmp_path: Path, name: str, markup: str) -> Path:
    (tmp_path / name).write_text(markup, encoding="utf-8")
    return tmp_path


def test_pages_follow_telegrams_numbering_not_plain_name_order(tmp_path: Path) -> None:
    _write(tmp_path, "messages.html", _page(_message(1)))
    _write(tmp_path, "messages10.html", _page(_message(3)))
    _write(tmp_path, "messages2.html", _page(_message(2)))
    (tmp_path / "result.html").write_text(_page(_message(99)), encoding="utf-8")
    (tmp_path / "messages3.html.bak").write_text(_page(_message(98)), encoding="utf-8")

    ids = [observation.message_id for observation in ExportObservationSource(tmp_path).observe()]

    assert ids == [1, 2, 3]


def test_service_rows_with_links_are_not_observations_and_leak_no_reply(tmp_path: Path) -> None:
    pinned = _service(1, 'Traders team by Mozart pinned <a href="#go_to_message7" onclick="return GoToMessage(7)">this message</a>')
    _write(tmp_path, "messages.html", _page(_service(-1, "8 January 2026"), pinned, _message(7), _message(8, joined=True)))

    observations = list(ExportObservationSource(tmp_path).observe())

    assert [(o.message_id, o.reply_to) for o in observations] == [(7, None), (8, None)]


def test_reply_to_a_message_in_another_chat_has_no_target(tmp_path: Path) -> None:
    other_chat = _message(5, extra='<div class="reply_to details">\nIn reply to a message in another chat\n</div>\n')
    _write(tmp_path, "messages.html", _page(other_chat))

    observation = next(iter(ExportObservationSource(tmp_path).observe()))

    assert observation.reply_to is None


def test_media_titles_inside_a_block_are_not_the_message_text(tmp_path: Path) -> None:
    nested = _message(
        5,
        text=None,
        extra=(
            '<div class="media_wrap clearfix"><div class="title bold">\nVoice message\n</div>'
            '<div class="text">\nmedia caption\n</div></div>\n'
        ),
    )
    _write(tmp_path, "messages.html", _page(nested))

    observation = next(iter(ExportObservationSource(tmp_path).observe()))

    assert observation.text is None


def test_missing_directory_fails_when_observe_is_called(tmp_path: Path) -> None:
    with pytest.raises(ExportReadError, match="cannot read export directory"):
        ExportObservationSource(tmp_path / "missing").observe()


def test_directory_without_pages_is_unreadable(tmp_path: Path) -> None:
    (tmp_path / "result.html").write_text("<html></html>", encoding="utf-8")

    with pytest.raises(ExportReadError, match="no Telegram export pages"):
        ExportObservationSource(tmp_path).observe()


def test_a_file_in_place_of_the_directory_is_unreadable(tmp_path: Path) -> None:
    export = tmp_path / "messages.html"
    export.write_text(_page(_message(1)), encoding="utf-8")

    with pytest.raises(SourceReadError, match="cannot read export directory"):
        ExportObservationSource(export).observe()


@pytest.mark.parametrize(
    ("block", "reason"),
    [
        (_message(8700, element_id="", title=None), "message \\(no id\\): message block has no usable id"),
        (_message(8700, title=None), "message8700: message block has no date title"),
        (_message(8700, title="yesterday"), "message8700: unreadable date title 'yesterday'"),
        (_message(-5), "message-5: message block has no usable id"),
    ],
)
def test_a_message_block_the_reader_cannot_read_fails_with_its_location(
    tmp_path: Path,
    block: str,
    reason: str,
) -> None:
    _write(tmp_path, "messages.html", _page(_message(1), block))

    with pytest.raises(ExportReadError, match=reason) as exc_info:
        list(ExportObservationSource(tmp_path).observe())

    assert "messages.html" in str(exc_info.value)


def test_a_page_that_ends_inside_a_block_is_truncated(tmp_path: Path) -> None:
    (tmp_path / "messages.html").write_text(_page(_message(1))[:-40], encoding="utf-8")

    with pytest.raises(ExportReadError, match="messages.html: page ends inside message block 'message1'"):
        list(ExportObservationSource(tmp_path).observe())


def test_a_page_that_is_not_utf8_is_unreadable(tmp_path: Path) -> None:
    (tmp_path / "messages.html").write_bytes(b"<html>\xff\xfe</html>")

    with pytest.raises(ExportReadError, match="cannot read export page"):
        list(ExportObservationSource(tmp_path).observe())


def test_an_empty_page_yields_nothing(tmp_path: Path) -> None:
    _write(tmp_path, "messages.html", _page())

    assert list(ExportObservationSource(tmp_path).observe()) == []
