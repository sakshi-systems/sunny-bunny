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
    MtprotoDeletedMessages,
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
) -> int:
    return run_relay(
        polls=polls,
        media_dir=tmp_path / "media",
        backfill=backfill,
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
    _relay_env(monkeypatch)
    transport = FakeRelayTransport(
        poll_script=[[]],
        connect_error=MtprotoTransportError("connect", "login required"),
    )

    code = _run_relay(tmp_path, monkeypatch, transport)

    assert code == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == (
        "analyst relay: connect failed: mtproto connect failed: login required\n"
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
