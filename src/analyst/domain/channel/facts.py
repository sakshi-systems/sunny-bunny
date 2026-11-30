"""Channel-independent interpreted facts: the profile contract of spec 002
(+ the 004 SIZE_REPORT kind).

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
    """Actions a message can carry; 003 stacks several per message."""

    DEAL_ANNOUNCED = "deal_announced"  # 📌 new deal (market/pending/hedge mode)
    ENTRY_CHANGE = "entry_change"  # «поменял отложку», отложка moved/cancelled
    ENTRY_CANCEL = "entry_cancel"  # «снял/убрал отложку» — cancel-only, O17
    TP_CHANGE = "tp_change"  # тейк moved/added/cancelled (price may be on chart)
    BREAKEVEN_MOVE = "breakeven_move"  # БУ / ГП (stop to averaged entry)
    STOP_SET = "stop_set"  # СТ / СЛ / «Стоп в БУ» (fixed) — kind stays distinct
    STOP_OUT = "stop_out"  # выбил / stopped out
    EXIT_PARTIAL = "exit_partial"  # closed a share / first take / откуп
    EXIT_FINAL = "exit_final"  # closed all / Well Done / последний тейк
    EXIT_BULK = "exit_bulk"  # closed many deals listed together
    SIZE_OVERRIDE = "size_override"  # «на N СП», «на всю малину» directives
    SIZE_REPORT = "size_report"  # 004: «В сделке 2 СП» — stated size, no directive
    COMMENTARY = "commentary"  # market info, reasoning (no engine action)
    CHANNEL_META = "channel_meta"  # pinned dictionary, channel housekeeping
    CORRECTION = "correction"  # explicit correction of an earlier fact
    UNPROCESSED = "unprocessed"  # O4: standard dictionary cannot parse it


# Uncertainty flags — the closed set (spec 002 + the two 003 additions).
# Emission rules:
# - level_on_chart: a level's price is absent from the text; it lives on the
#   chart image (announcement levels, «поменял отложку», тейк without a
#   decimal, БУ without a price).
# - chart_authoritative: a level carries a price parsed from TEXT decimals
#   (O8) — the chart image is the price authority; the engine prefers OCR.
# - time_interpolated: the fact's time was interpolated between block-head
#   timestamps (O6); exact head times carry no flag.
# - ambiguous_ticker: the deal ticker is 1–2 letters (#h_l_1, #at_l_1) or a
#   bare-ticker bulk list — asset identity / target deal is unclear.
# - negation_scope_unclear: retired emitter — O3 settled the scopes of
#   «Стоп в БУ пока что НЕ» / «Без БУ»; kept in the closed set for stability.
# - bulk_target_unclear: a bare-ticker bulk exit lists a ticker with no deal
#   anywhere in the profile's pass-1 deal map (O7: resolution to the latest
#   open deal per ticker is engine work).
# - mode_unclear: an announcement whose mode line matches none of
#   «С текущих» / «Отложка» / «Хэдж-шорт».
# - chart_price (009): a level's price was FILLED from chart-image
#   evidence — image, not text; the level keeps ``on_chart=True`` (it
#   IS chart-nominated), the price rides the level's own field.
# - chart_alignment_by_price_order (009): n == m > 1 levels of a role
#   were paired to the chart candidates by ascending price on both
#   sides — the ordering assumption, made explicit (no corpus case).
# - chart_ambiguous_candidates (009): the role's levels could not be
#   matched one-to-one to the candidates — the payload after ": "
#   lists the candidate prices verbatim; NEVER a pick.
# - no_chart_candidate (009): a nominated role found no candidate line
#   of its color on the message's image.
# - chart_price_unreadable (009): the matched candidate's price text
#   was unreadable — the payload after ": " is the provider's per-line
#   note verbatim (the flag rides bare when the provider stated none).
# - size_source (O18, 018): provenance of a size the message did NOT
#   state — ``size_source: default`` names the 1-СП default injection
#   (O12's default made a general rule): the default is an injection
#   with an explicit source, never a guess; a stated size never
#   carries it.
# - chart_zone_split (O18, 018): the zone family's equal split —
#   ``chart_zone_split: <per>+<per>`` rides a fact whose zone levels
#   were expanded to the chart's cyan-line count (the chart arbitrates
#   the zone count, m > n); the payload after ": " joins the per-zone
#   value of the STATED total (int-if-integral, else decimal) with
#   "+". The fact's ``size_sp`` stays the stated TOTAL — the split is
#   per-zone structure, never a new size field.
LEVEL_ON_CHART: Final = "level_on_chart"
CHART_AUTHORITATIVE: Final = "chart_authoritative"
TIME_INTERPOLATED: Final = "time_interpolated"
AMBIGUOUS_TICKER: Final = "ambiguous_ticker"
NEGATION_SCOPE_UNCLEAR: Final = "negation_scope_unclear"
BULK_TARGET_UNCLEAR: Final = "bulk_target_unclear"
MODE_UNCLEAR: Final = "mode_unclear"
CHART_PRICE: Final = "chart_price"
CHART_ALIGNMENT_BY_PRICE_ORDER: Final = "chart_alignment_by_price_order"
CHART_AMBIGUOUS_CANDIDATES: Final = "chart_ambiguous_candidates"
NO_CHART_CANDIDATE: Final = "no_chart_candidate"
CHART_PRICE_UNREADABLE: Final = "chart_price_unreadable"
SIZE_SOURCE: Final = "size_source"
CHART_ZONE_SPLIT: Final = "chart_zone_split"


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
        time: Message timestamp: the exact head time, or the interpolated
            time of a joined continuation (O6, flagged ``time_interpolated``);
            ``None`` only for a continuation before any block head.
        continuation: The message is a joined continuation (its block
            carried no date; the time may be interpolated).
        deal_id: ``{TICKER}_{l|s}_{N}`` from a hashtag or inherited from the
            reply chain; lower-case, the deal's join key.
        deal_by_reply_only: The deal was resolved via the reply target —
            the message itself carries no hashtag.
        ticker: Ticker as written at its source (announcement headers keep
            their case, e.g. ``ZEN``; deal tags are lower-case, e.g. ``btc``).
        side: From the ``_l_``/``_s_`` suffix or «Хэдж-шорт».
        timeframe: ``4H`` / ``1D`` / ``24H`` … as written.
        kind: The action kind; a message stacks several facts (spec 003).
        mode: ``current`` / ``pending`` / ``hedge_short`` (announcements);
            O17: an ENTRY_CHANGE whose place half is an отложка carries
            ``pending`` — the announcement-mode vocabulary reused; a
            market-companion resend keeps ``None`` (the resend path
            never derives ``market``).
        levels: Order levels of the action; empty when the action has none.
            Text-decimal prices carry ``chart_authoritative`` (O8).
        share: Fraction of the position, only when the text states it
            (треть → 1/3; «выставил 2 равных тейка» → 1/2 per level per
            O3); never inferred from defaults.
        share_verbatim: The share token as written («треть», «2/3», «75%»).
        share_scope: O2 semantics of the share (005): ``None`` exactly
            when ``share`` is ``None``; otherwise ``"original"`` (a plain
            fraction of the original allocation), ``"of_remainder"``
            («половину остатка» — a fraction OF what remains) or
            ``"all_remainder"`` («оставшуюся 1/3», «последнюю треть»,
            «вторую половину» — the fraction names the remaining amount
            itself). O13a (006) adds ``"of_rung"``: a SPLIT share
            («разделил тейк пополам») — the fraction applies to the split
            take's OWN share, not to the position. The scope lives in
            the line, not in the structured verbatim, so it is a profile
            decision (the engine must not read evidence).
        size_sp: Position size from «на N СП» (or 1 for «на всю малину»);
            fractional sizes stay ``None`` (evidence keeps the verbatim).
            004: ``SIZE_REPORT`` facts carry the deal size the text states
            («В сделке 2 СП») — the denominator the engine's share math
            needs, not a size directive.
        size_semantics: O14 (014): what a SIZE fact's stated size MEANS —
            ``"increment"`` (an add-on purchase line: «доберу еще на
            3 СП» — the position GROWS by N), ``"set_to"`` (the
            добор-volume target form «объем добора до N СП») or ``None``
            (every other SIZE fact: O12 reductions, all SIZE_REPORT
            statements). Profile→engine data only: never serialized,
            never an event field.
        negated: The stated action is explicitly not applied: keep-list
            bulk facts («кроме:») and the stop-stays fact of «Без БУ».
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
    share_scope: str | None = None
    size_semantics: str | None = None
