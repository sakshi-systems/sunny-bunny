"""Interpreted facts — the profile's output and the engine's only input (contract §2, FACT-1…FACT-19).

A fact is one interpreted instruction of one message, carrying its channel-independent meaning and
nothing of the source: no HTML, no chart pixels, no tag grammar. Every fact names its source message
(``source``, FACT-1), the deal it acts on (the channel tag) or none, the levels it names with their
prices exactly as the source shows them or unresolved (FACT-10, O8), and explicit markers and
uncertainty (FACT-19). The kinds are the contract's: ``DEAL_ANNOUNCE`` (FACT-2), ``ENTRY_CHANGE``,
``ENTRY_CANCEL``, ``ENTRY_FILL`` (FACT-3), ``ADD`` (FACT-4), ``TAKE``, ``TAKE_PLAN_CHANGE`` (FACT-5),
``STOP_SET``, ``STOP_SUPPRESS`` (FACT-6), ``EXIT``, ``STOP_OUT`` (FACT-7), ``RETRACTION`` (FACT-8),
``COMMENTARY`` and ``UNHANDLED`` (FACT-9), the tombstone ``MESSAGE_DELETED`` (OBS-3) and ``VOICE``
(NOSIG-3). The union is discriminated by ``kind``.

What the profile leaves to the engine — because only the ledger can decide it — is left unset:
``size_sp`` is ``None`` when the text states no size (the engine applies the 1 СП default where a
size is allocated, FACT-11), a closing fact's ``share`` is ``None`` when the text gives none (the
engine applies the chart default or the whole remainder, FACT-12), and a БУ stop comes with no price
for the engine to resolve at the entry (FACT-15). Prices are ``Decimal`` and shares ``Fraction``: no
float reaches the ledger (strict validation refuses one).

Bulk instructions (LEDGER-12, RES-12) are a scope instead of a deal: ``ENTRY_CANCEL`` and ``EXIT``
carry ``scope`` and ``deal=None``; the ledger resolves the targets among the deals it saw born, and a
scope the text leaves unclear is said so on the fact (``Scope`` of kind ``unclear``, O33).

A fact under a tag whose announce the engine never observed is not processed as a position result: the
engine emits the ``unborn_deal`` record for it (NOSIG-8, LEDGER-8, O32). What the profile can do to
prevent that is to deliver the announce — a live start leads no deal whose announce it did not receive.

Image evidence stays explicit (Phase 4a): a level the text does not price is carried unresolved with
the marker ``level_unresolved_chart`` (UNC-1, O8), and a text that delegates its zones to the chart's
colored lines («по голубым линиям», O18) carries a ``zone_request`` beside them for the image phase.
"""

from __future__ import annotations

import re
from decimal import Decimal
from fractions import Fraction
from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from analyst.domain.signals.values import (
    Level,
    Scope,
    Share,
    SourceReference,
    Stop,
    Uncertainty,
    ZoneRequest,
)
from analyst.domain.signals.vocabulary import Flag, Marker, Side

_FACT_ID = re.compile(r"^[a-z]+:\d+#\d+$")


class FactBase(BaseModel):
    """What every fact carries (FACT-1). The kinds add the fields of their own; see ``Fact``.

    Immutable and strict like every value of this layer: a float is refused where a price or a
    share is due, and a field the contract does not name is an error.
    """

    model_config = ConfigDict(frozen=True, strict=True)

    id: str
    source: SourceReference
    deal: str | None = None
    side: Side | None = None
    symbol: str | None = None
    quote: str | None = None
    timeframe: str | None = None
    size_sp: Fraction | None = None
    commodity: bool = False
    flags: tuple[Flag, ...] = ()
    markers: tuple[Marker, ...] = ()
    uncertainties: tuple[Uncertainty, ...] = ()
    notes: tuple[str, ...] = ()

    @field_validator("id")
    @classmethod
    def id_is_source_message_and_index(cls, value: str) -> str:
        if not _FACT_ID.fullmatch(value):
            raise ValueError(f"a fact id is source:message_id#index, not {value!r}")
        return value


