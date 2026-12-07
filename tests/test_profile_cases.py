"""The profile against the representative cases: every case's messages yield the case's facts.

Each case is read from its own messages (copied from the export in :mod:`tests.profile_messages`)
on the recall the fixture messages before it build, and the profile's facts are projected into
the shape the reference writes facts in and compared with the case's ``facts`` field by field.
The cases are a subset check: a field the case does not name is free, and a field the case
names must match, be a field the fact contract does not carry (``NOT_CARRIED``), or be one of
the documented variances (``VARIANCES``) with exactly the documented value. A case the profile
reads differently fails here, visibly.
"""

import json
from typing import Any

import pytest

from analyst.adapters.telegram.profile import TelegramTextProfile
from analyst.domain.channel import (
    AutoBuWithheld,
    BulkCancel,
    BulkExit,
    CloseConfirmed,
    Correction,
    DuplicateAnnouncement,
    EntryActivated,
    EntryAnnounced,
    EntryChanged,
    Exit,
    Fact,
    NoSignal,
    SizeAdded,
    StopHit,
    StopMoved,
    TakeLevelCancelled,
    TakeLevelsSet,
    TakeSplit,
    Unprocessed,
)
from analyst.domain.channel.observations import SourceObservation
from analyst.domain.vocabulary import FACT_KINDS, FLAGS, Flag
from analyst.ports.profile import ChannelProfileProtocol, MessageWindow
from tests.case_fact_expectations import FACTS
from tests.engine_support import at
from tests.profile_messages import CASE_MESSAGES, EXPORT_IDS, MESSAGES

MISSING = object()
"""A field the case names that the projected fact does not carry at all."""

NOT_CARRIED: frozenset[tuple[str, str]] = frozenset({("exit", "subject"), ("exit", "outcome"), ("entry_announced", "replaced")})
"""Case fields the fact contract has no room for: the engine needs none of them (an exit's subject and
outcome are its manual execution; a re-placed pending is read from the announcement on a withdrawn deal)."""

VARIANCES: dict[tuple[str, int, str], tuple[object, object]] = {
    ("B05", 1, "kind"): ("entry_announced", "entry_replaced_with_market"),
    ("A01", 0, "takes"): (["0.008815"], MISSING),
    ("A01", 0, "stop"): ("0.003720", MISSING),
    ("B12", 0, "takes"): (["0.30450"], MISSING),
    ("B12", 0, "stop"): ("0.23930", MISSING),
    ("X02", 1, "take_index"): (1, MISSING),
    ("X03", 1, "take_index"): (1, MISSING),
    ("X16", 0, "kind"): ("duplicate_announcement", "entry_announced"),
}
"""Where the profile's fact differs from the case's, with both values: B05 by the task's ruling (both
«вошел по текущим» wordings are the replaced-with-market kind, which the engine reads like a market
announcement); A01 and B12 because those prices live on the chart and the text profile leaves them to
the image extraction phase; X02 and X03 because «закрыл тейк» names its take by no index — the engine
resolves the deal's one live take, and the result carries its index; X16 because every 📌 reaches the
engine as an announcement and the engine alone judges the re-post a duplicate."""


def observation_of(message_id: int) -> SourceObservation:
    message = MESSAGES[message_id]
    return SourceObservation(
        source="export",
        message_id=message_id,
        time=at(message_id).time,
        text=message.text,
        photo=message.photo,
        reply_to=message.reply_to,
        joined=message.joined,
        media=message.media,
    )


def case_facts(case_id: str) -> list[Fact]:
    """The profile's facts for the case's own messages, on the recall of the fixture messages before them."""
    first = CASE_MESSAGES[case_id][0]
    profile = TelegramTextProfile()
    window = MessageWindow(EXPORT_IDS)
    for message_id in sorted(mid for mid in MESSAGES if mid < first):
        profile.interpret(observation_of(message_id), window)
    facts: list[Fact] = []
    for message_id in CASE_MESSAGES[case_id]:
        facts.extend(profile.interpret(observation_of(message_id), window))
    return facts


