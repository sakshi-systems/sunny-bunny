"""Live loop tests (013 B3): session deltas, ``analyst live``, backoff, gate.

Fake transport + fake reader, zero real network: the transport is an
in-memory script (the test_live_source drain pattern), the reader a
recording stand-in at the CLI's construction site (the
test_ocr_composition pattern), and the configuration-gate test
replaces the transport constructor with one that fails the test if it
is ever reached. The real smoke against the live Bot API is the
owner-gated procedure of the spec — NOT a test here, no skipif gates.
Message texts are verbatim corpus lines (the test_text_profile /
test_wire_output constants name the ids); floats are binary-exact so
plain ``==`` pins the math (house style).

The session-invariant groups touch ``LiveSession`` private state
deliberately — the spec states the invariants over ``_buffer`` /
``_emitted`` themselves — hence the scoped pyright ignores on exactly
those lines.
"""

from __future__ import annotations

import json
import sys
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, cast

import pytest

from analyst.adapters.cli import main as cli_main
from analyst.adapters.cli.live import run_live
from analyst.adapters.output.serialize import serialize
from analyst.adapters.telegram.bot_api import (
    LONG_POLL_TIMEOUT,
    TelegramLiveSource,
    TelegramTransportError,
)
from analyst.adapters.telegram.export_html import read_export
from analyst.app.live_session import LiveSession
from analyst.domain.channel.chart import ChartColor, ChartLine, ChartReading
from analyst.domain.channel.observation import SourceObservation

CHANNEL_ID = -1001234567890
PLANTED_TOKEN = "planted-live-token-value"
UTC_TIME = datetime(2026, 1, 8, 20, 45, tzinfo=timezone.utc)
EXPORT_TITLE = "08.01.2026 20:45:00 UTC+00:00"
DEFAULT_FROM = "Traders team by Mozart"

# Verbatim corpus lines (the test_text_profile / test_wire_output
# constants name the ids), in their plain-text (live post) form.
ANNOUNCE_MARKET_8704 = "📌 ZEN / USDT - 1D\n\nС текущих\n\n#zen_l_1"
ANNOUNCE_PENDING_8742 = (
    "📌 BTC / USDT - 1D\n\n"
    "Новая отложка на 3 СП по голубым линиям, без тейка\n\n#btc_l_23"
)
RESEND_8701 = "#1000pepe_l_25 - поменял отложку"
STACKED_EXIT_8702 = (
    "#btc_l_22 - по 97000$ закрыл 2/3 позы\n\n"
    "На остаток тейк на 103890$\n\nСтоп в БУ"
)
COMMENTARY_9176 = (
    "#sol_l_24 - солана снова оживает, оба поставленных ранее ТП актуальны"
)
FINAL_TAKE_9195 = (
    "#zec_l_15 - закрыл финальный тейк. "
    "Сняли почти +33% чистого роста менее чем за 3 дня\n\nWell Done"
)
PENDING_ANNOUNCE_8700 = "📌 1000PEPE / USDT - 1D\n\nОтложка\n\n#1000pepe_l_25"
# The take/exit pair of the downstream-propagation group: the take's
# share of the ORIGINAL allocation, then an exit whose own share is
# also original-scope — its percent divides by what remains.
TAKE_TWO_THIRDS = "#zen_l_1 - по 97000$ закрыл 2/3 позы"
TAKE_ONE_HALF = "#zen_l_1 - по 97000$ закрыл 1/2 позы"
EXIT_ONE_THIRD = "#zen_l_1 - по 98000$ закрыл 1/3 позы"
TAKE_BTC = "#btc_l_22 - по 88000$ закрыл 2/3 позы"
ANNOUNCE_ZEN_DEFERRED = "📌 ZEN / USDT - 1D\n\nОтложка\n\n#zen_l_1"


@pytest.fixture(autouse=True)
def clear_settings_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    """No ANALYST_* leaks between tests (the test_settings hygiene)."""
    for name in (
        "ANALYST_SOURCE_MODE",
        "ANALYST_CHANNEL_ID",
        "ANALYST_TELEGRAM_BOT_TOKEN",
    ):
        monkeypatch.delenv(name, raising=False)


