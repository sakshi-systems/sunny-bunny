"""Typed profile port: the channel interpretation boundary every profile adapter implements.

A channel profile owns one channel's source grammar: which words mean an entry, a cancel or an
exit, which hashtag is which deal, and which price is approximate. It hands the common
engine facts of the interpreted-fact contract and never decides deal meaning. Another channel
supplies another profile; the engine holds no channel branch.

Chart evidence enters the same way for every profile: the composition reads the observation's
photo through the extraction port and hands the profile the :class:`ChartReading` beside the
observation, after asking the profile what the message's text says about its chart
(:class:`ChartHint`). The profile turns levels into facts; a reading never becomes a fact by
itself.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol, runtime_checkable

from analyst.domain.channel.facts import Fact
from analyst.domain.channel.observations import SourceObservation
from analyst.domain.signals.chart import ChartReading
from analyst.ports.extraction import ChartHint

__all__ = ["ChannelProfileProtocol", "MessageWindow", "ProfileContext"]


@runtime_checkable
class ProfileContext(Protocol):
    """What a profile cannot know from one message alone.

    ``has_message`` says whether a message id exists in the observed window, so that a reply
    to a message outside it is marked unresolved rather than guessed at. Nothing here decides
    deal meaning: that is the engine's, and the grammar's.
    """

    def has_message(self, message_id: int) -> bool: ...


@dataclass(frozen=True, slots=True)
class MessageWindow:
    """A :class:`ProfileContext` over the message ids of the observed window."""

    message_ids: frozenset[int]
    def has_message(self, message_id: int) -> bool:
        return message_id in self.message_ids


@runtime_checkable
class ChannelProfileProtocol(Protocol):
    """Interprets one observation into zero or more facts of the contract's vocabulary.

    ``interpret`` is called once per observation in source order; a profile may keep
    run-scoped recall of what it has read (which tags a message spoke about, which tags it
    announced) but never of a deal's state. Facts carry the observation's identity, original
    time, reply target and media reference so a result always traces to its message. The
    protocol is structural, so the concrete profile satisfies it without composition importing
    it for the type's sake.

    ``chart`` is the reading of the observation's photo, or ``None`` when the message has no
    photo or no reader ran: the profile then leaves chart-sourced prices ``None`` with their
    flags, exactly as a text-only read does. ``chart_hint`` is what the message's text says
    about its chart, asked before the photo is read.
    """

    def interpret(self, observation: SourceObservation, context: ProfileContext, chart: ChartReading | None = None) -> Sequence[Fact]: ...
    def chart_hint(self, observation: SourceObservation) -> ChartHint: ...
