"""Wire adapter tests (spec 007 Parts D+E, delivered as task 008).

Constructed fixtures only (house rule: corpus files are not fixtures).
The corpus texts embedded for the CLI mini-export are verbatim lines
of the messages the test_text_profile constants name. Classification
tests walk the shipped MATRIX table itself; the corpus tallies
(210/142/330 after O19's stop-less flip) were verified on the real
export in a scratch run, not in fixtures.
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, cast

import pytest

from analyst.adapters.cli import main as cli_main
from analyst.adapters.output import MATRIX, MatrixRow, classify, serialize
from analyst.adapters.output.matrix import MatrixCondition
from analyst.domain.channel.facts import (
    FactKind,
    InterpretedFact,
    Level,
    Side,
)
from analyst.domain.channel.observation import SourceObservation
from analyst.domain.engine import DealLedger
from analyst.domain.signals import (
    EventKind,
    MessageResult,
    NoSignal,
    SignalEvent,
    project,
)
from analyst.domain.signals.projection import NOTE_NO_STOP_IN_CHANNEL

_TZ = timezone(timedelta(hours=6))
_TIME = datetime(2026, 1, 8, 20, 45, tzinfo=_TZ)
_EPOCH_SECONDS = 1767622892  # 2026-01-05 20:21:32 UTC+06:00
_DATE_PLUS_6 = "05.01.2026 20:21:32 UTC+06:00"

_EVENT_KEYS = {
    "kind",
    "wire_support",
    "wire_notes",
    "strategy_source_id",
    "direction",
    "stop_percent",
    "stop_price",
    "percent",
    "created_at",
    "signal_price",
    "execution_type",
    "local",
}
_LOCAL_KEYS = {"share", "share_scope", "size_sp", "stop_kind", "levels", "notes"}

# HTML block helpers, same shape as test_export_reader's (page wrapping
# is structural, not data; each test file stays self-contained).
_DEFAULT_FROM = "Traders team by Mozart"


def _wrap_page(blocks: str) -> str:
    return (
        "<!DOCTYPE html><html><head><meta charset='utf-8'/></head>"
        "<body><div class='page_wrap'><div class='history'>"
        + blocks
        + "</div></div></body></html>"
    )


def _message_block(
    message_id: int,
    *,
    classes: str = "message default clearfix",
    title: str | None = _DATE_PLUS_6,
    from_name: str | None = _DEFAULT_FROM,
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


def _text_block(message_id: int, text: str) -> str:
    return _message_block(message_id, inner=f"<div class='text'>{text}</div>")


def _event_record(event: SignalEvent) -> dict[str, Any]:
    result = MessageResult(message_id=event.message_id, time=None, events=(event,))
    record = serialize(result)
    events = cast(list[dict[str, Any]], record["events"])
    return events[0]


def _result_record(result: MessageResult) -> dict[str, Any]:
    return cast(dict[str, Any], serialize(result))


def _obs(message_id: int, text: str | None = "текст") -> SourceObservation:
    return SourceObservation(
        message_id=message_id,
        time=_TIME,
        from_name="Traders team by Mozart" if text is not None else None,
        text=text,
        photo_paths=(),
        thumb_paths=(),
        edited=False,
        reply_to_message_id=None,
        source_page="messages.html",
    )


def _event_for(row: MatrixRow) -> SignalEvent:
    """An event meeting the matrix row's condition (kind + condition)."""
    if row.condition is MatrixCondition.STOP_LESS:
        # O19: the note is the condition's own carrier.
        return SignalEvent(
            message_id=9900,
            created_at=_EPOCH_SECONDS,
            kind=row.kind,
            execution_type="market",
            notes=(NOTE_NO_STOP_IN_CHANNEL,),
        )
    if row.condition is MatrixCondition.PERCENT_FULL:
        return SignalEvent(
            message_id=9900, created_at=_EPOCH_SECONDS, kind=row.kind, percent=1.0
        )
    if row.condition is MatrixCondition.PERCENT_FRACTIONAL:
        return SignalEvent(
            message_id=9900, created_at=_EPOCH_SECONDS, kind=row.kind, percent=0.5
        )
    if row.condition is MatrixCondition.PERCENT_NONE:
        return SignalEvent(message_id=9900, created_at=_EPOCH_SECONDS, kind=row.kind)
    if row.condition is MatrixCondition.EXECUTION_TYPE_NONE:
        return SignalEvent(
            message_id=9900,
            created_at=_EPOCH_SECONDS,
            kind=row.kind,
            execution_type=None,
        )
    return SignalEvent(
        message_id=9900,
        created_at=_EPOCH_SECONDS,
        kind=row.kind,
        execution_type="market",
    )


