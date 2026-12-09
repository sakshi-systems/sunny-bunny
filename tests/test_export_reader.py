"""The saved-export reader on small synthetic HTML fragments.

Each fragment mirrors what Telegram Desktop's exporter writes (``export_output_html.cpp``): the class
names, the nesting and the formatting newline and indent around a text block. The canonical export
holds no edit, forward or missing photo, so these shapes are asserted here rather than on the corpus.
"""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import pytest

from analyst.adapters.telegram.export import (
    ExportFormatError,
    ExportReader,
    is_photo_reference,
    parse_date_title,
)
from analyst.domain.channel import (
    EDIT_TIME_UNKNOWN,
    PHOTO_FILE_MISSING,
    MediaReference,
    SourceObservation,
)
from analyst.ports import SourceObservationProtocol

DATE_TITLE = "05.01.2026 20:21:32 UTC+06:00"
DATE_UTC = datetime(2026, 1, 5, 14, 21, 32, tzinfo=UTC)
USERPIC = '<div class="pull_left userpic_wrap"><div class="userpic userpic1"><div class="initials">T</div></div></div>'


def message_html(
    message_id: int,
    *,
    classes: str = "default clearfix",
    title: str = DATE_TITLE,
    shown: str = "20:21",
    reply: str | None = None,
    media: str = "",
    text: str | None = None,
    header: str = "",
    footer: str = "",
) -> str:
    """One ``div.message`` block laid out as the exporter writes it."""
    wrapped = "joined" not in classes
    parts = [f'<div class="message {classes}" id="message{message_id}">\n']
    if wrapped:
        parts.append(f"{USERPIC}\n")
    parts.append('<div class="body">\n')
    parts.append(f'<div class="pull_right date details" title="{title}">\n{shown}\n</div>\n')
    if wrapped:
        parts.append('<div class="from_name">\nTraders team by Mozart \n</div>\n')
    parts.append(header)
    if reply is not None:
        parts.append(f'<div class="reply_to details">\nIn reply to {reply}\n</div>\n')
    if media:
        parts.append(f'<div class="media_wrap clearfix">\n{media}\n</div>\n')
    if text is not None:
        parts.append(f'<div class="text">\n{text}\n       </div>\n')
    parts.append(footer)
    parts.append("</div>\n</div>\n")
    return "".join(parts)


def service_html(message_id: int, text: str) -> str:
    return f'<div class="message service" id="message{message_id}">\n<div class="body details">\n{text}\n</div>\n</div>\n'


def photo_html(name: str = "photo_1@05-01-2026_20-21-32") -> str:
    return (
        f'<a class="photo_wrap clearfix pull_left" href="photos/{name}.jpg">\n'
        f'<img class="photo" src="photos/{name}_thumb.jpg" style="width: 260px; height: 207px"/>\n</a>\n'
    )


def page(*blocks: str) -> str:
    return (
        "<!DOCTYPE html>\n<html>\n <head>\n  <meta charset=\"utf-8\"/>\n<title>Exported Data</title>\n"
        '  <link href="css/style.css" rel="stylesheet"/>\n  <script src="js/script.js" type="text/javascript">\n\n  </script>\n'
        " </head>\n <body onload=\"CheckLocation();\">\n  <div class=\"page_wrap\">\n   <div class=\"page_header\">\n"
        '    <div class="content">\n     <div class="text bold">\nTraders team by Mozart \n     </div>\n    </div>\n   </div>\n'
        '   <div class="page_body chat_page">\n    <div class="history">\n\n     '
        + "\n     ".join(blocks)
        + '\n    </div>\n   </div>\n  </div>\n </body>\n\n</html>\n'
    )


def write_export(tmp_path: Path, pages: dict[str, str]) -> Path:
    for name, html in pages.items():
        (tmp_path / name).write_text(html, encoding="utf-8")
    return tmp_path


def read(tmp_path: Path, pages: dict[str, str]) -> list[SourceObservation]:
    return list(ExportReader(write_export(tmp_path, pages)).observations())


def single(tmp_path: Path, block: str) -> SourceObservation:
    observations = read(tmp_path, {"messages.html": page(block)})
    assert len(observations) == 1
    return observations[0]


def photo_dir(tmp_path: Path, *names: str) -> None:
    photos = tmp_path / "photos"
    photos.mkdir()
    for name in names:
        (photos / name).write_bytes(b"\xff\xd8jpeg")


# --- The reader is a source -------------------------------------------------------------------------

