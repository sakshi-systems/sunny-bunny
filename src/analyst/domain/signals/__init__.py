"""Domain signals: the emission surface result form + projection (007)."""

from __future__ import annotations

from analyst.domain.signals.projection import project
from analyst.domain.signals.result import (
    EventKind,
    MessageResult,
    NoSignal,
    SignalEvent,
)

__all__ = [
    "EventKind",
    "MessageResult",
    "NoSignal",
    "SignalEvent",
    "project",
]
