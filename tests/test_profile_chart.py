"""The profile over chart evidence: what a :class:`ChartReading` does to the facts, and what it never does.

The readings here are built by hand (the reader's own logic is tested in
``test_chart_reader.py``); the last section runs the real reader over the axis fixtures and
compares the facts and results with the representative cases, whose chart prices were read by
hand and are what OCR must produce.
"""

import json
from pathlib import Path
from typing import cast

import pytest

from analyst.adapters.ocr import BybitChartReader
from analyst.adapters.telegram.profile import TelegramTextProfile
from analyst.domain.channel import (
    DealEngine,
    EntryAnnounced,
    EntryChanged,
    Fact,
    SizeAdded,
    TakeLevelsSet,
)
from analyst.domain.channel.observations import SourceObservation
from analyst.domain.signals import EntryResult, Result
from analyst.domain.signals.chart import ChartColor, ChartLevel, ChartReading, ChartRole
from analyst.domain.vocabulary import Flag
from analyst.ports.extraction import ChartHint
from analyst.ports.profile import ChannelProfileProtocol, MessageWindow
from tests.case_expectations import EXPECTED
from tests.engine_support import Json, assert_subset, at, dicts
from tests.profile_messages import EXPORT_IDS, MESSAGES
from tests.test_profile_cases import observation_of

FIXTURES = Path(__file__).parent / "fixtures" / "chart_axis"
WINDOW = MessageWindow(EXPORT_IDS)
ROLE: dict[ChartColor, ChartRole] = {"magenta": "entry", "green": "take", "red": "stop", "cyan": "add_on", "yellow": "add_on"}


def reading(*levels: tuple[str, str | None, bool]) -> ChartReading:
    """A reading from ``(colour, price, doubt)`` triples, in chart order."""
    built = tuple(ChartLevel(role=ROLE[cast(ChartColor, color)], color=cast(ChartColor, color), price=price, doubt=doubt) for color, price, doubt in levels)
    return ChartReading(levels=built, chart_doubt_count=sum(1 for level in built if level.doubt))


def facts_of(message_id: int, chart: ChartReading | None, profile: TelegramTextProfile | None = None) -> list[Fact]:
    return list((profile or TelegramTextProfile()).interpret(observation_of(message_id), WINDOW, chart))


def one(facts: list[Fact], kind: type) -> object:
    found = [fact for fact in facts if isinstance(fact, kind)]
    assert len(found) == 1, found
    return found[0]


def flags_of(fact: Fact) -> set[Flag]:
    return set(fact.flags)


def message_with(message_id: int, text: str, *, reply_to: int | None = None) -> SourceObservation:
    """An observation with the given text at the export's own time for the id."""
    return SourceObservation(source="export", message_id=message_id, time=at(message_id).time, text=text, reply_to=reply_to, joined=True, media="photo")


# -- announcements --------------------------------------------------------------------------------------------------------


def test_plural_zone_family_makes_every_label_of_that_colour_a_level() -> None:
    """A04: «по голубым линиям» with two cyan labels: both are levels, chart order, zones cyan, no take (deferred), stop unread."""
    chart = reading(("cyan", "84090.0", False), ("cyan", "71560.0", False))

    fact = one(facts_of(8742, chart), EntryAnnounced)

    assert isinstance(fact, EntryAnnounced)
    assert [(level.price, level.source) for level in fact.entry.levels] == [("84090.0", "chart"), ("71560.0", "chart")]
    assert fact.entry.zones == "cyan"
    assert fact.take_deferred and fact.takes is None
    assert fact.stop is not None and fact.stop.action == "set_candle_close" and fact.stop.price is None and fact.stop.source == "chart"
    assert flags_of(fact) == {"U-LEVEL-ON-CHART", "U-CHART-UNREAD"}