def test_the_reader_satisfies_the_intake_port() -> None:
    source: SourceObservationProtocol = ExportReader(Path("."))
    assert callable(source.observations)


# --- Date titles (OBS-5) ------------------------------------------------------------------------------

@pytest.mark.parametrize(
    ("title", "expected"),
    [
        (DATE_TITLE, DATE_UTC),
        ("05.01.2026 00:00:00 UTC+06:00", datetime(2026, 1, 4, 18, 0, tzinfo=UTC)),
        ("31.12.2025 23:59:59 UTC-08:00", datetime(2026, 1, 1, 7, 59, 59, tzinfo=UTC)),
        ("01.01.2026 05:45:16 UTC+05:45", datetime(2026, 1, 1, 0, 0, 16, tzinfo=UTC)),
    ],
)
def test_date_titles_convert_to_aware_utc(title: str, expected: datetime) -> None:
    parsed = parse_date_title(title)
    assert parsed == expected
    assert parsed.tzinfo == UTC


@pytest.mark.parametrize("title", ["", "05.01.2026 20:21:32", "05.01.2026 20:21:32 MSK", "yesterday", "05.13.2026 20:21:32 UTC+06:00"])
def test_unparsable_date_titles_are_export_errors(title: str) -> None:
    with pytest.raises(ExportFormatError):
        parse_date_title(title)


# --- The edit marker (OBS-2) ----------------------------------------------------------------------------

@pytest.mark.parametrize("label", ['<span class="edited">(edited)</span>', '<span class="edited">edited</span>'])
def test_edit_marker_is_carried_with_its_time_unset(tmp_path: Path, label: str) -> None:
    observation = single(tmp_path, message_html(8700, text=f"Text<br><br>#tag {label}"))
    assert observation.edited is True
    assert observation.edited_at is None
    assert observation.observed_at == observation.sent_at == DATE_UTC
    assert observation.markers == (EDIT_TIME_UNKNOWN,)
    assert observation.text == "Text\n\n#tag"


def test_edit_word_in_the_date_block_marks_the_revision_edited(tmp_path: Path) -> None:
    observation = single(tmp_path, message_html(8700, title=f"{DATE_TITLE} edited", text="Text"))
    assert observation.edited is True
    assert observation.markers == (EDIT_TIME_UNKNOWN,)

    observation = single(tmp_path, message_html(8700, shown="20:21 (edited)", text="Text"))
    assert observation.edited is True


def test_the_word_edited_in_the_text_is_content_not_a_marker(tmp_path: Path) -> None:
    observation = single(tmp_path, message_html(8700, text="Отложка (edited)"))
    assert observation.edited is False
    assert observation.markers == ()
    assert observation.text == "Отложка (edited)"


def test_an_unedited_message_carries_no_edit_marker(tmp_path: Path) -> None:
    observation = single(tmp_path, message_html(8700, text="Text"))
    assert observation.edited is False
    assert observation.edited_at is None
    assert observation.markers == ()


# --- Forwarded messages ---------------------------------------------------------------------------------

FORWARDED_HEADER = (
    '<div class="pull_left forwarded userpic_wrap"><div class="userpic userpic2"><div class="initials">O</div></div></div>\n'
    '<div class="forwarded body">\n<div class="from_name">\nOriginal Author'
    ' <span class="date details" title="01.01.2026 10:00:00 UTC+03:00"> 01.01.2026 10:00:00 UTC+03:00</span>\n</div>\n'
)


def test_forwarded_message_keeps_its_own_send_time_and_the_forwarded_text(tmp_path: Path) -> None:
    photo_dir(tmp_path, "photo_9.jpg")
    observation = single(
        tmp_path,
        message_html(
            8700,
            header=FORWARDED_HEADER,
            reply='<a href="#go_to_message1" onclick="return GoToMessage(1)">this message</a>',
            media=photo_html("photo_9"),
            text="Forwarded text<br>second line",
            footer="</div>\n",
        ),
    )
    assert observation.forwarded is True
    assert observation.sent_at == DATE_UTC  # the message's date block, not the forwarded header's
    assert observation.text == "Forwarded text\nsecond line"
    assert observation.reply_to == 1
    assert observation.media == (MediaReference(kind="photo", path="photos/photo_9.jpg"),)
    assert observation.markers == ()


def test_an_unforwarded_message_is_not_flagged(tmp_path: Path) -> None:
    assert single(tmp_path, message_html(8700, text="Text")).forwarded is False


