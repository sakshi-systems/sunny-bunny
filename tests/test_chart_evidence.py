"""Chart-evidence seam tests (spec 009, Parts A-C).

Constructed observations carrying corpus-verbatim message texts (house
rule: corpus FILES are not fixtures — lines are quoted); the reader is
a fixture answering by image path, its calls recorded. Floats are
chosen binary-exact so plain ``==`` pins the values.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, cast

from analyst.adapters.output.matrix import classify
from analyst.adapters.output.serialize import serialize
from analyst.domain.channel.chart import ChartColor, ChartLine, ChartReading
from analyst.domain.channel.facts import (
    CHART_ALIGNMENT_BY_PRICE_ORDER,
    CHART_PRICE,
    LEVEL_ON_CHART,
    NO_CHART_CANDIDATE,
    InterpretedFact,
)
from analyst.domain.channel.observation import SourceObservation
from analyst.domain.engine import DealLedger
from analyst.domain.signals import MessageResult, project
from analyst.profiles.traders_team import TradersTeamTextProfile

_TZ = timezone(timedelta(hours=6))
_TIME = datetime(2026, 1, 8, 20, 45, tzinfo=_TZ)

# Corpus-verbatim message texts (ChatExport_2026-11-02_sample).
_PENDING_ANNOUNCE = "📌 1000PEPE / USDT - 1D\n\nОтложка\n\n#1000pepe_l_25"  # 8700
_CURRENT_ANNOUNCE = "📌 ZEN / USDT - 1D\n\nС текущих\n\n#zen_l_1"  # 8704
_STOP_IN_BU = "#xmr_l_2 - закрыл 75% позы\n\nСтоп в БУ"  # 8713
_EQUAL_TAKES = "#sol_l_24 - выставил 2 равных тейка"  # 8793
_EXTRA_BUY_LINES = (
    "#bnb_l_19 - по голубым линиям добавлюсь еще на 2 СП\n\nБез тейка"  # 8779
)
_STOP_STAYS = "#ton_l_9 - закрыл треть\n\nСтоп в БУ пока что НЕ перевожу"  # 8925
_EXIT_ONLY = "#xmr_l_2 - закрыл 75% позы"  # 8713 without the stop line


class _FixtureReader:
    """A ChartReader answering by image path; every call recorded."""

    def __init__(self, readings: dict[str, ChartReading]) -> None:
        self._readings = readings
        self.calls: list[str] = []

    def read_chart(self, image_path: Path) -> ChartReading:
        self.calls.append(str(image_path))
        return self._readings[str(image_path)]


def _obs(
    message_id: int, text: str, *, photo: str | None = "photos/shot.jpg"
) -> SourceObservation:
    return SourceObservation(
        message_id=message_id,
        time=_TIME,
        from_name="Traders team by Mozart",
        text=text,
        photo_paths=(photo,) if photo is not None else (),
        thumb_paths=(),
        edited=False,
        reply_to_message_id=None,
        source_page="messages.html",
    )


def _reading(*lines: ChartLine, notes: tuple[str, ...] = ()) -> ChartReading:
    return ChartReading(lines=tuple(lines), notes=notes)


def _line(
    color: ChartColor,
    price: float | None,
    price_text: str | None = None,
    note: str | None = None,
) -> ChartLine:
    return ChartLine(color=color, price=price, price_text=price_text, note=note)


def _parse(
    observations: tuple[SourceObservation, ...], reader: _FixtureReader | None = None
) -> tuple[InterpretedFact, ...]:
    return tuple(
        TradersTeamTextProfile().parse_all(observations, chart_reader=reader)
    )


def _results(
    observations: tuple[SourceObservation, ...], reader: _FixtureReader | None = None
) -> tuple[MessageResult, ...]:
    facts = list(
        TradersTeamTextProfile().parse_all(observations, chart_reader=reader)
    )
    ledger = DealLedger.build(facts)
    return project(observations, facts, ledger)


def _serialized(result: MessageResult) -> dict[str, Any]:
    return cast(dict[str, Any], serialize(result))


def _event_records(record: dict[str, Any]) -> list[dict[str, Any]]:
    return cast(list[dict[str, Any]], record["events"])


# -- Part B: the enrichment rules --------------------------------------


def test_one_to_one_fill_gains_chart_price_note() -> None:
    reader = _FixtureReader(
        {"photos/shot.jpg": _reading(_line(ChartColor.PURPLE, 0.008815, "0.008815"))}
    )
    (fact,) = _parse((_obs(8700, _PENDING_ANNOUNCE),), reader)
    level = fact.levels[0]
    assert level.role == "entry"
    assert level.price == 0.008815
    assert level.on_chart is True  # the level IS chart-nominated
    assert level.note is None  # the level's own note untouched
    assert CHART_PRICE in fact.uncertainty  # provenance: image, not text
    assert LEVEL_ON_CHART not in fact.uncertainty  # fully settled
    assert reader.calls == ["photos/shot.jpg"]


def test_ambiguous_candidates_never_pick() -> None:
    # 8779: two cyan lines against one extra_buy level — stays None,
    # the note lists the candidate prices verbatim; the deferred take
    # finds no green line (no_chart_candidate).
    reader = _FixtureReader(
        {
            "photos/shot.jpg": _reading(
                _line(ChartColor.CYAN, 706.70, "706.70"),
                _line(ChartColor.CYAN, 510.80, "510.80"),
            )
        }
    )
    facts = _parse((_obs(8779, _EXTRA_BUY_LINES),), reader)
    by_kind = {fact.kind.value: fact for fact in facts}
    extra = by_kind["size_override"]
    assert extra.levels[0].role == "extra_buy"
    assert extra.levels[0].price is None  # NEVER pick
    assert extra.levels[0].note == "по голубым линиям"
    assert "chart_ambiguous_candidates: 706.70, 510.80" in extra.uncertainty
    take = by_kind["tp_change"]
    assert take.levels[0].price is None
    assert NO_CHART_CANDIDATE in take.uncertainty
    # «Без тейка» is the deferred state (004): the fact never carried
    # level_on_chart — the note is the honesty carrier there.
    assert LEVEL_ON_CHART not in take.uncertainty
    assert len(reader.calls) == 1  # one photo, one read


def test_no_chart_candidate() -> None:
    # A stop statement whose image holds only a green line: no red
    # candidate, the price stays None with the note.
    reader = _FixtureReader(
        {"photos/shot.jpg": _reading(_line(ChartColor.GREEN, 2.5, "2.5"))}
    )
    facts = _parse((_obs(8713, _STOP_IN_BU),), reader)
    stop = next(fact for fact in facts if fact.kind.value == "stop_set")
    assert stop.levels[0].price is None
    assert NO_CHART_CANDIDATE in stop.uncertainty
    assert LEVEL_ON_CHART in stop.uncertainty
    assert CHART_PRICE not in stop.uncertainty


def test_unreadable_candidate_keeps_none_with_provider_note() -> None:
    reader = _FixtureReader(
        {
            "photos/shot.jpg": _reading(
                _line(ChartColor.PURPLE, None, None, "label box covers the gridline")
            )
        }
    )
    (fact,) = _parse((_obs(8700, _PENDING_ANNOUNCE),), reader)
    assert fact.levels[0].price is None
    assert LEVEL_ON_CHART in fact.uncertainty
    assert (
        "chart_price_unreadable: label box covers the gridline"
        in fact.uncertainty
    )
    assert CHART_PRICE not in fact.uncertainty


def test_pairwise_price_order_for_equal_counts() -> None:
    # 8793 «выставил 2 равных тейка»: two take levels, two green
    # candidates — both sides ordered by price, filled pairwise, the
    # ordering assumption stated as a note.
    reader = _FixtureReader(
        {
            "photos/shot.jpg": _reading(
                _line(ChartColor.GREEN, 0.061, "0.061"),
                _line(ChartColor.GREEN, 0.052, "0.052"),
            )
        }
    )
    facts = _parse((_obs(8793, _EQUAL_TAKES),), reader)
    assert [fact.levels[0].price for fact in facts] == [0.052, 0.061]
    for fact in facts:
        assert CHART_ALIGNMENT_BY_PRICE_ORDER in fact.uncertainty
        assert CHART_PRICE in fact.uncertainty
        assert LEVEL_ON_CHART not in fact.uncertainty


def test_color_role_disagreement_cyan_never_fills_take() -> None:
    # The fact's role wins: cyan lines are extra-buy candidates and
    # must not fill take levels, even at matching counts.
    reader = _FixtureReader(
        {
            "photos/shot.jpg": _reading(
                _line(ChartColor.CYAN, 0.052, "0.052"),
                _line(ChartColor.CYAN, 0.061, "0.061"),
            )
        }
    )
    facts = _parse((_obs(8793, _EQUAL_TAKES),), reader)
    for fact in facts:
        assert fact.levels[0].price is None
        assert NO_CHART_CANDIDATE in fact.uncertainty
        assert LEVEL_ON_CHART in fact.uncertainty
        assert CHART_PRICE not in fact.uncertainty


def test_reader_none_facts_identical_to_absent_parse() -> None:
    observations = (
        _obs(8779, _EXTRA_BUY_LINES),
        _obs(8700, _PENDING_ANNOUNCE),
        _obs(8713, _STOP_IN_BU, photo=None),
    )
    absent = _parse(observations)
    explicit_none = _parse(observations, None)
    assert absent == explicit_none  # the default path, byte for byte


def test_photo_message_without_onchart_levels_never_reads() -> None:
    reader = _FixtureReader({"photos/shot.jpg": _reading()})
    observations = (_obs(8713, _EXIT_ONLY),)
    assert _parse(observations, reader) == _parse(observations)
    assert reader.calls == []


def test_photo_read_once_per_message_and_once_per_path() -> None:
    # One message, one read (the reading is shared across its roles).
    reader = _FixtureReader(
        {"photos/ton.jpg": _reading(_line(ChartColor.RED, 4.2, "4.2"))}
    )
    _parse((_obs(8925, _STOP_STAYS, photo="photos/ton.jpg"),), reader)
    assert reader.calls == ["photos/ton.jpg"]
    # The memo is per parse_all call, keyed by path: two messages
    # sharing a photo read it once.
    shared = _FixtureReader({"photos/pepe.jpg": _reading()})
    observations = (
        _obs(8700, _PENDING_ANNOUNCE, photo="photos/pepe.jpg"),
        _obs(8704, _CURRENT_ANNOUNCE, photo="photos/pepe.jpg"),
    )
    _parse(observations, shared)
    assert shared.calls == ["photos/pepe.jpg"]


def test_message_without_photo_never_reads() -> None:
    reader = _FixtureReader(
        {"photos/shot.jpg": _reading(_line(ChartColor.PURPLE, 1.0, "1.0"))}
    )
    observations = (_obs(8700, _PENDING_ANNOUNCE, photo=None),)
    assert _parse(observations, reader) == _parse(observations)
    assert reader.calls == []


def test_negated_stop_level_participates() -> None:
    # «Стоп в БУ пока что НЕ» — the stop-stays fact is negated, but
    # its on-chart level is part of the message's nomination (the
    # grounding counts it): one red line fills it.
    reader = _FixtureReader(
        {"photos/shot.jpg": _reading(_line(ChartColor.RED, 4.2, "4.2"))}
    )
    facts = _parse((_obs(8925, _STOP_STAYS),), reader)
    stop = next(fact for fact in facts if fact.negated)
    assert stop.levels[0].price == 4.2
    assert stop.levels[0].note == "no BU move"  # the honesty carrier stays
    assert CHART_PRICE in stop.uncertainty
    assert LEVEL_ON_CHART not in stop.uncertainty


# -- Part C: projection + serialization consume settled prices ---------


def test_settled_deferred_entry_signal_price_and_wire_note() -> None:
    reader = _FixtureReader(
        {"photos/shot.jpg": _reading(_line(ChartColor.PURPLE, 950.80, "950.80"))}
    )
    result = _results((_obs(8700, _PENDING_ANNOUNCE),), reader)[0]
    (event,) = result.events
    assert event.kind.value == "deferred_entry"
    assert event.signal_price == 950.80
    assert event.execution_type == "limit"  # price data never re-classifies
    assert CHART_PRICE in event.notes
    assert LEVEL_ON_CHART not in event.notes
    record = _serialized(result)
    (event_record,) = _event_records(record)
    assert event_record["signal_price"] == "950.8"
    assert event_record["wire_support"] == "degraded"
    assert "signal_price_none" not in event_record["wire_notes"]  # gone
    assert "6.2" in event_record["wire_notes"]  # the §6.2 mark stays
    assert CHART_PRICE in event_record["local"]["notes"]


def test_settled_entry_and_stop_prices() -> None:
    reader = _FixtureReader(
        {
            "photos/zen.jpg": _reading(_line(ChartColor.PURPLE, 0.5, "0.5")),
            "photos/xmr.jpg": _reading(_line(ChartColor.RED, 105.0, "105.0")),
        }
    )
    observations = (
        _obs(8704, _CURRENT_ANNOUNCE, photo="photos/zen.jpg"),
        _obs(8713, _STOP_IN_BU, photo="photos/xmr.jpg"),
    )
    results = _results(observations, reader)
    events = [event for result in results for event in result.events]
    entry = next(event for event in events if event.kind.value == "entry")
    assert entry.signal_price == 0.5
    assert CHART_PRICE in entry.notes
    assert LEVEL_ON_CHART not in entry.notes
    stop_statement = next(
        event for event in events if event.kind.value == "stop_statement"
    )
    assert stop_statement.stop_price == 105.0
    assert stop_statement.stop_kind == "БУ"  # level note survived the fill
    assert CHART_PRICE in stop_statement.notes
    assert LEVEL_ON_CHART not in stop_statement.notes


def test_unsettled_keeps_level_on_chart_note() -> None:
    reader = _FixtureReader({"photos/shot.jpg": _reading()})
    result = _results((_obs(8700, _PENDING_ANNOUNCE),), reader)[0]
    (event,) = result.events
    assert event.signal_price is None
    assert LEVEL_ON_CHART in event.notes
    assert CHART_PRICE not in event.notes
    record = _serialized(result)
    assert "signal_price_none" in _event_records(record)[0]["wire_notes"]


def test_event_tallies_and_wire_classes_unchanged_with_prices() -> None:
    observations = (
        _obs(8700, _PENDING_ANNOUNCE, photo="photos/a.jpg"),
        _obs(8704, _CURRENT_ANNOUNCE, photo="photos/b.jpg"),
        _obs(8713, _STOP_IN_BU, photo="photos/c.jpg"),
        _obs(8779, _EXTRA_BUY_LINES, photo="photos/d.jpg"),
    )
    filling = _FixtureReader(
        {
            "photos/a.jpg": _reading(_line(ChartColor.PURPLE, 950.80, "950.80")),
            "photos/b.jpg": _reading(_line(ChartColor.PURPLE, 0.5, "0.5")),
            "photos/c.jpg": _reading(_line(ChartColor.RED, 105.0, "105.0")),
            "photos/d.jpg": _reading(
                _line(ChartColor.CYAN, 706.70, "706.70"),
                _line(ChartColor.CYAN, 510.80, "510.80"),
            ),
        }
    )
    plain = _results(observations)
    enriched = _results(observations, filling)
    signature = [
        (event.kind, classify(event).support)
        for result in plain
        for event in result.events
    ]
    enriched_signature = [
        (event.kind, classify(event).support)
        for result in enriched
        for event in result.events
    ]
    assert enriched_signature == signature  # prices add data only
    assert [result.no_signal for result in enriched] == [
        result.no_signal for result in plain
    ]
    # ... while the prices themselves did settle on the enriched side.
    deferred = next(
        event
        for result in enriched
        for event in result.events
        if event.kind.value == "deferred_entry"
    )
    assert deferred.signal_price == 950.80


def test_take_level_local_price_visible() -> None:
    reader = _FixtureReader(
        {
            "photos/shot.jpg": _reading(
                _line(ChartColor.GREEN, 0.061, "0.061"),
                _line(ChartColor.GREEN, 0.052, "0.052"),
            )
        }
    )
    result = _results((_obs(8793, _EQUAL_TAKES),), reader)[0]
    takes = [event for event in result.events if event.kind.value == "take_level"]
    assert [event.levels[0].price for event in takes] == [0.052, 0.061]
    for event in takes:
        assert CHART_PRICE in event.notes
        assert LEVEL_ON_CHART not in event.notes
    record = _serialized(result)
    take_records = [
        event for event in _event_records(record) if event["kind"] == "take_level"
    ]
    assert [
        event["local"]["levels"][0]["price"] for event in take_records
    ] == [0.052, 0.061]