def test_singular_zone_wording_with_several_candidates_picks_none_and_carries_them_all() -> None:
    """O18: «по голубой линии» (singular) with two cyan labels: neither is a level, both are carried unresolved."""
    chart = reading(("cyan", "84090.0", False), ("cyan", "71560.0", False), ("red", "60000.0", False))
    message = message_with(8742, (MESSAGES[8742].text or "").replace("по голубым линиям", "по голубой линии"))

    fact = one(list(TelegramTextProfile().interpret(message, WINDOW, chart)), EntryAnnounced)

    assert isinstance(fact, EntryAnnounced)
    assert [(level.price, level.source) for level in fact.entry.levels] == [("84090.0", "unresolved"), ("71560.0", "unresolved")]
    assert flags_of(fact) == {"U-LEVEL-ON-CHART", "U-CHART-AMBIGUOUS"}


def test_singular_zone_wording_with_one_candidate_takes_it() -> None:
    chart = reading(("cyan", "71560.0", False))

    fact = one(facts_of(8742, chart), EntryAnnounced)

    assert isinstance(fact, EntryAnnounced)
    assert [(level.price, level.source) for level in fact.entry.levels] == [("71560.0", "chart")]
    assert flags_of(fact) == {"U-LEVEL-ON-CHART", "U-CHART-UNREAD"}


def test_a_reading_without_the_named_colour_leaves_the_level_unread() -> None:
    chart = reading(("magenta", "0.006244", False))

    fact = one(facts_of(8742, chart), EntryAnnounced)

    assert isinstance(fact, EntryAnnounced)
    assert [(level.price, level.source) for level in fact.entry.levels] == [(None, "chart")]
    assert "U-CHART-UNREAD" in flags_of(fact)


def test_an_uncoloured_announcement_reads_magenta_entries_green_takes_and_the_red_stop() -> None:
    """A01: entry, take and stop from the chart, all source chart, the only flag U-LEVEL-ON-CHART."""
    chart = reading(("green", "0.008815", False), ("magenta", "0.006244", False), ("red", "0.003720", False))

    fact = one(facts_of(8700, chart), EntryAnnounced)

    assert isinstance(fact, EntryAnnounced)
    assert [(level.price, level.source) for level in fact.entry.levels] == [("0.006244", "chart")]
    assert [(take.price, take.source) for take in fact.take_levels()] == [("0.008815", "chart")]
    assert fact.stop is not None and (fact.stop.action, fact.stop.price, fact.stop.source) == ("set_candle_close", "0.003720", "chart")
    assert flags_of(fact) == {"U-LEVEL-ON-CHART"}


def test_several_magenta_labels_are_all_entries() -> None:
    chart = reading(("magenta", "12.160", False), ("magenta", "11.900", False))

    fact = one(facts_of(8704, chart), EntryAnnounced)

    assert isinstance(fact, EntryAnnounced)
    assert [(level.price, level.source) for level in fact.entry.levels] == [("12.160", "chart"), ("11.900", "chart")]


def test_several_red_labels_pick_no_stop_and_say_so() -> None:
    chart = reading(("red", "7.930", False), ("red", "7.500", False))

    fact = one(facts_of(8704, chart), EntryAnnounced)

    assert isinstance(fact, EntryAnnounced)
    assert fact.stop is not None and fact.stop.price is None
    assert "U-CHART-AMBIGUOUS" in flags_of(fact)


# -- unread and doubted evidence reaches the fact unchanged -------------------------------------------------------------


def test_a_doubted_label_is_a_none_price_with_the_doubt_flag() -> None:
    chart = reading(("green", "16.380", False), ("magenta", None, True), ("red", "7.930", False))

    fact = one(facts_of(8704, chart), EntryAnnounced)

    assert isinstance(fact, EntryAnnounced)
    assert [(level.price, level.source) for level in fact.entry.levels] == [(None, "chart")]
    assert fact.stop is not None and fact.stop.price == "7.930"
    assert "U-CHART-DOUBT" in flags_of(fact) and "U-CHART-UNREAD" not in flags_of(fact)