# --- Photos and missing files (OBS-6) ----------------------------------------------------------------------

def test_a_photo_reference_whose_file_is_missing_is_kept_and_marked(tmp_path: Path) -> None:
    (tmp_path / "photos").mkdir()
    observation = single(tmp_path, message_html(8700, media=photo_html(), text="Text"))
    assert observation.media == (MediaReference(kind="photo", path="photos/photo_1@05-01-2026_20-21-32.jpg"),)
    assert observation.photos == observation.media
    assert observation.markers == (PHOTO_FILE_MISSING,)
    assert observation.voice is False


def test_a_photo_reference_whose_file_is_present_carries_no_marker(tmp_path: Path) -> None:
    photo_dir(tmp_path, "photo_1@05-01-2026_20-21-32.jpg")
    observation = single(tmp_path, message_html(8700, media=photo_html(), text="Text"))
    assert observation.markers == ()
    assert observation.photos == (MediaReference(kind="photo", path="photos/photo_1@05-01-2026_20-21-32.jpg"),)


def test_a_photo_the_export_did_not_download_is_a_reference_without_a_path(tmp_path: Path) -> None:
    media = (
        '<div class="media clearfix pull_left media_photo">\n<div class="fill pull_left">\n</div>\n'
        '<div class="body">\n<div class="title bold">\nPhoto\n</div>\n'
        '<div class="description">\nNot included, change data exporting settings to download.\n</div>\n'
        '<div class="status details">\n1280x720, 2.3 MB\n</div>\n</div>\n</div>\n'
    )
    observation = single(tmp_path, message_html(8700, media=media))
    assert observation.media == (MediaReference(kind="photo", path=None),)
    assert observation.markers == (PHOTO_FILE_MISSING,)


def test_an_album_is_several_photo_references_under_one_observation(tmp_path: Path) -> None:
    photo_dir(tmp_path, "photo_1.jpg", "photo_2.jpg")
    observation = single(tmp_path, message_html(8700, media=photo_html("photo_1") + "\n" + photo_html("photo_2"), text=None))
    assert [reference.path for reference in observation.photos] == ["photos/photo_1.jpg", "photos/photo_2.jpg"]
    assert observation.markers == ()
    assert observation.text == ""


@pytest.mark.parametrize(
    ("href", "expected"),
    [
        ("photos/photo_5759@05-01-2026_20-21-32.jpg", True),
        ("photos/photo_5759@05-01-2026_20-21-32_thumb.jpg", False),
        ("images/media_photo.png", False),
        ("", False),
    ],
)
def test_photo_references_exclude_thumbs_and_ui_images(href: str, expected: bool) -> None:
    assert is_photo_reference(href) is expected


def test_thumbs_and_emoji_images_are_never_references(tmp_path: Path) -> None:
    photo_dir(tmp_path, "photo_1@05-01-2026_20-21-32.jpg")
    observation = single(
        tmp_path,
        message_html(
            8700,
            media='<a class="photo_wrap clearfix pull_left" href="photos/photo_1@05-01-2026_20-21-32.jpg">'
            '<img class="photo" src="photos/photo_1@05-01-2026_20-21-32_thumb.jpg"/></a>',
            text='<img class="emoji" src="images/emoji/1.png"/> Text <a href="" onclick="return ShowNotLoadedEmoji();">✔️</a>',
        ),
    )
    assert [reference.path for reference in observation.media] == ["photos/photo_1@05-01-2026_20-21-32.jpg"]
    assert observation.text == " Text ✔️"


# --- Replies (OBS-7) ----------------------------------------------------------------------------------------

def test_cross_page_reply_link_is_resolved(tmp_path: Path) -> None:
    observation = single(tmp_path, message_html(8906, reply='<a href="messages8.html#go_to_message8898">this message</a>', text="Text"))
    assert observation.reply_to == 8898


def test_same_page_reply_link_is_resolved(tmp_path: Path) -> None:
    observation = single(tmp_path, message_html(8701, reply='<a href="#go_to_message8700" onclick="return GoToMessage(8700)">this message</a>', text="Text"))
    assert observation.reply_to == 8700


def test_reply_into_another_chat_has_no_target_id(tmp_path: Path) -> None:
    observation = single(tmp_path, message_html(8701, reply="a message in another chat", text="Text"))
    assert observation.reply_to is None


