"""Tests for the Telegram HTML export reader on synthetic mini-pages."""

from __future__ import annotations

import json
import sys
from dataclasses import FrozenInstanceError
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from analyst.adapters.cli.observations import main as cli_main
from analyst.adapters.telegram.export_html import read_export
from analyst.domain.channel.observation import SourceObservation

_DATE_PLUS_6 = "05.01.2026 20:21:32 UTC+06:00"
_DEFAULT_TEXT = (
    "📌 <strong>1000PEPE / USDT - 1D</strong><br><br>"
    "Отложка<br><br><a href='https://t.example/h'>#hashtag</a>"
)
_DEFAULT_PLAIN_TEXT = "📌 1000PEPE / USDT - 1D\n\nОтложка\n\n#hashtag"


def _wrap_page(blocks: str) -> str:
    return (
        "<!DOCTYPE html><html><head><meta charset='utf-8'/></head>"
        "<body><div class='page_wrap'><div class='history'>"
        + blocks
        + "</div></div></body></html>"
    )


def _write_page(directory: Path, name: str, blocks: str) -> None:
    (directory / name).write_text(_wrap_page(blocks), encoding="utf-8")


def _message_block(
    message_id: int,
    *,
    classes: str = "message default clearfix",
    title: str | None = _DATE_PLUS_6,
    from_name: str | None = "Traders team by Mozart",
    inner: str = "",
) -> str:
    parts = [
        f"<div class='{classes}' id='message{message_id}'>",
        "<div class='body'>",
    ]
    if title is not None:
        parts.append(
            f"<div class='pull_right date details' title='{title}'>20:21</div>"
        )
    if from_name is not None:
        parts.append(f"<div class='from_name'>{from_name}</div>")
    parts.append(inner)
    parts.append("</div></div>")
    return "".join(parts)


def _text_block(message_id: int, text_html: str = _DEFAULT_TEXT) -> str:
    return _message_block(message_id, inner=f"<div class='text'>{text_html}</div>")


def _photos_inner() -> str:
    first = "photos/photo_1@05-01-2026_20-21-32"
    second = "photos/photo_2@05-01-2026_20-21-40"
    return (
        "<div class='media_wrap clearfix'>"
        f"<a class='photo_wrap pull_left' href='{first}.jpg'>"
        f"<img class='photo' src='{first}_thumb.jpg' style='width: 42px'/>"
        "</a>"
        f"<a class='photo_wrap pull_left' href='{second}.jpg'>"
        f"<img class='photo' src='{second}_thumb.jpg' style='width: 42px'/>"
        "</a></div>"
    )


def _reply_inner() -> str:
    return (
        "<div class='reply_to details'>In reply to "
        "<a href='#go_to_message8700'>this message</a></div>"
    )


def _read_all(directory: Path) -> list[SourceObservation]:
    return list(read_export(directory))


def test_text_message_fields(tmp_path: Path) -> None:
    _write_page(tmp_path, "messages.html", _text_block(100))
    observations = _read_all(tmp_path)
    assert len(observations) == 1
    obs = observations[0]
    assert obs.message_id == 100
    assert obs.from_name == "Traders team by Mozart"
    assert obs.text == _DEFAULT_PLAIN_TEXT
    assert obs.time == datetime(
        2026, 1, 5, 20, 21, 32, tzinfo=timezone(timedelta(hours=6))
    )
    assert obs.photo_paths == ()
    assert obs.thumb_paths == ()
    assert obs.edited is False
    assert obs.reply_to_message_id is None
    assert obs.source_page == "messages.html"


def test_text_plain_text_rules(tmp_path: Path) -> None:
    html = "A &amp; B &lt;tag&gt;   extra\tspaces<br>tail"
    _write_page(tmp_path, "messages.html", _text_block(101, text_html=html))
    obs = _read_all(tmp_path)[0]
    assert obs.text == "A & B <tag> extra spaces\ntail"


def test_photo_and_thumb_paths(tmp_path: Path) -> None:
    block = _message_block(102, from_name="Alice", inner=_photos_inner())
    _write_page(tmp_path, "messages.html", block)
    obs = _read_all(tmp_path)[0]
    first = "photos/photo_1@05-01-2026_20-21-32"
    second = "photos/photo_2@05-01-2026_20-21-40"
    assert obs.photo_paths == (first + ".jpg", second + ".jpg")
    assert obs.thumb_paths == (first + "_thumb.jpg", second + "_thumb.jpg")
    assert obs.text is None


def test_edited_marker(tmp_path: Path) -> None:
    edited = _message_block(
        103,
        classes="message default clearfix edited",
        from_name="Bob",
        inner="<div class='text'>Fixed typo</div>",
    )
    _write_page(tmp_path, "messages.html", edited + _text_block(104))
    observations = _read_all(tmp_path)
    assert observations[0].edited is True
    assert observations[1].edited is False


