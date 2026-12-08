from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

import pytest
from profile_oracle import CaseMessage, assert_matches, read_cases
from test_profile_chart_colours import GREEN, PURPLE, RED, chart, entry, tag

from analyst.adapters.telegram import SavedExportReader
from analyst.domain.channel import (
    Content,
    Fact,
    FactStop,
    MessageObservation,
    MissedMessage,
    TagReference,
)
from analyst.domain.signals import Level, Outcome, Uncertainty
from analyst.profiles.traders_team import TradersTeamProfile
from analyst.profiles.traders_team.gaps import (
    ACTION_CLASS_NOT_STATED,
    CHART_NOT_SETTLED,
    EXECUTION_KIND_NOT_STATED,
)
from analyst.profiles.traders_team.reading import accounted, read, read_tag

SAMPLE = (
    Path(__file__).parents[1] / "reference/telegram-signals/ChatExport_2026-11-02_sample"
)
PROFILE = TradersTeamProfile()
# O8 — Prices: the chart settles the levels and the stop, one reason for both
DEFERRED_GAPS = (
    Uncertainty("levels", CHART_NOT_SETTLED),
    Uncertainty("stop", CHART_NOT_SETTLED),
)
MARKET_GAPS = (
    Uncertainty("levels", CHART_NOT_SETTLED),
    Uncertainty("stop", CHART_NOT_SETTLED),
)
HEDGE_GAPS = (
    Uncertainty("action class", ACTION_CLASS_NOT_STATED),
    Uncertainty("execution kind", EXECUTION_KIND_NOT_STATED),
    Uncertainty("levels", CHART_NOT_SETTLED),
    Uncertainty("stop", CHART_NOT_SETTLED),
)
HEDGE_LIST = "📌 Открыл хэдж-шорты на 1D-ТФ:\n\n{lines}\n\n{tags}"


@pytest.fixture(scope="module")
def sample() -> dict[int, MessageObservation]:
    return {item.message_id: item for item in SavedExportReader(SAMPLE).observations()}


@pytest.fixture(scope="module")
def cases() -> dict[int, CaseMessage]:
    return read_cases()


def hand_built(text: str | None) -> MessageObservation:
    return MessageObservation(
        source="channel",
        message_id=1,
        time=datetime(2026, 1, 5, 12, 0, tzinfo=timezone.utc),
        content=Content(text, None),
        reply_to=None,
    )


def only_fact(result: tuple[Fact, ...] | Outcome | MissedMessage) -> Fact:
    assert isinstance(result, tuple)
    assert len(result) == 1
    return result[0]


def pinned(body: str, tag: str = "#vet_l_5", pin: str = "📌 VET / USDT - 4H") -> str:
    return f"{pin}\n\n{body}\n\n{tag}"


@pytest.mark.parametrize(
    ("message_id", "tag", "ticker", "timeframe"),
    [
        (8700, "1000pepe_l_25", "1000PEPE", "1D"),
        (8719, "xrp_l_16", "XRP", "1D"),
        (8748, "rose_l_8", "ROSE", "1D"),
        (8749, "hype_l_8", "HYPE", "4H"),
        (8790, "trx_l_9", "TRX", "1D"),
    ],
)
def test_deferred_entry_of_the_pinned_announcement(
    sample: dict[int, MessageObservation],
    cases: dict[int, CaseMessage],
    message_id: int,
    tag: str,
    ticker: str,
    timeframe: str,
) -> None:
    # O22 — «Отложка» is a deferred entry; O5 — the listed remark of 8790 is ignored
    obs = sample[message_id]
    result = PROFILE.interpret(obs)
    fact = only_fact(result)
    assert fact.reference == TagReference(tag, ticker, "long")
    assert fact.action_class == "deferred entry"
    assert fact.execution_kind == "limit"
    assert fact.timeframe == timeframe
    assert (fact.levels, fact.size, fact.stop) == ((), None, None)
    assert fact.gaps == DEFERRED_GAPS
    assert (fact.source, fact.message_id, fact.time) == (
        obs.source,
        obs.message_id,
        obs.time,
    )
    assert_matches(obs, result, cases[message_id])


