"""Relay CLI tests (026 Part D): gate, connect, backfill, tombstones,
loop semantics — fake transport, zero network, zero telethon.

The transport is an in-memory script (the test_live FakeTransport
pattern, widened to the relay's surface: connect/close/backfill plus
the 024 poll_events/download_photo/ack); the session deltas are
pinned against a REFERENCE LiveSession over a reference source fed
the identical script (the test_live group-7 pattern); the gate test
replaces the transport constructor with one that fails the test if
it is ever reached. Importing ``relay.py`` never imports telethon
(the 025 lazy-import seam — the first test pins it). Message texts
are verbatim corpus lines (the test_live constants' ids); floats are
binary-exact so plain ``==`` pins the math (house style).
"""

from __future__ import annotations

import json
import signal
import sys
from collections.abc import Callable, Iterable, Sequence
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, cast

import pytest

from analyst.adapters.cli import main as cli_main
from analyst.adapters.cli.relay import run_relay
from analyst.adapters.output.serialize import serialize
from analyst.adapters.telegram.mtproto import (
    SOURCE_PAGE,
    MtprotoDeletedMessages,
    MtprotoEditedMessage,
    MtprotoEvent,
    MtprotoLiveSource,
    MtprotoNewMessage,
    MtprotoTransportError,
)
from analyst.app.live_session import LiveSession

CHANNEL_ID = -1001234567890
API_ID = 777888
PLANTED_API_HASH = "planted-relay-api-hash-DO-NOT-LEAK"
PLANTED_SESSION = "planted-relay-session-DO-NOT-LEAK"
UTC_TIME = datetime(2026, 1, 8, 20, 45, tzinfo=timezone.utc)
DEFAULT_FROM = "Traders team by Mozart"
EXPORT_TITLE = "08.01.2026 20:45:00 UTC+00:00"

# Verbatim corpus lines (the test_live constants name the ids), in
# their plain-text (live post) form.
ANNOUNCE_MARKET_8704 = "📌 ZEN / USDT - 1D\n\nС текущих\n\n#zen_l_1"
RESEND_8701 = "#1000pepe_l_25 - поменял отложку"
STACKED_EXIT_8702 = (
    "#btc_l_22 - по 97000$ закрыл 2/3 позы\n\n"
    "На остаток тейк на 103890$\n\nСтоп в БУ"
)
PENDING_ANNOUNCE_8700 = "📌 1000PEPE / USDT - 1D\n\nОтложка\n\n#1000pepe_l_25"


@pytest.fixture(autouse=True)
def clear_settings_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    """No ANALYST_* leaks between tests (the test_live hygiene)."""
    for name in (
        "ANALYST_SOURCE_MODE",
        "ANALYST_CHANNEL_ID",
        "ANALYST_MTPROTO_API_ID",
        "ANALYST_MTPROTO_API_HASH",
        "ANALYST_MTPROTO_SESSION",
    ):
        monkeypatch.delenv(name, raising=False)


def _relay_env(
    monkeypatch: pytest.MonkeyPatch,
    *,
    api_hash: str = PLANTED_API_HASH,
    session: str = PLANTED_SESSION,
) -> None:
    monkeypatch.setenv("ANALYST_SOURCE_MODE", "mtproto")
    monkeypatch.setenv("ANALYST_CHANNEL_ID", str(CHANNEL_ID))
    monkeypatch.setenv("ANALYST_MTPROTO_API_ID", str(API_ID))
    monkeypatch.setenv("ANALYST_MTPROTO_API_HASH", api_hash)
    monkeypatch.setenv("ANALYST_MTPROTO_SESSION", session)


def _mtproto_new(message_id: int, text: str) -> MtprotoNewMessage:
    """A wire-shaped new-message record, text-only."""
    return MtprotoNewMessage(
        chat_id=CHANNEL_ID,
        message_id=message_id,
        date=UTC_TIME,
        from_name=DEFAULT_FROM,
        text=text,
        photo_handle=None,
        reply_to_message_id=None,
    )


def _mtproto_photo_message(message_id: int, text: str) -> MtprotoNewMessage:
    """A wire-shaped record carrying a photo (handle = str of the id)."""
    return replace(_mtproto_new(message_id, text), photo_handle=str(message_id))


class FakeRelayTransport:
    """In-memory relay transport: a scripted wire + scripted history.

    Each ``poll_events`` call pops the next script step — a batch of
    neutral events, or an exception instance to raise (the backoff
    path). ``backfill`` serves the scripted history records (or
    raises the scripted error); ``download_photo`` serves the photo
    map or raises the scripted per-handle error (the backfill
    photo-skip path). ``on_poll`` runs at the top of each poll, with
    the 1-based poll number — the SIGINT test fires the signal there,
    exactly where the wire thread would deliver one.
    """

    def __init__(
        self,
        *,
        poll_script: Iterable[Sequence[MtprotoEvent] | Exception] = (),
        backfill_records: Iterable[MtprotoNewMessage] | None = None,
        backfill_error: MtprotoTransportError | None = None,
        connect_error: MtprotoTransportError | None = None,
        on_poll: Callable[[int], None] | None = None,
    ) -> None:
        # Fresh list[MtprotoEvent] copies — a Sequence[MtprotoEvent]
        # input may be the narrower list[MtprotoNewMessage] (lists
        # are invariant, sequences are not).
        self._script: list[list[MtprotoEvent] | Exception] = [
            list(step) if not isinstance(step, Exception) else step
            for step in poll_script
        ]
        self._backfill_records = (
            list(backfill_records) if backfill_records is not None else None
        )
        self._backfill_error = backfill_error
        self._connect_error = connect_error
        self._on_poll = on_poll
        self.photo_bytes: dict[str, bytes] = {}
        self.photo_errors: dict[str, MtprotoTransportError] = {}
        self.connect_calls = 0
        self.close_calls = 0
        self.backfill_calls: list[int] = []
        self.ack_calls = 0
        self.poll_calls = 0

    def connect(self) -> None:
        self.connect_calls += 1
        if self._connect_error is not None:
            raise self._connect_error

    def close(self) -> None:
        self.close_calls += 1

    def backfill(self, limit: int) -> list[MtprotoNewMessage]:
        self.backfill_calls.append(limit)
        if self._backfill_error is not None:
            raise self._backfill_error
        assert self._backfill_records is not None
        return list(self._backfill_records)

    def poll_events(self, timeout: float) -> list[MtprotoEvent]:
        self.poll_calls += 1
        if self._on_poll is not None:
            self._on_poll(self.poll_calls)
        step: Sequence[MtprotoEvent] | Exception = (
            self._script.pop(0) if self._script else []
        )
        if isinstance(step, Exception):
            raise step
        return list(step)

    def download_photo(self, handle: str) -> bytes:
        if handle in self.photo_errors:
            raise self.photo_errors[handle]
        return self.photo_bytes[handle]

    def ack(self) -> None:
        self.ack_calls += 1