# -- the classification matrix, walked end-to-end -----------------------


def test_matrix_covers_every_kind() -> None:
    assert {row.kind for row in MATRIX} == set(EventKind)


def test_matrix_conditions_partition_entry_and_exit() -> None:
    # O19: STOP_LESS joins the entry-family conditions — it is
    # orthogonal to execution_type and fires FIRST (the kind's own
    # rows keep their positions below it).
    entry_conditions = {
        row.condition
        for row in MATRIX
        if row.kind is EventKind.ENTRY
    }
    assert entry_conditions == {
        MatrixCondition.STOP_LESS,
        MatrixCondition.EXECUTION_TYPE_STATED,
        MatrixCondition.EXECUTION_TYPE_NONE,
    }
    for kind in (EventKind.DEFERRED_ENTRY, EventKind.ENTRY_RESEND):
        conditions = [row.condition for row in MATRIX if row.kind is kind]
        assert conditions[0] is MatrixCondition.STOP_LESS
        assert MatrixCondition.STOP_LESS not in conditions[1:]
    exit_conditions = {
        row.condition for row in MATRIX if row.kind is EventKind.EXIT
    }
    assert exit_conditions == {
        MatrixCondition.PERCENT_FULL,
        MatrixCondition.PERCENT_FRACTIONAL,
        MatrixCondition.PERCENT_NONE,
    }


@pytest.mark.parametrize("row", MATRIX)
def test_matrix_row_walked_end_to_end(row: MatrixRow) -> None:
    event = _event_for(row)
    assert classify(event) is row
    record = _event_record(event)
    assert record["wire_support"] == row.support.value
    assert set(row.gaps) <= set(record["wire_notes"])


def test_no_row_left_unmatched() -> None:
    # The two field-partitioned kinds classify on every value state.
    for percent in (1.0, 0.5, None):
        event = SignalEvent(
            message_id=9900, created_at=_EPOCH_SECONDS, kind=EventKind.EXIT,
            percent=percent,
        )
        classify(event)
    for execution_type in ("market", "limit", None):
        event = SignalEvent(
            message_id=9900,
            created_at=_EPOCH_SECONDS,
            kind=EventKind.ENTRY,
            execution_type=execution_type,
        )
        classify(event)


# -- rendering rules ----------------------------------------------------


@pytest.mark.parametrize(
    ("percent", "rendered"),
    [
        (2 / 3, "0.6666666666666666"),  # 8702: no silent rounding
        (2.4, "2.4"),  # 8936: the reopened-deal reading, unclamped
        (1.0, "1.0"),
        (0.5, "0.5"),
        (None, None),
    ],
)
def test_percent_renders_as_proto_string(percent: float, rendered: str) -> None:
    event = SignalEvent(
        message_id=9900,
        created_at=_EPOCH_SECONDS,
        kind=EventKind.EXIT,
        percent=percent,
    )
    assert _event_record(event)["percent"] == rendered


def test_proto_string_price_fields_and_local_numbers() -> None:
    event = SignalEvent(
        message_id=9900,
        created_at=_EPOCH_SECONDS,
        kind=EventKind.ENTRY,
        signal_price=0.4515,
        stop_price=103890.0,
        levels=(Level(0.4515, False, "entry"),),
    )
    record = _event_record(event)
    assert record["signal_price"] == "0.4515"
    assert record["stop_price"] == "103890.0"
    assert record["stop_percent"] is None  # never stated by this channel
    level = record["local"]["levels"][0]
    assert level["price"] == 0.4515  # channel form stays numeric in local