def test_colour_row_with_without_take_keeps_the_chart_reason(
    sample: dict[int, MessageObservation], cases: dict[int, CaseMessage]
) -> None:
    # O18 — the blue zone of message 8779: the colour reason and the «без тейка» reason
    # collapse into the one chart reason
    result = PROFILE.interpret(sample[8742])
    fact = only_fact(result)
    assert fact.size == Decimal(3)
    assert fact.gaps == (
        Uncertainty("levels", CHART_NOT_SETTLED),
        Uncertainty("stop", CHART_NOT_SETTLED),
    )
    assert_matches(sample[8742], result, cases[8742])


def test_without_take_keeps_the_chart_reason(
    sample: dict[int, MessageObservation], cases: dict[int, CaseMessage]
) -> None:
    # O3 — БУ and negation scope: «без тейка» with no colour row
    # O8 — Prices: the chart reason is unchanged by it
    result = PROFILE.interpret(sample[8769])
    fact = only_fact(result)
    assert fact.size == Decimal(2)
    assert fact.gaps == (
        Uncertainty("levels", CHART_NOT_SETTLED),
        Uncertainty("stop", CHART_NOT_SETTLED),
    )
    assert_matches(sample[8769], result, cases[8769])


def test_row_with_the_timeframe_wording_yields_its_fact(
    sample: dict[int, MessageObservation],
) -> None:
    # «по дневке» adds nothing to the fact
    fact = only_fact(PROFILE.interpret(sample[8767]))
    assert fact.reference == TagReference("vvv_l_2", "VVV", "long")
    assert fact.gaps == DEFERRED_GAPS
    assert (fact.size, fact.timeframe) == (None, "1D")


def test_announcement_without_a_pin_yields_no_fact(
    sample: dict[int, MessageObservation],
) -> None:
    # O4 — Vocabulary absent from the sample
    assert read(sample[8723]) == ()
    reading = PROFILE.interpret(sample[8723])
    outcome = reading.outcome if isinstance(reading, MissedMessage) else reading
    assert isinstance(outcome, Outcome)
    assert (outcome.kind, outcome.reason) == ("not processed", "outside the vocabulary")


def test_message_of_listed_tags_and_no_row_yields_no_fact(
    sample: dict[int, MessageObservation],
) -> None:
    # O4 — Vocabulary absent from the sample
    assert read(sample[8712]) == ()
    reading = PROFILE.interpret(sample[8712])
    outcome = reading.outcome if isinstance(reading, MissedMessage) else reading
    assert isinstance(outcome, Outcome)
    assert outcome.reason == "outside the vocabulary"


@pytest.mark.parametrize(
    "pin", ["📌 BTC USDT - 1D", "📌 BTC / USDT 1D", "📌 Платина (XPT) - 1D"]
)
def test_pin_of_another_wording_yields_no_fact(pin: str) -> None:
    # A pin of any other wording is no pin
    assert read(hand_built(f"{pin}\n\nОтложка\n\n#btc_l_1")) == ()


@pytest.mark.parametrize("opening", ["⚠️ BTC / USDT - 1D", "• BTC / USDT - 1D"])
def test_only_the_literal_pin_mark_opens_a_pin(opening: str) -> None:
    assert read(hand_built(f"{opening}\n\nОтложка\n\n#btc_l_1")) == ()


def test_doubled_pin_mark_is_no_pin() -> None:
    assert read(hand_built("📌📌 BTC / USDT - 1D\n\nОтложка\n\n#btc_l_1")) == ()


def test_commodity_pin_gives_its_timeframe() -> None:
    fact = only_fact(
        read(hand_built(pinned("Отложка", "#xag_s_3", "📌 Серебро (XAG) - 4H")))
    )
    assert fact.timeframe == "4H"
    assert fact.reference == TagReference("xag_s_3", "XAG", "short")


def test_all_in_alias_gives_size_one() -> None:
    # O12 — «на всю малину»
    fact = only_fact(read(hand_built(pinned("Отложка на всю малину"))))
    assert fact.size == Decimal(1)


QUALIFIER_CHART = chart(
    tag(PURPLE, "0.006244"),
    tag(GREEN, "0.008815"),
    tag(RED, "0.003720"),
)


def test_qualifier_line_acts_on_the_row_before_it() -> None:
    # O3 — БУ and negation scope: «Без тейка» after the row
    observation = hand_built(pinned("Отложка\n\nБез тейка"))
    fact = only_fact(PROFILE.interpret(observation, QUALIFIER_CHART))
    assert fact.levels == (entry("0.006244"),)
    assert fact.stop == FactStop("triggered", Decimal("0.003720"))
    assert fact.gaps == ()


