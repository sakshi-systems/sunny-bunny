"""A small fact builder for the engine tests.

Every helper makes one interpreted fact as a profile would hand it to the engine (FACT-1): the id
``source:message_id#index`` is numbered per message, the source reference carries the message's own
time, prices are ``Decimal`` and shares ``Fraction`` — never floats (FACT-10, FACT-12). Defaults
follow the contract: a long on ``USDT`` unless stated, the chart's origin, 1 СП when no size is
stated (FACT-11). The engine tests cite the rule each fact exercises.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from fractions import Fraction
from typing import Any

from analyst.adapters.output.json import project
from analyst.domain.channel import (
    Add,
    Commentary,
    DealAnnounce,
    DealEngine,
    EntryCancel,
    EntryChange,
    EntryFill,
    Exit,
    Fact,
    Level,
    MessageDeleted,
    Retraction,
    Scope,
    Share,
    ShareOfOriginal,
    SourceReference,
    Stop,
    StopOut,
    StopSet,
    StopSuppress,
    Take,
    TakePlanChange,
    Unhandled,
    Voice,
)
from analyst.domain.signals.results import NoSignal, Result, SignalResult

T0 = datetime(2026, 1, 14, 18, 55, 3, tzinfo=UTC)
Price = str | None


def dec(price: Price) -> Decimal | None:
    return None if price is None else Decimal(price)


def frac(value: int | str | Fraction) -> Fraction:
    return value if isinstance(value, Fraction) else Fraction(value)


def fnum(value: Decimal | Fraction | None) -> float:
    """A price or share as a number for comparison; unresolved is a test's own mistake to compare."""
    assert value is not None
    return float(value)


def lv(role: str, price: Price, *, origin: str = "chart", color: str | None = None, share: Fraction | None = None) -> Level:
    """A level (FACT-10): the price as the source shows it, or ``None`` when it is unresolved."""
    return Level(role=role, price=dec(price), origin=origin, color=color, share=share)  # type: ignore[arg-type]


def entry(price: Price, color: str = "purple") -> Level:
    return lv("entry", price, color=color)


def zone(price: Price, color: str = "blue") -> Level:
    return lv("zone", price, color=color)


def take(price: Price, origin: str = "chart") -> Level:
    return lv("take", price, origin=origin, color="green" if origin == "chart" else None)


def cc(price: Price, timeframe: str | None = None, *, origin: str = "chart") -> Stop:
    """The chart's red line: a candle-close stop (FACT-15)."""
    return Stop(kind="candle_close", price=dec(price), timeframe=timeframe, origin=origin)  # type: ignore[arg-type]


def bu(price: Price = None, *, origin: str = "text") -> Stop:
    """БУ: a fixed stop at breakeven — at the entry when no price is given (PIN-4)."""
    return Stop(kind="fixed", basis="breakeven", price=dec(price), origin=origin)  # type: ignore[arg-type]


def fixed(price: str, *, origin: str = "text") -> Stop:
    return Stop(kind="fixed", basis="price", price=Decimal(price), origin=origin)  # type: ignore[arg-type]


def gp(price: Price = None, *, origin: str = "text") -> Stop:
    """ГП: a fixed stop at a guaranteed profit — a basis of its own, never resolved at the entry (O42)."""
    return Stop(kind="fixed", basis="guaranteed_profit", price=dec(price), origin=origin)  # type: ignore[arg-type]


def third() -> ShareOfOriginal:
    return ShareOfOriginal(fraction=Fraction(1, 3))


def half() -> ShareOfOriginal:
    return ShareOfOriginal(fraction=Fraction(1, 2))


def percent(value: str) -> ShareOfOriginal:
    return ShareOfOriginal(fraction=Fraction(value) / 100)