def project(fact: Fact) -> dict[str, Any]:
    """A fact in the shape the reference writes facts in: only what the fact carries."""
    data: dict[str, Any] = {"kind": fact.kind, "deal": fact.deal_id}
    if fact.side is not None:
        data["side"] = fact.side
    instrument = fact.instrument
    if instrument.ticker is not None:
        data["ticker"] = instrument.ticker
    if instrument.display is not None:
        data["display"] = instrument.display
    if instrument.timeframe is not None:
        data["timeframe"] = instrument.timeframe
    if instrument.asset_class is not None:
        data["asset_class"] = instrument.asset_class
    match fact:
        case EntryAnnounced():
            if fact.entry.kind is not None:
                data["entry_kind"] = fact.entry.kind
            if fact.entry.size is not None:
                data["size"] = fact.entry.size.units
            if fact.entry.zones is not None:
                data["zones"] = fact.entry.zones
            if fact.take_deferred:
                data["takes"] = []
                data["take_deferred"] = True
            elif fact.takes is not None:
                data["takes"] = [take.price for take in fact.takes]
            if fact.takes_count is not None:
                data["takes_count"] = fact.takes_count
            if fact.stop is not None and fact.stop.price is not None:
                data["stop"] = fact.stop.price
            if fact.risk_mark:
                data["risk_mark"] = True
        case EntryChanged():
            if fact.size is not None:
                data["size"] = fact.size
            if fact.size_basis is not None:
                data["size_basis"] = fact.size_basis
            if fact.zones is not None:
                data["zones"] = fact.zones
        case EntryActivated():
            if fact.price is not None:
                data["price"] = fact.price
            if fact.manual:
                data["manual"] = True
            if fact.reported_late:
                data["reported_late"] = True
            if fact.filled_on is not None:
                data["filled_on"] = fact.filled_on
        case SizeAdded():
            data["size"] = fact.size
            if fact.zones is not None:
                data["zones"] = fact.zones
        case Exit():
            data["share"] = _share_of(fact)
            if fact.take_index is not None:
                data["take_index"] = fact.take_index
            if fact.price is not None:
                data["price"] = fact.price
            if fact.execution is not None:
                data["execution"] = fact.execution
            if fact.trigger is not None:
                data["trigger"] = fact.trigger
            if fact.final:
                data["final"] = True
            if fact.share is not None and fact.share.basis == "original":
                data["of"] = "accumulated"
        case StopHit():
            data["stop_kind"] = "breakeven"
            data["subject"] = "position"
        case StopMoved():
            data["action"] = fact.action
            if fact.price is not None:
                data["price"] = fact.price
        case TakeSplit():
            data["parts"] = fact.parts
            data["basis"] = "that_take"
        case TakeLevelsSet():
            if fact.on is not None:
                data["on"] = fact.on
            if fact.change is not None:
                data["change"] = fact.change
            if fact.takes_count is not None:
                data["takes_count"] = fact.takes_count
                data["equal"] = True
            if fact.takes is not None:
                prices = [take.price for take in fact.takes]
                if len(prices) == 1 and prices[0] is not None:
                    data["price"] = prices[0]
                else:
                    data["takes"] = prices
                    data["equal"] = True
            data["basis"] = "remainder" if fact.on == "remainder" else "position"
        case TakeLevelCancelled():
            data["take_index"] = fact.take_index
        case BulkExit():
            data["scope"] = fact.scope
            if fact.deals is not None:
                data["deals"] = list(fact.deals)
            if fact.except_deals:
                data["except_deals"] = list(fact.except_deals)
            if fact.except_tickers:
                data["except_tickers"] = list(fact.except_tickers)
        case BulkCancel():
            data["scope"] = fact.scope
            if fact.except_asset_classes:
                data["except_asset_classes"] = list(fact.except_asset_classes)
        case Correction():
            if fact.retargets is not None:
                data["retargets"] = fact.retargets
            if fact.from_deal is not None:
                data["from_deal"] = fact.from_deal
            if fact.amends is not None:
                data["amends"] = fact.amends
            if fact.stop is not None and fact.stop.price is not None:
                data["price"] = fact.stop.price
        case NoSignal() | Unprocessed():
            data["reason"] = fact.reason
        case CloseConfirmed() | DuplicateAnnouncement() | AutoBuWithheld():
            pass
        case _:
            pass
    return data


def _share_of(fact: Exit) -> str:
    """The share as the case writes it: a fraction of the original position, or the remainder it names."""
    if fact.share is None:
        return None  # type: ignore[return-value]
    if fact.share.basis == "original":
        return fact.share.fraction
    return "remainder" if fact.share.fraction == "1" else "half_of_remainder"


def _align(expected: list[dict[str, Any]], actual: list[dict[str, Any]]) -> list[dict[str, Any] | None]:
    """The actual fact behind each expected one, in order of the deal each speaks about.

    A fact's kind is compared like any other field (B05's kind is a documented variance), so the
    alignment goes by deal; non-signals the case does not list are skipped.
    """
    aligned: list[dict[str, Any] | None] = []
    cursor = 0
    for want in expected:
        found = None
        for index in range(cursor, len(actual)):
            have = actual[index]
            if have["kind"] in {"no_signal", "unprocessed"} and want["kind"] not in {"no_signal", "unprocessed"}:
                continue
            if have.get("deal") == want.get("deal"):
                found = have
                cursor = index + 1
                break
        aligned.append(found)
    return aligned