class DealAnnounce(FactBase):
    """A new deal tag (FACT-2): side, symbol and quote, timeframe, the entry kind, the size, the
    flags, the take-deferred state, the entry levels, the take levels and the stop."""

    kind: Literal["DEAL_ANNOUNCE"] = "DEAL_ANNOUNCE"
    entry_kind: Literal["market", "deferred"]
    take_deferred: bool = False
    levels: tuple[Level, ...] = ()
    stop: Stop | None = None
    zone_request: ZoneRequest | None = None


class EntryChange(FactBase):
    """Pending level(s) replaced — the broker does cancel + place (FACT-3, O17). ``levels`` are the
    new entry or zone levels; a take or stop level the attached chart re-draws is carried as a
    reference level of the same roles (8701). ``zone_request`` is the text's delegation of the
    zones to the chart's colored lines (O18), when it names them."""

    kind: Literal["ENTRY_CHANGE"] = "ENTRY_CHANGE"
    levels: tuple[Level, ...] = ()
    stop: Stop | None = None
    zone_request: ZoneRequest | None = None


class EntryCancel(FactBase):
    """Cancel only, nothing re-placed (FACT-3, O17). ``levels`` name the cancelled pendings when the
    ledger holds none; a cancelled level carries no price — a cancellation of a limit order has none
    (O30) — and the chart is never asked for one. A scope makes it a bulk cancel."""

    kind: Literal["ENTRY_CANCEL"] = "ENTRY_CANCEL"
    levels: tuple[Level, ...] = ()
    scope: Scope | None = None


class EntryFill(FactBase):
    """A pending filled, or activated by hand — only from an explicit report (FACT-3, LEDGER-2).
    ``manual`` is a hand activation at market (8755). ``stop`` is the stop the message's chart draws,
    when it draws one: the position's stop is carried as the channel last drew it (RES-6)."""

    kind: Literal["ENTRY_FILL"] = "ENTRY_FILL"
    levels: tuple[Level, ...] = ()
    manual: bool = False
    stop: Stop | None = None


class Add(FactBase):
    """The position grows by N СП at the zones (FACT-4). ``extends_deal`` names the open position the
    add adds to when the tag's own deal is closed (O14: 8804 under ``btc_l_22`` extends ``btc_l_23``)."""

    kind: Literal["ADD"] = "ADD"
    levels: tuple[Level, ...] = ()
    extends_deal: str | None = None
    take_deferred: bool = False
    stop: Stop | None = None
    zone_request: ZoneRequest | None = None


class Take(FactBase):
    """Close a share at a take level the text prices, or at market (O37: a take the text does not price is at
    market at the current price; ``manual`` — «вручную» — names a close the text makes by hand, O9). The take
    is named by its level, or by ``take_index`` (1-based). ``names_take`` says whether the message names a take
    of the plan — by its index, or as the remaining one («последний тейк») — or only a share: a close by hand
    that names no take leaves the plan standing (O38). The share is one of FACT-12's kinds or ``None`` for the
    chart default."""

    kind: Literal["TAKE"] = "TAKE"
    levels: tuple[Level, ...] = ()
    share: Share | None = None
    manual: bool = False
    take_index: int | None = None
    reference_price: Decimal | None = None
    names_take: bool = False


class TakePlanChange(FactBase):
    """Set, split, raise or cancel take levels without changing the position (FACT-5).
    ``replaces`` names the take being split, raised or cancelled — by price, or by ``take_index``."""

    kind: Literal["TAKE_PLAN_CHANGE"] = "TAKE_PLAN_CHANGE"
    change: Literal["set", "split", "equal", "raise", "cancel"]
    levels: tuple[Level, ...] = ()
    replaces: Level | None = None
    take_index: int | None = None


class StopSet(FactBase):
    """A stop placed or moved (FACT-6): fixed — БУ, ГП or an explicit price — or candle-close."""

    kind: Literal["STOP_SET"] = "STOP_SET"
    stop: Stop


class StopSuppress(FactBase):
    """Take now, do not move to BU («Без БУ» — O3, O19-A). ``stop`` is the stop the suppression
    refers to when the fact names it; otherwise the ledger's."""

    kind: Literal["STOP_SUPPRESS"] = "STOP_SUPPRESS"
    stop: Stop | None = None


class Exit(FactBase):
    """A manual close at market of a share or of all that remains (FACT-7, O21). A scope makes it a
    bulk exit. ``reference_price`` is a price the text states for the close («~87900$»)."""

    kind: Literal["EXIT"] = "EXIT"
    share: Share | None = None
    scope: Scope | None = None
    reference_price: Decimal | None = None