class Facts:
    """One builder per test: numbers fact ids per message and keeps the message times straight."""

    def __init__(self, start: datetime = T0) -> None:
        self._start = start
        self._index: dict[int, int] = {}
        self._minutes: dict[int, int] = {}

    def at(self, message_id: int, minutes: int = 0) -> datetime:
        moment = self._start + timedelta(minutes=minutes)
        self._minutes[message_id] = max(minutes, self._minutes.get(message_id, minutes))
        return moment

    def source(self, message_id: int, minutes: int = 0, *, sent: bool = True, reply_to: int | None = None) -> SourceReference:
        moment = self.at(message_id, minutes)
        return SourceReference(source="export", message_id=message_id, observed_at=moment, sent_at=moment if sent else None, reply_to=reply_to)

    def id(self, message_id: int) -> str:
        index = self._index.get(message_id, 0)
        self._index[message_id] = index + 1
        return f"export:{message_id}#{index}"

    def _base(self, message_id: int, minutes: int, deal: str | None, **fields: Any) -> dict[str, Any]:  # noqa: ANN401 — test helper
        return {"id": self.id(message_id), "source": self.source(message_id, minutes, reply_to=fields.pop("reply_to", None)), "deal": deal, **fields}

    # ---- entries (FACT-2, FACT-3) --------------------------------------------------------------------

    def announce(
        self,
        message_id: int,
        deal: str,
        *,
        entry_price: Price = None,
        takes: Sequence[Price] = (),
        stop: Stop | None = None,
        kind: str = "deferred",
        zones: Sequence[Price] = (),
        side: str = "long",
        symbol: str | None = None,
        quote: str | None = "USDT",
        timeframe: str | None = "1D",
        size: int | str | Fraction | None = None,
        flags: Sequence[str] = (),
        commodity: bool = False,
        take_deferred: bool = False,
        minutes: int = 0,
        zone_color: str = "blue",
        **fields: Any,  # noqa: ANN401 — test helper
    ) -> DealAnnounce:
        levels = [zone(price, zone_color) for price in zones] if zones else [entry(entry_price)]
        levels += [take(price) for price in takes]
        return DealAnnounce(
            **self._base(
                message_id, minutes, deal,
                side=symbol_side(side), symbol=symbol or deal.split("_")[0].upper(), quote=None if commodity else quote, timeframe=timeframe,
                entry_kind="market" if kind == "market" else "deferred", take_deferred=take_deferred, levels=tuple(levels), stop=stop,
                size_sp=None if size is None else frac(size), flags=tuple(flags), commodity=commodity, **fields,
            )
        )

    def change(self, message_id: int, deal: str, *, prices: Sequence[Price], roles: str = "entry", minutes: int = 0, stop: Stop | None = None, takes: Sequence[Price] = (), size: int | str | Fraction | None = None, timeframe: str | None = None, zone_color: str = "blue", **fields: Any) -> EntryChange:  # noqa: ANN401 — test helper
        levels = [lv(roles, price, color="purple" if roles == "entry" else zone_color) for price in prices] + [take(price) for price in takes]
        return EntryChange(**self._base(message_id, minutes, deal, levels=tuple(levels), stop=stop, timeframe=timeframe, size_sp=None if size is None else frac(size), **fields))

    def cancel(self, message_id: int, deal: str | None = None, *, minutes: int = 0, prices: Sequence[Price] = (), scope: Scope | None = None, **fields: Any) -> EntryCancel:  # noqa: ANN401 — test helper
        levels = tuple(lv("entry", price, color="purple") for price in prices)
        return EntryCancel(**self._base(message_id, minutes, deal, levels=levels, scope=scope, **fields))

    def fill(self, message_id: int, deal: str, *, price: Price = None, manual: bool = False, minutes: int = 0, origin: str = "chart", stop: Stop | None = None, **fields: Any) -> EntryFill:  # noqa: ANN401 — test helper
        levels = (lv("entry", price, origin=origin, color="purple" if origin == "chart" else None),) if price is not None else ()
        return EntryFill(**self._base(message_id, minutes, deal, levels=levels, manual=manual, stop=stop, **fields))

    def add(self, message_id: int, deal: str, *, zones: Sequence[Price], extends: str | None = None, size: int | str | Fraction | None = None, minutes: int = 0, stop: Stop | None = None, take_deferred: bool = False, zone_color: str = "blue", **fields: Any) -> Add:  # noqa: ANN401 — test helper
        return Add(
            **self._base(
                message_id, minutes, deal,
                levels=tuple(zone(price, zone_color) for price in zones), extends_deal=extends, size_sp=None if size is None else frac(size), stop=stop, take_deferred=take_deferred, **fields,
            )
        )

    # ---- closes (FACT-5, FACT-7) -----------------------------------------------------------------------

    def take(self, message_id: int, deal: str, *, price: Price, share: Share | None = None, manual: bool = False, minutes: int = 0, index: int | None = None, origin: str = "chart", names_take: bool | None = None, reference: Price = None, **fields: Any) -> Take:  # noqa: ANN401 — test helper
        """A take (O37): ``price`` is the text's when ``origin`` is ``text`` — a limit close at that price — and
        the chart's current price otherwise: a close at market. ``index`` names the plan's take, and so does
        ``names_take`` («последний тейк»); a close by hand that names no take leaves the plan standing (O38).
        ``reference`` is a price the text states for a manual close, carried beside the levels (O9)."""
        # O37: a chart-origin level of a take fact is the chart's current price — the close's own level, not a
        # plan level — and carries no color; an announce's plan takes stay green (``take``).
        level = take(price, origin).model_copy(update={"color": None}) if origin == "chart" else take(price, origin)
        return Take(**self._base(message_id, minutes, deal, levels=(level,), share=share, manual=manual, take_index=index, names_take=index is not None if names_take is None else names_take, reference_price=dec(reference), **fields))

    def plan(self, message_id: int, deal: str, *, change: str, prices: Sequence[Price] = (), replaces: Price = None, minutes: int = 0, origin: str = "chart", index: int | None = None, **fields: Any) -> TakePlanChange:  # noqa: ANN401 — test helper
        return TakePlanChange(
            **self._base(
                message_id, minutes, deal,
                change="set", levels=tuple(take(price, origin) for price in prices), replaces=None if replaces is None else take(replaces), take_index=index, **fields,
            )
        ).model_copy(update={"change": change})

    def stop_set(self, message_id: int, deal: str, *, stop: Stop, minutes: int = 0, **fields: Any) -> StopSet:  # noqa: ANN401 — test helper
        return StopSet(**self._base(message_id, minutes, deal, stop=stop, **fields))

    def suppress(self, message_id: int, deal: str, *, minutes: int = 0, **fields: Any) -> StopSuppress:  # noqa: ANN401 — test helper
        return StopSuppress(**self._base(message_id, minutes, deal, **fields))

    def exit(self, message_id: int, deal: str | None = None, *, share: Share | None = None, minutes: int = 0, scope: Scope | None = None, reference: Price = None, side: str | None = None, **fields: Any) -> Exit:  # noqa: ANN401 — test helper
        return Exit(**self._base(message_id, minutes, deal, share=share, scope=scope, reference_price=dec(reference), side=side, **fields))

    def stop_out(self, message_id: int, deal: str, *, share: Share | None = None, minutes: int = 0, **fields: Any) -> StopOut:  # noqa: ANN401 — test helper
        return StopOut(**self._base(message_id, minutes, deal, share=share, **fields))

    # ---- control records (FACT-8, FACT-9, OBS-3) ---------------------------------------------------------

    def retract(self, message_id: int, *, withdraws: int, withdraws_deal: str | None, deal: str | None, replacements: Sequence[Fact], minutes: int = 0, reply_to: int | None = None, revises: int | None = None) -> Retraction:
        """A retraction (FACT-8): ``withdraws`` the message, ``withdraws_deal`` the deal it withdraws — or ``None``
        for the engine to name the one deal the withdrawn facts acted under, as a revision of an edited
        message does (O39); ``deal`` the replacement's deal; the replacements are numbered under the retraction's
        own id. ``revises`` makes the retraction the corrected text of an edited message — a correction that is
        the revision (O39, FACT-8): the earlier revision of that message is withdrawn with the corrected one."""
        # The retraction is the message's own fact — its first; the replacements were built by the caller and
        # are numbered under it, as the engine numbers them.
        identifier = f"export:{message_id}#0"
        self._index[message_id] = 1
        numbered = [replacement.model_copy(update={"id": f"{identifier}.{n}"}) for n, replacement in enumerate(replacements, start=1)]
        base = self._base(message_id, minutes, deal, withdraws_message_id=withdraws, withdraws_deal=withdraws_deal, replacements=tuple(numbered), reply_to=reply_to, revises_message_id=revises)
        base["id"] = identifier
        return Retraction(**base)

    def commentary(self, message_id: int, deal: str | None = None, *, minutes: int = 0, **fields: Any) -> Commentary:  # noqa: ANN401 — test helper
        return Commentary(**self._base(message_id, minutes, deal, **fields))

    def unhandled(self, message_id: int, deal: str | None = None, *, minutes: int = 0, **fields: Any) -> Unhandled:  # noqa: ANN401 — test helper
        return Unhandled(**self._base(message_id, minutes, deal, **fields))

    def voice(self, message_id: int, *, minutes: int = 0) -> Voice:
        return Voice(**self._base(message_id, minutes, None))

    def deleted(self, message_id: int, *, minutes: int = 0, at: datetime | None = None) -> MessageDeleted:
        """A tombstone (OBS-3): the message id and the delete time, nothing else."""
        return MessageDeleted(id=self.id(message_id), source=SourceReference(source="export", message_id=message_id, observed_at=at or self.at(message_id, minutes)))

    def scope(self, kind: str, *, excludes: Sequence[str] = (), tags: Sequence[str] = ()) -> Scope:
        return Scope(kind="all_open_pendings", excludes=tuple(excludes), tags=tuple(tags)).model_copy(update={"kind": kind})  # type: ignore[arg-type]