def test_an_unread_chart_leaves_every_level_none_and_unread() -> None:
    fact = one(facts_of(8700, ChartReading(unread_reason="no_level_labels")), EntryAnnounced)

    assert isinstance(fact, EntryAnnounced)
    assert [(level.price, level.source) for level in fact.entry.levels] == [(None, "chart")]
    assert fact.takes is None and fact.takes_count is None  # the take's count is the chart's to give: unknown, not one
    assert fact.stop is not None and fact.stop.price is None
    assert flags_of(fact) == {"U-LEVEL-ON-CHART", "U-CHART-UNREAD"}


def test_without_a_reading_the_fact_is_what_the_text_alone_reads() -> None:
    """No photo, or no reader: the chart-sourced prices stay None as before, with U-LEVEL-ON-CHART alone."""
    fact = one(facts_of(8700, None), EntryAnnounced)

    assert isinstance(fact, EntryAnnounced)
    assert [(level.price, level.source) for level in fact.entry.levels] == [(None, "chart")]
    assert fact.takes is None and fact.stop is None
    assert flags_of(fact) == {"U-LEVEL-ON-CHART"}


def test_a_price_the_text_states_is_never_overridden() -> None:
    """O24: «На остаток тейк на 103890$» keeps its text price whatever the chart's green labels say."""
    chart = reading(("green", "103000", False))

    fact = one(facts_of(8702, chart), TakeLevelsSet)

    assert isinstance(fact, TakeLevelsSet)
    assert [(take.price, take.source) for take in fact.levels()] == [("103890", "text")]
    assert flags_of(fact) == set()


# -- counts come from the text, prices from the chart only when they match (O24) ---------------------------------------


def test_a_text_count_is_priced_when_the_chart_has_exactly_that_many_takes() -> None:
    chart = reading(("green", "0.21390", False), ("green", "0.19780", False))

    fact = one(facts_of(8793, chart), TakeLevelsSet)

    assert isinstance(fact, TakeLevelsSet)
    assert [(take.price, take.source) for take in fact.levels()] == [("0.21390", "chart"), ("0.19780", "chart")]
    assert fact.takes_count is None


def test_a_text_count_is_kept_unpriced_when_the_chart_disagrees_in_number() -> None:
    """8776-style: cancelled lines stay drawn; «выставил 2 равных тейка» with three green labels is two unpriced takes, ambiguous."""
    chart = reading(("green", "0.21390", False), ("green", "0.19780", False), ("green", "0.17000", False))

    fact = one(facts_of(8793, chart), TakeLevelsSet)

    assert isinstance(fact, TakeLevelsSet)
    assert fact.takes_count == 2 and fact.takes is None and fact.level_source == "chart"
    assert flags_of(fact) == {"U-LEVEL-ON-CHART", "U-CHART-AMBIGUOUS"}


def test_a_text_count_with_no_green_label_is_unread() -> None:
    chart = reading(("magenta", "106.80", False))

    fact = one(facts_of(8793, chart), TakeLevelsSet)

    assert isinstance(fact, TakeLevelsSet)
    assert fact.takes_count == 2
    assert "U-CHART-UNREAD" in flags_of(fact)


def test_a_take_set_without_a_count_takes_the_single_green_label_or_none() -> None:
    one_green = reading(("green", "77690.0", False), ("magenta", "1", False))
    fact = one(facts_of(8916, one_green), TakeLevelsSet)
    assert isinstance(fact, TakeLevelsSet) and [(take.price, take.source) for take in fact.levels()] == [("77690.0", "chart")]

    two_greens = reading(("green", "77690.0", False), ("green", "75640.0", False))
    fact = one(facts_of(8916, two_greens), TakeLevelsSet)
    assert isinstance(fact, TakeLevelsSet) and [(take.price, take.source) for take in fact.levels()] == [(None, "chart")]
    assert "U-CHART-AMBIGUOUS" in flags_of(fact)


# -- changes and add-ons read the colour the text names, or the one it last named --------------------------------------


