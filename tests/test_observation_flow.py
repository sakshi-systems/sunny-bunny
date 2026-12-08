from collections.abc import Callable, Iterable
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Literal

import pytest

from analyst.app import ObservationFlow
from analyst.domain.channel import (
    AbsentMedia,
    Content,
    DealEngine,
    DeleteObservation,
    EditObservation,
    Fact,
    MessageObservation,
    MissedMessage,
    Observation,
    Photo,
    Poll,
    TagReference,
)
from analyst.domain.signals import (
    ChartEvidence,
    Level,
    Outcome,
    Result,
)

TIME = datetime(2026, 1, 5, 20, 21, 32, tzinfo=timezone(timedelta(hours=6)))
TAG = "1000pepe_l_25"
Call = tuple[object, ...]
Returned = tuple[Fact, ...] | Outcome | MissedMessage


class RecordingReader:
    def __init__(self, calls: list[Call], evidence: ChartEvidence | None) -> None:
        self._calls = calls
        self._evidence = evidence

    def read(self, photo: Photo) -> ChartEvidence | None:
        self._calls.append(("read", photo))
        return self._evidence


class RecordingProfile:
    def __init__(self, calls: list[Call], returned: Returned) -> None:
        self._calls = calls
        self._returned = returned

    def interpret(
        self, observation: MessageObservation, evidence: ChartEvidence | None = None
    ) -> Returned:
        self._calls.append(("interpret", observation, evidence))
        return self._returned


class StubSource:
    def __init__(self, observations: tuple[Observation, ...]) -> None:
        self._observations = observations

    def observations(self) -> Iterable[Observation]:
        return self._observations


def observe(
    media: Photo | AbsentMedia | Poll | None, message_id: int = 1
) -> MessageObservation:
    return MessageObservation(
        source="channel",
        message_id=message_id,
        time=TIME,
        content=Content(text="text", media=media),
        reply_to=None,
    )


def outcome(message_id: int = 7) -> Outcome:
    return Outcome(
        kind="no signal",
        reason="commentary",
        source="channel",
        message_id=message_id,
        time=TIME,
    )


def missed(tag: str = TAG, message_id: int = 8) -> MissedMessage:
    return MissedMessage(
        Outcome(
            kind="not processed",
            reason="outside the vocabulary",
            source="channel",
            message_id=message_id,
            time=TIME,
        ),
        (TagReference(tag, "1000PEPE", "long"),),
    )


def entry(message_id: int = 5, tag: str = TAG) -> Fact:
    return Fact(
        reference=TagReference(tag, "1000PEPE", "long"),
        action_class="market entry",
        source="channel",
        message_id=message_id,
        time=TIME,
        levels=(Level("entry", Decimal("100"), None, None),),
        size=None,
        execution_kind="market",
        stop=None,
        timeframe="1D",
        gaps=(),
    )


def evidence() -> ChartEvidence:
    return ChartEvidence(())


def build(
    returned: Returned,
    chart: ChartEvidence | None = None,
    engine: DealEngine | None = None,
) -> tuple[ObservationFlow, list[Call]]:
    calls: list[Call] = []
    flow = ObservationFlow(
        RecordingProfile(calls, returned),
        RecordingReader(calls, chart),
        DealEngine() if engine is None else engine,
    )
    return flow, calls


@pytest.mark.parametrize(
    "returned",
    [(entry(),), outcome(), missed()],
    ids=["facts", "outcome", "missed message"],
)
def test_photo_message_reads_once_before_the_profile(returned: Returned) -> None:
    photo = Photo("photos/a.jpg")
    observation = observe(photo)
    flow, calls = build(returned)

    flow.step(observation)

    assert [call[0] for call in calls] == ["read", "interpret"]
    assert calls[0] == ("read", photo)


@pytest.mark.parametrize(
    "media",
    [None, AbsentMedia("video"), Poll("question", ("a", "b"))],
    ids=["no media", "absent media", "poll"],
)
def test_message_without_a_photo_never_reads(
    media: AbsentMedia | Poll | None,
) -> None:
    observation = observe(media)
    flow, calls = build(outcome())

    flow.step(observation)

    assert calls == [("interpret", observation, None)]


def test_reader_returning_none_hands_the_profile_no_evidence() -> None:
    observation = observe(Photo("photos/a.jpg"))
    flow, calls = build(outcome(), chart=None)

    flow.step(observation)

    assert calls[1] == ("interpret", observation, None)