class _NoBackfillTransport:
    """A relay transport WITHOUT the backfill surface (the presence
    check's negative case)."""

    def __init__(self) -> None:
        self.connect_calls = 0
        self.close_calls = 0

    def connect(self) -> None:
        self.connect_calls += 1

    def close(self) -> None:
        self.close_calls += 1

    def poll_events(self, timeout: float) -> list[MtprotoEvent]:
        return []

    def download_photo(self, handle: str) -> bytes:
        return b""

    def ack(self) -> None:
        pass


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


def _serialized_lines(results: tuple[Any, ...]) -> list[str]:
    return [json.dumps(serialize(result), ensure_ascii=False) for result in results]


def _run_relay(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    transport: FakeRelayTransport | _NoBackfillTransport,
    *,
    polls: int | None = 1,
    backfill: int = 0,
    raw_log: Path | None = None,
) -> int:
    return run_relay(
        polls=polls,
        media_dir=tmp_path / "media",
        backfill=backfill,
        raw_log=raw_log,
        transport_factory=lambda api_id, api_hash, session, channel_id: transport,
    )


# -- 1: the module import never pulls telethon ---------------------------


def test_importing_relay_never_imports_telethon() -> None:
    # relay.py imports the transport class at module scope; the 025
    # lazy-import seam keeps telethon out of every import graph.
    assert "telethon" not in sys.modules


# -- 2: the configuration gate ---------------------------------------------