def test_a_message_link_inside_the_text_is_not_a_reply(tmp_path: Path) -> None:
    observation = single(
        tmp_path,
        message_html(8712, text='см. <a href="messages8.html#go_to_message8700">этот пост</a> и <a href="https://t.me/c/1444303154/647">здесь</a>'),
    )
    assert observation.reply_to is None
    assert observation.text == "см. этот пост и здесь"


def test_a_reply_quote_is_not_message_text(tmp_path: Path) -> None:
    reply = '<a href="#go_to_message8700" onclick="return GoToMessage(8700)">this message</a><div class="quote">quoted preview</div>'
    observation = single(tmp_path, message_html(8701, reply=reply, text="Text"))
    assert observation.reply_to == 8700
    assert observation.text == "Text"


# --- Messages without text; voice, file, video and poll (OBS-6) ---------------------------------------------

VOICE_MEDIA = (
    '<div class="media clearfix pull_left media_voice_message">\n<div class="fill pull_left">\n</div>\n'
    '<div class="body">\n<div class="title bold">\nVoice message\n</div>\n'
    '<div class="description">\nNot included, change data exporting settings to download.\n</div>\n'
    '<div class="status details">\n07:52, 1.6 MB\n</div>\n</div>\n</div>\n'
)


def test_voice_message_carries_the_voice_marker_and_no_text(tmp_path: Path) -> None:
    observation = single(tmp_path, message_html(8787, media=VOICE_MEDIA))
    assert observation.voice is True
    assert observation.text == ""
    assert observation.media == (MediaReference(kind="voice", path=None),)
    assert observation.photos == ()


def test_message_with_no_text_block_has_empty_text(tmp_path: Path) -> None:
    photo_dir(tmp_path, "photo_1.jpg")
    observation = single(tmp_path, message_html(8700, media=photo_html("photo_1")))
    assert observation.text == ""
    assert observation.voice is False


def test_file_video_and_poll_media_kinds_are_recorded(tmp_path: Path) -> None:
    media = (
        '<div class="media clearfix pull_left media_video">\n<div class="fill pull_left">\n</div>\n<div class="body">\n'
        '<div class="title bold">\nVideo file\n</div>\n<div class="status details">\n08:42, 73.1 MB\n</div>\n</div>\n</div>\n'
        '<div class="media_poll">\n<div class="question bold">\nНужны новые сделки?</div>\n<div class="details">\nAnonymous poll\n</div>\n'
        '<div class="answer">\n- Да <span class="details">83 votes</span>\n</div>\n<div class="total details&#x09;">\n233 votes\n</div>\n</div>\n'
    )
    observation = single(tmp_path, message_html(9282, media=media, text="Если у вас не грузится"))
    assert observation.media == (MediaReference(kind="video", path=None), MediaReference(kind="poll", path=None))
    assert observation.text == "Если у вас не грузится"


def test_a_downloaded_file_keeps_its_link(tmp_path: Path) -> None:
    media = (
        '<a class="media clearfix pull_left block_link media_file" href="files/tk23%20intro.mp4">\n'
        '<div class="body">\n<div class="title bold">\ntk23 intro.mp4\n</div>\n</div>\n</a>\n'
    )
    observation = single(tmp_path, message_html(9281, media=media))
    assert observation.media == (MediaReference(kind="file", path="files/tk23%20intro.mp4"),)


# --- Text fidelity ------------------------------------------------------------------------------------------

def test_text_keeps_line_breaks_spaces_and_reduces_hashtags_to_plain_tags(tmp_path: Path) -> None:
    text = (
        "📌 <strong>1000PEPE / USDT - 1D</strong><br><br>Отложка<br><br>"
        '<a href="" onclick="return ShowHashtag(&quot;1000pepe_l_25&quot;)">#1000pepe_l_25</a>'
    )
    observation = single(tmp_path, message_html(8700, text=text))
    assert observation.text == "📌 1000PEPE / USDT - 1D\n\nОтложка\n\n#1000pepe_l_25"


def test_text_between_inline_tags_keeps_its_space_and_entities(tmp_path: Path) -> None:
    observation = single(tmp_path, message_html(8700, text="a</strong> <strong>b &amp; c &#39;d&#39;<em>e</em>"))
    assert observation.text == "a b & c 'd'e"


def test_text_that_starts_with_a_tag_or_break_keeps_its_own_lines(tmp_path: Path) -> None:
    observation = single(tmp_path, message_html(8700, text='<a href="" onclick="return ShowHashtag(&quot;t&quot;)">#t</a> - line<br>next'))
    assert observation.text == "#t - line\nnext"
    observation = single(tmp_path, message_html(8700, text="<br>after a leading break"))
    assert observation.text == "\nafter a leading break"
    observation = single(tmp_path, message_html(8700, text="ends with a break<br>"))
    assert observation.text == "ends with a break\n"


