"""Helpers for the engine tests: compact fact builders and the case comparison.

The builders fill what a channel profile would settle outside the engine under test: the side
read from the tag, a source time, and the chart level defaults. Nothing here is product code.
A builder left without ``when`` takes the export's own time for its message id when the export
holds that id (:mod:`tests.export_times`), and the default time otherwise, so the synthetic rule
scenarios and the export-driven cases share one set of builders.
"""

from collections.abc import Iterable, Mapping, Sequence
from datetime import datetime
from typing import Any, Literal, cast

from analyst.domain.channel import (
    AutoBuWithheld,
    BulkCancel,
    BulkExit,
    CloseConfirmed,
    Correction,
    DealEngine,
    DuplicateAnnouncement,
    EntryActivated,
    EntryAnnounced,
    EntryCancelled,
    EntryChanged,
    EntryReplacedWithMarket,
    EntrySpec,
    Exit,
    Fact,
    FactSource,
    Instrument,
    Level,
    NoSignal,
    Share,
    SizeAdded,
    SizeSpec,
    StopHit,
    StopMoved,
    StopSpec,
    TakeLevel,
    TakeLevelCancelled,
    TakeLevelsSet,
    TakeSplit,
    Unprocessed,
)
from analyst.domain.signals.results import Result
from analyst.domain.vocabulary import (
    AssetClass,
    EntryKind,
    Execution,
    Flag,
    LevelSource,
    Side,
    SizeBasis,
    StopAction,
    TakeChange,
    Trigger,
    Zone,
)
from tests.export_times import TIMES

DEFAULT_TIME = "17.04.2026 18:43:25"
"""The time a synthetic fact carries when its message is not one of the export's (the export's own offset is added)."""


class _Unset:
    """Marks a builder argument the caller left out."""


_NO_STOP: Any = _Unset()

Json = Mapping[str, Any] | Sequence[Any] | str | int | float | bool | None
Observation = Sequence[Fact]
Message = Observation | Fact
"""One message: a sequence of facts, or a bare fact when the message carries but one."""


def at(message_id: int, when: str | None = None) -> FactSource:
    """A fact source at the message id: the export's own time when it is one of the export's messages.

    ``when``, when given, is a full ``DD.MM.YYYY HH:MM:SS UTC±HH:MM`` string; otherwise the export's
    time for the id, or the default time for a synthetic id, carries the export's ``+06:00`` offset.
    """
    text = when if when is not None else f"{TIMES.get(message_id, DEFAULT_TIME)} UTC+06:00"
    return FactSource(message_id=message_id, time=datetime.strptime(text, "%d.%m.%Y %H:%M:%S UTC%z"))


def side_of(deal: str) -> Side:
    return "short" if "_s_" in deal else "long"


def inst(
    ticker: str | None = None,
    timeframe: str | None = None,
    asset_class: AssetClass | None = None,
    display: str | None = None,
) -> Instrument:
    return Instrument(ticker=ticker, timeframe=timeframe, asset_class=asset_class, display=display)


def level(price: str | None = None, source: LevelSource = "chart") -> Level:
    return Level(price=price, source=source)


def take(price: str | None = None, source: LevelSource = "chart", share: str | None = None) -> TakeLevel:
    return TakeLevel(price=price, source=source, share=share)


def chart_stop(price: str | None = None) -> StopSpec:
    """The red chart level: a candle-close stop on the deal's timeframe, price read or not."""
    return StopSpec(action="set_candle_close", price=price, source="chart")


def text_stop(price: str, action: StopAction = "set_candle_close") -> StopSpec:
    return StopSpec(action=action, price=price, source="text")


def _stop_arg(stop: Any) -> StopSpec | None:
    return None if stop is _NO_STOP else stop


def _take_levels(prices: Sequence[str | None] | None, source: LevelSource) -> tuple[TakeLevel, ...] | None:
    return None if prices is None else tuple(take(price, source) for price in prices)