def test_an_add_on_in_the_plural_takes_every_label_of_its_colour() -> None:
    """B11: «по голубым линиям добавлюсь еще на 2 СП» with cyan 706.70 and 510.80: both levels, chart order, take deferred."""
    chart = reading(("magenta", "950.80", False), ("red", "715.10", False), ("cyan", "706.70", False), ("cyan", "510.80", False))

    fact = one(facts_of(8779, chart), SizeAdded)

    assert isinstance(fact, SizeAdded)
    assert [(level.price, level.source) for level in fact.levels] == [("706.70", "chart"), ("510.80", "chart")]
    assert fact.zones == "cyan" and fact.take_deferred
    assert flags_of(fact) == {"U-LEVEL-ON-CHART"}


def test_an_add_on_in_the_singular_with_several_candidates_is_ambiguous() -> None:
    chart = reading(("cyan", "706.70", False), ("cyan", "510.80", False))
    message = message_with(8779, (MESSAGES[8779].text or "").replace("по голубым линиям", "по голубой линии"), reply_to=MESSAGES[8779].reply_to)

    fact = one(list(TelegramTextProfile().interpret(message, WINDOW, chart)), SizeAdded)

    assert isinstance(fact, SizeAdded)
    assert [(level.price, level.source) for level in fact.levels] == [("706.70", "unresolved"), ("510.80", "unresolved")]
    assert "U-CHART-AMBIGUOUS" in flags_of(fact)


def test_a_change_without_a_colour_word_reads_the_lines_the_deal_was_placed_by() -> None:
    """8742 placed btc_l_23 by the cyan lines; «поменял отложку» names no colour and reads those same lines."""
    profile = TelegramTextProfile()
    profile.interpret(observation_of(8742), WINDOW, reading(("cyan", "84090.0", False), ("cyan", "71560.0", False)))
    change = message_with(8768, "#btc_l_23 - поменял отложку", reply_to=8742)

    fact = one(list(profile.interpret(change, WINDOW, reading(("cyan", "80000.0", False), ("cyan", "70000.0", False)))), EntryChanged)

    assert isinstance(fact, EntryChanged)
    assert [(level.price, level.source) for level in fact.levels] == [("80000.0", "chart"), ("70000.0", "chart")]
    assert fact.zones == "cyan"


def test_a_change_on_a_deal_with_no_known_colour_reads_the_magenta_entries() -> None:
    fact = one(facts_of(8701, reading(("magenta", "0.006000", False))), EntryChanged)

    assert isinstance(fact, EntryChanged)
    assert [(level.price, level.source) for level in fact.levels] == [("0.006000", "chart")]
    assert fact.zones is None


# -- the hint -------------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("message_id", "hint"),
    [
        (8742, ChartHint(zones="cyan", entry_kind="deferred", take_deferred=True)),
        (8704, ChartHint(zones=None, entry_kind="market", take_deferred=False)),
        (8700, ChartHint(zones=None, entry_kind="deferred", take_deferred=False)),
        (8779, ChartHint(zones="cyan", entry_kind=None, take_deferred=True)),
    ],
)
def test_the_hint_says_what_the_text_says_about_the_chart(message_id: int, hint: ChartHint) -> None:
    assert TelegramTextProfile().chart_hint(observation_of(message_id)) == hint


def test_the_profile_still_satisfies_the_port_with_the_reading() -> None:
    profile = TelegramTextProfile()
    assert isinstance(profile, ChannelProfileProtocol)
    facts = profile.interpret(observation_of(8706), WINDOW, None)
    assert [fact.kind for fact in facts] == ["entry_cancelled"]


# -- the real reader over the fixtures, against the representative cases ----------------------------------------------


def engine_results(facts: list[Fact]) -> list[dict[str, object]]:
    return dicts(DealEngine().apply(facts))


def levels_of(result: dict[str, object]) -> list[dict[str, object]]:
    return cast(list[dict[str, object]], result["levels"])


