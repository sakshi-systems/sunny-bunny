from collections.abc import Iterator
from typing import Literal, assert_never

from analyst.domain.channel import (
    DealEngine,
    DeleteObservation,
    EditObservation,
    MessageObservation,
    MissedMessage,
    Observation,
    Photo,
)
from analyst.domain.signals import Outcome, Result
from analyst.ports import (
    ChannelProfileProtocol,
    ChartEvidenceProtocol,
    SourceObservationProtocol,
)


class ObservationFlow:
    def __init__(
        self,
        profile: ChannelProfileProtocol,
        charts: ChartEvidenceProtocol,
        engine: DealEngine,
    ) -> None:
        self._profile = profile
        self._charts = charts
        self._engine = engine

    def step(self, observation: Observation) -> tuple[Result | Outcome, ...]:
        match observation:
            case MessageObservation():
                media = observation.content.media
                evidence = self._charts.read(media) if isinstance(media, Photo) else None
                got = self._profile.interpret(observation, evidence)
                if isinstance(got, Outcome):
                    return (got,)
                if isinstance(got, MissedMessage):
                    return (self._engine.step_missed(got),)
                return self._engine.step(got)
            case EditObservation():
                return (self._engine.step_revised(self._revision(observation, "edit")),)
            case DeleteObservation():
                return (self._engine.step_revised(self._revision(observation, "delete")),)
            case _:
                assert_never(observation)

    def _revision(
        self,
        observation: EditObservation | DeleteObservation,
        reason: Literal["edit", "delete"],
    ) -> Outcome:
        return Outcome(
            kind="not processed",
            reason=reason,
            source=observation.source,
            message_id=observation.message_id,
            time=observation.time,
        )

    def run(self, source: SourceObservationProtocol) -> Iterator[Result | Outcome]:
        for observation in source.observations():
            yield from self.step(observation)
