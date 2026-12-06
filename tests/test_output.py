"""The output adapter: results printed exactly as ``to_dict()`` gives them, and the run summary.

The results are built directly, so every field the adapter prints is one the test put there:
a line must equal ``json.dumps(result.to_dict())`` byte for byte, with the wire mark, the flags
and the deal state after included, and the summary must count what the results carry and
repeat what the snapshot holds, adding nothing.
"""

import json
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from io import StringIO

from analyst.adapters.output import (
    RunSummary,
    format_summary,
    result_to_json,
    summarize,
    write_json_array,
    write_json_lines,
)
from analyst.domain.channel import DealSummary, LedgerSnapshot
from analyst.domain.channel.facts import FactSource, Instrument
from analyst.domain.signals import (
    DealStateView,
    EntryResult,
    ExitResult,
    LevelView,
    NoSignalResult,
    Result,
    Wire,
)
from analyst.domain.vocabulary import Flag

OFFSET = timezone(timedelta(hours=6))


def source(message_id: int) -> FactSource:
    return FactSource(
        message_id=message_id,
        time=datetime(2026, 1, 5, 20, 21, 32, tzinfo=OFFSET),
        photo=f"photos/photo_{message_id}.jpg",
    )


def entry(message_id: int = 8700) -> EntryResult:
    return EntryResult(
        deal_id="1000pepe_l_25",
        side="long",
        instrument=Instrument(ticker="1000PEPE", timeframe="1D"),
        flags=("U-LEVEL-ON-CHART",),
        wire=Wire(support="partial", notes=("W-CANDLE-CLOSE-STOP",)),
        state_after=DealStateView(status="announced", remaining="1", accumulated_size="1"),
        source=source(message_id),
        execution="limit",
        levels=(LevelView(price=None, source="chart"),),
        size="1",
    )


def exit_(message_id: int = 8702, flags: tuple[Flag, ...] = ("U-NEVER-ANNOUNCED",)) -> ExitResult:
    return ExitResult(
        deal_id="btc_l_22",
        side="long",
        instrument=Instrument(ticker="BTC"),
        flags=flags,
        wire=Wire(support="supported"),
        state_after=DealStateView(status="open", remaining="0.3333", accumulated_size="1"),
        source=source(message_id),
        price="97000",
        execution="limit",
        trigger="take",
        finality="partial",
    )


def commentary(message_id: int = 8787) -> NoSignalResult:
    return NoSignalResult(
        deal_id=None,
        side=None,
        instrument=Instrument(),
        flags=(),
        wire=Wire(support="uncarryable", notes=("W-LEDGER-ONLY",)),
        state_after=None,
        source=source(message_id),
        reason="закрыл вручную; комментарий",
    )


def snapshot() -> LedgerSnapshot:
    return LedgerSnapshot(
        open=(
            DealSummary(
                deal_id="btc_l_22", side="long", ticker="BTC", status="open", remaining="0.3333", accumulated_size="1"
            ),
        ),
        announced=(
            DealSummary(
                deal_id="1000pepe_l_25", side="long", ticker="1000PEPE", status="announced", remaining="1", accumulated_size="1"
            ),
        ),
        closed=(
            DealSummary(deal_id="link_l_11", side="long", ticker="LINK", status="closed", remaining="0", accumulated_size="1"),
        ),
        withdrawn=2,
    )


def as_json(result: Result) -> str:
    return json.dumps(result.to_dict(), ensure_ascii=False)


def test_json_lines_print_each_result_as_to_dict_gives_it() -> None:
    results = [entry(), exit_(), commentary()]
    stream = StringIO()

    assert write_json_lines(results, stream) == 3

    text = stream.getvalue()
    assert text == "".join(as_json(result) + "\n" for result in results)
    lines = text.splitlines()
    assert len(lines) == 3
    for line, result in zip(lines, results, strict=True):
        assert json.loads(line) == result.to_dict()
    first = json.loads(lines[0])
    assert first["wire"] == {"support": "partial", "notes": ["W-CANDLE-CLOSE-STOP"]}
    assert first["flags"] == ["U-LEVEL-ON-CHART"]
    assert first["after"] == {"status": "announced", "remaining": "1", "accumulated_size": "1", "open_levels": [], "takes": []}
    assert json.loads(lines[1])["after"]["remaining"] == "0.3333"  # type: ignore[index]


