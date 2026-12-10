"""The value types the fact and the result share (contract §2.1, §4): the source reference, a level,
a stop, a scope, a share and an uncertainty entry.

They live beside the result vocabulary so that neither the facts nor the results import the other's
package. Prices are ``Decimal`` and shares ``Fraction`` under strict validation — a float is refused
at the boundary, never carried into the ledger.
"""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from fractions import Fraction
from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from analyst.domain.signals.vocabulary import (
    LevelColor,
    LevelOrigin,
    LevelRole,
    LevelStatus,
    ScopeKind,
    StopBasis,
    StopKind,
    UncertaintyKind,
)

SourceName = Literal["export", "telegram"]
"""The source a fact or an observation came from (OBS-1)."""


class _Value(BaseModel):
    """A value of the fact and result layer: immutable, strict — a float is refused where a price or a share is due."""

    model_config = ConfigDict(frozen=True, strict=True)


class SourceReference(_Value):
    """The observation a fact came from (FACT-1, RES-10): the result carries the same reference.

    ``message_id`` and ``observed_at`` are always present; ``sent_at`` and ``reply_to`` are the
    source's when it shows them. A tombstone carries the id and the delete time and nothing else
    (OBS-3). Times are aware UTC (OBS-5).
    """

    source: SourceName
    message_id: int
    observed_at: datetime
    sent_at: datetime | None = None
    reply_to: int | None = None

    @field_validator("observed_at", "sent_at")
    @classmethod
    def times_are_aware_utc(cls, value: datetime | None) -> datetime | None:
        if value is None:
            return None
        if value.tzinfo is None:
            raise ValueError("fact times must be timezone-aware")
        return value.astimezone(timezone.utc)


class Uncertainty(_Value):
    """An explicit uncertainty entry (§6.2): the kind and what the source leaves unsettled."""

    kind: UncertaintyKind
    detail: str


class Level(_Value):
    """A level the fact names (FACT-10): role, price — a number or unresolved, never guessed — the
    share of the allocated position it takes or closes when stated, and its origin. ``color`` is the
    candidate's color as the profile read it; ``status`` marks a level the message cancels."""

    role: LevelRole
    price: Decimal | None
    share: Fraction | None = None
    origin: LevelOrigin
    color: LevelColor | None = None
    status: LevelStatus = "active"
    note: str | None = None


class Stop(_Value):
    """A stop (FACT-15): ``fixed`` at breakeven (БУ, O4), at a guaranteed profit (ГП — a basis of its own,
    O42) or at an explicit price, or ``candle_close`` with its timeframe. A БУ stop may come without a price: the
    engine resolves it at the entry, or carries it unresolved (FACT-15, 8702 → 8703). A ГП is never resolved at
    the entry: its price is the text's or the chart's, else unresolved (O42)."""

    kind: StopKind
    basis: StopBasis | None = None
    price: Decimal | None = None
    timeframe: str | None = None
    origin: LevelOrigin | None = None

    @model_validator(mode="after")
    def basis_matches_kind(self) -> Self:
        if self.kind == "candle_close" and self.basis is not None:
            raise ValueError("a candle-close stop has no fixed basis")
        if self.kind == "fixed" and self.basis is None:
            raise ValueError("a fixed stop is at breakeven, at a guaranteed profit or at a price")
        return self


class ZoneRequest(_Value):
    """A request the text hands to the chart (O18, UNC-4): the zones are «по голубым линиям» — the
    lines of that color drawn on the message's chart, all of them when ``plural`` — and the size
    the text states for the set is split equally among them. The profile carries the request and
    the levels unresolved; reading the count and the prices off the chart is the image phase's.
    ``size_sp`` is the stated size, or ``None`` for the 1 СП default (FACT-11)."""

    color: LevelColor
    plural: bool
    size_sp: Fraction | None = None


class Scope(_Value):
    """A bulk instruction's scope (RES-12): every open pending — minus ``commodities`` or the
    excluded tags — every open long or every open short minus the excluded tags (the kind of the
    instruction's side), or the listed tags themselves.
    ``unclear`` is the text's own failure to say which (O33): the profile says so on the fact, the
    engine resolves no target and logs the instruction as important."""

    kind: ScopeKind
    excludes: tuple[str, ...] = ()
    tags: tuple[str, ...] = ()
    note: str | None = None


"""The share a close takes (FACT-12): one of the four kinds below, discriminated by ``kind``."""


class ShareOfOriginal(_Value):
    """An explicit fraction of the original allocated position: «треть» is 1/3, «75%» is 3/4 (O2)."""

    kind: Literal["of_original"] = "of_original"
    fraction: Fraction


class ShareOfRemainder(_Value):
    """An explicit fraction of what remains: «половину остатка» (O2) — the basis is ``remainder``."""

    kind: Literal["of_remainder"] = "of_remainder"
    fraction: Fraction


class ShareChartDefault(_Value):
    """No share in the text: the chart default by take — one level closes all, two half each, three
    a third each (FACT-12). The engine reads the share off the plan."""

    kind: Literal["chart_default"] = "chart_default"


class WholeRemainder(_Value):
    """All that remains: «закрыл оставшуюся …», «вышел из всех»."""

    kind: Literal["whole_remainder"] = "whole_remainder"


Share = Annotated[ShareOfOriginal | ShareOfRemainder | ShareChartDefault | WholeRemainder, Field(discriminator="kind")]


__all__ = [
    "Level",
    "Scope",
    "Share",
    "ShareChartDefault",
    "ShareOfOriginal",
    "ShareOfRemainder",
    "SourceName",
    "SourceReference",
    "Stop",
    "Uncertainty",
    "WholeRemainder",
    "ZoneRequest",
]