def _obs(message_id: int, text: str, *, edited: bool = False) -> SourceObservation:
    """A live-shaped observation (the 012 mapping's output form)."""
    return SourceObservation(
        message_id=message_id,
        time=UTC_TIME,
        from_name=DEFAULT_FROM,
        text=text,
        photo_paths=(),
        thumb_paths=(),
        edited=edited,
        reply_to_message_id=None,
        source_page="telegram_live",
    )


def _post(
    message_id: int,
    *,
    text: str | None = None,
    caption: str | None = None,
    photo_file_id: str | None = None,
    signature: str | None = None,
) -> dict[str, Any]:
    """A Bot API channel post, the test_live_source form."""
    post: dict[str, Any] = {
        "message_id": message_id,
        "date": int(UTC_TIME.timestamp()),
        "chat": {"id": CHANNEL_ID, "title": "Traders team"},
    }
    if signature is not None:
        post["author_signature"] = signature
    if text is not None:
        post["text"] = text
    if caption is not None:
        post["caption"] = caption
    if photo_file_id is not None:
        post["photo"] = [
            {"file_id": photo_file_id, "width": 1280, "height": 800}
        ]
    return post


def _update(
    update_id: int, post: dict[str, Any], *, edited: bool = False
) -> dict[str, Any]:
    key = "edited_channel_post" if edited else "channel_post"
    return {"update_id": update_id, key: post}


class FakeTransport:
    """In-memory TelegramTransport: a scripted poll sequence + files.

    Each ``get_updates`` call pops the next script step — a list of
    updates to return, or an exception instance to raise (the backoff
    path). Files serve from dicts, the test_live_source pattern.
    """

    def __init__(self, script: list[list[dict[str, Any]] | Exception]) -> None:
        self._script: list[list[dict[str, Any]] | Exception] = list(script)
        self.updates_calls: list[tuple[int | None, int]] = []
        self.get_file_calls: list[str] = []
        self.download_calls: list[str] = []
        self.file_paths: dict[str, str] = {}
        self.file_contents: dict[str, bytes] = {}

    def get_updates(self, offset: int | None, timeout: int) -> list[dict[str, Any]]:
        self.updates_calls.append((offset, timeout))
        step: list[dict[str, Any]] | Exception = (
            self._script.pop(0) if self._script else []
        )
        if isinstance(step, Exception):
            raise step
        return step

    def get_file(self, file_id: str) -> str:
        self.get_file_calls.append(file_id)
        return self.file_paths[file_id]

    def download_file(self, file_path: str) -> bytes:
        self.download_calls.append(file_path)
        return self.file_contents[file_path]


def _wrap_page(blocks: str) -> str:
    return (
        "<!DOCTYPE html><html><head><meta charset='utf-8'/></head>"
        "<body><div class='page_wrap'><div class='history'>"
        + blocks
        + "</div></div></body></html>"
    )


def _text_block(message_id: int, text: str) -> str:
    return (
        f"<div class='message default clearfix' id='message{message_id}'>"
        "<div class='body'>"
        f"<div class='pull_right date details' title='{EXPORT_TITLE}'>20:45</div>"
        f"<div class='from_name'>{DEFAULT_FROM}</div>"
        f"<div class='text'>{text}</div>"
        "</div></div>"
    )


def _live_env(
    monkeypatch: pytest.MonkeyPatch, *, token: str = PLANTED_TOKEN
) -> None:
    monkeypatch.setenv("ANALYST_SOURCE_MODE", "telegram")
    monkeypatch.setenv("ANALYST_CHANNEL_ID", str(CHANNEL_ID))
    monkeypatch.setenv("ANALYST_TELEGRAM_BOT_TOKEN", token)


def _run_live_cli(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], *extra: str
) -> tuple[int, str, str]:
    monkeypatch.setattr(sys, "argv", ["analyst", "live", *extra])
    code = cli_main()
    captured = capsys.readouterr()
    return code, captured.out, captured.err


def _serialized_lines(results: tuple[Any, ...]) -> list[str]:
    return [json.dumps(serialize(result), ensure_ascii=False) for result in results]


# -- 1: delta emission over waves ---------------------------------------