def test_a_code_block_keeps_its_inner_newlines(tmp_path: Path) -> None:
    observation = single(tmp_path, message_html(8700, text="code:<br><pre><code>line 1\n  line 2</code></pre>"))
    assert observation.text == "code:\nline 1\n  line 2"


def test_service_blocks_never_become_observations(tmp_path: Path) -> None:
    observations = read(
        tmp_path,
        {
            "messages.html": page(
                message_html(9278, text="Pinned post"),
                service_html(9279, 'Traders team by Mozart pinned <a href="#go_to_message9278" onclick="return GoToMessage(9278)">this message</a>'),
                message_html(9280, classes="default clearfix joined", text="#info"),
                service_html(-1083, "31 October 2026"),
            )
        },
    )
    assert [observation.id for observation in observations] == [9278, 9280]


def test_joined_flag_is_carried(tmp_path: Path) -> None:
    observations = read(
        tmp_path,
        {"messages.html": page(message_html(8700, text="a"), message_html(8703, classes="default clearfix joined", text="b"))},
    )
    assert [observation.joined for observation in observations] == [False, True]
    assert observations[1].text == "b"


# --- Pages, order and invalid exports ---------------------------------------------------------------------------

def test_pages_are_read_in_page_order_and_document_order(tmp_path: Path) -> None:
    observations = read(
        tmp_path,
        {
            "messages10.html": page(message_html(3001, text="c3"), message_html(3002, text="c4")),
            "messages.html": page(message_html(1001, text="a1")),
            "messages2.html": page(message_html(2001, text="b1"), message_html(2002, text="b2")),
            "messages_old.html": page(message_html(9999, text="ignored")),
            "result.html": page(message_html(8888, text="ignored")),
        },
    )
    assert [observation.id for observation in observations] == [1001, 2001, 2002, 3001, 3002]
    assert [path.name for path in ExportReader(tmp_path).pages()] == ["messages.html", "messages2.html", "messages10.html"]


def test_construction_is_inert_and_errors_surface_on_read(tmp_path: Path) -> None:
    reader = ExportReader(tmp_path / "missing")
    with pytest.raises(ExportFormatError, match="not a directory"):
        list(reader.observations())


def test_a_broken_later_page_leaves_no_partial_stream(tmp_path: Path) -> None:
    write_export(tmp_path, {"messages.html": page(message_html(8700, text="a")), "messages2.html": "<html><body><p>broken</p></body></html>"})
    with pytest.raises(ExportFormatError, match="no Telegram message block"):
        list(ExportReader(tmp_path).observations())


def test_a_directory_without_pages_is_an_export_error(tmp_path: Path) -> None:
    (tmp_path / "photos").mkdir()
    (tmp_path / "notes.txt").write_text("not an export")
    with pytest.raises(ExportFormatError, match="no messages\\*\\.html page"):
        list(ExportReader(tmp_path).observations())


def test_a_page_without_message_blocks_is_an_export_error(tmp_path: Path) -> None:
    with pytest.raises(ExportFormatError, match="no Telegram message block"):
        read(tmp_path, {"messages.html": "<html><body><p>not telegram</p></body></html>"})


def test_a_channel_message_without_numeric_id_is_an_export_error(tmp_path: Path) -> None:
    block = '<div class="message default clearfix" id="message">\n<div class="body">\n<div class="pull_right date details" title="x">x</div>\n</div>\n</div>\n'
    with pytest.raises(ExportFormatError, match="no numeric id"):
        read(tmp_path, {"messages.html": page(block)})


def test_a_channel_message_without_date_is_an_export_error(tmp_path: Path) -> None:
    block = '<div class="message default clearfix" id="message8700">\n<div class="body">\n<div class="text">\nText\n</div>\n</div>\n</div>\n'
    with pytest.raises(ExportFormatError, match="no date block"):
        read(tmp_path, {"messages.html": page(block)})


def test_an_undecodable_page_is_an_export_error(tmp_path: Path) -> None:
    write_export(tmp_path, {"messages.html": "irrelevant"})
    (tmp_path / "messages.html").write_bytes(b"<html>\xff\xfe not utf-8</html>")
    with pytest.raises(ExportFormatError, match="cannot read"):
        list(ExportReader(tmp_path).observations())