class StopOut(FactBase):
    """A stop closed the remainder («вышла в БУ» — O15). The share defaults to all that remains.
    ``stop`` is the БУ the message itself states or draws, when it does; otherwise the engine carries
    the one the channel last stated, or none — never one presumed from the broker's law (O31)."""

    kind: Literal["STOP_OUT"] = "STOP_OUT"
    share: Share | None = None
    stop: Stop | None = None


class Retraction(FactBase):
    """Withdraws the facts of an earlier message and carries the replacements (FACT-8: 8920). A revision of an
    edited message withdraws its own message (O39): ``withdraws_message_id`` is then the revision's own id, and
    ``withdraws_deal`` names the one deal the withdrawn facts acted under, or none when they named none or
    several. Where the corrected text of an edited message is itself a correction, that correction is the
    revision (O39, FACT-8): ``revises_message_id`` then names the edited message, whose earlier revision is
    withdrawn together with the facts of the message the correction withdraws."""

    kind: Literal["RETRACTION"] = "RETRACTION"
    withdraws_message_id: int
    withdraws_deal: str | None
    replacements: tuple["Fact", ...] = ()
    revises_message_id: int | None = None

    @model_validator(mode="after")
    def replacements_are_not_retractions(self) -> Self:
        if any(isinstance(replacement, Retraction) for replacement in self.replacements):
            raise ValueError("a retraction's replacements are deal facts, not another retraction (FACT-8)")
        return self

    @model_validator(mode="after")
    def the_revised_message_is_another(self) -> Self:
        if self.revises_message_id == self.withdraws_message_id:
            raise ValueError(
                "a retraction withdraws the message it corrects and revises another: `revises_message_id` repeats `withdraws_message_id`, "
                "and a revision of a message's own text withdraws that message and carries no second field"
            )
        return self


class Commentary(FactBase):
    """No deal action (FACT-9): a remark, a status review, praise."""

    kind: Literal["COMMENTARY"] = "COMMENTARY"


class Unhandled(FactBase):
    """Non-standard text: ignored with the note «message not processed» (FACT-9, NOSIG-2, O4)."""

    kind: Literal["UNHANDLED"] = "UNHANDLED"


class Voice(FactBase):
    """A voice message: not a trigger for an entry, accompanying information ignored (NOSIG-3, O11)."""

    kind: Literal["VOICE"] = "VOICE"


class MessageDeleted(FactBase):
    """A tombstone (OBS-3): the message id and the delete time, nothing else. The profile emits it
    verbatim from a delete observation and interprets nothing; the engine applies O29 to it."""

    kind: Literal["MESSAGE_DELETED"] = "MESSAGE_DELETED"

    @model_validator(mode="after")
    def a_tombstone_carries_nothing_else(self) -> Self:
        if any(
            (
                self.deal is not None,
                self.side is not None,
                self.symbol is not None,
                self.quote is not None,
                self.timeframe is not None,
                self.size_sp is not None,
                self.commodity,
                self.flags,
                self.markers,
                self.uncertainties,
                self.notes,
                self.source.sent_at is not None,
            )
        ):
            raise ValueError("a tombstone carries the message id and the observed time, nothing else (OBS-3)")
        return self


Fact = Annotated[
    DealAnnounce
    | EntryChange
    | EntryCancel
    | EntryFill
    | Add
    | Take
    | TakePlanChange
    | StopSet
    | StopSuppress
    | Exit
    | StopOut
    | Retraction
    | Commentary
    | Unhandled
    | Voice
    | MessageDeleted,
    Field(discriminator="kind"),
]
"""The interpreted fact: a discriminated union by ``kind`` (FACT-1). ``FactBase`` holds the common fields."""

Retraction.model_rebuild()

__all__ = [
    "Add",
    "Commentary",
    "DealAnnounce",
    "EntryCancel",
    "EntryChange",
    "EntryFill",
    "Exit",
    "Fact",
    "FactBase",
    "MessageDeleted",
    "Retraction",
    "StopOut",
    "StopSet",
    "StopSuppress",
    "Take",
    "TakePlanChange",
    "Unhandled",
    "Voice",
]