def test_entry_execution_type_always_explicit() -> None:
    event = SignalEvent(
        message_id=9900,
        created_at=_EPOCH_SECONDS,
        kind=EventKind.ENTRY,
        execution_type="market",
    )
    record = _event_record(event)
    assert record["execution_type"] == "market"
    assert record["wire_support"] == "carried"
    assert record["wire_notes"] == []


def test_entry_without_execution_type_degrades() -> None:
    # A mode-less announcement: sending an absent value would lean on
    # the proto's read-as-market default — degraded, the None named.
    event = SignalEvent(
        message_id=9900,
        created_at=_EPOCH_SECONDS,
        kind=EventKind.ENTRY,
        execution_type=None,
    )
    record = _event_record(event)
    assert record["wire_support"] == "degraded"
    assert "execution_type" in record
    assert record["execution_type"] is None
    assert "execution_type_none" in record["wire_notes"]


def test_entry_resend_carried_with_execution_type_none() -> None:
    # §3 stateless correlation: same (source_id, direction), new price —
    # O17 family C (market companion / manual activation): the missing
    # execution_type renders explicitly, class stays carried.
    event = SignalEvent(
        message_id=9900,
        created_at=_EPOCH_SECONDS,
        kind=EventKind.ENTRY_RESEND,
        strategy_source_id="test_l_1",
        direction=Side.SHORT,
        signal_price=97.5,
    )
    record = _event_record(event)
    assert record["wire_support"] == "carried"
    assert record["execution_type"] is None
    assert record["direction"] == "SHORT"
    assert record["signal_price"] == "97.5"
    assert "execution_type_none" in record["wire_notes"]
    assert "6.4" in record["wire_notes"]


def test_entry_resend_degraded_with_limit_execution() -> None:
    # O17: the отложка resend (cancel + place, LIMIT by definition)
    # lands as limit semantics on this door — degraded, §6.2, the same
    # treatment as deferred_entry; the 6.4/execution_type_none notes
    # fell away for the отложка family.
    event = SignalEvent(
        message_id=9900,
        created_at=_EPOCH_SECONDS,
        kind=EventKind.ENTRY_RESEND,
        strategy_source_id="test_l_1",
        direction=Side.LONG,
        signal_price=97.5,
        execution_type="limit",
    )
    record = _event_record(event)
    assert record["wire_support"] == "degraded"
    assert record["execution_type"] == "limit"
    assert record["wire_notes"] == ["6.2"]


def test_entry_cancel_uncarryable_without_execution_type_note() -> None:
    # O17: a pending-cancel maps to NEITHER re-send (edit) NOR exit —
    # uncarryable, §6.4 (the pin has no cancel carrier); the None
    # execution_type is NOT a missing field (not applicable: nothing
    # is placed), so no execution_type_none blocker note names it.
    event = SignalEvent(
        message_id=9900,
        created_at=_EPOCH_SECONDS,
        kind=EventKind.ENTRY_CANCEL,
        strategy_source_id="test_l_1",
        direction=Side.LONG,
    )
    record = _event_record(event)
    assert record["wire_support"] == "uncarryable"
    assert record["execution_type"] is None
    assert record["wire_notes"] == ["6.4"]
    assert "execution_type_none" not in record["wire_notes"]


def test_direction_renders_proto_enum_names() -> None:
    for side, rendered in ((Side.LONG, "LONG"), (Side.SHORT, "SHORT")):
        event = SignalEvent(
            message_id=9900,
            created_at=_EPOCH_SECONDS,
            kind=EventKind.ENTRY,
            direction=side,
        )
        assert _event_record(event)["direction"] == rendered
    unbound = SignalEvent(
        message_id=9900, created_at=_EPOCH_SECONDS, kind=EventKind.EXIT
    )
    assert _event_record(unbound)["direction"] is None