def announced(
    deal: str,
    message_id: int,
    *,
    ticker: str | None = None,
    tf: str | None = None,
    asset_class: AssetClass | None = None,
    display: str | None = None,
    kind: EntryKind | None = "deferred",
    size: str | None = None,
    levels: Sequence[str | None] = (None,),
    zones: Zone | None = None,
    takes: Sequence[str | None] | None = None,
    takes_count: int | None = None,
    take_source: LevelSource = "chart",
    take_deferred: bool = False,
    stop: Any = _NO_STOP,
    risk_mark: bool = False,
    flags: Iterable[Flag] = (),
    pinned: bool = False,
    when: str | None = None,
) -> EntryAnnounced:
    return EntryAnnounced(
        deal_id=deal,
        source=at(message_id, when),
        side=side_of(deal),
        instrument=inst(ticker, tf, asset_class, display),
        flags=tuple(flags),
        entry=EntrySpec(
            kind=kind,
            levels=tuple(level(price) for price in levels),
            size=SizeSpec(units=size) if size else None,
            zones=zones,
        ),
        takes=_take_levels(takes, take_source),
        takes_count=takes_count,
        take_source=take_source,
        take_deferred=take_deferred,
        stop=_stop_arg(stop),
        risk_mark=risk_mark,
        pinned=pinned,
    )


def replaced_with_market(
    deal: str,
    message_id: int,
    *,
    ticker: str | None = None,
    tf: str | None = None,
    levels: Sequence[str | None] = (None,),
    takes: Sequence[str | None] | None = None,
    takes_count: int | None = None,
    stop: Any = _NO_STOP,
    when: str | None = None,
) -> EntryReplacedWithMarket:
    return EntryReplacedWithMarket(
        deal_id=deal,
        source=at(message_id, when),
        side=side_of(deal),
        instrument=inst(ticker, tf),
        entry=EntrySpec(kind="market", levels=tuple(level(price) for price in levels)),
        takes=_take_levels(takes, "chart"),
        takes_count=takes_count,
        stop=_stop_arg(stop),
    )


def changed(
    deal: str,
    message_id: int,
    *,
    ticker: str | None = None,
    tf: str | None = None,
    levels: Sequence[str | None] = (),
    size: str | None = None,
    size_basis: SizeBasis | None = None,
    takes: Sequence[str | None] | None = None,
    stop: Any = _NO_STOP,
    zones: Zone | None = None,
    when: str | None = None,
) -> EntryChanged:
    return EntryChanged(
        deal_id=deal,
        source=at(message_id, when),
        side=side_of(deal),
        instrument=inst(ticker, tf),
        levels=tuple(level(price) for price in levels),
        size=size,
        size_basis=size_basis,
        takes=_take_levels(takes, "chart"),
        stop=_stop_arg(stop),
        zones=zones,
    )


def cancelled(deal: str, message_id: int, *, when: str | None = None) -> EntryCancelled:
    return EntryCancelled(deal_id=deal, source=at(message_id, when), side=side_of(deal))


def activated(
    deal: str,
    message_id: int,
    *,
    price: str | None = None,
    manual: bool = False,
    reported_late: bool = False,
    filled_on: str | None = None,
    when: str | None = None,
) -> EntryActivated:
    return EntryActivated(
        deal_id=deal,
        source=at(message_id, when),
        side=side_of(deal),
        price=price,
        manual=manual,
        reported_late=reported_late,
        filled_on=filled_on,
    )


def size_added(
    deal: str,
    message_id: int,
    *,
    size: str,
    zones: Zone | None = None,
    levels: Sequence[str | None] = (None,),
    takes: Sequence[str | None] | None = None,
    take_deferred: bool = False,
    stop: Any = _NO_STOP,
    ticker: str | None = None,
    when: str | None = None,
) -> SizeAdded:
    return SizeAdded(
        deal_id=deal,
        source=at(message_id, when),
        side=side_of(deal),
        instrument=inst(ticker),
        size=size,
        zones=zones,
        levels=tuple(level(price) for price in levels),
        takes=_take_levels(takes, "chart"),
        take_deferred=take_deferred,
        stop=_stop_arg(stop),
    )