def test_result_to_json_is_to_dict_verbatim_with_non_ascii_kept() -> None:
    text = result_to_json(commentary())

    assert "\n" not in text
    assert text == as_json(commentary())
    assert "закрыл вручную" in text
    assert list(json.loads(text)) == ["source", "kind", "deal", "side", "reason", "flags", "wire"]


def test_json_array_prints_one_array_of_the_same_records() -> None:
    results = [entry(), exit_(), commentary()]
    stream = StringIO()

    assert write_json_array(results, stream) == 3

    text = stream.getvalue()
    assert text.startswith("[\n") and text.endswith("]\n")
    assert json.loads(text) == [result.to_dict() for result in results]


def test_no_results_print_no_lines_and_an_empty_array() -> None:
    lines, array = StringIO(), StringIO()

    assert write_json_lines([], lines) == 0
    assert write_json_array([], array) == 0

    assert lines.getvalue() == ""
    assert array.getvalue() == "[]\n"


def test_summary_counts_kinds_flags_wire_notes_and_support_and_repeats_the_snapshot() -> None:
    results: list[Result] = [
        entry(),
        exit_(),
        exit_(8741, flags=("U-NEVER-ANNOUNCED", "U-TAG-REUSE")),
        replace(commentary(), state_after=None),
        commentary(8801),
    ]

    summary = summarize(snapshot(), results)

    assert isinstance(summary, RunSummary)
    assert summary.open == snapshot().open and summary.announced == snapshot().announced
    assert len(summary.closed) == 1 and summary.withdrawn == 2
    assert summary.results == 5
    assert summary.by_kind == {"exit": 2, "no_signal": 2, "entry": 1}
    assert summary.by_flag == {"U-NEVER-ANNOUNCED": 2, "U-TAG-REUSE": 1, "U-LEVEL-ON-CHART": 1}
    assert summary.by_wire_note == {"W-LEDGER-ONLY": 2, "W-CANDLE-CLOSE-STOP": 1}
    assert summary.by_wire_support == {"supported": 2, "uncarryable": 2, "partial": 1}
    assert summary.to_dict() == {
        "open": [{"deal": "btc_l_22", "side": "long", "ticker": "BTC", "remaining": "0.3333", "accumulated_size": "1"}],
        "announced": [{"deal": "1000pepe_l_25", "side": "long", "ticker": "1000PEPE", "remaining": "1", "accumulated_size": "1"}],
        "closed": 1,
        "withdrawn": 2,
        "results": 5,
        "by_kind": summary.by_kind,
        "by_flag": summary.by_flag,
        "by_wire_note": summary.by_wire_note,
        "by_wire_support": summary.by_wire_support,
    }


def test_summary_counts_are_most_frequent_first_then_by_name() -> None:
    summary = summarize(snapshot(), [commentary(), commentary(8801), entry(), exit_(), commentary(8828)])

    assert list(summary.by_kind) == ["no_signal", "entry", "exit"]
    assert list(summary.by_flag) == ["U-LEVEL-ON-CHART", "U-NEVER-ANNOUNCED"]
    assert list(summary.by_wire_support) == ["uncarryable", "partial", "supported"]


def test_format_summary_prints_deals_with_remainder_and_size_then_the_counts() -> None:
    text = format_summary(summarize(snapshot(), [entry(), exit_(), commentary()]))

    assert text.splitlines() == [
        "open deals: 1",
        "  btc_l_22 long BTC remaining 0.3333 of 1",
        "announced pendings: 1",
        "  1000pepe_l_25 long 1000PEPE remaining 1 of 1",
        "closed deals: 1",
        "withdrawn: 2",
        "results: 3",
        "  by kind: entry 1, exit 1, no_signal 1",
        "  by flag: U-LEVEL-ON-CHART 1, U-NEVER-ANNOUNCED 1",
        "  by wire note: W-CANDLE-CLOSE-STOP 1, W-LEDGER-ONLY 1",
        "  by wire support: partial 1, supported 1, uncarryable 1",
    ]


def test_an_empty_run_summarizes_to_zero_counts_and_no_deals() -> None:
    text = format_summary(summarize(LedgerSnapshot(open=(), announced=(), closed=(), withdrawn=0), []))

    assert text.splitlines() == [
        "open deals: 0",
        "announced pendings: 0",
        "closed deals: 0",
        "withdrawn: 0",
        "results: 0",
        "  by kind: none",
        "  by flag: none",
        "  by wire note: none",
        "  by wire support: none",
    ]