def test_none_blockers_name_the_wire_fields() -> None:
    # created_at blocks every wire message (§4).
    no_time = SignalEvent(
        message_id=9900, created_at=None, kind=EventKind.EXIT, percent=1.0
    )
    assert "created_at_none" in _event_record(no_time)["wire_notes"]
    # signal_price blocks the deferred entry (its limit/trigger price).
    deferred_priced = SignalEvent(
        message_id=9900,
        created_at=_EPOCH_SECONDS,
        kind=EventKind.DEFERRED_ENTRY,
        signal_price=92000.0,
    )
    assert "signal_price_none" not in _event_record(deferred_priced)["wire_notes"]
    deferred_chart = SignalEvent(
        message_id=9900,
        created_at=None,
        kind=EventKind.DEFERRED_ENTRY,
        notes=("level_on_chart",),
    )
    record = _event_record(deferred_chart)
    # order: row gaps, then the blocker notes in table order.
    assert record["wire_notes"] == [
        "6.2",
        "created_at_none",
        "signal_price_none",
    ]


def test_source_id_none_named_by_no_source_binding() -> None:
    event = SignalEvent(
        message_id=9900,
        created_at=_EPOCH_SECONDS,
        kind=EventKind.EXIT,
        strategy_source_id=None,
        percent=1.0,
        notes=("no_source_binding",),
    )
    record = _event_record(event)
    assert "no_source_binding" in record["wire_notes"]
    assert record["strategy_source_id"] is None
    assert record["local"]["notes"] == ["no_source_binding"]


def test_wire_notes_order_gaps_blockers_domain_notes() -> None:
    event = SignalEvent(
        message_id=9900,
        created_at=_EPOCH_SECONDS,
        kind=EventKind.EXIT,
        percent=None,
        notes=("unknown_fraction", "no_source_binding"),
    )
    assert _event_record(event)["wire_notes"] == [
        "6.1",
        "unknown_fraction",
        "no_source_binding",
    ]


def test_stop_out_at_breakeven_wire_shape() -> None:
    # 9274-style «вышла в ноль» (O15): the fact is a STOP_OUT with the
    # at-breakeven level — the wire record is the standard stop_out row
    # (uncarryable, broker_side_execution_report only), local.stop_kind
    # «БУ», and the retired reading-point note appears NOWHERE.
    fact = InterpretedFact(
        message_id=9274,
        time=_TIME,
        continuation=False,
        deal_id="qlc_l_2",
        deal_by_reply_only=False,
        ticker="qlc",
        side=Side.LONG,
        timeframe=None,
        kind=FactKind.STOP_OUT,
        mode=None,
        levels=(Level(None, False, "stop", note="at breakeven"),),
        share=None,
        share_verbatim=None,
        size_sp=None,
        negated=False,
        uncertainty=(),
        evidence=("#qlc_l_2 - вышла в ноль",),
    )
    results = project(
        [_obs(9274, "#qlc_l_2 - вышла в ноль")],
        [fact],
        DealLedger.build([fact]),
    )
    record = _result_record(results[0])
    event = record["events"][0]
    assert event["kind"] == "stop_out"
    assert event["wire_support"] == "uncarryable"
    assert event["wire_notes"] == ["broker_side_execution_report"]
    assert event["percent"] is None
    assert event["local"]["stop_kind"] == "БУ"
    assert event["local"]["levels"] == []
    assert event["local"]["notes"] == []
    assert "reading_point_exit_at_breakeven_vs_price_returned" not in json.dumps(
        record
    )


def test_local_only_notes_stay_local() -> None:
    event = SignalEvent(
        message_id=9900,
        created_at=_EPOCH_SECONDS,
        kind=EventKind.ENTRY,
        direction=Side.SHORT,
        execution_type="market",
        notes=("hedge_short", "level_on_chart"),
        levels=(Level(None, True, "entry"),),
    )
    record = _event_record(event)
    assert record["wire_notes"] == []
    assert record["local"]["notes"] == ["hedge_short", "level_on_chart"]


