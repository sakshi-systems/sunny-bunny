from dataclasses import replace
from decimal import Decimal
from fractions import Fraction
from pathlib import Path

import pytest
from profile_oracle import (
    CaseMessage,
    TableRow,
    mismatches,
    read_cases,
    read_table,
)

from analyst.adapters.telegram import SavedExportReader
from analyst.domain.channel import (
    Fact,
    FactStop,
    MessageObservation,
    ReplyReference,
    TagReference,
)
from analyst.domain.signals import (
    ActionClass,
    ExecutionKind,
    Level,
    Outcome,
    Uncertainty,
)
from analyst.profiles.traders_team.table import compile_wording

SAMPLE = (
    Path(__file__).parents[1] / "reference/telegram-signals/ChatExport_2026-11-02_sample"
)


@pytest.fixture(scope="module")
def sample() -> dict[int, MessageObservation]:
    return {item.message_id: item for item in SavedExportReader(SAMPLE).observations()}


@pytest.fixture(scope="module")
def cases() -> dict[int, CaseMessage]:
    return read_cases()


@pytest.fixture(scope="module")
def rows() -> tuple[TableRow, ...]:
    return read_table()


def line_matches(obs: MessageObservation, row: TableRow) -> bool:
    pattern = compile_wording(row.wording)
    text = obs.content.text or ""
    return any(pattern.search(line) for line in text.splitlines())


def fact(
    obs: MessageObservation,
    action_class: ActionClass,
    reference: TagReference | ReplyReference,
    *,
    levels: tuple[Level, ...] = (),
    size: Decimal | None = None,
    execution_kind: ExecutionKind | None = None,
    stop: FactStop | None = None,
    gaps: tuple[Uncertainty, ...] = (),
) -> Fact:
    return Fact(
        reference,
        action_class,
        obs.source,
        obs.message_id,
        obs.time,
        levels,
        size,
        execution_kind,
        stop,
        None,
        gaps,
    )


BTC_22 = TagReference("btc_l_22", "BTC", "long")
BTC_23 = TagReference("btc_l_23", "BTC", "long")
RSR_7 = TagReference("rsr_l_7", "RSR", "long")


def take_97000(price: Decimal | None) -> Level:
    return Level("take", price, Fraction(2, 3), "position")


def partial_take(obs: MessageObservation, **kwargs: object) -> Fact:
    base = fact(
        obs,
        "partial take",
        BTC_22,
        levels=(take_97000(Decimal("97000")),),
        execution_kind="not stated",
        gaps=(Uncertainty("execution kind", "no market or limit stated"),),
    )
    return replace(base, **kwargs)


def test_table_citations_exist_in_the_export_and_carry_the_wording(
    sample: dict[int, MessageObservation], rows: tuple[TableRow, ...]
) -> None:
    # The table's Messages column cites case ids first, export ids after «export».
    assert {row.section for row in rows} == {
        "Announcements",
        "Add-ons and pendings",
        "Takes",
        "Stops",
        "Exits",
        "Outcomes without a fact",
    }
    for row in rows:
        for message_id in row.case_ids + row.export_ids:
            assert message_id in sample, (row.wording, message_id)
            assert line_matches(sample[message_id], row), (row.wording, message_id)


def test_table_reader_splits_case_and_export_ids(rows: tuple[TableRow, ...]) -> None:
    # The Messages cell: ids before «export» are case ids, after it export ids,
    # and a semicolon only separates.
    by_wording = {row.wording: row for row in rows}
    assert by_wording["Отложка"].case_ids == (8700, 8719, 8748, 8749, 8769)
    assert by_wording["Отложка"].export_ids == ()
    assert by_wording["Поставил новую отложку по дневке"].case_ids == ()
    assert by_wording["Поставил новую отложку по дневке"].export_ids == (8767, 8723)
    assert by_wording["Без БУ пока"].case_ids == (9087,)
    assert by_wording["Без БУ пока"].export_ids == (9113, 9161)