def test_reply_to_message_id(tmp_path: Path) -> None:
    block = _message_block(
        8701,
        from_name="Bob",
        inner=_reply_inner() + "<div class='text'>+1</div>",
    )
    _write_page(tmp_path, "messages.html", block)
    obs = _read_all(tmp_path)[0]
    assert obs.reply_to_message_id == 8700
    assert isinstance(obs.reply_to_message_id, int)
    assert isinstance(obs.message_id, int)


def test_joined_message_has_no_time_and_name(tmp_path: Path) -> None:
    joined = _message_block(
        200,
        classes="message default clearfix joined",
        title=None,
        from_name=None,
        inner="<div class='text'>Still text</div>",
    )
    _write_page(tmp_path, "messages.html", _text_block(199) + joined)
    observations = _read_all(tmp_path)
    assert observations[1].time is None
    assert observations[1].from_name is None
    assert observations[1].text == "Still text"


def test_utc_offsets_preserved(tmp_path: Path) -> None:
    plus6 = _message_block(
        1, from_name="A", inner="<div class='text'>a</div>"
    )
    minus5 = _message_block(
        2,
        title="10.02.2026 09:15:00 UTC-05:00",
        from_name="B",
        inner="<div class='text'>b</div>",
    )
    _write_page(tmp_path, "messages.html", plus6 + minus5)
    first, second = _read_all(tmp_path)
    assert first.time is not None
    assert first.time == datetime(
        2026, 1, 5, 20, 21, 32, tzinfo=timezone(timedelta(hours=6))
    )
    assert first.time.isoformat() == "2026-01-05T20:21:32+06:00"
    assert second.time is not None
    assert second.time == datetime(
        2026, 2, 10, 9, 15, tzinfo=timezone(timedelta(hours=-5))
    )
    assert second.time.isoformat() == "2026-02-10T09:15:00-05:00"


def test_order_across_pages_ignores_other_files(tmp_path: Path) -> None:
    _write_page(tmp_path, "messages1.html", _text_block(1))
    _write_page(tmp_path, "messages2.html", _text_block(2))
    other = tmp_path / "index.html"
    other.write_text(_wrap_page(_text_block(99)), encoding="utf-8")
    (tmp_path / "notes.txt").write_text("not a page", encoding="utf-8")
    ids = [obs.message_id for obs in _read_all(tmp_path)]
    assert ids == [1, 2]


def test_page_order_is_numeric_not_lexicographic(tmp_path: Path) -> None:
    _write_page(tmp_path, "messages10.html", _text_block(10))
    _write_page(tmp_path, "messages2.html", _text_block(2))
    _write_page(tmp_path, "messages.html", _text_block(0))
    ids = [obs.message_id for obs in _read_all(tmp_path)]
    assert ids == [0, 2, 10]


def test_empty_text_is_none(tmp_path: Path) -> None:
    no_text = _message_block(1, from_name="A")
    blank = _message_block(
        2, from_name="B", inner="<div class='text'>   </div>"
    )
    _write_page(tmp_path, "messages.html", no_text + blank)
    observations = _read_all(tmp_path)
    assert observations[0].text is None
    assert observations[1].text is None


def test_cli_observations_json_lines(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    _write_page(tmp_path, "messages.html", _text_block(100))
    monkeypatch.setattr(sys, "argv", ["analyst", "observations", str(tmp_path)])
    assert cli_main() == 0
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 1
    record = json.loads(lines[0])
    assert record["message_id"] == 100
    assert record["time"] == "2026-01-05T20:21:32+06:00"
    assert record["text"] == _DEFAULT_PLAIN_TEXT
    assert record["from_name"] == "Traders team by Mozart"
    assert record["photo_paths"] == []
    assert record["thumb_paths"] == []
    assert record["edited"] is False
    assert record["reply_to_message_id"] is None
    assert record["source_page"] == "messages.html"


def test_cli_limit_and_null_time(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    joined = _message_block(
        200,
        classes="message default clearfix joined",
        title=None,
        from_name=None,
        inner="<div class='text'>me too</div>",
    )
    _write_page(tmp_path, "messages.html", joined + _text_block(100))
    argv = ["analyst", "observations", str(tmp_path), "--limit", "1"]
    monkeypatch.setattr(sys, "argv", argv)
    assert cli_main() == 0
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 1
    record = json.loads(lines[0])
    assert record["message_id"] == 200
    assert record["time"] is None
    assert record["from_name"] is None


def test_observation_is_frozen() -> None:
    obs = SourceObservation(
        message_id=1,
        time=None,
        from_name=None,
        text=None,
        photo_paths=(),
        thumb_paths=(),
        edited=False,
        reply_to_message_id=None,
        source_page="messages.html",
    )
    with pytest.raises(FrozenInstanceError):
        setattr(obs, "message_id", 2)