def test_qualifier_line_before_any_row_acts_on_nothing() -> None:
    observation = hand_built(pinned("Без тейка\n\nОтложка"))
    fact = only_fact(PROFILE.interpret(observation, QUALIFIER_CHART))
    assert Level("take", Decimal("0.008815"), None, None) in fact.levels


def test_extra_clause_vetoes_the_message_through_interpret() -> None:
    # O4 — Vocabulary absent from the sample
    obs = hand_built(pinned("Отложка. Посмотрим что будет дальше"))
    assert len(read(obs)) == 1
    assert accounted(obs) is False
    reading = PROFILE.interpret(obs)
    outcome = reading.outcome if isinstance(reading, MissedMessage) else reading
    assert isinstance(outcome, Outcome)
    assert (outcome.kind, outcome.reason) == ("not processed", "outside the vocabulary")


def test_outcome_wording_beside_a_row_is_outside_the_vocabulary() -> None:
    # O5 — Hedge semantics: the outcome row takes no part in the accounting
    reading = PROFILE.interpret(hand_built(pinned("Отложка, можно было и подождать")))
    outcome = reading.outcome if isinstance(reading, MissedMessage) else reading
    assert isinstance(outcome, Outcome)
    assert outcome.reason == "outside the vocabulary"


@pytest.mark.parametrize(
    "line",
    [
        "🔥 BTC ETH 100 1000PEPE #btc_l_9 —",
        "Так BTC может и до 100.5 падать",
        "Перечислять здесь досконально не буду, т.к. большого влияния на портфель нет",
    ],
)
def test_symbols_and_listed_remarks_are_accounted(line: str) -> None:
    # O5 — Hedge semantics: a listed remark is ignored inside an action message
    obs = hand_built(pinned(f"Отложка\n\n{line}"))
    assert accounted(obs) is True
    assert only_fact(PROFILE.interpret(obs)).action_class == "deferred entry"


def test_read_tag_drops_a_trailing_mark() -> None:
    reference = read_tag("#vet_l_5,")
    assert reference is not None
    assert reference.tag == "vet_l_5"


def test_read_tag_normalizes_case() -> None:
    assert read_tag("#BTC_L_9") == TagReference("btc_l_9", "BTC", "long")


def test_read_tag_ignores_a_hashtag_that_is_no_tag() -> None:
    assert read_tag("#info") is None


def test_lone_tag_line_with_a_trailing_mark_is_the_reference() -> None:
    fact = only_fact(read(hand_built("📌 VET / USDT - 4H\n\nОтложка\n\n#vet_l_5,")))
    assert fact.reference == TagReference("vet_l_5", "VET", "long")


def test_reference_comes_only_from_the_last_non_empty_line() -> None:
    obs = hand_built("📌 VET / USDT - 4H\n\nОтложка\n\n#vet_l_5\n\nЖду реакции рынка")
    assert read(obs) == ()


def test_fact_carries_the_observation_identity() -> None:
    obs = hand_built(pinned("Отложка"))
    fact = only_fact(read(obs))
    assert (fact.source, fact.message_id, fact.time) == (
        obs.source,
        obs.message_id,
        obs.time,
    )


@pytest.mark.parametrize(
    ("message_id", "tag", "ticker"),
    [
        (8720, "h_l_1", "H"),
        (8722, "at_l_1", "AT"),
        (8753, "cc_l_1", "CC"),
        (8884, "aave_l_17", "AAVE"),
    ],
)
def test_market_entry_of_the_pinned_announcement(
    sample: dict[int, MessageObservation],
    cases: dict[int, CaseMessage],
    message_id: int,
    tag: str,
    ticker: str,
) -> None:
    # O1 — Tickers: a one-letter ticker is a ticker; O5 — the remarks are ignored
    obs = sample[message_id]
    result = PROFILE.interpret(obs)
    fact = only_fact(result)
    assert fact.reference == TagReference(tag, ticker, "long")
    assert fact.action_class == "market entry"
    assert fact.execution_kind == "market"
    assert fact.timeframe == "4H"
    assert (fact.levels, fact.size, fact.stop) == ((), None, None)
    assert fact.gaps == MARKET_GAPS
    assert_matches(obs, result, cases[message_id])