def exit_(
    deal: str,
    message_id: int,
    *,
    share: str | None = None,
    basis: Literal["original", "remainder"] = "original",
    take_index: int | None = None,
    price: str | None = None,
    execution: Execution | None = None,
    trigger: Trigger | None = None,
    final: bool = False,
    stated_remainder: str | None = None,
    remainder_before: str | None = None,
    flags: Iterable[Flag] = (),
    when: str | None = None,
) -> Exit:
    return Exit(
        deal_id=deal,
        source=at(message_id, when),
        side=side_of(deal),
        flags=tuple(flags),
        share=Share(basis=basis, fraction=share) if share is not None else None,
        take_index=take_index,
        price=price,
        execution=execution,
        trigger=trigger,
        final=final,
        stated_remainder=stated_remainder,
        remainder_before=remainder_before,
    )


def stop_hit(deal: str, message_id: int, *, when: str | None = None) -> StopHit:
    return StopHit(deal_id=deal, source=at(message_id, when), side=side_of(deal))


def stop_moved(
    deal: str,
    message_id: int,
    *,
    action: StopAction = "to_breakeven",
    price: str | None = None,
    source: LevelSource | None = None,
    when: str | None = None,
) -> StopMoved:
    return StopMoved(
        deal_id=deal,
        source=at(message_id, when),
        side=side_of(deal),
        action=action,
        price=price,
        level_source=source,
    )


def withheld(deal: str, message_id: int, *, when: str | None = None) -> AutoBuWithheld:
    return AutoBuWithheld(deal_id=deal, source=at(message_id, when), side=side_of(deal))


def take_split(
    deal: str,
    message_id: int,
    *,
    parts: int = 2,
    takes: Sequence[str | None] | None = None,
    when: str | None = None,
) -> TakeSplit:
    return TakeSplit(
        deal_id=deal,
        source=at(message_id, when),
        side=side_of(deal),
        parts=parts,
        takes=_take_levels(takes, "chart"),
    )


def takes_set(
    deal: str,
    message_id: int,
    *,
    prices: Sequence[str | None] | None = None,
    count: int | None = None,
    source: LevelSource = "chart",
    on: Literal["remainder"] | None = None,
    change: TakeChange | None = None,
    flags: Iterable[Flag] = (),
    when: str | None = None,
) -> TakeLevelsSet:
    return TakeLevelsSet(
        deal_id=deal,
        source=at(message_id, when),
        side=side_of(deal),
        flags=tuple(flags),
        takes=_take_levels(prices, source),
        takes_count=count,
        level_source=source if prices is None else None,
        on=on,
        change=change,
    )


def take_cancelled(deal: str, message_id: int, *, index: int, when: str | None = None) -> TakeLevelCancelled:
    return TakeLevelCancelled(deal_id=deal, source=at(message_id, when), side=side_of(deal), take_index=index)


def bulk_exit(
    message_id: int,
    *,
    deals: Sequence[str] | None = None,
    side: Side | None = None,
    except_deals: Sequence[str] = (),
    except_tickers: Sequence[str] = (),
    except_asset_classes: Sequence[AssetClass] = (),
    implied: bool = False,
    when: str | None = None,
) -> BulkExit:
    return BulkExit(
        deal_id=None,
        source=at(message_id, when),
        side=side,
        scope="all_open_positions",
        deals=tuple(deals) if deals is not None else None,
        except_deals=tuple(except_deals),
        except_tickers=tuple(except_tickers),
        except_asset_classes=tuple(except_asset_classes),
        implied=implied,
    )


def bulk_cancel(
    message_id: int,
    *,
    deals: Sequence[str] | None = None,
    side: Side | None = None,
    except_deals: Sequence[str] = (),
    except_tickers: Sequence[str] = (),
    except_asset_classes: Sequence[AssetClass] = (),
    implied: bool = False,
    when: str | None = None,
) -> BulkCancel:
    return BulkCancel(
        deal_id=None,
        source=at(message_id, when),
        side=side,
        scope="all_unfilled_pendings",
        deals=tuple(deals) if deals is not None else None,
        except_deals=tuple(except_deals),
        except_tickers=tuple(except_tickers),
        except_asset_classes=tuple(except_asset_classes),
        implied=implied,
    )