def test_case_messages_exist_in_the_export_and_read_into_closed_values(
    sample: dict[int, MessageObservation], cases: dict[int, CaseMessage]
) -> None:
    # Every case message is a message of the export; read_cases validates the
    # closed values of the Result contract.
    assert cases
    for message_id in cases:
        assert message_id in sample
    # O18 — the blue zone of message 8779
    add_on = cases[8779].results[0]
    assert add_on.action_class == "add-on"
    assert add_on.levels[0].price == Decimal("706.7")
    assert add_on.levels[0].share == Fraction(1, 2)
    assert add_on.levels[0].share_base == "size"
    assert add_on.size == Decimal(2)


def test_stated_price_is_compared_and_a_levels_gap_skips_it(
    sample: dict[int, MessageObservation], cases: dict[int, CaseMessage]
) -> None:
    # Levels: a stated price must agree with the case result.
    obs = sample[8702]
    case = cases[8702]
    assert mismatches(obs, (partial_take(obs),), case) == ()
    wrong = partial_take(obs, levels=(take_97000(Decimal("96000")),))
    assert mismatches(obs, (wrong,), case)
    # O24 — a gap on levels with no price states nothing to compare
    gap = Uncertainty("levels", "the chart holds the level")
    unpriced = partial_take(
        obs,
        levels=(take_97000(None),),
        gaps=(Uncertainty("execution kind", "not stated"), gap),
    )
    assert mismatches(obs, (unpriced,), case) == ()


def test_levels_compare_by_number(
    sample: dict[int, MessageObservation], cases: dict[int, CaseMessage]
) -> None:
    # Values compare by number: 706.7 is 706.70 and 1/2 is Fraction(1, 2).
    obs = sample[8779]
    case = cases[8779]
    entry = fact(
        obs,
        "add-on",
        TagReference("bnb_l_19", "BNB", "long"),
        levels=(
            Level("entry", Decimal("706.7"), Fraction(1, 2), "size"),
            Level("entry", Decimal("510.8"), Fraction(1, 2), "size"),
        ),
        execution_kind="limit",
        size=Decimal(2),
    )
    assert mismatches(obs, (entry,), case) == ()
    extra = replace(
        entry, levels=entry.levels + (Level("entry", Decimal(1), None, None),)
    )
    assert mismatches(obs, (extra,), case)
    wrong_share = replace(
        entry, levels=(Level("entry", None, Fraction(1, 3), "size"),)
    )
    assert mismatches(obs, (wrong_share,), case)


def test_execution_kind_gap_skips_the_comparison(
    sample: dict[int, MessageObservation], cases: dict[int, CaseMessage]
) -> None:
    # Execution kind: equal unless the fact lists a gap on it.
    obs = sample[9014]
    case = cases[9014]
    exit_level = (Level("exit", None, Fraction(1), "position"),)
    gapped = fact(
        obs,
        "final exit",
        RSR_7,
        levels=exit_level,
        execution_kind="not stated",
        gaps=(Uncertainty("execution kind", "the text names no order"),),
    )
    assert mismatches(obs, (gapped,), case) == ()
    assert mismatches(obs, (replace(gapped, gaps=()),), case)
    market = replace(gapped, execution_kind="market", gaps=())
    assert mismatches(obs, (market,), case) == ()


def test_size_is_compared_only_where_stated(
    sample: dict[int, MessageObservation], cases: dict[int, CaseMessage]
) -> None:
    # Size: an unstated size is not compared, a stated one must agree.
    obs = sample[8742]
    case = cases[8742]
    levels = (
        Level("entry", Decimal("84090"), Fraction(1, 2), "size"),
        Level("entry", Decimal("71560"), Fraction(1, 2), "size"),
    )
    deferred = fact(
        obs,
        "deferred entry",
        BTC_23,
        levels=levels,
        execution_kind="limit",
        size=None,
        gaps=(Uncertainty("stop", "no stop in the channel"),),
    )
    assert mismatches(obs, (deferred,), case) == ()
    assert mismatches(obs, (replace(deferred, size=Decimal(3)),), case) == ()
    assert mismatches(obs, (replace(deferred, size=Decimal(2)),), case)


def test_fact_with_no_partner_fails(
    sample: dict[int, MessageObservation], cases: dict[int, CaseMessage]
) -> None:
    # Pairing: the k-th fact of a class pairs with the k-th result of that class.
    obs = sample[8702]
    case = cases[8702]
    first = partial_take(obs)
    assert mismatches(obs, (first, first), case)
    other_class = fact(obs, "final exit", BTC_22, execution_kind="market")
    assert mismatches(obs, (other_class,), case)
    # A result with no fact partner is not a failure.
    assert mismatches(obs, (first,), case) == ()