@pytest.mark.parametrize("case_id", sorted(FACTS), ids=lambda case_id: case_id)
def test_representative_case_facts(case_id: str) -> None:
    expected = json.loads(FACTS[case_id])
    actual = [project(fact) for fact in case_facts(case_id)]
    aligned = _align(expected, actual)
    problems: list[str] = []
    variances: set[tuple[str, int, str]] = set()
    carried: set[tuple[str, str]] = set()
    for index, (want, have) in enumerate(zip(expected, aligned, strict=True)):
        if have is None:
            problems.append(f"fact {index} missing: {want}")
            continue
        for field, value in want.items():
            got = have.get(field, MISSING)
            if got == value:
                continue
            key = (case_id, index, field)
            if key in VARIANCES:
                variances.add(key)
                documented = VARIANCES[key]
                if documented[0] != value or documented[1] is not got:
                    problems.append(f"fact {index}.{field}: variance changed: case {value!r}, profile {got!r}, documented {documented!r}")
                continue
            if (str(want["kind"]), field) in NOT_CARRIED:
                carried.add((str(want["kind"]), field))
                if got is not MISSING:
                    problems.append(f"fact {index}.{field}: marked not carried, yet the profile gives {got!r}")
                continue
            problems.append(f"fact {index}.{field}: expected {value!r}, got {got!r}")
    extra = [have for have in actual if have["kind"] not in {"no_signal", "unprocessed"} and all(have is not a for a in aligned)]
    if extra:
        problems.append(f"deal facts the case does not list: {extra}")
    assert not problems, f"{case_id}: " + "; ".join(problems)
    stale = {key for key in VARIANCES if key[0] == case_id} - variances
    assert not stale, f"{case_id}: documented variances no longer reached: {sorted(stale)}"


def test_every_documented_variance_and_not_carried_field_is_reached() -> None:
    """The variance table and the not-carried list say exactly what the profile does, nothing stale."""
    reached: set[tuple[str, int, str]] = set()
    carried: set[tuple[str, str]] = set()
    for case_id in FACTS:
        expected = json.loads(FACTS[case_id])
        actual = [project(fact) for fact in case_facts(case_id)]
        for index, (want, have) in enumerate(zip(expected, _align(expected, actual), strict=True)):
            if have is None:
                continue
            for field, value in want.items():
                got = have.get(field, MISSING)
                if got == value:
                    continue
                if (case_id, index, field) in VARIANCES:
                    reached.add((case_id, index, field))
                elif (str(want["kind"]), field) in NOT_CARRIED:
                    carried.add((str(want["kind"]), field))
    assert reached == set(VARIANCES)
    assert carried == NOT_CARRIED


def test_every_case_is_driven() -> None:
    assert set(CASE_MESSAGES) == set(FACTS)
    assert len(FACTS) == 96


def test_every_fact_kind_is_produced_by_some_case() -> None:
    """Every fact kind of the contract but one is produced over the cases; ``duplicate_announcement`` is the engine's verdict on a re-posted 📌, which the profile hands over as an announcement."""
    kinds = {fact.kind for case_id in FACTS for fact in case_facts(case_id)}
    assert kinds <= FACT_KINDS
    assert FACT_KINDS - kinds == {"duplicate_announcement"}


def test_the_profile_emits_only_vocabulary_flags_and_these_ones() -> None:
    flags: set[Flag] = set()
    for case_id in FACTS:
        for fact in case_facts(case_id):
            flags.update(fact.flags)
    assert flags <= FLAGS
    assert flags == {"U-LEVEL-ON-CHART", "U-PRICE-APPROXIMATE", "U-BULK-SCOPE-IMPLIED"}


def test_every_fact_traces_to_its_message() -> None:
    for case_id, message_ids in CASE_MESSAGES.items():
        for fact in case_facts(case_id):
            assert fact.source.message_id in message_ids
            assert fact.source.time == at(fact.source.message_id).time
            assert fact.source.reply_to == MESSAGES[fact.source.message_id].reply_to
            assert fact.source.photo == MESSAGES[fact.source.message_id].photo


def test_the_profile_satisfies_the_port() -> None:
    profile = TelegramTextProfile()
    assert isinstance(profile, ChannelProfileProtocol)
    facts = profile.interpret(observation_of(8706), MessageWindow(EXPORT_IDS))
    assert [(fact.kind, fact.deal_id) for fact in facts] == [("entry_cancelled", "wlfi_l_1")]
