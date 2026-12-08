from typing import Literal

from analyst.domain.channel import AbsentMedia, Fact, MessageObservation, MissedMessage
from analyst.domain.signals import ChartEvidence, Outcome, ReasonCategory

from .reading import accounted, read, references
from .rows.outcomes import OUTCOME_ROWS


class TradersTeamProfile:
    def interpret(
        self, observation: MessageObservation, evidence: ChartEvidence | None = None
    ) -> tuple[Fact, ...] | Outcome | MissedMessage:
        text = observation.content.text
        if text is None:
            media = observation.content.media
            if isinstance(media, AbsentMedia) and media.kind == "voice message":
                return _outcome(observation, "no signal", "voice message")
            return _not_processed(observation)
        facts = read(observation, evidence)
        if facts:
            if accounted(observation):
                return facts
            return _not_processed(observation)
        lines = text.splitlines()
        for row in OUTCOME_ROWS:
            assert row.reason is not None  # Row guarantees it on an outcome row
            for line in lines:
                if row.pattern.search(line) is not None:
                    return _outcome(observation, "no signal", row.reason)
        return _not_processed(observation)


def _not_processed(observation: MessageObservation) -> Outcome | MissedMessage:
    """A message outside the vocabulary, with the references it names when it names any."""
    outcome = _outcome(observation, "not processed", "outside the vocabulary")
    named = references(observation)
    return MissedMessage(outcome, named) if named else outcome


def _outcome(
    observation: MessageObservation,
    kind: Literal["no signal", "not processed"],
    reason: ReasonCategory,
) -> Outcome:
    return Outcome(
        kind=kind,
        reason=reason,
        source=observation.source,
        message_id=observation.message_id,
        time=observation.time,
    )