def test_empty_facts_are_never_a_subset(
    sample: dict[int, MessageObservation], cases: dict[int, CaseMessage]
) -> None:
    # An empty tuple of facts disagrees in kind with every case.
    obs = sample[8702]
    assert mismatches(obs, (), cases[8702])
    assert mismatches(sample[8787], (), cases[8787])
    assert mismatches(obs, (partial_take(obs),), cases[8702]) == ()


def test_stop_is_compared_where_stated(
    sample: dict[int, MessageObservation], cases: dict[int, CaseMessage]
) -> None:
    # Stop: a stated kind and level must agree; a fact with no stop passes.
    obs = sample[8703]
    case = cases[8703]
    assert obs.reply_to is not None
    reference = ReplyReference(obs.reply_to)
    wrong = fact(
        obs, "stop set", reference, stop=FactStop("breakeven", Decimal("86000"))
    )
    assert mismatches(obs, (wrong,), case)
    right = replace(wrong, stop=FactStop("breakeven", Decimal("86230")))
    assert mismatches(obs, (right,), case) == ()
    wrong_kind = replace(wrong, stop=FactStop("triggered", None))
    assert mismatches(obs, (wrong_kind,), case)
    # a stop gap skips the comparison
    skipped = replace(
        wrong, gaps=(Uncertainty("stop", "the level is on the chart"),)
    )
    assert mismatches(obs, (skipped,), case) == ()

    first = sample[8702]
    move = fact(first, "stop move to breakeven", BTC_22, stop=None)
    assert mismatches(first, (move,), cases[8702]) == ()


def test_reply_reference_is_compared_with_the_observation(
    sample: dict[int, MessageObservation], cases: dict[int, CaseMessage]
) -> None:
    # Reference: a reply reference equals the observation's reply_to.
    obs = sample[8703]
    assert obs.reply_to is not None
    stop = FactStop("breakeven", Decimal("86230"))
    good = fact(obs, "stop set", ReplyReference(obs.reply_to), stop=stop)
    assert mismatches(obs, (good,), cases[8703]) == ()
    bad = fact(obs, "stop set", ReplyReference(obs.reply_to + 1), stop=stop)
    assert mismatches(obs, (bad,), cases[8703])
    # Reference: a tag equals the case's deal.
    tagged = fact(obs, "stop set", TagReference("eth_l_1", "ETH", "long"), stop=stop)
    assert mismatches(obs, (tagged,), cases[8703])


@pytest.mark.parametrize("message_id", [8787, 9280])
def test_outcome_cases(
    sample: dict[int, MessageObservation],
    cases: dict[int, CaseMessage],
    message_id: int,
) -> None:
    # Outcomes: kind, reason, source, message id and time are compared.
    obs = sample[message_id]
    case = cases[message_id]
    assert case.reason is not None
    assert case.outcome != "signal"
    good = Outcome(case.outcome, case.reason, obs.source, obs.message_id, obs.time)
    assert mismatches(obs, good, case) == ()
    wrong_reason = replace(good, reason="commentary")
    assert mismatches(obs, wrong_reason, case)
    wrong_kind = replace(good, kind="not processed")
    assert mismatches(obs, wrong_kind, case)
    wrong_id = replace(good, message_id=obs.message_id + 1)
    assert mismatches(obs, wrong_id, case)
    # An outcome against a signal case is a disagreement of kind.
    assert mismatches(sample[8702], replace(good, message_id=8702), cases[8702])


def test_wrong_case_fails_on_identity(
    sample: dict[int, MessageObservation], cases: dict[int, CaseMessage]
) -> None:
    # Identity: the observation is the case's message.
    obs = sample[8702]
    assert mismatches(obs, (partial_take(obs),), cases[8703])


def test_fact_of_another_message_fails(
    sample: dict[int, MessageObservation], cases: dict[int, CaseMessage]
) -> None:
    # Identity: every fact carries the observation's message id.
    obs = sample[8702]
    stray = replace(partial_take(obs), message_id=8703)
    assert mismatches(obs, (stray,), cases[8702])