def test_delta_emission_over_waves() -> None:
    session = LiveSession()
    wave_1 = [
        _obs(8704, ANNOUNCE_MARKET_8704),
        _obs(8742, ANNOUNCE_PENDING_8742),
        _obs(8701, RESEND_8701),
        _obs(8702, STACKED_EXIT_8702),
        _obs(9176, COMMENTARY_9176),
    ]

    delta_1 = session.apply(wave_1)

    assert [result.message_id for result in delta_1] == [
        8701,
        8702,
        8704,
        8742,
        9176,
    ]
    # An idle poll recomputes nothing and emits nothing.
    assert session.apply([]) == ()
    # A re-delivery of identical observations changes nothing: no
    # unchanged result is ever re-emitted.
    assert session.apply(wave_1) == ()

    delta_2 = session.apply([_obs(9195, FINAL_TAKE_9195)])

    assert [result.message_id for result in delta_2] == [9195]
    assert session.apply([]) == ()


# -- 2: an edit supersedes, the buffer keeps ONE entry -------------------


def test_edit_supersedes_and_replaces_the_buffer_entry() -> None:
    session = LiveSession()
    session.apply([_obs(100, TAKE_TWO_THIRDS), _obs(101, TAKE_BTC)])

    delta = session.apply([_obs(100, TAKE_ONE_HALF, edited=True)])

    # Independent deals: the edit re-emits exactly the edited message.
    assert [result.message_id for result in delta] == [100]
    record = serialize(delta[0])
    events = cast(list[dict[str, Any]], record["events"])
    local = cast(dict[str, Any], events[0]["local"])
    assert local["share"] == 0.5
    # The buffer holds ONE entry for the id — the LATEST revision.
    assert len(session._buffer) == 2  # pyright: ignore[reportPrivateUsage]
    buffer_entry = session._buffer[100]  # pyright: ignore[reportPrivateUsage]
    assert buffer_entry.edited is True
    assert buffer_entry.text == TAKE_ONE_HALF


# -- 3: an edit propagates downstream ------------------------------------


def test_edit_propagates_to_a_downstream_projection() -> None:
    # The concrete grammar pair: the take names its share of the
    # ORIGINAL allocation; the later exit's percent divides its own
    # original-scope share by what remains (1 − Σ consumed takes
    # strictly before it). Editing the take 2/3 → 1/2 moves the
    # remaining base 1/3 → 1/2, so the exit's percent moves
    # 0.9999999999999999 → 0.6666666666666666: BOTH lines re-emit
    # (deep-diff honesty, not just the edited id).
    session = LiveSession()
    first = session.apply([_obs(100, TAKE_TWO_THIRDS), _obs(101, EXIT_ONE_THIRD)])
    before = {result.message_id: serialize(result) for result in first}
    before_events = cast(
        list[dict[str, Any]], before[101]["events"]
    )
    assert before_events[0]["percent"] == "0.9999999999999999"

    delta = session.apply([_obs(100, TAKE_ONE_HALF, edited=True)])

    assert [result.message_id for result in delta] == [100, 101]
    after = {result.message_id: serialize(result) for result in delta}
    after_events = cast(list[dict[str, Any]], after[101]["events"])
    assert after_events[0]["percent"] == "0.6666666666666666"


# -- 4: out-of-order arrival sorts into source order ---------------------


def test_out_of_order_arrival_yields_ascending_results() -> None:
    session = LiveSession()

    delta_1 = session.apply(
        [_obs(103, COMMENTARY_9176), _obs(101, ANNOUNCE_MARKET_8704)]
    )

    assert [result.message_id for result in delta_1] == [101, 103]

    delta_2 = session.apply([_obs(102, RESEND_8701)])

    assert [result.message_id for result in delta_2] == [102]


# -- 5: the recompute invariants -----------------------------------------


def test_invariants_after_every_recompute() -> None:
    session = LiveSession()
    waves: list[list[SourceObservation]] = [
        [_obs(101, ANNOUNCE_MARKET_8704), _obs(103, COMMENTARY_9176)],
        [_obs(102, RESEND_8701)],
        [_obs(101, ANNOUNCE_ZEN_DEFERRED, edited=True)],
        [],
    ]
    for wave in waves:
        delta = session.apply(wave)
        # One result per buffer entry, after EVERY recompute.
        assert set(session._emitted) == set(session._buffer)  # pyright: ignore[reportPrivateUsage]
        ids = [result.message_id for result in delta]
        assert ids == sorted(ids)  # emission order = source order
        for result in delta:
            # The one-of style of test_signals: events XOR no_signal.
            assert (bool(result.events)) != (result.no_signal is not None)