def test_a01_with_the_real_reader_yields_the_cases_prices() -> None:
    chart = BybitChartReader().read(FIXTURES / "photo_5759_axis.png", ChartHint())
    facts = facts_of(8700, chart)

    fact = one(facts, EntryAnnounced)
    assert isinstance(fact, EntryAnnounced)
    assert [(take.price, take.source) for take in fact.take_levels()] == [("0.008815", "chart")]
    assert fact.stop is not None and fact.stop.price == "0.003720"
    expected = json.loads(EXPECTED["A01"])[0]
    entry = engine_results(facts)[0]
    assert_subset(cast(Json, expected["levels"]), levels_of(entry))
    assert_subset(cast(Json, expected["takes"]), cast(Json, entry["takes"]))
    assert_subset(cast(Json, expected["stop"]), cast(Json, entry["stop"]))


def test_a04_with_the_real_reader_yields_the_cases_levels() -> None:
    chart = BybitChartReader().read(FIXTURES / "photo_5793_axis.png", ChartHint())
    fact = one(facts_of(8742, chart), EntryAnnounced)
    assert isinstance(fact, EntryAnnounced)
    entry = engine_results([fact])[0]

    assert sorted(str(level["price"]) for level in levels_of(entry)) == ["71560.0", "84090.0"]
    assert {str(level["share_of_size"]) for level in levels_of(entry)} == {"3/2"}
    assert entry["takes"] == [] and cast(dict[str, object], entry["stop"])["price"] is None
    assert "U-CHART-UNREAD" in cast(list[str], entry["flags"])  # the chart shows no red label: the stop is on it, unread


def test_b11_with_the_real_reader_yields_the_cases_levels() -> None:
    chart = BybitChartReader().read(FIXTURES / "photo_5825_axis.png", ChartHint())
    add_on = engine_results(facts_of(8779, chart))[0]

    assert add_on["kind"] == "add_on"
    assert [(str(level["price"]), str(level["share_of_size"])) for level in levels_of(add_on)] == [("706.70", "1"), ("510.80", "1")]
    assert_subset(cast(Json, json.loads(EXPECTED["B11"])[0]["levels"]), levels_of(add_on))


def test_b10_with_the_real_reader_reads_the_yellow_labels_the_screenshot_shows() -> None:
    """The screenshot's yellow labels are 64330.0 and 50890.0; the case hand-read 81770.0 and 69240.0, which are cyan there."""
    chart = BybitChartReader().read(FIXTURES / "photo_5841_axis.png", ChartHint())
    fact = one(facts_of(8804, chart), SizeAdded)

    assert isinstance(fact, SizeAdded)
    assert [(level.price, level.source) for level in fact.levels] == [("64330.0", "chart"), ("50890.0", "chart")]


def test_a05_with_the_real_reader_entry_without_take_and_with_stop() -> None:
    chart = BybitChartReader().read(FIXTURES / "photo_5815_axis.png", ChartHint())
    fact = one(facts_of(8769, chart), EntryAnnounced)

    assert isinstance(fact, EntryAnnounced)
    assert [(level.price, level.source) for level in fact.entry.levels] == [("106.80", "chart")]
    assert fact.take_levels() == () and fact.stop is not None and fact.stop.price == "72.80"
    result = next(result for result in DealEngine().apply([fact]) if isinstance(result, EntryResult))
    assert result.stop is not None and result.stop.price == "72.80"
    assert [take.price for take in result.takes] == []
    assert "U-CHART-UNREAD" not in result.flags


def test_the_real_readings_reach_the_results_with_the_source_and_flag() -> None:
    chart = BybitChartReader().read(FIXTURES / "photo_5761_axis.png", ChartHint())
    results: list[Result] = DealEngine().apply(facts_of(8704, chart))

    entry = results[0]
    assert isinstance(entry, EntryResult)
    assert [(level.price, level.source) for level in entry.levels] == [("12.160", "chart")]
    assert [(take.price, take.source) for take in entry.takes] == [("16.380", "chart")]
    assert entry.stop is not None and (entry.stop.kind, entry.stop.price, entry.stop.source) == ("candle_close", "7.930", "chart")
    assert list(entry.flags) == ["U-LEVEL-ON-CHART"]