def test_reader_evidence_reaches_the_profile_as_the_same_object() -> None:
    observation = observe(Photo("photos/a.jpg"))
    chart = evidence()
    flow, calls = build(outcome(), chart=chart)

    flow.step(observation)

    assert calls[1][2] is chart


def test_facts_yield_what_the_engine_yields() -> None:
    flow, _ = build((entry(),))

    got = flow.step(observe(None))

    (result,) = got
    assert isinstance(result, Result)
    assert result.deal == TAG
    assert result.action_class == "market entry"


def test_outcome_is_returned_as_it_is() -> None:
    returned = outcome()
    flow, _ = build(returned)

    got = flow.step(observe(None))

    assert got == (returned,)
    assert got[0] is returned


def test_missed_message_marks_the_deal_hole() -> None:
    engine = DealEngine()
    opening, _ = build((entry(),), engine=engine)
    opening.step(observe(None, message_id=5))
    flow, _ = build(missed(), engine=engine)

    (got,) = flow.step(observe(None, message_id=8))

    assert isinstance(got, Outcome)
    assert got.deals == (TAG,)
    deal = engine.ledger.get(TAG)
    assert deal is not None
    assert deal.hole is True


def test_run_yields_entries_in_source_order() -> None:
    engine = DealEngine()
    calls: list[Call] = []
    seen: list[int] = []
    returns: dict[int, Returned] = {
        1: (entry(message_id=5),),
        2: outcome(message_id=6),
        3: (entry(message_id=7, tag="1000pepe_l_26"),),
    }

    class Sequenced:
        def interpret(
            self, observation: MessageObservation, evidence: ChartEvidence | None = None
        ) -> Returned:
            seen.append(observation.message_id)
            return returns[observation.message_id]

    flow = ObservationFlow(Sequenced(), RecordingReader(calls, None), engine)
    source = StubSource((observe(None, 1), observe(None, 2), observe(None, 3)))

    got = list(flow.run(source))

    assert [entry_.message_id for entry_ in got] == [5, 6, 7]
    assert seen == [1, 2, 3]
    assert isinstance(got[0], Result)
    assert isinstance(got[1], Outcome)
    assert isinstance(got[2], Result)


def edit(message_id: int, content: Content | None = None) -> EditObservation:
    return EditObservation(
        source="channel",
        message_id=message_id,
        time=TIME,
        content=Content("new text", None) if content is None else content,
    )


def delete(message_id: int) -> DeleteObservation:
    return DeleteObservation(source="channel", message_id=message_id, time=TIME)


@pytest.mark.parametrize(
    ("observation", "reason"),
    [
        (edit(5), "edit"),
        (delete(5), "delete"),
        (edit(5, Content("new", Photo("photos/a.jpg"))), "edit"),
    ],
    ids=["edit", "delete", "edit with a photo"],
)
def test_revision_yields_one_not_processed_outcome_and_reads_nothing(
    observation: EditObservation | DeleteObservation,
    reason: Literal["edit", "delete"],
) -> None:
    flow, calls = build((entry(),))

    got = flow.step(observation)

    assert got == (
        Outcome(
            kind="not processed",
            reason=reason,
            source="channel",
            message_id=5,
            time=TIME,
        ),
    )
    assert calls == []


@pytest.mark.parametrize("revise", [edit, delete], ids=["edit", "delete"])
def test_revision_marks_the_deal_the_message_opened(
    revise: Callable[[int], EditObservation | DeleteObservation],
) -> None:
    engine = DealEngine()
    opening, _ = build((entry(message_id=5),), engine=engine)
    opening.step(observe(None, message_id=5))
    flow, _ = build((entry(),), engine=engine)

    (got,) = flow.step(revise(5))

    assert isinstance(got, Outcome)
    assert got.deals == (TAG,)
    deal = engine.ledger.get(TAG)
    assert deal is not None
    assert deal.hole is True


def test_run_yields_message_edit_and_delete_in_source_order() -> None:
    flow, _ = build((entry(message_id=5),))
    source = StubSource((observe(None, 1), edit(5), delete(5)))

    got = list(flow.run(source))

    assert isinstance(got[0], Result)
    assert isinstance(got[1], Outcome)
    assert isinstance(got[2], Outcome)
    assert [item.reason for item in got[1:] if isinstance(item, Outcome)] == [
        "edit",
        "delete",
    ]
    assert [item.message_id for item in got] == [5, 5, 5]