# -- 6: export parity end-to-end -----------------------------------------


def test_export_parity_end_to_end(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    # The "same path, another adapter" property, executable: one small
    # synthetic export (5 messages, real grammar, UTC times) AND the
    # equivalent Bot API update sequence. source_page is the ONE field
    # the two adapters differ in — it lives on the observation and
    # never rides the wire record (the serialize envelope carries
    # message_id/time/no_signal/events only), so the exception is
    # asserted here, at the observation level; the wire records are
    # compared with full ==, field-for-field.
    export_dir = tmp_path / "export"
    export_dir.mkdir()
    messages = [
        (8701, "#1000pepe_l_25 - поменял отложку"),
        (
            8702,
            "#btc_l_22 - по 97000$ закрыл 2/3 позы<br><br>"
            "На остаток тейк на 103890$<br><br>Стоп в БУ",
        ),
        (8704, "📌 ZEN / USDT - 1D<br><br>С текущих<br><br>#zen_l_1"),
        (
            8742,
            "📌 BTC / USDT - 1D<br><br>"
            "Новая отложка на 3 СП по голубым линиям, без тейка<br><br>#btc_l_23",
        ),
        (9176, COMMENTARY_9176),
    ]
    (export_dir / "messages.html").write_text(
        _wrap_page("".join(_text_block(mid, text) for mid, text in messages)),
        encoding="utf-8",
    )
    monkeypatch.setattr(sys, "argv", ["analyst", "events", str(export_dir)])
    assert cli_main() == 0
    events_records = [
        json.loads(line) for line in capsys.readouterr().out.splitlines()
    ]
    export_observations = list(read_export(export_dir))

    posts = {
        message_id: _post(
            message_id, text=text, signature=DEFAULT_FROM
        )
        for message_id, text in (
            (8701, RESEND_8701),
            (8702, STACKED_EXIT_8702),
            (8704, ANNOUNCE_MARKET_8704),
            (8742, ANNOUNCE_PENDING_8742),
            (9176, COMMENTARY_9176),
        )
    }
    transport = FakeTransport(
        [
            [
                _update(10, posts[8701]),
                _update(11, posts[8702]),
                _update(12, posts[8704]),
            ],
            [_update(13, posts[8742]), _update(14, posts[9176])],
        ]
    )
    source = TelegramLiveSource(transport, CHANNEL_ID, tmp_path / "media")
    session = LiveSession()  # no charts: reader None on BOTH sides
    emitted: dict[int, dict[str, Any]] = {}
    live_observations: list[SourceObservation] = []
    wave_ids: list[list[int]] = []
    offset: int | None = None
    for _ in range(2):
        observations, next_offset = source.poll(offset)
        offset = next_offset if next_offset is not None else offset
        live_observations.extend(observations)
        delta = session.apply(observations)
        wave_ids.append([result.message_id for result in delta])
        for result in delta:
            emitted[result.message_id] = serialize(result)

    # Wave 2 emits only the two new messages; nothing re-emitted.
    assert wave_ids == [[8701, 8702, 8704], [8742, 9176]]
    # The two adapters' observations differ EXACTLY in source_page.
    assert len(live_observations) == len(export_observations)
    for export_obs, live_obs in zip(export_observations, live_observations):
        assert live_obs == replace(export_obs, source_page="telegram_live")
        assert export_obs.source_page == "messages.html"
        assert live_obs.source_page == "telegram_live"
    # The FINAL emission set equals `analyst events` per message_id,
    # field-for-field.
    assert set(emitted) == {
        cast(int, record["message_id"]) for record in events_records
    }
    for record in events_records:
        assert emitted[cast(int, record["message_id"])] == record


# -- 7: the CLI loop over a fake transport --------------------------------


def test_cli_loop_emits_session_deltas_and_stops_after_n_polls(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    _live_env(monkeypatch)
    batch_1 = [
        _update(10, _post(8704, text=ANNOUNCE_MARKET_8704)),
        _update(11, _post(8702, text=STACKED_EXIT_8702)),
    ]
    batch_2 = [_update(12, _post(8701, text=RESEND_8701))]
    transport = FakeTransport([batch_1, batch_2])

    def _factory(token: str) -> FakeTransport:
        return transport

    monkeypatch.setattr("analyst.adapters.cli.live.BotApiTransport", _factory)

    code, out, err = _run_live_cli(
        monkeypatch,
        capsys,
        "--polls",
        "2",
        "--media-dir",
        str(tmp_path / "media"),
    )

    assert code == 0
    assert err == ""
    # The reference session over the identical scripted sequence: the
    # CLI's stdout lines match its deltas exactly.
    reference = LiveSession()
    reference_source = TelegramLiveSource(
        FakeTransport([batch_1, batch_2]), CHANNEL_ID, tmp_path / "ref-media"
    )
    expected: list[str] = []
    offset: int | None = None
    for _ in range(2):
        observations, next_offset = reference_source.poll(offset)
        offset = next_offset if next_offset is not None else offset
        expected.extend(_serialized_lines(reference.apply(observations)))
    assert out.splitlines() == expected
    assert len(expected) == 3  # wave 1: two lines; wave 2: the new message only
    # --polls 2 stops after two SUCCESSFUL polls; the offset advanced.
    assert transport.updates_calls == [
        (None, LONG_POLL_TIMEOUT),
        (12, LONG_POLL_TIMEOUT),
    ]


# -- 8: backoff -------------------------------------------------------------


def test_backoff_doubles_resets_and_keeps_the_loop(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    # The spec's named 1,2,1 sleep schedule needs a failure AFTER a
    # success to show the reset (1 → 2 → reset → 1); that makes three
    # failures, hence three diagnostic lines — the "two stderr lines"
    # wording pairs with a two-failure script whose schedule is [1, 2].
    # The schedule is the substance here; the failures never write
    # stdout and the loop continues through all of them.
    _live_env(monkeypatch)
    failure = TelegramTransportError("getUpdates", 500, "internal server error")
    transport = FakeTransport(
        [
            failure,
            TelegramTransportError("getUpdates", 500, "internal server error"),
            [_update(10, _post(8704, text=ANNOUNCE_MARKET_8704))],
            TelegramTransportError("getUpdates", 502, "bad gateway"),
            [_update(11, _post(8701, text=RESEND_8701))],
        ]
    )
    sleeps: list[float] = []

    code = run_live(
        polls=2,
        media_dir=tmp_path / "media",
        transport_factory=lambda token: transport,
        sleep=sleeps.append,
    )

    assert code == 0
    assert sleeps == [1, 2, 1]
    assert len(transport.updates_calls) == 5
    captured = capsys.readouterr()
    err_lines = captured.err.splitlines()
    assert len(err_lines) == 3
    for line in err_lines:
        stamp, _, rest = line.partition(" ")
        datetime.fromisoformat(stamp)  # raises when not an ISO stamp
        assert "telegram bot api getUpdates failed" in rest
    out_lines = captured.out.splitlines()
    assert [json.loads(line)["message_id"] for line in out_lines] == [8704, 8701]


# -- 9: the configuration gate ----------------------------------------------


def test_configuration_gate_names_missing_vars_and_never_the_token(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    # Any transport construction past the gate fails the test fast —
    # the gate must return BEFORE the transport exists.
    def _never_constructed(token: str) -> Any:
        raise AssertionError("transport constructed despite the gate")

    monkeypatch.setattr(
        "analyst.adapters.cli.live.BotApiTransport", _never_constructed
    )

    # (a) no telegram mode: exit 2, the requirement named.
    code, out, err = _run_live_cli(monkeypatch, capsys)
    assert code == 2
    assert out == ""
    assert "ANALYST_SOURCE_MODE=telegram" in err

    # (b) telegram mode, channel set, token missing: the token's
    # ABSENCE is named; the mode is fine and not named.
    monkeypatch.setenv("ANALYST_SOURCE_MODE", "telegram")
    monkeypatch.setenv("ANALYST_CHANNEL_ID", str(CHANNEL_ID))
    code, out, err = _run_live_cli(monkeypatch, capsys)
    assert code == 2
    assert out == ""
    assert "ANALYST_TELEGRAM_BOT_TOKEN" in err
    assert "ANALYST_SOURCE_MODE" not in err

    # (c) the 012-finding regression: token present, channel missing —
    # pydantic's error context would echo the parsed input (the token
    # value included); the constructed message never does.
    monkeypatch.setenv("ANALYST_TELEGRAM_BOT_TOKEN", PLANTED_TOKEN)
    monkeypatch.delenv("ANALYST_CHANNEL_ID", raising=False)
    code, out, err = _run_live_cli(monkeypatch, capsys)
    assert code == 2
    assert out == ""
    assert "ANALYST_CHANNEL_ID" in err
    assert PLANTED_TOKEN not in out
    assert PLANTED_TOKEN not in err

    # (d) an unparsable mode value: the same gate, names only.
    monkeypatch.setenv("ANALYST_SOURCE_MODE", "banana")
    monkeypatch.setenv("ANALYST_CHANNEL_ID", str(CHANNEL_ID))
    code, out, err = _run_live_cli(monkeypatch, capsys)
    assert code == 2
    assert out == ""
    assert "ANALYST_SOURCE_MODE=telegram" in err
    assert PLANTED_TOKEN not in err


# -- 10: the photo cache ------------------------------------------------------


class _CountingReader:
    """Stands in for RapidOcrChartReader at the CLI's construction site.

    Records every read; the answers are queued one per call, so the
    test pins WHICH call saw WHICH reading.
    """

    instances: list["_CountingReader"] = []
    answers: list[ChartReading] = []

    def __init__(self) -> None:
        self.reads: list[Path] = []
        _CountingReader.instances.append(self)

    def read_chart(self, image_path: Path) -> ChartReading:
        self.reads.append(image_path)
        return _CountingReader.answers[len(self.reads) - 1]


def test_photo_cache_reads_once_until_the_file_changes(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    _CountingReader.instances = []
    _CountingReader.answers = [
        ChartReading(
            (ChartLine(ChartColor.PURPLE, 0.5, "0.5", note=None),), ()
        ),
        ChartReading(
            (ChartLine(ChartColor.PURPLE, 9.5, "9.5", note=None),), ()
        ),
    ]
    monkeypatch.setattr(
        "analyst.adapters.chart_ocr.RapidOcrChartReader", _CountingReader
    )
    _live_env(monkeypatch)
    media_dir = tmp_path / "media"
    transport = FakeTransport(
        [
            [
                _update(
                    10,
                    _post(
                        8700, caption=PENDING_ANNOUNCE_8700, photo_file_id="photo-1"
                    ),
                )
            ],
            [_update(11, _post(8701, text=COMMENTARY_9176))],
            [
                _update(
                    12,
                    _post(
                        8700,
                        caption=PENDING_ANNOUNCE_8700,
                        photo_file_id="photo-2",
                    ),
                    edited=True,
                )
            ],
        ]
    )
    # The edit's re-download serves DIFFERENT bytes: the same absolute
    # path is overwritten, the stat tuple (mtime, size) changes.
    transport.file_paths["photo-1"] = "photos/file_1.jpg"
    transport.file_contents["photos/file_1.jpg"] = b"photo-v1-bytes"
    transport.file_paths["photo-2"] = "photos/file_2.jpg"
    transport.file_contents["photos/file_2.jpg"] = b"photo-v2-bytes-longer"

    def _factory(token: str) -> FakeTransport:
        return transport

    monkeypatch.setattr("analyst.adapters.cli.live.BotApiTransport", _factory)

    code, out, _ = _run_live_cli(
        monkeypatch, capsys, "--charts", "--polls", "3", "--media-dir", str(media_dir)
    )

    assert code == 0
    lines = out.splitlines()
    assert len(lines) == 3
    first = cast(dict[str, Any], json.loads(lines[0]))
    middle = cast(dict[str, Any], json.loads(lines[1]))
    second = cast(dict[str, Any], json.loads(lines[2]))
    # Poll 1: the announcement reads its chart once (answer one).
    assert first["message_id"] == 8700
    first_events = cast(list[dict[str, Any]], first["events"])
    assert first_events[0]["signal_price"] == "0.5"
    # Poll 2: a new message recomputes the whole session — the
    # UNCHANGED photo is served from the cache (no re-read, no
    # re-emission of 8700).
    assert middle["message_id"] == 8701
    assert middle["no_signal"] == "commentary"
    # Poll 3: the edit's re-download overwrote the file — a fresh
    # reading (answer two), never the cached one.
    assert second["message_id"] == 8700
    second_events = cast(list[dict[str, Any]], second["events"])
    assert second_events[0]["signal_price"] == "9.5"
    assert first != second
    (inner,) = _CountingReader.instances
    assert len(inner.reads) == 2
    assert inner.reads[0] == inner.reads[1]
    photo = media_dir / f"{CHANNEL_ID}_8700_0.jpg"
    assert photo.read_bytes() == b"photo-v2-bytes-longer"


# -- 11: session deletions (O28 part 1: the mechanical truth only) ---


def test_delete_removes_the_buffered_id() -> None:
    session = LiveSession()
    session.apply([_obs(100, TAKE_TWO_THIRDS), _obs(103, COMMENTARY_9176)])

    session.apply([], deletions=[100])

    # The deleted id leaves BOTH maps — the invariant extended.
    assert 100 not in session._buffer  # pyright: ignore[reportPrivateUsage]
    assert set(session._emitted) == set(session._buffer)  # pyright: ignore[reportPrivateUsage]
    # And it is gone from a subsequent apply's output.
    delta = session.apply([_obs(104, RESEND_8701)])
    assert [result.message_id for result in delta] == [104]


def test_delete_changes_a_downstream_result_and_reemits() -> None:
    # The 013 pair: the exit's percent divides its original-scope
    # share by what remains (1 − Σ consumed takes strictly before
    # it). Deleting the take empties the consumed sum, so the exit's
    # percent moves and the exit RE-EMITS — although no observation
    # arrived this poll. The deleted id itself yields no result and
    # no delta line: its disappearance from the stream IS the delta.
    session = LiveSession()
    first = session.apply([_obs(100, TAKE_TWO_THIRDS), _obs(101, EXIT_ONE_THIRD)])
    before = {result.message_id: serialize(result) for result in first}
    before_events = cast(list[dict[str, Any]], before[101]["events"])
    assert before_events[0]["percent"] == "0.9999999999999999"

    delta = session.apply([], deletions=[100])

    assert [result.message_id for result in delta] == [101]
    after_events = cast(list[dict[str, Any]], serialize(delta[0])["events"])
    assert after_events[0]["percent"] == "0.3333333333333333"


def test_delete_without_downstream_change_emits_nothing() -> None:
    session = LiveSession()
    session.apply([_obs(100, TAKE_TWO_THIRDS), _obs(103, COMMENTARY_9176)])

    # The recompute ran; the take's result does not depend on the
    # commentary, so nothing re-emits (no tombstone line, no
    # wholesale re-emission — the delete-semantics ruling is owed).
    assert session.apply([], deletions=[103]) == ()


def test_unknown_id_deletion_is_a_noop() -> None:
    session = LiveSession()
    session.apply([_obs(100, TAKE_TWO_THIRDS)])

    # A deletion of an id never buffered: ignored honestly, no error
    # (the source's deletion list still surfaces the wire fact).
    assert session.apply([], deletions=[999]) == ()
    assert set(session._emitted) == set(session._buffer)  # pyright: ignore[reportPrivateUsage]


def test_deletions_only_poll_still_recomputes(tmp_path: Path) -> None:
    # The idle shortcut applies only when NOTHING arrived: a
    # deletions-only poll recomputes the whole session. The proof is
    # the chart reader's call count — the profile consults it once
    # per message photo per recompute (the read cache is the CLI's
    # wrapper, never the session's).
    _CountingReader.instances = []
    _CountingReader.answers = [ChartReading((), ()), ChartReading((), ())]
    photo = tmp_path / "photo.jpg"
    photo.write_bytes(b"planted-chart-bytes")
    session = LiveSession(_CountingReader())
    session.apply(
        [
            SourceObservation(
                message_id=8700,
                time=UTC_TIME,
                from_name=DEFAULT_FROM,
                text=PENDING_ANNOUNCE_8700,
                photo_paths=(str(photo),),
                thumb_paths=(),
                edited=False,
                reply_to_message_id=None,
                source_page="telegram_live",
            )
        ]
    )
    (reader,) = _CountingReader.instances
    assert len(reader.reads) == 1

    # Even an unknown-id deletion (a no-op delete) is still a
    # non-idle poll: the recompute re-reads the photo.
    assert session.apply([], deletions=[999]) == ()
    assert len(reader.reads) == 2
