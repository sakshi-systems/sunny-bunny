"""Helpers of the Mozart profile tests: synthetic observations, corpus messages by id, a ledger context.

The corpus is test input only: it is read here, never by the profile (architecture; task conventions).
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from fractions import Fraction
from pathlib import Path

from analyst.adapters.telegram.export import ExportReader
from analyst.domain.channel import Fact, SourceObservation
from analyst.domain.signals.vocabulary import DealStatus
from analyst.ports import InterpretationContext, LedgerDeal
from analyst.profiles.mozart import MozartProfile

ROOT = Path(__file__).resolve().parents[1]
EXPORT = ROOT / "reference" / "telegram-signals" / "ChatExport_2026-11-02_sample"
T0 = datetime(2026, 1, 5, 14, 21, 32, tzinfo=UTC)
PROFILE = MozartProfile()
EMPTY = InterpretationContext.empty()


def message(text: str, *, message_id: int = 1, reply_to: int | None = None, minutes: int = 0, voice: bool = False, source: str = "export") -> SourceObservation:
    """A synthetic observation of ``text`` at ``T0 + minutes``."""
    from analyst.domain.channel import MediaReference

    moment = T0 + timedelta(minutes=minutes)
    return SourceObservation(
        source=source,  # type: ignore[arg-type]
        id=message_id,
        sent_at=moment,
        observed_at=moment,
        reply_to=reply_to,
        text=text,
        media=(MediaReference(kind="voice"),) if voice else (),
    )


def tombstone(message_id: int, *, minutes: int = 0, source: str = "export") -> SourceObservation:
    moment = T0 + timedelta(minutes=minutes)
    return SourceObservation(source=source, kind="delete", id=message_id, sent_at=moment, observed_at=moment)  # type: ignore[arg-type]


_corpus: dict[int, SourceObservation] | None = None


def corpus() -> Mapping[int, SourceObservation]:
    """The canonical export's observations by message id (read once per process)."""
    global _corpus
    if _corpus is None:
        assert EXPORT.is_dir(), f"the canonical export is missing at {EXPORT}"
        _corpus = {observation.id: observation for observation in ExportReader(EXPORT).observations()}
    return _corpus


def corpus_message(message_id: int) -> SourceObservation:
    return corpus()[message_id]


def read(text_or_id: str | int | SourceObservation, context: InterpretationContext | None = None) -> tuple[Fact, ...]:
    """The profile's facts for a text, or for a corpus message by id."""
    observation = corpus_message(text_or_id) if isinstance(text_or_id, int) else text_or_id if isinstance(text_or_id, SourceObservation) else message(text_or_id)
    return PROFILE.interpret(observation, EMPTY if context is None else context)


def ledger(deals: Mapping[str, DealStatus | tuple[DealStatus, Sequence[int]]]) -> InterpretationContext:
    """A ledger context: ``{"btc_l_22": "closed", "btc_l_23": ("announced", [8742])}``."""
    return InterpretationContext(
        {
            tag: LedgerDeal(status=value, fed_by=()) if isinstance(value, str) else LedgerDeal(status=value[0], fed_by=tuple(value[1]))
            for tag, value in deals.items()
        }
    )


def kinds(facts: Sequence[Fact]) -> list[str]:
    return [fact.kind for fact in facts]


def one_of(facts: Sequence[Fact], kind: str) -> Fact:
    """The one fact of ``kind``; a test's own mistake if there is not exactly one."""
    matching = [fact for fact in facts if fact.kind == kind]
    assert len(matching) == 1, f"expected one {kind}, got {kinds(facts)}"
    return matching[0]


def unresolved(level_role: str, color: str | None) -> dict[str, object]:
    """An unresolved chart level of ``role`` and ``color`` (O8, UNC-1)."""
    return {"role": level_role, "price": None, "share": None, "origin": "chart", "color": color, "status": "active"}


def level_dict(level: object) -> dict[str, object]:
    from analyst.domain.channel import Level

    assert isinstance(level, Level)
    return {"role": level.role, "price": level.price, "share": level.share, "origin": level.origin, "color": level.color, "status": level.status}


def sp(value: object) -> Fraction | None:
    if value is None:
        return None
    return value if isinstance(value, Fraction) else Fraction(Decimal(str(value)))


__all__ = ["EMPTY", "EXPORT", "PROFILE", "ROOT", "T0", "corpus", "corpus_message", "kinds", "ledger", "level_dict", "message", "one_of", "read", "sp", "tombstone", "unresolved"]
