"""Domain result form of the emission surface (spec 007, Part A).

The broker-shaped output contract of roadmap Phase 3: every observed
message becomes either a list of events or an explicit no-signal —
never both, never neither (the silent-result check). ``SignalEvent``
starts from the wire shapes of ``signal_contract.proto`` (field NAMES,
no transport claim) and extends where the channel needs more than the
wire can narrow (CONTRACTS §6/§8): shares, scopes, sizes, stop kinds,
levels and notes stay local extensions.

Nothing here computes anything: the projection (``projection.py``)
fills these records; a value the channel never stated stays ``None``
and rides a note instead — never invented, never defaulted.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum

from analyst.domain.channel.facts import Level, Side


class EventKind(StrEnum):
    """The event kinds of the Part A source→kind table (+ O17's cancel)."""

    ENTRY = "entry"  # DEAL_ANNOUNCED mode=current / hedge_short
    DEFERRED_ENTRY = "deferred_entry"  # DEAL_ANNOUNCED mode=pending (отложка)
    ENTRY_RESEND = "entry_resend"  # ENTRY_CHANGE — stateless re-send (§3)
    ENTRY_CANCEL = "entry_cancel"  # ENTRY_CANCEL — pending cancel-only (O17)
    EXIT = "exit"  # EXIT_PARTIAL/EXIT_FINAL + bulk-resolved closures
    STOP_OUT = "stop_out"  # STOP_OUT (broker-side execution report)
    TAKE_LEVEL = "take_level"  # TP_CHANGE (incl. O13a splits)
    STOP_STATEMENT = "stop_statement"  # STOP_SET / BREAKEVEN_MOVE (non-negated)
    SIZE = "size"  # SIZE_OVERRIDE / SIZE_REPORT
    CORRECTION = "correction"  # CORRECTION — local note only


class NoSignal(StrEnum):
    """Why a message yielded no events (the closed set, spec Part A).

    ``voice`` — no facts from a voice observation (O11).
    ``no_facts`` — text observation the profile yielded nothing for.
    ``commentary`` — only COMMENTARY facts.
    ``channel_meta`` — only CHANNEL_META facts.
    ``unprocessed`` — the standard dictionary could not parse it (O4).
    ``negated_only`` — only negated facts and no ledger-resolved closure
    at that message (empty in this corpus: the two all-negated keep-list
    messages emit events via their ledger closures; the member exists
    for other corpora).
    """

    VOICE = "voice"
    NO_FACTS = "no_facts"
    COMMENTARY = "commentary"
    CHANNEL_META = "channel_meta"
    UNPROCESSED = "unprocessed"
    NEGATED_ONLY = "negated_only"


@dataclass(frozen=True)
class SignalEvent:
    """One broker-shaped event (wire names first, local extensions last).

    Attributes:
        message_id: The fact's message (provenance).
        created_at: Unix seconds from the fact time (CONTRACTS §4);
            ``None`` when the fact time is ``None`` — never invented.
        kind: The Part A kind of the source fact.
        strategy_source_id: The deal_id join key (CONTRACTS §8);
            ``None`` for untargeted action facts — marked with a note.
        direction: Deal side; ``None`` when unbound.
        signal_price: The entry/limit level price as stated; ``None``
            when the level lives on the chart image (noted).
        execution_type: ``"market"`` | ``"limit"`` | the triggered pair
            the pinned gRPC face cannot carry | ``None`` when the fact
            contract does not state it.
        stop_price: The stop level price; ``None`` when on the chart.
        stop_percent: Stop distance — never stated by this channel,
            stays ``None``.
        percent: Share of what REMAINS the exit closes (CONTRACTS §3),
            per Part C; ``None`` when unknown — never defaulted.
        share: The channel's stated share (local; source verbatim
            semantics live in ``share_scope``).
        share_scope: ``"original"`` / ``"of_remainder"`` /
            ``"all_remainder"`` / ``"of_rung"`` (O2/O13a), local.
        size_sp: Position size in СП (local; source-relative — the wire
            gap the contract-readiness notes mark).
        stop_kind: СЛ / СТ / МДС / ЛС / БУ — kept distinct per
            CHANNEL-RULES, never folded into one "stop".
        levels: The fact's order levels, local extension.
        notes: Honesty carriers — the §3/§6/owner-reading-point markers
            the projection attaches.
    """

    message_id: int
    created_at: int | None
    kind: EventKind
    strategy_source_id: str | None = None
    direction: Side | None = None
    signal_price: float | None = None
    execution_type: str | None = None
    stop_price: float | None = None
    stop_percent: float | None = None
    percent: float | None = None
    share: float | None = None
    share_scope: str | None = None
    size_sp: int | None = None
    stop_kind: str | None = None
    levels: tuple[Level, ...] = ()
    notes: tuple[str, ...] = ()


@dataclass(frozen=True)
class MessageResult:
    """The result of one OBSERVATION: events XOR an explicit no-signal.

    Attributes:
        message_id: The observation's message id.
        time: The fact-side message time (interpolated continuations
            included, O6); the observation's own time when it yielded
            no facts; ``None`` allowed.
        events: The message's events in projection order (fact order,
            then ledger-resolved bulk closures sorted by deal_id).
        no_signal: The closed-set reason when there are no events.
    """

    message_id: int
    time: datetime | None
    events: tuple[SignalEvent, ...] = ()
    no_signal: str | None = None

    def __post_init__(self) -> None:
        """Hard one-of invariant: events or no_signal, never both."""
        has_events = bool(self.events)
        has_reason = self.no_signal is not None
        if has_events and has_reason:
            raise ValueError(
                f"MessageResult {self.message_id}: events and no_signal"
                " are mutually exclusive"
            )
        if not has_events and not has_reason:
            raise ValueError(
                f"MessageResult {self.message_id}: exactly one of"
                " events / no_signal must be set"
            )