def test_local_subobject_shape() -> None:
    event = SignalEvent(
        message_id=9900,
        created_at=_EPOCH_SECONDS,
        kind=EventKind.SIZE,
        strategy_source_id="test_l_1",
        size_sp=2,
        stop_kind="СЛ",
        share=0.5,
        share_scope="original",
        levels=(Level(64330.0, False, "stop", "СЛ"),),
    )
    record = _event_record(event)
    assert record["wire_support"] == "uncarryable"
    assert record["wire_notes"] == ["source_relative_size"]
    local = record["local"]
    assert set(local) == _LOCAL_KEYS
    assert local["size_sp"] == 2
    assert local["stop_kind"] == "СЛ"
    assert local["share"] == 0.5
    assert local["share_scope"] == "original"
    level = local["levels"][0]
    assert set(level) == {"price", "on_chart", "role", "note"}
    assert level == {"price": 64330.0, "on_chart": False, "role": "stop", "note": "СЛ"}


def test_envelope_key_sets_and_no_signal() -> None:
    result = MessageResult(message_id=8787, time=None, no_signal=NoSignal.VOICE)
    record = serialize(result)
    assert set(record) == {"message_id", "time", "no_signal", "events"}
    assert record["message_id"] == 8787
    assert record["time"] is None
    assert record["no_signal"] == "voice"
    assert record["events"] == []
    with_event = MessageResult(
        message_id=9900,
        time=_TIME,
        events=(SignalEvent(message_id=9900, created_at=None, kind=EventKind.EXIT),),
    )
    with_record = _result_record(with_event)
    assert set(with_record) == {"message_id", "time", "no_signal", "events"}
    assert with_record["time"] == _TIME.isoformat()
    assert with_record["no_signal"] is None
    assert set(with_record["events"][0]) == _EVENT_KEYS


# -- CLI: `analyst events` on a constructed mini-export -----------------

# Verbatim corpus lines (the test_text_profile constants name the ids).
_ANNOUNCE_MARKET_8704 = "📌 ZEN / USDT - 1D<br><br>С текущих<br><br>#zen_l_1"
_ANNOUNCE_PENDING_8742 = (
    "📌 BTC / USDT - 1D<br><br>"
    "Новая отложка на 3 СП по голубым линиям, без тейка<br><br>#btc_l_23"
)
_RESEND_8701 = "#1000pepe_l_25 - поменял отложку"
_STACKED_8702 = (
    "#btc_l_22 - по 97000$ закрыл 2/3 позы<br><br>"
    "На остаток тейк на 103890$<br><br>Стоп в БУ"
)
_COMMENTARY_9176 = (
    "#sol_l_24 - солана снова оживает, оба поставленных ранее ТП актуальны"
)
_EXIT_HALF_8882_LINE = (
    "#xag_l_1 - закрыл половину остатка, верхний ТП без изменений"
)


def _run_cli(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: Any, *extra: str
) -> list[dict[str, Any]]:
    argv = ["analyst", "events", str(tmp_path), *extra]
    monkeypatch.setattr(sys, "argv", argv)
    assert cli_main() == 0
    return [json.loads(line) for line in capsys.readouterr().out.splitlines()]