def symbol_side(side: str) -> str:
    assert side in ("long", "short")
    return side


def run(engine: DealEngine, *facts: Fact) -> list[Result]:
    """Apply facts in order and flatten the results."""
    return [result for fact in facts for result in engine.apply(fact)]


def wire(results: Iterable[Result]) -> list[dict[str, Any]]:
    return [project(result) for result in results]


def signals(results: Iterable[Result]) -> list[SignalResult]:
    return [result for result in results if isinstance(result, SignalResult)]


def one(results: Sequence[Result]) -> Result:
    (result,) = results
    return result


def signal(results: Sequence[Result]) -> SignalResult:
    """The one signal record of a fact that yields exactly one."""
    (result,) = results
    assert isinstance(result, SignalResult), f"expected a signal, got {result}"
    return result


def no_signal(results: Sequence[Result]) -> NoSignal:
    (result,) = results
    assert isinstance(result, NoSignal), f"expected a no-signal, got {result}"
    return result


__all__ = [
    "Facts",
    "T0",
    "bu",
    "cc",
    "dec",
    "entry",
    "fixed",
    "frac",
    "fnum",
    "gp",
    "half",
    "lv",
    "no_signal",
    "one",
    "percent",
    "run",
    "signal",
    "signals",
    "take",
    "third",
    "wire",
    "zone",
]
