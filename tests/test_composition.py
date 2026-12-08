import json
import os
from collections.abc import Iterable, Iterator
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from analyst.adapters.output import serialize
from analyst.adapters.telegram import SavedExportReader
from analyst.app import (
    TRADERS_TEAM_IDENTITY,
    ObservationFlow,
    UnknownSourceIdentityError,
    compose,
    default_registry,
    run_export,
)
from analyst.config import AnalystSettings
from analyst.domain.channel import (
    Content,
    DealEngine,
    MessageObservation,
    Observation,
    Photo,
)
from analyst.domain.signals import ChartEvidence
from analyst.profiles.traders_team import TradersTeamProfile

SAMPLE = (
    Path(__file__).parents[1] / "reference/telegram-signals/ChatExport_2026-11-02_sample"
)
TIME = datetime(2026, 1, 5, 20, 21, 32, tzinfo=timezone(timedelta(hours=6)))


@pytest.fixture(autouse=True)
def clear_settings_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in tuple(os.environ):
        if name.upper() in {"ANALYST_SOURCE_MODE", "ANALYST_CHANNEL_ID"}:
            monkeypatch.delenv(name)


class FailingReader:
    def read(self, photo: Photo) -> ChartEvidence | None:
        raise AssertionError("no message carries a photo")


class FailingSource:
    def observations(self) -> Iterable[Observation]:
        raise AssertionError("the source must not be read")


class StubSource:
    def __init__(self, observations: tuple[Observation, ...]) -> None:
        self._observations = observations

    def observations(self) -> Iterable[Observation]:
        return self._observations


def observe(
    message_id: int, text: str, source: str = TRADERS_TEAM_IDENTITY
) -> MessageObservation:
    return MessageObservation(
        source=source,
        message_id=message_id,
        time=TIME,
        content=Content(text=text, media=None),
        reply_to=None,
    )


def three_messages(source: str = TRADERS_TEAM_IDENTITY) -> StubSource:
    return StubSource(
        (
            observe(10, "📌 1000PEPE / USDT - 1D\n\nОтложка\n\n#1000pepe_l_25", source),
            observe(20, "среднесрочные", source),
            observe(30, "📌 VET / USDT - 4H\n\nОтложка\n\n#vet_l_5", source),
        )
    )


def test_lines_follow_the_flow_in_source_order() -> None:
    source = three_messages()
    lines = list(compose(source, TRADERS_TEAM_IDENTITY, FailingReader(), default_registry()))
    expected = [
        serialize(entry)
        for entry in ObservationFlow(TradersTeamProfile(), FailingReader(), DealEngine()).run(
            source
        )
    ]
    assert lines == expected
    parsed = [json.loads(line) for line in lines]
    assert [entry["message_id"] for entry in parsed] == [10, 20, 30]
    assert parsed[0]["type"] == "result"
    assert parsed[1]["type"] == "outcome"
    assert parsed[1]["kind"] == "not processed"
    assert parsed[2]["type"] == "result"


def test_one_profile_serves_two_identities() -> None:
    profile = TradersTeamProfile()
    registry = {"a": profile, "b": profile}
    for identity in ("a", "b"):
        lines = list(compose(three_messages(), identity, FailingReader(), registry))
        assert len(lines) == 3


def test_unregistered_identity_fails_before_the_first_line() -> None:
    with pytest.raises(UnknownSourceIdentityError, match="unknown") as error:
        compose(FailingSource(), "unknown", FailingReader(), default_registry())
    assert error.value.identity == "unknown"


def test_run_export_finds_the_first_profile_under_a_configured_channel() -> None:
    lines = run_export(SAMPLE, AnalystSettings(channel_id=12345))
    assert isinstance(lines, Iterator)


def test_default_registry_without_a_channel_id_holds_the_export_title_only() -> None:
    assert set(default_registry()) == {TRADERS_TEAM_IDENTITY}


def test_default_registry_adds_the_channel_id_for_the_same_profile() -> None:
    registry = default_registry(12345)
    assert set(registry) == {TRADERS_TEAM_IDENTITY, "12345"}
    assert registry["12345"] is registry[TRADERS_TEAM_IDENTITY]


def test_configured_channel_id_yields_the_same_lines_as_the_profile_flow() -> None:
    source = three_messages("12345")
    lines = list(compose(source, "12345", FailingReader(), default_registry(12345)))
    expected = [
        serialize(entry)
        for entry in ObservationFlow(TradersTeamProfile(), FailingReader(), DealEngine()).run(
            source
        )
    ]
    assert lines == expected
    assert len(lines) == 3


def test_run_export_rejects_telegram_mode() -> None:
    with pytest.raises(ValueError, match="ANALYST_SOURCE_MODE") as error:
        run_export(SAMPLE, AnalystSettings(source_mode="telegram", channel_id=12345))
    assert not isinstance(error.value, UnknownSourceIdentityError)


@pytest.mark.slow
def test_run_export_prints_the_first_observation_first() -> None:
    first = next(iter(SavedExportReader(SAMPLE).observations()))
    parsed = json.loads(next(run_export(SAMPLE)))
    assert isinstance(parsed, dict)
    assert parsed["message_id"] == first.message_id