def test_cli_events_json_lines(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    page = _wrap_page(
        _text_block(8704, _ANNOUNCE_MARKET_8704)
        + _text_block(8742, _ANNOUNCE_PENDING_8742)
        + _text_block(8701, _RESEND_8701)
        + _text_block(8702, _STACKED_8702)
        + _text_block(9176, _COMMENTARY_9176)
    )
    (tmp_path / "messages.html").write_text(page, encoding="utf-8")
    records = _run_cli(tmp_path, monkeypatch, capsys)
    assert [record["message_id"] for record in records] == [
        8704,
        8742,
        8701,
        8702,
        9176,
    ]

    entry = records[0]["events"][0]
    assert entry["kind"] == "entry"
    # O19: zen_l_1 is stop-less in this mini-stream — the placement
    # is named (no_stop_in_channel) and the broker rejects it.
    assert entry["wire_support"] == "uncarryable"
    assert entry["wire_notes"] == ["broker_requires_stop"]
    assert entry["strategy_source_id"] == "zen_l_1"
    assert entry["direction"] == "LONG"
    assert entry["execution_type"] == "market"
    assert entry["created_at"] == _EPOCH_SECONDS
    # O18: the visible size default rides the local notes.
    assert entry["local"]["size_sp"] == 1
    assert entry["local"]["notes"] == [
        "level_on_chart",
        "no_stop_in_channel",
        "size_source: default",
    ]

    deferred = records[1]["events"][0]
    assert deferred["kind"] == "deferred_entry"
    # O19: stop-less deferred — the §6.2 gap keeps its position, the
    # broker_requires_stop gap is appended, the class flips.
    assert deferred["wire_support"] == "uncarryable"
    assert deferred["wire_notes"] == ["6.2", "broker_requires_stop",
                                      "signal_price_none"]
    assert deferred["execution_type"] == "limit"
    assert deferred["local"]["size_sp"] == 3

    resend = records[2]["events"][0]
    assert resend["kind"] == "entry_resend"
    # O17: «поменял отложку» is cancel + place of a pending — LIMIT by
    # definition. O19: stop-less — the §6.4 row fires with the new gap
    # (the §6.2 limit-degradation note falls away for this class).
    assert resend["wire_support"] == "uncarryable"
    assert resend["wire_notes"] == ["6.4", "broker_requires_stop"]
    assert resend["execution_type"] == "limit"
    assert resend["strategy_source_id"] == "1000pepe_l_25"
    assert resend["local"]["notes"] == [
        "cancel_plus_place",
        "level_on_chart",
        "no_stop_in_channel",
    ]

    exit_, take, stop = records[3]["events"]
    assert exit_["kind"] == "exit"
    assert exit_["wire_support"] == "degraded"
    assert exit_["wire_notes"] == ["6.1", "never_announced_deal"]
    assert exit_["percent"] == "0.6666666666666666"
    assert exit_["local"]["share"] == 2 / 3
    assert exit_["local"]["share_scope"] == "original"
    assert take["kind"] == "take_level"
    assert take["wire_support"] == "uncarryable"
    assert take["wire_notes"] == ["6.5"]
    assert take["local"]["levels"][0]["price"] == 103890.0
    assert stop["kind"] == "stop_statement"
    assert stop["wire_support"] == "uncarryable"
    assert stop["wire_notes"] == ["6.5", "6.7"]
    assert stop["local"]["stop_kind"] == "БУ"

    assert records[4]["no_signal"] == "commentary"
    assert records[4]["events"] == []


def test_cli_events_limit_is_a_prefix(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    page = _wrap_page(
        _text_block(8704, _ANNOUNCE_MARKET_8704)
        + _text_block(8742, _ANNOUNCE_PENDING_8742)
        + _text_block(8701, _RESEND_8701)
    )
    (tmp_path / "messages.html").write_text(page, encoding="utf-8")
    full = _run_cli(tmp_path, monkeypatch, capsys)
    limited = _run_cli(tmp_path, monkeypatch, capsys, "--limit", "2")
    assert len(limited) == 2
    assert limited == full[:2]


def test_cli_events_limit_parses_the_whole_stream(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    # --limit caps PRINTED lines, never the input: a joined continuation
    # (m2) interpolates its time from the LATER head (m3) — the printed
    # line must carry a created_at, which a truncated input could not.
    later = "05.01.2026 21:21:32 UTC+06:00"
    page = _wrap_page(
        _text_block(8704, _ANNOUNCE_MARKET_8704)
        + _message_block(
            8702,
            classes="message default clearfix joined",
            title=None,
            from_name=None,
            inner=f"<div class='text'>{_EXIT_HALF_8882_LINE}</div>",
        )
        + _message_block(8703, title=later, inner=_commentary_inner())
    )
    (tmp_path / "messages.html").write_text(page, encoding="utf-8")
    records = _run_cli(tmp_path, monkeypatch, capsys, "--limit", "2")
    assert len(records) == 2
    assert records[1]["message_id"] == 8702
    event = records[1]["events"][0]
    assert event["kind"] == "exit"
    assert event["created_at"] is not None


def _commentary_inner() -> str:
    return f"<div class='text'>{_COMMENTARY_9176}</div>"
