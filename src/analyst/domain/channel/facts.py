"""Channel-independent interpreted facts: the profile contract of spec 002.

Records produced by a channel profile (``analyst.ports.profile``) from raw
channel text; the temporal engine consumes them without knowing the source
channel. TEXT ONLY — no OCR, no chart reading: levels that live on the chart
image are ``price=None, on_chart=True``. Nothing here is ever invented:
a value absent from the text stays ``None`` and is flagged in
``uncertainty``.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from typing import Final


class Side(StrEnum):
    """Deal side: ``long``/``short`` (``_l_``/``_s_`` tag suffix or «Хэдж-шорт»)."""

    LONG = "long"
    SHORT = "short"


class FactKind(StrEnum):
    """Dominant action of a message (one per message in 002 scope)."""

    DEAL_ANNOUNCED = "deal_announced"  # 📌 new deal (market/pending/hedge mode)
    ENTRY_CHANGE = "entry_change"  # «поменял отложку», отложка moved
    TP_CHANGE = "tp_change"  # тейк moved/added (price may be on chart)
    BREAKEVEN_MOVE = "breakeven_move"  # БУ (stop to averaged entry); negatable
    STOP_SET = "stop_set"  # СТ / ГП / «Стоп в БУ» (fixed) — kind stays distinct
    STOP_OUT = "stop_out"  # выбил / stopped out
    EXIT_PARTIAL = "exit_partial"  # closed a share / first take closed / откуп
    EXIT_FINAL = "exit_final"  # closed all / Well Done / последний тейк
    EXIT_BULK = "exit_bulk"  # closed many deals listed together
    SIZE_OVERRIDE = "size_override"  # «на N СП», share/size directives
    COMMENTARY = "commentary"  # market info, reasoning (no engine action)
    CHANNEL_META = "channel_meta"  # pinned dictionary, channel housekeeping
    CORRECTION = "correction"  # explicit correction of an earlier fact


# Uncertainty flags — the closed set of spec 002. Emission rules:
# - level_on_chart: a level's price is absent from the text; it lives on the
#   chart image (announcement levels, «поменял отложку», тейк without a
#   decimal, БУ without a price).
# - ambiguous_ticker: the deal ticker is 1–2 letters (#h_l_1, #at_l_1) or a
#   bare-ticker bulk list — asset identity / target deal is unclear.
# - negation_scope_unclear: a negation is present but its scope is an open
#   survey question («Стоп в БУ пока что НЕ», NOTES §8.5).
# - bulk_target_unclear: a bulk exit's target set is not the listed deals
#   («кроме:» keep-lists name the survivors; the closed set is unnamed).
# - mode_unclear: an announcement whose mode line matches none of
#   «С текущих» / «Отложка» / «Хэдж-шорт».
LEVEL_ON_CHART: Final = "level_on_chart"
AMBIGUOUS_TICKER: Final = "ambiguous_ticker"
NEGATION_SCOPE_UNCLEAR: Final = "negation_scope_unclear"
BULK_TARGET_UNCLEAR: Final = "bulk_target_unclear"
MODE_UNCLEAR: Final = "mode_unclear"


@dataclass(frozen=True)
class Level:
    """One order level mentioned by a fact.

    Attributes:
        price: The price as written in the text, or ``None`` when the level
            lives on the chart image (never invented).
        on_chart: True when only the image carries the level.
        role: One of ``entry`` / ``take`` / ``stop`` / ``extra_buy``.
        note: Verbatim qualifier, e.g. «голубая линия» / «без тейка».
    """

    price: float | None
    on_chart: bool
    role: str
    note: str | None = None


@dataclass(frozen=True)
class InterpretedFact:
    """One interpreted (message, deal, action) record of the 002 backbone.

    Attributes:
        message_id: Export message id the fact came from.
        time: Message timestamp exactly as read (``None`` for joined
            continuations — interpolation is a later concern).
        continuation: The message is a joined continuation with unknown time.
        deal_id: ``{TICKER}_{l|s}_{N}`` from a hashtag or inherited from the
            reply chain; lower-case, the deal's join key.
        deal_by_reply_only: The deal was resolved via the reply target —
            the message itself carries no hashtag.
        ticker: Ticker as written at its source (announcement headers keep
            their case, e.g. ``ZEN``; deal tags are lower-case, e.g. ``btc``).
        side: From the ``_l_``/``_s_`` suffix or «Хэдж-шорт».
        timeframe: ``4H`` / ``1D`` / ``24H`` … as written.
        kind: The dominant action kind (single per message in 002).
        mode: ``current`` / ``pending`` / ``hedge_short`` (announcements).
        levels: Order levels of the action; empty when the action has none.
        share: Fraction of the position, only when the text states it
            (треть → 1/3); never inferred from defaults.
        share_verbatim: The share token as written («треть», «2/3», «75%»).
        size_sp: Position size from «на N СП»; fractional sizes stay ``None``
            (the int field cannot hold them, evidence keeps the verbatim).
        negated: An explicit negation rides the fact («Без БУ пока»,
            «Стоп в БУ пока что НЕ», «кроме:» keep-lists).
        uncertainty: Flags from the closed set above, in emission order.
        evidence: Verbatim action-zone lines that carried the markers.
    """

    message_id: int
    time: datetime | None
    continuation: bool
    deal_id: str | None
    deal_by_reply_only: bool
    ticker: str | None
    side: Side | None
    timeframe: str | None
    kind: FactKind
    mode: str | None
    levels: tuple[Level, ...]
    share: float | None
    share_verbatim: str | None
    size_sp: int | None
    negated: bool
    uncertainty: tuple[str, ...]
    evidence: tuple[str, ...]
