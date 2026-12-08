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
    MissingRelaySettingsError,
    ObservationFlow,
    SourceModeMismatchError,
    UnknownSourceIdentityError,
    compose,
    default_registry,
    run,
)
from analyst.config import AnalystSettings, RelaySettings
from analyst.domain.channel import (
    Content,
    DealEngine,
    DeleteObservation,
    EditObservation,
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
        if name.upper().startswith("ANALYST_TELEGRAM_") or name.upper() in {
            "ANALYST_SOURCE_MODE",
            "ANALYST_CHANNEL_ID",
        }:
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


def test_run_finds_the_first_profile_under_a_configured_channel() -> None:
    lines = run(SAMPLE, AnalystSettings(channel_id=12345))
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


def test_run_refuses_a_path_in_telegram_mode() -> None:
    with pytest.raises(SourceModeMismatchError, match="ANALYST_SOURCE_MODE"):
        run(SAMPLE, AnalystSettings(source_mode="telegram", channel_id=12345))


def test_run_refuses_no_path_in_export_mode() -> None:
    with pytest.raises(SourceModeMismatchError, match="ANALYST_SOURCE_MODE"):
        run(None, AnalystSettings())


class StubChartReader:
    def __init__(self, root: Path) -> None:
        self.root = root

    def read(self, photo: Photo) -> ChartEvidence | None:
        raise AssertionError("no message carries a photo")


def test_telegram_mode_runs_the_relay_through_the_flow(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    text = "📌 VET / USDT - 4H\n\nОтложка\n\n#vet_l_5"
    recorded: list[tuple[object, ...]] = []

    class FakeRelay:
        def __init__(self, *arguments: object) -> None:
            recorded.append(arguments)

        def observations(self) -> Iterator[Observation]:
            yield MessageObservation(
                source="-100123",
                message_id=30,
                time=TIME,
                content=Content(text=text, media=None),
                reply_to=None,
            )
            yield EditObservation(
                source="-100123",
                message_id=30,
                time=TIME,
                content=Content(text=text, media=None),
            )
            yield DeleteObservation(source="-100123", message_id=30, time=TIME)

    monkeypatch.setattr("analyst.adapters.telegram.relay.TelegramRelay", FakeRelay)
    monkeypatch.setattr("analyst.app.composition.RapidOcrChartReader", StubChartReader)

    lines = run(
        None,
        AnalystSettings(source_mode="telegram", channel_id=-100123),
        RelaySettings(
            api_id=1,
            api_hash="h",
            session=tmp_path / "s",
            media_root=tmp_path / "m",
        ),
    )
    parsed = [json.loads(line) for line in lines]

    assert recorded == [(1, "h", tmp_path / "s", tmp_path / "m", -100123)]
    result, edit, delete = parsed
    assert result["type"] == "result" and result["deal"] == "vet_l_5"
    assert edit["type"] == "outcome" and edit["reason_category"] == "edit"
    assert edit["deals"] == [result["deal"]]
    assert delete["type"] == "outcome" and delete["reason_category"] == "delete"
    assert delete["deals"] == [result["deal"]]


def test_missing_relay_variable_is_named(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ANALYST_TELEGRAM_API_ID", "1")
    monkeypatch.setenv("ANALYST_TELEGRAM_SESSION", "s")
    monkeypatch.setenv("ANALYST_TELEGRAM_MEDIA_ROOT", "m")

    with pytest.raises(MissingRelaySettingsError) as error:
        run(None, AnalystSettings(source_mode="telegram", channel_id=-100123))

    assert "ANALYST_TELEGRAM_API_HASH" in str(error.value)
    assert error.value.variables == ("ANALYST_TELEGRAM_API_HASH",)


def test_invalid_relay_api_id_is_named(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ANALYST_TELEGRAM_API_ID", "abc")
    monkeypatch.setenv("ANALYST_TELEGRAM_API_HASH", "h")
    monkeypatch.setenv("ANALYST_TELEGRAM_SESSION", "s")
    monkeypatch.setenv("ANALYST_TELEGRAM_MEDIA_ROOT", "m")

    with pytest.raises(MissingRelaySettingsError) as error:
        run(None, AnalystSettings(source_mode="telegram", channel_id=-100123))

    assert "ANALYST_TELEGRAM_API_ID" in str(error.value)
    assert error.value.variables == ("ANALYST_TELEGRAM_API_ID",)


@pytest.mark.slow
def test_run_prints_the_first_observation_first() -> None:
    first = next(iter(SavedExportReader(SAMPLE).observations()))
    parsed = json.loads(next(run(SAMPLE)))
    assert isinstance(parsed, dict)
    assert parsed["message_id"] == first.message_id