def correction(
    deal: str,
    message_id: int,
    *,
    retargets: int | None = None,
    from_deal: str | None = None,
    amends: int | None = None,
    stop: StopSpec | None = None,
    when: str | None = None,
) -> Correction:
    return Correction(
        deal_id=deal,
        source=at(message_id, when),
        side=side_of(deal),
        retargets=retargets,
        from_deal=from_deal,
        amends=amends,
        stop=stop,
    )


def close_confirmed(deal: str, message_id: int, *, when: str | None = None) -> CloseConfirmed:
    return CloseConfirmed(deal_id=deal, source=at(message_id, when), side=side_of(deal))


def duplicate(deal: str, message_id: int, *, when: str | None = None) -> DuplicateAnnouncement:
    return DuplicateAnnouncement(deal_id=deal, source=at(message_id, when), side=side_of(deal))


def no_signal(
    deal: str | None,
    message_id: int,
    reason: str,
    *,
    report: bool = True,
    position: bool = False,
    stated_remainder: str | None = None,
    flags: Iterable[Flag] = (),
    when: str | None = None,
) -> NoSignal:
    return NoSignal(
        deal_id=deal,
        source=at(message_id, when),
        side=side_of(deal) if deal is not None else None,
        flags=tuple(flags),
        reason=reason,
        report=report,
        position=position,
        stated_remainder=stated_remainder,
    )


def unprocessed(deal: str | None, message_id: int, reason: str, *, when: str | None = None) -> Unprocessed:
    return Unprocessed(
        deal_id=deal,
        source=at(message_id, when),
        side=side_of(deal) if deal is not None else None,
        reason=reason,
    )


def run(messages: Iterable[Message]) -> tuple[DealEngine, list[Result]]:
    """A fresh engine fed the messages in order; the engine and every result are returned.

    A message is a sequence of facts or a bare fact when it carries but one.
    """
    engine = DealEngine()
    results: list[Result] = []
    for message in messages:
        results.extend(engine.apply(facts_of(message)))
    return engine, results


def facts_of(message: Message) -> list[Fact]:
    """The facts of one message, whether it is written as a sequence of facts or as a bare fact."""
    return [message] if isinstance(message, Fact) else list(message)


def d(result: Result) -> dict[str, Any]:
    """A result's ``to_dict()`` as plain JSON data the tests index freely."""
    return cast(dict[str, Any], result.to_dict())


def dicts(results: Iterable[Result]) -> list[dict[str, Any]]:
    return [d(result) for result in results]


def assert_subset(expected: Json, actual: Json, path: str = "") -> None:
    """``actual`` carries every field ``expected`` names with the same value; other fields are free.

    The representative cases are subset checks: unspecified fields are not compared, nested
    mappings are compared key by key and sequences element by element. No field is exempt: a case
    the engine disagrees with fails on the field, visibly.
    """
    if isinstance(expected, Mapping):
        assert isinstance(actual, Mapping), f"{path}: expected a mapping, got {actual!r}"
        for key, value in expected.items():
            assert key in actual, f"{path}.{key}: missing in {dict(actual)!r}"
            assert_subset(value, actual[key], f"{path}.{key}" if path else str(key))
    elif isinstance(expected, list):
        assert isinstance(actual, list), f"{path}: expected a list, got {actual!r}"
        assert len(expected) == len(actual), f"{path}: expected {len(expected)} items, got {len(actual)}: {actual!r}"
        for index, (want, have) in enumerate(zip(expected, actual, strict=True)):
            assert_subset(want, have, f"{path}[{index}]")
    else:
        assert expected == actual, f"{path}: expected {expected!r}, got {actual!r}"