def test_hedge_short_gives_an_entry_with_nothing_stated(
    sample: dict[int, MessageObservation], cases: dict[int, CaseMessage]
) -> None:
    # O5 — Hedge semantics
    result = PROFILE.interpret(sample[8808])
    fact = only_fact(result)
    assert fact.reference == TagReference("hype_s_1", "HYPE", "short")
    assert fact.action_class == "entry"
    assert fact.execution_kind == "not stated"
    assert fact.timeframe == "1D"
    assert (fact.levels, fact.size, fact.stop) == ((), None, None)
    assert fact.gaps == HEDGE_GAPS
    assert_matches(sample[8808], result, cases[8808])


def test_market_entry_takes_the_last_tag_not_the_one_in_the_bracket(
    sample: dict[int, MessageObservation],
) -> None:
    # O4 — Vocabulary absent from the sample: the bracket clause is no listed remark
    fact = only_fact(read(sample[9202]))
    assert fact.action_class == "market entry"
    assert fact.reference == TagReference("ltc_l_8", "LTC", "long")
    reading = PROFILE.interpret(sample[9202])
    outcome = reading.outcome if isinstance(reading, MissedMessage) else reading
    assert isinstance(outcome, Outcome)
    assert (outcome.kind, outcome.reason) == ("not processed", "outside the vocabulary")


def test_prose_with_current_prices_and_no_pin_or_tag_yields_no_fact(
    sample: dict[int, MessageObservation],
) -> None:
    # O4 — Vocabulary absent from the sample
    assert read(sample[9286]) == ()


def test_commodity_pin_gives_its_timeframe_to_a_market_entry() -> None:
    # O1 — Tickers: the owner quoted «С текущих» as a deal announcement; the commodity
    # pin «📌 Серебро (XAG) - ⟨TF⟩» is a pin per the workload's first channel text grammar
    fact = only_fact(
        read(hand_built(pinned("С текущих", "#xag_s_3", "📌 Серебро (XAG) - 4H")))
    )
    assert fact.action_class == "market entry"
    assert fact.timeframe == "4H"
    assert fact.reference == TagReference("xag_s_3", "XAG", "short")


def test_hedge_short_list_gives_one_entry_per_tag_with_its_size(
    sample: dict[int, MessageObservation], cases: dict[int, CaseMessage]
) -> None:
    # O5 — Hedge semantics; O12 — the sizes are the list lines' own
    result = PROFILE.interpret(sample[8833])
    assert isinstance(result, tuple)
    assert [fact.reference for fact in result] == [
        TagReference("btc_s_6", "BTC", "short"),
        TagReference("eth_s_5", "ETH", "short"),
        TagReference("xrp_s_2", "XRP", "short"),
    ]
    assert [fact.size for fact in result] == [Decimal(3), Decimal(3), Decimal(1)]
    for fact in result:
        assert fact.action_class == "entry"
        assert fact.execution_kind == "not stated"
        assert fact.timeframe == "1D"
        assert (fact.levels, fact.stop) == ((), None)
        assert fact.gaps == HEDGE_GAPS
    assert_matches(sample[8833], result, cases[8833])


def test_hedge_short_list_with_tags_on_separate_lines_keeps_line_order() -> None:
    # O5 — Hedge semantics
    obs = hand_built(
        HEDGE_LIST.format(
            lines="1) BTC - на 3 СП\n2) ETH - на 3 СП\n3) XRP - на 1 СП",
            tags="#btc_s_6\n#eth_s_5\n#xrp_s_2",
        )
    )
    result = PROFILE.interpret(obs)
    assert isinstance(result, tuple)
    assert [fact.reference for fact in result] == [
        TagReference("btc_s_6", "BTC", "short"),
        TagReference("eth_s_5", "ETH", "short"),
        TagReference("xrp_s_2", "XRP", "short"),
    ]
    assert [fact.size for fact in result] == [Decimal(3), Decimal(3), Decimal(1)]


def test_hedge_short_list_tag_no_list_line_names_has_no_size() -> None:
    # O12 — a size comes from the list line of the tag's own ticker
    obs = hand_built(
        HEDGE_LIST.format(
            lines="1) BTC - на 3 СП\n2) XRP - на 1 СП",
            tags="#btc_s_6 | #eth_s_5 | #xrp_s_2",
        )
    )
    result = PROFILE.interpret(obs)
    assert isinstance(result, tuple)
    assert [fact.size for fact in result] == [Decimal(3), None, Decimal(1)]
    assert all(fact.action_class == "entry" for fact in result)
