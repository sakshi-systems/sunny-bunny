"""OCR composition tests (011): path resolution, CLI wiring, doubt notes.

Constructed fixtures only (house rule: corpus files are not fixtures —
the message texts embedded for the CLI mini-export are verbatim corpus
lines the test_text_profile constants name, and the photo files are
plain bytes: the reader is a fixture, no OCR runs here). No
full-corpus OCR test — that run is the integrator's check; the
real-photo reader itself is covered by test_chart_ocr.py (010).
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, cast

import pytest

from analyst.adapters.cli import main as cli_main
from analyst.adapters.cli.events import PathResolvingChartReader
from analyst.adapters.output.serialize import serialize
from analyst.adapters.telegram.export_html import read_export
from analyst.domain.channel.chart import ChartColor, ChartLine, ChartReading
from analyst.domain.channel.facts import (
    FactKind,
    InterpretedFact,
    Level,
    Side,
)
from analyst.domain.channel.observation import SourceObservation
from analyst.domain.engine import DealLedger
from analyst.domain.signals import project
from analyst.domain.signals.projection import (
    _with_chart_doubt_notes,  # pyright: ignore[reportPrivateUsage]
)
from analyst.profiles.traders_team import TradersTeamTextProfile

_TZ = timezone(timedelta(hours=6))
_TIME = datetime(2026, 1, 8, 20, 45, tzinfo=_TZ)
_EPOCH_SECONDS = 1767622892  # 2026-01-05 20:21:32 UTC+06:00
_DATE_PLUS_6 = "05.01.2026 20:21:32 UTC+06:00"
_DEFAULT_FROM = "Traders team by Mozart"

# Corpus-verbatim message texts (ChatExport_2026-11-02_sample; the
# test_text_profile constants name the ids) in their HTML form.
_PENDING_ANNOUNCE_8700 = (
    "📌 1000PEPE / USDT - 1D<br><br>Отложка<br><br>#1000pepe_l_25"
)
_EXTRA_BUY_8779 = (
    "#bnb_l_19 - по голубым линиям добавлюсь еще на 2 СП<br><br>Без тейка"
)

_ANSWER = ChartReading((), ("fixture reading",))


class _RecordingReader:
    """A fixture inner reader: records paths, answers a fixed reading."""

    def __init__(self, answer: ChartReading) -> None:
        self.answer = answer
        self.paths: list[Path] = []

    def read_chart(self, image_path: Path) -> ChartReading:
        self.paths.append(image_path)
        return self.answer


def _wrap_page(blocks: str) -> str:
    return (
        "<!DOCTYPE html><html><head><meta charset='utf-8'/></head>"
        "<body><div class='page_wrap'><div class='history'>"
        + blocks
        + "</div></div></body></html>"
    )


def _message_block(message_id: int, text: str, photo: str) -> str:
    photo_html = (
        f"<a class='photo_wrap pull_left' href='{photo}'>"
        f"<img class='photo' src='{photo}_thumb.jpg'/></a>"
    )
    return (
        f"<div class='message default clearfix' id='message{message_id}'>"
        "<div class='body'>"
        f"<div class='pull_right date details' title='{_DATE_PLUS_6}'>20:21</div>"
        f"<div class='from_name'>{_DEFAULT_FROM}</div>"
        f"{photo_html}"
        f"<div class='text'>{text}</div>"
        "</div></div>"
    )


def _cyan_pair() -> ChartReading:
    return ChartReading(
        (
            ChartLine(
                color=ChartColor.CYAN, price=706.70, price_text="706.70", note=None
            ),
            ChartLine(
                color=ChartColor.CYAN, price=510.80, price_text="510.80", note=None
            ),
        ),
        (),
    )


class _FakeOcrReader:
    """Stands in for RapidOcrChartReader at the CLI's construction site.

    Every instance records the paths the profile asks it to read; the
    answer is the class attribute (the test sets it before the run).
    """

    instances: list["_FakeOcrReader"] = []
    answer: ChartReading = ChartReading((), ())

    def __init__(self) -> None:
        self.paths: list[Path] = []
        _FakeOcrReader.instances.append(self)

    def read_chart(self, image_path: Path) -> ChartReading:
        self.paths.append(image_path)
        return _FakeOcrReader.answer


def _run_cli(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    *extra: str,
) -> list[dict[str, Any]]:
    argv = ["analyst", "events", str(tmp_path), *extra]
    monkeypatch.setattr(sys, "argv", argv)
    assert cli_main() == 0
    return [json.loads(line) for line in capsys.readouterr().out.splitlines()]


def _write_export(tmp_path: Path, blocks: str) -> None:
    (tmp_path / "messages.html").write_text(_wrap_page(blocks), encoding="utf-8")


# -- B1: the path-resolving wrapper -------------------------------------


def test_wrapper_resolves_relative_paths_against_base(tmp_path: Path) -> None:
    photo = tmp_path / "photos" / "photo.jpg"
    photo.parent.mkdir()
    photo.write_bytes(b"photo")
    inner = _RecordingReader(_ANSWER)
    wrapper = PathResolvingChartReader(inner, tmp_path)
    reading = wrapper.read_chart(Path("photos/photo.jpg"))
    assert inner.paths == [photo]
    assert reading is _ANSWER


def test_wrapper_passes_absolute_paths_through(tmp_path: Path) -> None:
    photo = tmp_path / "photo.jpg"
    photo.write_bytes(b"photo")
    inner = _RecordingReader(_ANSWER)
    wrapper = PathResolvingChartReader(inner, tmp_path)
    wrapper.read_chart(photo)
    assert inner.paths == [photo]


def test_wrapper_delegates_missing_resolved_path_as_is(tmp_path: Path) -> None:
    # No file at base/photos/missing.jpg: the ORIGINAL href goes to the
    # inner reader unchanged — its graceful empty-reading behavior
    # stands (the wrapper never raises, never invents a path).
    inner = _RecordingReader(_ANSWER)
    wrapper = PathResolvingChartReader(inner, tmp_path)
    reading = wrapper.read_chart(Path("photos/missing.jpg"))
    assert inner.paths == [Path("photos/missing.jpg")]
    assert reading is _ANSWER


# -- B1: the CLI wiring --------------------------------------------------


def test_cli_charts_constructs_reader_and_reads_resolved_paths(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    _FakeOcrReader.instances = []
    _FakeOcrReader.answer = ChartReading(
        (
            ChartLine(
                color=ChartColor.PURPLE,
                price=0.008815,
                price_text="0.008815",
                note=None,
            ),
        ),
        (),
    )
    monkeypatch.setattr(
        "analyst.adapters.chart_ocr.RapidOcrChartReader", _FakeOcrReader
    )
    photo = tmp_path / "photos" / "photo_8700.jpg"
    photo.parent.mkdir()
    photo.write_bytes(b"photo")
    _write_export(
        tmp_path,
        _message_block(8700, _PENDING_ANNOUNCE_8700, "photos/photo_8700.jpg"),
    )
    records = _run_cli(tmp_path, monkeypatch, capsys, "--charts")
    assert len(_FakeOcrReader.instances) == 1
    assert _FakeOcrReader.instances[0].paths == [photo]
    event = records[0]["events"][0]
    assert event["kind"] == "deferred_entry"
    assert event["signal_price"] == "0.008815"
    # The fill retires the signal_price_none gap note. O19: the
    # mini-stream's 1000pepe_l_25 is stop-less — the §6.2 gap keeps
    # its position, broker_requires_stop is appended.
    assert event["wire_notes"] == ["6.2", "broker_requires_stop"]
    # 018: the size-less announcement's visible default rides the
    # local notes (after the provenance note). O19: the stop-less
    # marker rides with the kind's own notes, before the 018 flag.
    assert event["local"]["notes"] == [
        "triggered_semantics_degraded_to_limit",
        "chart_price",
        "no_stop_in_channel",
        "size_source: default",
    ]


def test_cli_without_charts_never_constructs_the_reader(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    _FakeOcrReader.instances = []
    monkeypatch.setattr(
        "analyst.adapters.chart_ocr.RapidOcrChartReader", _FakeOcrReader
    )
    photo = tmp_path / "photos" / "photo_8700.jpg"
    photo.parent.mkdir()
    photo.write_bytes(b"photo")
    _write_export(
        tmp_path,
        _message_block(8700, _PENDING_ANNOUNCE_8700, "photos/photo_8700.jpg"),
    )
    argv = ["analyst", "events", str(tmp_path)]
    monkeypatch.setattr(sys, "argv", argv)
    assert cli_main() == 0
    lines = capsys.readouterr().out.splitlines()
    assert _FakeOcrReader.instances == []
    # The output equals the no-reader run of the same export (the
    # composition itself, driven directly).
    observations = list(read_export(tmp_path))
    facts = list(TradersTeamTextProfile().parse_all(observations))
    ledger = DealLedger.build(facts)
    (result,) = project(observations, facts, ledger)
    expected = json.dumps(serialize(result), ensure_ascii=False)
    assert lines == [expected]
    event = json.loads(lines[0])["events"][0]
    assert event["signal_price"] is None
    # O19: stop-less placement — the new gap joins the §6.2 mark and
    # the unfilled-price blocker.
    assert event["wire_notes"] == [
        "6.2",
        "broker_requires_stop",
        "signal_price_none",
    ]


def test_cli_charts_missing_photo_delegates_the_original_href(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    # The photo href names no existing file: the wrapper hands the
    # ORIGINAL href to the reader (as-is) — the answer still flows and
    # the doubt notes land on the events exactly as with a real read.
    _FakeOcrReader.instances = []
    _FakeOcrReader.answer = _cyan_pair()
    monkeypatch.setattr(
        "analyst.adapters.chart_ocr.RapidOcrChartReader", _FakeOcrReader
    )
    _write_export(
        tmp_path,
        _message_block(8779, _EXTRA_BUY_8779, "photos/photo_8779.jpg"),
    )
    records = _run_cli(tmp_path, monkeypatch, capsys, "--charts")
    assert len(_FakeOcrReader.instances) == 1
    assert _FakeOcrReader.instances[0].paths == [Path("photos/photo_8779.jpg")]
    size_event, take_event = records[0]["events"]
    assert size_event["kind"] == "size"
    # O18: the chart's two cyan lines WIN — the zone level expands to
    # two (ascending), the stated 2 СП splits 1+1 (the ambiguous
    # note is gone).
    assert [level["price"] for level in size_event["local"]["levels"]] == [
        510.80,
        706.70,
    ]
    assert size_event["local"]["notes"] == ["chart_zone_split: 1+1"]
    assert take_event["kind"] == "take_level"
    assert take_event["local"]["notes"] == [
        "level_on_chart",
        "no_chart_candidate",
        "chart_doubt_count: 1",
    ]


# -- B2: the chart-doubt notes on the projection ------------------------


def _obs(
    message_id: int,
    text: str | None = "текст сообщения",
    *,
    photo: str | None = None,
) -> SourceObservation:
    return SourceObservation(
        message_id=message_id,
        time=_TIME,
        from_name=_DEFAULT_FROM if text is not None else None,
        text=text,
        photo_paths=(photo,) if photo is not None else (),
        thumb_paths=(),
        edited=False,
        reply_to_message_id=None,
        source_page="messages.html",
    )


def _fact(
    message_id: int,
    kind: FactKind,
    *,
    uncertainty: tuple[str, ...] = (),
    mode: str | None = None,
    levels: tuple[Level, ...] = (),
    size_sp: int | None = None,
) -> InterpretedFact:
    return InterpretedFact(
        message_id=message_id,
        time=_TIME,
        continuation=False,
        deal_id="test_l_1",
        deal_by_reply_only=False,
        ticker="test",
        side=Side.LONG,
        timeframe=None,
        kind=kind,
        mode=mode,
        levels=levels,
        share=None,
        share_verbatim=None,
        share_scope=None,
        size_sp=size_sp,
        negated=False,
        uncertainty=uncertainty,
        evidence=(),
    )


def _event_notes(
    fact: InterpretedFact, observation: SourceObservation
) -> tuple[str, ...]:
    """The notes of the (single) event the fact emits."""
    ledger = DealLedger.build([fact])
    (result,) = project([observation], [fact], ledger)
    assert result.events
    return result.events[0].notes


def test_no_chart_candidate_rides_the_event_notes() -> None:
    # O20: одно вхождение — нота счёта 1, последняя в doubt-блоке.
    fact = _fact(
        1,
        FactKind.TP_CHANGE,
        levels=(Level(None, True, "take", "tp deferred"),),
        uncertainty=("no_chart_candidate",),
    )
    assert _event_notes(fact, _obs(1)) == (
        "level_on_chart",
        "no_chart_candidate",
        "chart_doubt_count: 1",
    )


def test_ambiguous_listing_rides_the_event_notes_verbatim() -> None:
    listing = "chart_ambiguous_candidates: 706.70, 510.80"
    fact = _fact(
        2,
        FactKind.SIZE_OVERRIDE,
        levels=(Level(None, True, "extra_buy", "по голубым линиям"),),
        size_sp=2,
        uncertainty=("level_on_chart", listing),
    )
    assert _event_notes(fact, _obs(2)) == (listing, "chart_doubt_count: 1")


def test_unreadable_flag_rides_with_its_provider_note() -> None:
    fact = _fact(
        3,
        FactKind.TP_CHANGE,
        levels=(Level(None, True, "take", "tp deferred"),),
        uncertainty=("chart_price_unreadable: label too blurry",),
    )
    assert _event_notes(fact, _obs(3)) == (
        "level_on_chart",
        "chart_price_unreadable: label too blurry",
        "chart_doubt_count: 1",
    )


def test_fact_without_doubt_flags_keeps_notes_unchanged() -> None:
    # O20: ноль сомнительных флагов — ноты не меняются, ноты счёта
    # нет вовсе.
    fact = _fact(
        4,
        FactKind.TP_CHANGE,
        levels=(Level(None, True, "take", "tp deferred"),),
        uncertainty=("level_on_chart", "time_interpolated"),
    )
    assert _event_notes(fact, _obs(4)) == ("level_on_chart",)


def test_filled_level_still_swaps_level_on_chart_for_chart_price() -> None:
    # 009's rule under B2: a chart-settled level carries chart_price,
    # not level_on_chart; no doubt flags, no doubt notes. O19: the
    # constructed deal is stop-less — the marker rides after the
    # kind's own notes.
    fact = _fact(
        5,
        FactKind.DEAL_ANNOUNCED,
        mode="pending",
        levels=(Level(0.008815, True, "entry"),),
        uncertainty=("chart_price",),
    )
    assert _event_notes(fact, _obs(5)) == (
        "triggered_semantics_degraded_to_limit",
        "chart_price",
        "no_stop_in_channel",
    )


def test_doubt_flags_dedupe_and_keep_fact_order() -> None:
    fact = _fact(
        6,
        FactKind.TP_CHANGE,
        levels=(Level(None, True, "take", "tp deferred"),),
        uncertainty=(
            "chart_alignment_by_price_order",
            "no_chart_candidate",
            "no_chart_candidate",
            "chart_price_unreadable: label too blurry",
        ),
    )
    assert _event_notes(fact, _obs(6)) == (
        "level_on_chart",
        "chart_alignment_by_price_order",
        "no_chart_candidate",
        "chart_price_unreadable: label too blurry",
        "chart_doubt_count: 4",
    )


def test_two_listings_with_different_payloads_both_ride() -> None:
    fact = _fact(
        7,
        FactKind.TP_CHANGE,
        levels=(Level(None, True, "take", "tp deferred"),),
        uncertainty=(
            "chart_ambiguous_candidates: 706.70, 510.80",
            "chart_ambiguous_candidates: 950.80",
        ),
    )
    assert _event_notes(fact, _obs(7)) == (
        "level_on_chart",
        "chart_ambiguous_candidates: 706.70, 510.80",
        "chart_ambiguous_candidates: 950.80",
        "chart_doubt_count: 2",
    )


def test_repeated_same_flag_one_note_count_two() -> None:
    # O20: тот же флаг дважды — одна флаговая нота (дедуп внутри
    # факта), счёт вхождений 2.
    fact = _fact(
        8,
        FactKind.TP_CHANGE,
        levels=(Level(None, True, "take", "tp deferred"),),
        uncertainty=("no_chart_candidate", "no_chart_candidate"),
    )
    assert _event_notes(fact, _obs(8)) == (
        "level_on_chart",
        "no_chart_candidate",
        "chart_doubt_count: 2",
    )


def test_flag_already_in_event_notes_count_rides_once() -> None:
    # O20: флаг уже был в нотах события — не дублируется, а нота
    # счёта едет всё равно (фолд случился — в этом смысл) и сама
    # максимум один раз. Ветка защитная: ни один конструктор события
    # не кладёт сомнительный флаг в нотах, поэтому проход гоняется
    # напрямую на уже размеченном событии.
    fact = _fact(
        9,
        FactKind.TP_CHANGE,
        levels=(Level(None, True, "take", "tp deferred"),),
        uncertainty=("no_chart_candidate",),
    )
    ledger = DealLedger.build([fact])
    (result,) = project([_obs(9)], [fact], ledger)
    (event,) = result.events
    assert event.notes == (
        "level_on_chart",
        "no_chart_candidate",
        "chart_doubt_count: 1",
    )
    again = _with_chart_doubt_notes(event, fact)
    assert again.notes == event.notes


# -- B2 end-to-end: the 8779 spot through the profile -------------------


def test_8779_doubt_notes_reach_the_serialized_events() -> None:
    # Two cyan candidates against one extra_buy level: O18 — the
    # chart's line count arbitrates, the level expands and the split
    # rides the events' local.notes — the corpus spot check, on a
    # constructed observation with the verbatim text.
    reader = _RecordingReader(_cyan_pair())
    observation = _obs(
        8779,
        "#bnb_l_19 - по голубым линиям добавлюсь еще на 2 СП\n\nБез тейка",
        photo="photos/photo_8779.jpg",
    )
    facts = list(
        TradersTeamTextProfile().parse_all([observation], chart_reader=reader)
    )
    ledger = DealLedger.build(facts)
    (result,) = project([observation], facts, ledger)
    record = cast(dict[str, Any], serialize(result))
    events = cast(list[dict[str, Any]], record["events"])
    size_event, take_event = events
    assert size_event["kind"] == "size"
    assert [level["price"] for level in size_event["local"]["levels"]] == [
        510.80,
        706.70,
    ]
    assert [level["role"] for level in size_event["local"]["levels"]] == [
        "extra_buy",
        "extra_buy",
    ]
    assert [
        level["note"] for level in size_event["local"]["levels"]
    ] == ["по голубым линиям", "по голубым линиям"]
    assert size_event["local"]["notes"] == ["chart_zone_split: 1+1"]
    assert take_event["kind"] == "take_level"
    assert take_event["local"]["notes"] == [
        "level_on_chart",
        "no_chart_candidate",
        "chart_doubt_count: 1",
    ]