def test_configuration_gate_names_missing_vars_and_never_the_values(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    # Any transport construction past the gate fails the test fast —
    # the gate must return BEFORE the transport exists.
    def _never_constructed(
        api_id: int, api_hash: str, session: str, channel_id: int
    ) -> Any:
        raise AssertionError("transport constructed despite the gate")

    monkeypatch.setattr(
        "analyst.adapters.cli.relay.TelethonMtprotoTransport", _never_constructed
    )

    # (a) no mtproto mode: exit 2, the requirement named.
    code = run_relay(polls=1)
    assert code == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "ANALYST_SOURCE_MODE=mtproto" in captured.err

    # (b) mtproto mode, everything but the session: the session's
    # ABSENCE is named; the mode is fine and not named.
    monkeypatch.setenv("ANALYST_SOURCE_MODE", "mtproto")
    monkeypatch.setenv("ANALYST_CHANNEL_ID", str(CHANNEL_ID))
    monkeypatch.setenv("ANALYST_MTPROTO_API_ID", str(API_ID))
    monkeypatch.setenv("ANALYST_MTPROTO_API_HASH", PLANTED_API_HASH)
    code = run_relay(polls=1)
    assert code == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "ANALYST_MTPROTO_SESSION" in captured.err
    assert "ANALYST_SOURCE_MODE" not in captured.err
    assert PLANTED_API_HASH not in captured.err
    assert PLANTED_SESSION not in captured.err

    # (c) the 012-finding regression, ported: the sentinel-valued
    # api_hash present while the channel is missing — pydantic's
    # error context would echo the parsed input (the value included);
    # the constructed message never does.
    monkeypatch.setenv("ANALYST_MTPROTO_SESSION", PLANTED_SESSION)
    monkeypatch.delenv("ANALYST_CHANNEL_ID", raising=False)
    code = run_relay(polls=1)
    assert code == 2
    captured = capsys.readouterr()
    assert "ANALYST_CHANNEL_ID" in captured.err
    assert PLANTED_API_HASH not in captured.err
    assert PLANTED_SESSION not in captured.err

    # (d) a wrong mode value: the same gate, names only.
    monkeypatch.setenv("ANALYST_SOURCE_MODE", "banana")
    monkeypatch.setenv("ANALYST_CHANNEL_ID", str(CHANNEL_ID))
    code = run_relay(polls=1)
    assert code == 2
    captured = capsys.readouterr()
    assert "ANALYST_SOURCE_MODE=mtproto" in captured.err
    assert PLANTED_API_HASH not in captured.err


def test_configuration_gate_names_each_of_the_five(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    for missing in (
        "ANALYST_SOURCE_MODE",
        "ANALYST_CHANNEL_ID",
        "ANALYST_MTPROTO_API_ID",
        "ANALYST_MTPROTO_API_HASH",
        "ANALYST_MTPROTO_SESSION",
    ):
        with monkeypatch.context() as context:
            context.setenv("ANALYST_SOURCE_MODE", "mtproto")
            for name, value in (
                ("ANALYST_CHANNEL_ID", str(CHANNEL_ID)),
                ("ANALYST_MTPROTO_API_ID", str(API_ID)),
                ("ANALYST_MTPROTO_API_HASH", PLANTED_API_HASH),
                ("ANALYST_MTPROTO_SESSION", PLANTED_SESSION),
            ):
                context.setenv(name, value)
            context.delenv(missing, raising=False)
            code = run_relay(polls=1)
        assert code == 2
        captured = capsys.readouterr()
        assert captured.out == ""
        assert missing in captured.err
        assert PLANTED_API_HASH not in captured.err
        assert PLANTED_SESSION not in captured.err


# -- 3: connect --------------------------------------------------------------


def test_connect_failure_exits_2_and_closes_once(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    # 028 re-pins the SURVIVING 026 rule: every OTHER connect error
    # is exit 2 (the "login required" reason now carries exit 3 —
    # its own test, group 9).
    _relay_env(monkeypatch)
    transport = FakeRelayTransport(
        poll_script=[[]],
        connect_error=MtprotoTransportError("connect", "transport is closed"),
    )

    code = _run_relay(tmp_path, monkeypatch, transport)

    assert code == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == (
        "analyst relay: connect failed: mtproto connect failed: transport is closed\n"
    )
    assert transport.connect_calls == 1
    assert transport.poll_calls == 0
    # The finally block ran: exactly one close, even on the exit path.
    assert transport.close_calls == 1


# -- 4: backfill --------------------------------------------------------------


def test_backfill_zero_is_never_called(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _relay_env(monkeypatch)
    transport = FakeRelayTransport(
        poll_script=[[_mtproto_new(8701, RESEND_8701)]],
        backfill_records=[_mtproto_new(8702, STACKED_EXIT_8702)],
    )

    code = _run_relay(tmp_path, monkeypatch, transport, backfill=0)

    assert code == 0
    assert transport.backfill_calls == []
    # Only the poll delta: no initial burst.
    ids = [
        json.loads(line)["message_id"]
        for line in capsys.readouterr().out.splitlines()
    ]
    assert ids == [8701]


def test_backfill_unsupported_transport_exits_2(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _relay_env(monkeypatch)
    transport = _NoBackfillTransport()

    code = _run_relay(tmp_path, monkeypatch, transport, backfill=5)

    assert code == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == "analyst relay: transport does not support backfill\n"
    # Connect happens first (startup fail-fast), then the gate.
    assert transport.connect_calls == 1
    assert transport.close_calls == 1


def test_backfill_fetch_failure_exits_2(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _relay_env(monkeypatch)
    transport = FakeRelayTransport(
        poll_script=[[]],
        backfill_error=MtprotoTransportError("backfill", "history unavailable"),
    )

    code = _run_relay(tmp_path, monkeypatch, transport, backfill=10)

    assert code == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == (
        "analyst relay: backfill failed: mtproto backfill failed:"
        " history unavailable\n"
    )
    assert transport.backfill_calls == [10]
    assert transport.poll_calls == 0
    assert transport.close_calls == 1


def test_backfill_success_emits_the_initial_burst_ascending(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _relay_env(monkeypatch)
    records = [
        _mtproto_new(8702, STACKED_EXIT_8702),
        _mtproto_new(8704, ANNOUNCE_MARKET_8704),
    ]
    transport = FakeRelayTransport(poll_script=[[]], backfill_records=records)

    code = _run_relay(tmp_path, monkeypatch, transport, backfill=2, polls=1)

    assert code == 0
    assert transport.backfill_calls == [2]
    # Reference: the same records through the same seam, then the
    # same session — the CLI's stdout lines match its deltas exactly.
    reference_source = MtprotoLiveSource(
        transport, CHANNEL_ID, tmp_path / "reference-media"
    )
    observations, skipped_ids = reference_source.backfill_observations(records)
    assert skipped_ids == []
    reference = LiveSession()
    expected = _serialized_lines(reference.apply(observations))
    out_lines = capsys.readouterr().out.splitlines()
    assert out_lines == expected
    # The burst is ascending (the session's emission order) and there
    # is no tombstone anywhere in it.
    ids = [cast(int, json.loads(line)["message_id"]) for line in out_lines]
    assert ids == [8702, 8704]
    assert all('"deleted"' not in line for line in out_lines)


def test_backfill_photo_skip_continues(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _relay_env(monkeypatch)
    photo_message = _mtproto_photo_message(8700, PENDING_ANNOUNCE_8700)
    plain_message = _mtproto_new(8701, RESEND_8701)
    transport = FakeRelayTransport(
        poll_script=[[]],
        backfill_records=[photo_message, plain_message],
    )
    transport.photo_errors["8700"] = MtprotoTransportError(
        "download_photo", "media unavailable"
    )

    code = _run_relay(tmp_path, monkeypatch, transport, backfill=2, polls=1)

    # The failure did NOT abort the snapshot: the relay continued.
    assert code == 0
    captured = capsys.readouterr()
    err_lines = captured.err.splitlines()
    # ONE stderr line, ids only — never a path error text.
    assert err_lines == [
        "analyst relay: backfill skipped photo downloads for message ids: [8700]"
    ]
    # Reference: the same records through the same seam (the photo
    # download fails there identically) — the photo message maps
    # photo-less, both messages emit.
    reference_source = MtprotoLiveSource(
        transport, CHANNEL_ID, tmp_path / "reference-media"
    )
    observations, skipped_ids = reference_source.backfill_observations(
        [photo_message, plain_message]
    )
    assert skipped_ids == [8700]
    assert observations[0].photo_paths == ()
    reference = LiveSession()
    expected = _serialized_lines(reference.apply(observations))
    assert captured.out.splitlines() == expected
    ids = [cast(int, json.loads(line)["message_id"]) for line in expected]
    assert ids == [8700, 8701]


def test_backfill_applied_before_the_first_poll(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _relay_env(monkeypatch)
    transport = FakeRelayTransport(
        poll_script=[[_mtproto_new(8704, ANNOUNCE_MARKET_8704)]],
        backfill_records=[_mtproto_new(9999, RESEND_8701)],
    )

    code = _run_relay(tmp_path, monkeypatch, transport, backfill=1, polls=1)

    assert code == 0
    ids = [
        cast(int, json.loads(line)["message_id"])
        for line in capsys.readouterr().out.splitlines()
    ]
    # The backfilled 9999 bursts FIRST, then the poll's 8704: had the
    # poll applied first, the ids would arrive as one burst ordered
    # [8704, 9999].
    assert ids == [9999, 8704]


# -- 5: tombstones -------------------------------------------------------------


def test_tombstones_before_deltas_wire_order_never_buffered(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _relay_env(monkeypatch)
    batch_1 = [
        _mtproto_new(8701, RESEND_8701),
        _mtproto_new(8702, STACKED_EXIT_8702),
    ]
    # Wire order: the buffered 8702 FIRST, then the never-buffered
    # 8700 — not ascending, not deduped; verbatim.
    batch_2 = [
        _mtproto_new(8704, ANNOUNCE_MARKET_8704),
        MtprotoDeletedMessages(chat_id=CHANNEL_ID, message_ids=(8702, 8700)),
    ]
    transport = FakeRelayTransport(poll_script=[batch_1, batch_2])

    code = _run_relay(tmp_path, monkeypatch, transport, polls=2)

    assert code == 0
    out_lines = capsys.readouterr().out.splitlines()
    # The reference session over the identical scripted sequence: the
    # relay's lines are its tombstones interleaved with its deltas.
    reference = LiveSession()
    reference_source = MtprotoLiveSource(
        FakeRelayTransport(poll_script=[batch_1, batch_2]),
        CHANNEL_ID,
        tmp_path / "reference-media",
    )
    expected: list[str] = []
    observations_1, deletions_1 = reference_source.poll()
    assert deletions_1 == []
    expected.extend(_serialized_lines(reference.apply(observations_1)))
    observations_2, deletions_2 = reference_source.poll()
    expected.extend(
        json.dumps({"message_id": mid, "deleted": True}, ensure_ascii=False)
        for mid in deletions_2
    )
    expected.extend(_serialized_lines(reference.apply(observations_2, deletions_2)))
    assert out_lines == expected
    # The tombstone JSON shape, exactly (json.dumps default
    # separators), wire order preserved, the never-buffered id
    # included — and both BEFORE the batch's delta lines.
    assert out_lines[2] == '{"message_id": 8702, "deleted": true}'
    assert out_lines[3] == '{"message_id": 8700, "deleted": true}'
    ids = [cast(int, json.loads(line)["message_id"]) for line in out_lines]
    assert ids[-1] == 8704
    assert len(out_lines) == 5


def test_deletion_only_batch_tombstones_no_deltas_no_dedup(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _relay_env(monkeypatch)
    batch_1 = [_mtproto_new(8701, RESEND_8701)]
    # One delete event with a repeated id: three tombstone lines, in
    # exactly this order — no dedup, no sort; nothing was observed,
    # so no delta lines join them.
    batch_2 = [
        MtprotoDeletedMessages(chat_id=CHANNEL_ID, message_ids=(8704, 8700, 8704))
    ]
    transport = FakeRelayTransport(poll_script=[batch_1, batch_2])

    code = _run_relay(tmp_path, monkeypatch, transport, polls=2)

    assert code == 0
    reference = LiveSession()
    reference_source = MtprotoLiveSource(
        FakeRelayTransport(poll_script=[batch_1, batch_2]),
        CHANNEL_ID,
        tmp_path / "reference-media",
    )
    observations_1, _deletions_1 = reference_source.poll()
    expected = _serialized_lines(reference.apply(observations_1))
    observations_2, deletions_2 = reference_source.poll()
    expected.extend(
        json.dumps({"message_id": mid, "deleted": True}, ensure_ascii=False)
        for mid in deletions_2
    )
    expected.extend(_serialized_lines(reference.apply(observations_2, deletions_2)))
    out_lines = capsys.readouterr().out.splitlines()
    assert out_lines == expected
    assert out_lines[1:] == [
        '{"message_id": 8704, "deleted": true}',
        '{"message_id": 8700, "deleted": true}',
        '{"message_id": 8704, "deleted": true}',
    ]


def test_export_path_never_emits_tombstones(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    # The already-covered composition, untouched — a smoke assert:
    # `analyst events` output stays tombstone-free.
    export_dir = tmp_path / "export"
    export_dir.mkdir()
    (export_dir / "messages.html").write_text(
        _wrap_page(
            _text_block(8701, RESEND_8701)
            + _text_block(8704, "📌 ZEN / USDT - 1D<br><br>С текущих<br><br>#zen_l_1")
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr(sys, "argv", ["analyst", "events", str(export_dir)])

    assert cli_main() == 0
    out = capsys.readouterr().out
    assert out
    assert '"deleted"' not in out
    for line in out.splitlines():
        record = cast(dict[str, Any], json.loads(line))
        assert "deleted" not in record


# -- 6: loop semantics ----------------------------------------------------------


def test_transport_error_backoff_never_exits_the_loop(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _relay_env(monkeypatch)
    failure = MtprotoTransportError("poll_events", "rpc timeout")
    transport = FakeRelayTransport(
        poll_script=[
            failure,
            MtprotoTransportError("poll_events", "rpc timeout"),
            [_mtproto_new(8704, ANNOUNCE_MARKET_8704)],
            MtprotoTransportError("poll_events", "flood wait"),
            [_mtproto_new(8701, RESEND_8701)],
        ]
    )
    sleeps: list[float] = []

    code = run_relay(
        polls=2,
        media_dir=tmp_path / "media",
        transport_factory=lambda api_id, api_hash, session, channel_id: transport,
        sleep=sleeps.append,
    )

    assert code == 0
    # The 1,2,1 schedule: two consecutive failures, a success that
    # resets, one failure, then the second success ends the run.
    assert sleeps == [1, 2, 1]
    # All five attempts were made — the loop NEVER exited on errors.
    assert transport.poll_calls == 5
    captured = capsys.readouterr()
    err_lines = captured.err.splitlines()
    assert len(err_lines) == 3
    for line in err_lines:
        stamp, _, rest = line.partition(" ")
        datetime.fromisoformat(stamp)  # raises when not an ISO stamp
        assert "mtproto poll_events failed" in rest
    ids = [
        cast(int, json.loads(line)["message_id"])
        for line in captured.out.splitlines()
    ]
    assert ids == [8704, 8701]
    assert transport.close_calls == 1


def test_empty_batch_counts_as_a_successful_poll(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _relay_env(monkeypatch)
    transport = FakeRelayTransport(
        poll_script=[
            [],
            [_mtproto_new(8701, RESEND_8701)],
            [],
        ]
    )

    code = _run_relay(tmp_path, monkeypatch, transport, polls=3)

    assert code == 0
    # Three SUCCESSFUL polls — the empty ones counted; an empty batch
    # writes no output.
    assert transport.poll_calls == 3
    ids = [
        cast(int, json.loads(line)["message_id"])
        for line in capsys.readouterr().out.splitlines()
    ]
    assert ids == [8701]
    assert transport.close_calls == 1


def test_sigint_stops_the_loop_and_closes_once(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _relay_env(monkeypatch)

    def _raise_stop(poll_number: int) -> None:
        if poll_number == 1:
            # Delivered where the wire thread would deliver one: the
            # poll in flight may finish; the loop then stops.
            signal.raise_signal(signal.SIGINT)

    transport = FakeRelayTransport(
        poll_script=[[_mtproto_new(8704, ANNOUNCE_MARKET_8704)]],
        on_poll=_raise_stop,
    )

    code = run_relay(
        polls=5,
        media_dir=tmp_path / "media",
        transport_factory=lambda api_id, api_hash, session, channel_id: transport,
    )

    assert code == 0
    # The poll in flight finished: its delta printed; then the loop
    # ended on the stop flag — not on --polls (5 would run 5 polls).
    assert transport.poll_calls == 1
    ids = [
        cast(int, json.loads(line)["message_id"])
        for line in capsys.readouterr().out.splitlines()
    ]
    assert ids == [8704]
    assert transport.close_calls == 1


# -- 7: CLI registration ----------------------------------------------------------


def test_cli_help_shows_the_four_relay_flags(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(sys, "argv", ["analyst", "relay", "--help"])
    with pytest.raises(SystemExit) as exit_info:
        cli_main()
    assert exit_info.value.code == 0
    help_text = capsys.readouterr().out
    for flag in ("--charts", "--polls", "--media-dir", "--backfill"):
        assert flag in help_text
    # The top-level help keeps listing every subcommand — the
    # registration added one, changed none.
    monkeypatch.setattr(sys, "argv", ["analyst", "--help"])
    with pytest.raises(SystemExit) as top_exit:
        cli_main()
    assert top_exit.value.code == 0
    top_help = capsys.readouterr().out
    for command in ("observations", "events", "live", "relay"):
        assert command in top_help


def test_cli_dispatches_relay_and_runs_the_loop(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _relay_env(monkeypatch)
    transport = FakeRelayTransport(
        poll_script=[[_mtproto_new(8701, RESEND_8701)]]
    )

    def _factory(
        api_id: int, api_hash: str, session: str, channel_id: int
    ) -> FakeRelayTransport:
        return transport

    monkeypatch.setattr("analyst.adapters.cli.relay.TelethonMtprotoTransport", _factory)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "analyst",
            "relay",
            "--polls",
            "1",
            "--media-dir",
            str(tmp_path / "media"),
        ],
    )

    code = cli_main()

    assert code == 0
    assert transport.connect_calls == 1
    assert transport.close_calls == 1
    out_lines = capsys.readouterr().out.splitlines()
    ids = [cast(int, json.loads(line)["message_id"]) for line in out_lines]
    assert ids == [8701]


# -- 8: the raw log (027) -------------------------------------------------------


def _mtproto_edited(message_id: int, text: str) -> MtprotoEditedMessage:
    """A wire-shaped edited-message record, text-only (the edit path)."""
    return MtprotoEditedMessage(
        chat_id=CHANNEL_ID,
        message_id=message_id,
        date=UTC_TIME,
        from_name=DEFAULT_FROM,
        text=text,
        photo_handle=None,
        reply_to_message_id=None,
    )


def _raw_records(raw_path: Path) -> list[dict[str, Any]]:
    """The raw log's lines, parsed — the file is the test subject."""
    return [
        cast(dict[str, Any], json.loads(line))
        for line in raw_path.read_text(encoding="utf-8").splitlines()
    ]


def test_raw_log_new_and_edited_lines_field_by_field(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _relay_env(monkeypatch)
    raw_path = tmp_path / "raw.jsonl"
    edited_text = RESEND_8701 + "\n\nОтложка 0.052"
    transport = FakeRelayTransport(
        poll_script=[
            [_mtproto_new(8701, RESEND_8701)],
            [_mtproto_edited(8701, edited_text)],
        ]
    )

    code = _run_relay(tmp_path, monkeypatch, transport, polls=2, raw_log=raw_path)

    assert code == 0
    # The raw log is a FILE, never stdout: the serialize envelope
    # never carries source_page — the raw line's one distinctive key.
    assert '"source_page"' not in capsys.readouterr().out
    records = _raw_records(raw_path)
    assert len(records) == 2
    assert records[0] == {
        "message_id": 8701,
        "date": UTC_TIME.isoformat(),
        "text": RESEND_8701,
        "from": DEFAULT_FROM,
        "edited": False,
        "media": "",
        "source_page": SOURCE_PAGE,
    }
    assert records[1] == {
        "message_id": 8701,
        "date": UTC_TIME.isoformat(),
        "text": edited_text,
        "edited": True,
        "from": DEFAULT_FROM,
        "media": "",
        "source_page": SOURCE_PAGE,
    }
    # The spec's key order, exactly (json.dumps keeps it).
    assert list(records[0]) == [
        "message_id",
        "date",
        "text",
        "from",
        "edited",
        "media",
        "source_page",
    ]


def test_raw_log_media_is_the_absolute_photo_path(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _relay_env(monkeypatch)
    photo_message = _mtproto_photo_message(8700, PENDING_ANNOUNCE_8700)
    transport = FakeRelayTransport(poll_script=[[photo_message]])
    transport.photo_bytes["8700"] = b"\xff\xd8fake-jpg"
    raw_path = tmp_path / "raw.jsonl"

    code = _run_relay(tmp_path, monkeypatch, transport, raw_log=raw_path)

    assert code == 0
    records = _raw_records(raw_path)
    expected_media = str(
        (tmp_path / "media" / f"{CHANNEL_ID}_8700_0.jpg").resolve()
    )
    assert records[0]["media"] == expected_media
    media_path = Path(cast(str, records[0]["media"]))
    assert media_path.is_absolute()
    assert media_path.exists()
    # Text verbatim, unicode and newlines kept as the observation
    # holds them.
    assert records[0]["text"] == PENDING_ANNOUNCE_8700


def test_backfilled_messages_raw_log_the_same_way(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _relay_env(monkeypatch)
    photo_message = _mtproto_photo_message(8700, PENDING_ANNOUNCE_8700)
    plain = _mtproto_new(8704, ANNOUNCE_MARKET_8704)
    # An anonymous sender (from_name None): the line keeps it null —
    # from as resolved, never invented.
    anonymous = replace(_mtproto_new(8701, RESEND_8701), from_name=None)
    transport = FakeRelayTransport(
        poll_script=[[anonymous]],
        backfill_records=[photo_message, plain],
    )
    transport.photo_bytes["8700"] = b"\xff\xd8fake-jpg"
    raw_path = tmp_path / "raw.jsonl"

    code = _run_relay(
        tmp_path, monkeypatch, transport, backfill=2, raw_log=raw_path
    )

    assert code == 0
    records = _raw_records(raw_path)
    # Backfill lines first (batch order), then the poll line.
    assert [record["message_id"] for record in records] == [8700, 8704, 8701]
    expected_media = str(
        (tmp_path / "media" / f"{CHANNEL_ID}_8700_0.jpg").resolve()
    )
    assert records[0]["media"] == expected_media
    assert records[1]["text"] == ANNOUNCE_MARKET_8704
    assert records[1]["media"] == ""
    assert records[2]["from"] is None
    assert records[2]["edited"] is False


def test_raw_deletion_lines_wire_order_no_dedup(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _relay_env(monkeypatch)
    # One delete event with a repeated id: three raw deletion lines in
    # exactly the wire order — the tombstone contract, raw side.
    batch = [
        MtprotoDeletedMessages(chat_id=CHANNEL_ID, message_ids=(8704, 8700, 8704))
    ]
    transport = FakeRelayTransport(poll_script=[batch])
    raw_path = tmp_path / "raw.jsonl"

    code = _run_relay(tmp_path, monkeypatch, transport, raw_log=raw_path)

    assert code == 0
    records = _raw_records(raw_path)
    assert [record["message_id"] for record in records] == [8704, 8700, 8704]
    for record in records:
        assert set(record) == {"message_id", "deleted", "date"}
        assert record["deleted"] is True
        date = datetime.fromisoformat(cast(str, record["date"]))
        assert date.tzinfo is not None
    # One stamp for the whole batch (the observation moment).
    assert len({record["date"] for record in records}) == 1


def test_raw_log_unopenable_path_exits_2(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _relay_env(monkeypatch)
    # A DIRECTORY at the file path: open('a') fails portably.
    blocked = tmp_path / "blocked"
    blocked.mkdir()
    transport = FakeRelayTransport(poll_script=[[]])

    def _never_constructed(
        api_id: int, api_hash: str, session: str, channel_id: int
    ) -> FakeRelayTransport:
        raise AssertionError("transport constructed despite the raw log gate")

    code = run_relay(
        polls=1,
        media_dir=tmp_path / "media",
        raw_log=blocked,
        transport_factory=_never_constructed,
    )

    assert code == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == (
        f"analyst relay: cannot open raw log {blocked}: IsADirectoryError\n"
    )
    assert transport.poll_calls == 0


def test_seen_store_skips_torn_lines(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _relay_env(monkeypatch)
    # One valid line (8700), one garbage line, one torn last line
    # (8701, truncated — a crash between write and flush): only the
    # valid id suppresses; the torn one costs its suppression alone.
    raw_path = tmp_path / "raw.jsonl"
    raw_path.write_text(
        '{"message_id": 8700, "date": "2026-01-08T20:45:00+00:00",'
        ' "text": "x", "from": null, "edited": false, "media": "",'
        f' "source_page": "{SOURCE_PAGE}"}}\n'
        "not json at all\n"
        '{"message_id": 8701, "date"',
        encoding="utf-8",
    )
    transport = FakeRelayTransport(
        poll_script=[[]],
        backfill_records=[
            _mtproto_new(8700, PENDING_ANNOUNCE_8700),
            _mtproto_new(8701, RESEND_8701),
        ],
    )

    code = _run_relay(tmp_path, monkeypatch, transport, backfill=2, raw_log=raw_path)

    assert code == 0
    ids = [
        cast(int, json.loads(line)["message_id"])
        for line in capsys.readouterr().out.splitlines()
    ]
    assert ids == [8701]


def test_restart_second_backfill_emits_no_duplicate_deltas(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _relay_env(monkeypatch)
    records = [
        _mtproto_new(8700, PENDING_ANNOUNCE_8700),
        _mtproto_new(8701, RESEND_8701),
    ]
    raw_path = tmp_path / "raw.jsonl"

    # Run 1: a fresh relay, an empty raw log — the backfill seeds the
    # context, bursts its deltas and logs its observations.
    transport_1 = FakeRelayTransport(poll_script=[[]], backfill_records=records)
    code_1 = _run_relay(tmp_path, monkeypatch, transport_1, backfill=2, raw_log=raw_path)
    assert code_1 == 0
    ids_1 = [
        cast(int, json.loads(line)["message_id"])
        for line in capsys.readouterr().out.splitlines()
    ]
    assert ids_1 == [8700, 8701]
    assert [record["message_id"] for record in _raw_records(raw_path)] == [8700, 8701]

    # Run 2: a FRESH relay instance (a restart), the same history, the
    # same raw-log path. The window still feeds the buffer but emits
    # ZERO delta lines — a restart duplicates no output.
    transport_2 = FakeRelayTransport(poll_script=[[]], backfill_records=records)
    code_2 = _run_relay(tmp_path, monkeypatch, transport_2, backfill=2, raw_log=raw_path)
    assert code_2 == 0
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == ""
    # The raw log grew by the re-observed window (an observation is an
    # observation): suppression is a DELTA rule, never a logging rule.
    assert [record["message_id"] for record in _raw_records(raw_path)] == [
        8700,
        8701,
        8700,
        8701,
    ]


def test_restart_edit_after_restart_emits(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _relay_env(monkeypatch)
    records = [_mtproto_new(8701, RESEND_8701)]
    raw_path = tmp_path / "raw.jsonl"
    transport_1 = FakeRelayTransport(poll_script=[[]], backfill_records=records)
    code_1 = _run_relay(tmp_path, monkeypatch, transport_1, backfill=1, raw_log=raw_path)
    assert code_1 == 0
    capsys.readouterr()

    # Run 2: the backfill is suppressed, then a live EDIT arrives —
    # edits are never skipped (an edit is a new wire event). The edit
    # appends «Стоп в БУ» (the stacked-exit's corpus phrase): the
    # resend's record changes — its wire support class moves.
    edited_text = RESEND_8701 + "\n\nСтоп в БУ"
    edit = _mtproto_edited(8701, edited_text)
    transport_2 = FakeRelayTransport(poll_script=[[edit]], backfill_records=records)
    code_2 = _run_relay(tmp_path, monkeypatch, transport_2, backfill=1, raw_log=raw_path)
    assert code_2 == 0
    out_lines = capsys.readouterr().out.splitlines()

    # Reference: the same records through the same seam, the same
    # session — the edit's delta is the relay's whole stdout.
    reference_transport = FakeRelayTransport(
        poll_script=[[edit]], backfill_records=records
    )
    reference_source = MtprotoLiveSource(
        reference_transport, CHANNEL_ID, tmp_path / "reference-media"
    )
    reference = LiveSession()
    seed_observations, _skipped = reference_source.backfill_observations(records)
    reference.apply(seed_observations)
    poll_observations, _deletions = reference_source.poll()
    expected = _serialized_lines(reference.apply(poll_observations))
    assert out_lines == expected
    assert [cast(int, json.loads(line)["message_id"]) for line in out_lines] == [8701]
    # The raw log: run 1's line, the re-observed backfill, the edit.
    records_after = _raw_records(raw_path)
    assert [record["message_id"] for record in records_after] == [8701, 8701, 8701]
    assert [record["edited"] for record in records_after] == [False, False, True]
    assert records_after[2]["text"] == edited_text


def test_restart_backfill_still_feeds_the_buffer(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _relay_env(monkeypatch)
    records = [_mtproto_new(8701, RESEND_8701)]
    raw_path = tmp_path / "raw.jsonl"
    transport_1 = FakeRelayTransport(poll_script=[[]], backfill_records=records)
    code_1 = _run_relay(tmp_path, monkeypatch, transport_1, backfill=1, raw_log=raw_path)
    assert code_1 == 0
    capsys.readouterr()

    # Run 2: the backfill is suppressed, then a live poll delivers an
    # UNCHANGED duplicate of 8701. The backfill FED the buffer (the
    # engine's context is rebuilt): the duplicate's record equals the
    # stored one — NO delta line. A starved buffer (the backfill
    # skipped instead of applied) would emit 8701 as new. Telethon's
    # update-state never redelivers live; the duplicate models the
    # buffer-rebuild proof, the observation is what a restart's
    # in-window edge would deliver.
    duplicate = _mtproto_new(8701, RESEND_8701)
    transport_2 = FakeRelayTransport(
        poll_script=[[duplicate]], backfill_records=records
    )
    code_2 = _run_relay(tmp_path, monkeypatch, transport_2, backfill=1, raw_log=raw_path)

    assert code_2 == 0
    captured = capsys.readouterr()
    assert captured.out == ""
    # The duplicate still raw-logs (an observation is an observation).
    assert [record["message_id"] for record in _raw_records(raw_path)] == [
        8701,
        8701,
        8701,
    ]


def test_live_polls_never_suppress_seen_ids(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _relay_env(monkeypatch)
    records = [_mtproto_new(8701, RESEND_8701)]
    raw_path = tmp_path / "raw.jsonl"
    transport_1 = FakeRelayTransport(poll_script=[[]], backfill_records=records)
    code_1 = _run_relay(tmp_path, monkeypatch, transport_1, backfill=1, raw_log=raw_path)
    assert code_1 == 0
    capsys.readouterr()

    # Run 2 WITHOUT backfill: a live poll delivers 8701 — an id the
    # raw log already holds. Live polls are UNCHANGED by 027: the
    # delta emits (the seen-store suppresses backfill only).
    redelivery = _mtproto_new(8701, RESEND_8701)
    transport_2 = FakeRelayTransport(poll_script=[[redelivery]])
    code_2 = _run_relay(tmp_path, monkeypatch, transport_2, raw_log=raw_path)

    assert code_2 == 0
    ids = [
        cast(int, json.loads(line)["message_id"])
        for line in capsys.readouterr().out.splitlines()
    ]
    assert ids == [8701]


def test_restart_deletion_tombstones_raw_and_event(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _relay_env(monkeypatch)
    records = [
        _mtproto_new(8700, PENDING_ANNOUNCE_8700),
        _mtproto_new(8704, ANNOUNCE_MARKET_8704),
    ]
    raw_path = tmp_path / "raw.jsonl"
    transport_1 = FakeRelayTransport(poll_script=[[]], backfill_records=records)
    code_1 = _run_relay(tmp_path, monkeypatch, transport_1, backfill=2, raw_log=raw_path)
    assert code_1 == 0
    capsys.readouterr()

    # Run 2: the backfill is suppressed; a live batch deletes the
    # buffered 8700 and delivers a new 8702 — the deletion tombstones
    # on BOTH surfaces (stdout event + raw line), the raw deletion
    # line BEFORE the batch's observation line.
    batch = [
        _mtproto_new(8702, STACKED_EXIT_8702),
        MtprotoDeletedMessages(chat_id=CHANNEL_ID, message_ids=(8700,)),
    ]
    transport_2 = FakeRelayTransport(poll_script=[batch], backfill_records=records)
    code_2 = _run_relay(tmp_path, monkeypatch, transport_2, backfill=2, raw_log=raw_path)
    assert code_2 == 0
    out_lines = capsys.readouterr().out.splitlines()
    assert out_lines[0] == '{"message_id": 8700, "deleted": true}'

    # Reference: the same sequence — the tombstone plus the batch's
    # deltas, in order.
    reference_transport = FakeRelayTransport(
        poll_script=[batch], backfill_records=records
    )
    reference_source = MtprotoLiveSource(
        reference_transport, CHANNEL_ID, tmp_path / "reference-media"
    )
    reference = LiveSession()
    seed_observations, _skipped = reference_source.backfill_observations(records)
    reference.apply(seed_observations)
    poll_observations, deletions = reference_source.poll()
    expected = [
        json.dumps({"message_id": mid, "deleted": True}, ensure_ascii=False)
        for mid in deletions
    ]
    expected.extend(_serialized_lines(reference.apply(poll_observations, deletions)))
    assert out_lines == expected

    records_after = _raw_records(raw_path)
    assert [record["message_id"] for record in records_after] == [
        8700,
        8704,
        8700,
        8704,
        8700,
        8702,
    ]
    deletion_record = records_after[4]
    assert set(deletion_record) == {"message_id", "deleted", "date"}
    assert deletion_record["deleted"] is True
    date = datetime.fromisoformat(cast(str, deletion_record["date"]))
    assert date.tzinfo is not None


def test_flag_absent_no_raw_file_same_stdout(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _relay_env(monkeypatch)
    records = [
        _mtproto_new(8700, PENDING_ANNOUNCE_8700),
        _mtproto_new(8701, RESEND_8701),
    ]
    # Without --raw-log: no raw file is created anywhere under the
    # run's tree, and the stdout is byte-identical to the same run
    # WITH the flag (the raw log changes no stdout line) — the 026
    # behavior, unchanged.
    transport_a = FakeRelayTransport(poll_script=[[]], backfill_records=records)
    code_a = _run_relay(tmp_path, monkeypatch, transport_a, backfill=2)
    assert code_a == 0
    out_a = capsys.readouterr().out
    assert list(tmp_path.rglob("*.jsonl")) == []

    transport_b = FakeRelayTransport(poll_script=[[]], backfill_records=records)
    code_b = _run_relay(
        tmp_path, monkeypatch, transport_b, backfill=2, raw_log=tmp_path / "raw.jsonl"
    )
    assert code_b == 0
    out_b = capsys.readouterr().out
    assert out_b == out_a
    assert (tmp_path / "raw.jsonl").exists()


def test_cli_help_shows_the_raw_log_flag(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(sys, "argv", ["analyst", "relay", "--help"])
    with pytest.raises(SystemExit) as exit_info:
        cli_main()
    assert exit_info.value.code == 0
    help_text = capsys.readouterr().out
    for flag in ("--charts", "--polls", "--media-dir", "--backfill", "--raw-log"):
        assert flag in help_text


def test_cli_dispatches_relay_with_raw_log(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _relay_env(monkeypatch)
    transport = FakeRelayTransport(poll_script=[[_mtproto_new(8701, RESEND_8701)]])

    def _factory(
        api_id: int, api_hash: str, session: str, channel_id: int
    ) -> FakeRelayTransport:
        return transport

    monkeypatch.setattr("analyst.adapters.cli.relay.TelethonMtprotoTransport", _factory)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "analyst",
            "relay",
            "--polls",
            "1",
            "--media-dir",
            str(tmp_path / "media"),
            "--raw-log",
            str(tmp_path / "raw.jsonl"),
        ],
    )

    code = cli_main()

    assert code == 0
    ids = [
        cast(int, json.loads(line)["message_id"])
        for line in capsys.readouterr().out.splitlines()
    ]
    assert ids == [8701]
    assert [record["message_id"] for record in _raw_records(tmp_path / "raw.jsonl")] == [
        8701
    ]


# -- 9: exit code 3 + per-line flush (028) --------------------------------------


def test_connect_failure_login_required_exits_3_and_closes_once(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    # 028 Part A: an unauthorized session is the service's stop
    # signal — the unit's RestartPreventExitStatus=3 reads exactly
    # this exit code, so a lost/revoked session never retries against
    # Telegram every 10 s. Same stderr discipline as exit 2: names,
    # no secrets, ONE line.
    _relay_env(monkeypatch)
    raw_path = tmp_path / "raw.jsonl"
    transport = FakeRelayTransport(
        poll_script=[[]],
        connect_error=MtprotoTransportError("connect", "login required"),
    )

    code = _run_relay(tmp_path, monkeypatch, transport, raw_log=raw_path)

    assert code == 3
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == (
        "analyst relay: connect failed: mtproto connect failed: login required\n"
    )
    assert transport.connect_calls == 1
    assert transport.poll_calls == 0
    # The finally block ran: exactly one close, even on the exit path.
    assert transport.close_calls == 1
    # No raw-log lines: the writer opened before the transport (the
    # 027 order) but connect failed before anything was observed —
    # the journal of a dead session is empty; the file itself exists.
    assert raw_path.exists()
    assert raw_path.read_text(encoding="utf-8") == ""


def test_cli_dispatch_login_required_exits_the_process_with_3(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    # The console script turns main()'s return into the process exit
    # status — the 3 the unit's RestartPreventExitStatus=3 reads.
    _relay_env(monkeypatch)
    transport = FakeRelayTransport(
        poll_script=[[]],
        connect_error=MtprotoTransportError("connect", "login required"),
    )

    def _factory(
        api_id: int, api_hash: str, session: str, channel_id: int
    ) -> FakeRelayTransport:
        return transport

    monkeypatch.setattr("analyst.adapters.cli.relay.TelethonMtprotoTransport", _factory)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "analyst",
            "relay",
            "--polls",
            "1",
            "--media-dir",
            str(tmp_path / "media"),
        ],
    )

    assert cli_main() == 3
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == (
        "analyst relay: connect failed: mtproto connect failed: login required\n"
    )
    assert transport.close_calls == 1


def test_stdout_and_raw_log_lines_flushed_as_written(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # 028 Part B: the unit runs with PYTHONUNBUFFERED=1, but the code
    # must not depend on it — every stdout line (tombstone + delta)
    # and every raw-log line is flushed the moment it is written: a
    # SIGKILL between lines may lose the line being formed, never the
    # lines already emitted. The pin: stdout is a REAL block-buffered
    # file (a regular file — open() block-buffers it, not a tty), and
    # the on-disk bytes are read MID-RUN (at the top of the second
    # poll, before batch 2 exists and before any handle is closed)
    # through separate read handles — only flushed data can appear.
    monkeypatch.delenv("PYTHONUNBUFFERED", raising=False)
    _relay_env(monkeypatch)
    raw_path = tmp_path / "raw.jsonl"
    stdout_path = tmp_path / "events.jsonl"
    stdout_handle = stdout_path.open("w", encoding="utf-8")
    monkeypatch.setattr(sys, "stdout", stdout_handle)
    # The capture is genuinely block-buffered — a tty or line
    # buffering would make this pin vacuous.
    assert stdout_handle.line_buffering is False

    batch_1 = [
        _mtproto_new(8701, RESEND_8701),
        MtprotoDeletedMessages(chat_id=CHANNEL_ID, message_ids=(8700,)),
    ]
    batch_2 = [_mtproto_new(8704, ANNOUNCE_MARKET_8704)]
    snapshots: list[tuple[bytes, bytes]] = []

    def _on_poll(number: int) -> None:
        if number == 2:
            snapshots.append((stdout_path.read_bytes(), raw_path.read_bytes()))

    transport = FakeRelayTransport(poll_script=[batch_1, batch_2], on_poll=_on_poll)

    code = _run_relay(tmp_path, monkeypatch, transport, polls=2, raw_log=raw_path)

    assert code == 0
    # The reference session over the identical script (the group-5
    # pattern): expected stdout = batch 1's tombstones then deltas,
    # batch 2's after them.
    reference = LiveSession()
    reference_source = MtprotoLiveSource(
        FakeRelayTransport(poll_script=[batch_1, batch_2]),
        CHANNEL_ID,
        tmp_path / "reference-media",
    )
    observations_1, deletions_1 = reference_source.poll()
    expected_batch_1 = [
        json.dumps({"message_id": mid, "deleted": True}, ensure_ascii=False)
        for mid in deletions_1
    ]
    expected_batch_1.extend(_serialized_lines(reference.apply(observations_1, deletions_1)))
    observations_2, deletions_2 = reference_source.poll()
    expected_stdout = list(expected_batch_1)
    expected_stdout.extend(
        json.dumps({"message_id": mid, "deleted": True}, ensure_ascii=False)
        for mid in deletions_2
    )
    expected_stdout.extend(_serialized_lines(reference.apply(observations_2, deletions_2)))

    # The MID-RUN snapshot: batch 1's lines are already on disk —
    # through the block-buffered stdout handle and the raw writer,
    # neither closed yet. Batch 2 is NOT there yet.
    assert len(snapshots) == 1
    stdout_bytes, raw_bytes = snapshots[0]
    assert stdout_bytes.decode("utf-8").splitlines() == expected_batch_1
    raw_lines = raw_bytes.decode("utf-8").splitlines()
    assert len(raw_lines) == 2
    deletion_record = cast(dict[str, Any], json.loads(raw_lines[0]))
    assert deletion_record["message_id"] == 8700
    assert deletion_record["deleted"] is True
    # The raw deletion date is the observation moment (the 027
    # contract) — tz-aware ISO, unpinned beyond that.
    deletion_stamp = datetime.fromisoformat(cast(str, deletion_record["date"]))
    assert deletion_stamp.tzinfo is not None
    assert cast(dict[str, Any], json.loads(raw_lines[1])) == {
        "message_id": 8701,
        "date": UTC_TIME.isoformat(),
        "text": RESEND_8701,
        "from": DEFAULT_FROM,
        "edited": False,
        "media": "",
        "source_page": SOURCE_PAGE,
    }

    # After the run the whole output is on disk — every line of both
    # batches (the file was never flushed by US, only by the code's
    # own per-line flushes).
    assert stdout_path.read_text(encoding="utf-8").splitlines() == expected_stdout
    stdout_handle.close()
