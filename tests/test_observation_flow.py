"""The window read over the intake port: context first, then the window, once each, no look-ahead."""

from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime, timedelta

import pytest

from analyst.app.flow import observation_window
from analyst.domain.channel import SourceObservation
from analyst.ports import SourceObservationProtocol

T0 = datetime(2026, 4, 16, 0, 0, tzinfo=UTC)


def at(minutes: int, message_id: int) -> SourceObservation:
    moment = T0 + timedelta(minutes=minutes)
    return SourceObservation(source="telegram", id=message_id, sent_at=moment, observed_at=moment)


class CountingSource:
    """A source that records how far the flow pulled it: a look-ahead would show as an over-pull."""

    def __init__(self, observations: list[SourceObservation]) -> None:
        self._observations = observations
        self.pulled = 0

    def observations(self) -> Iterator[SourceObservation]:
        for observation in self._observations:
            self.pulled += 1
            yield observation


def test_a_later_source_satisfies_the_same_port() -> None:
    source: SourceObservationProtocol = CountingSource([])
    assert callable(source.observations)


def test_window_read_supplies_every_earlier_observation_flagged_then_the_window_in_order() -> None:
    stream = [at(0, 1), at(30, 2), at(60, 3), at(90, 4), at(120, 5), at(150, 6)]
    since, until = T0 + timedelta(minutes=60), T0 + timedelta(minutes=120)
    window = list(observation_window(CountingSource(stream), since, until))
    assert [observation.id for observation in window] == [1, 2, 3, 4]
    assert [observation.context_only for observation in window] == [True, True, False, False]
    assert all(observation.source == "telegram" for observation in window)
    assert [observation.id for observation in stream if observation.context_only] == []  # the source's objects are untouched


def test_window_bounds_are_half_open() -> None:
    stream = [at(59, 1), at(60, 2), at(119, 3), at(120, 4)]
    window = list(observation_window(CountingSource(stream), T0 + timedelta(minutes=60), T0 + timedelta(minutes=120)))
    assert [observation.id for observation in window] == [1, 2, 3]
    assert [observation.context_only for observation in window] == [True, False, False]


def test_no_context_leaves_only_the_window() -> None:
    stream = [at(0, 1), at(90, 2)]
    window = list(observation_window(CountingSource(stream), T0 + timedelta(minutes=60), T0 + timedelta(minutes=120), context=False))
    assert [observation.id for observation in window] == [2]


def test_the_read_stops_at_the_first_observation_after_the_window() -> None:
    stream = [at(0, 1), at(90, 2), at(130, 3), at(200, 4)]
    source = CountingSource(stream)
    assert [o.id for o in observation_window(source, T0 + timedelta(minutes=60), T0 + timedelta(minutes=120))] == [1, 2]
    assert source.pulled == 3  # the observation that ended the window was looked at, nothing after it


def test_an_edit_observed_in_the_window_belongs_to_the_window_not_the_context() -> None:
    original = at(0, 1)
    edit = original.model_copy(update={"kind": "edit", "observed_at": T0 + timedelta(minutes=90), "edited": True, "edited_at": T0 + timedelta(minutes=90)})
    window = list(observation_window(CountingSource([original, edit]), T0 + timedelta(minutes=60), T0 + timedelta(minutes=120)))
    assert [(o.id, o.kind, o.context_only) for o in window] == [(1, "message", True), (1, "edit", False)]


def test_an_empty_or_unreached_window_yields_nothing() -> None:
    stream = [at(0, 1)]
    assert list(observation_window(CountingSource(stream), T0 + timedelta(minutes=60), T0 + timedelta(minutes=120), context=False)) == []
    assert list(observation_window(CountingSource([]), T0 + timedelta(minutes=60), T0 + timedelta(minutes=120))) == []


def test_window_bounds_must_be_aware_and_ordered() -> None:
    source = CountingSource([])
    with pytest.raises(ValueError, match="aware"):
        list(observation_window(source, datetime(2026, 4, 17), datetime(2026, 4, 18, tzinfo=UTC)))
    with pytest.raises(ValueError, match="since must be before until"):
        list(observation_window(source, T0, T0))
