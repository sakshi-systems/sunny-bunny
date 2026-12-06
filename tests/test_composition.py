import os
from pathlib import Path

import pytest

from analyst.adapters.telegram import ExportObservationSource
from analyst.adapters.telegram.profile import TelegramTextProfile
from analyst.app import select_profile, select_source
from analyst.config import AnalystSettings
from analyst.domain.channel import DealEngine, SourceObservation
from analyst.domain.signals import CorrectionResult, Result
from analyst.ports import (
    ChannelProfileProtocol,
    MessageWindow,
    SourceObservationProtocol,
    SourceUnavailableError,
)
from tests.engine_support import dicts

FIXTURE_EXPORT = Path(__file__).parent / "fixtures" / "telegram_export"


@pytest.fixture(autouse=True)
def clear_settings_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in tuple(os.environ):
        if name.upper() in {"ANALYST_SOURCE_MODE", "ANALYST_CHANNEL_ID"}:
            monkeypatch.delenv(name)


def test_export_mode_selects_the_saved_export_reader() -> None:
    source = select_source(AnalystSettings(), export_dir=FIXTURE_EXPORT)

    assert isinstance(source, ExportObservationSource)
    assert isinstance(source, SourceObservationProtocol)
    assert source.export_dir == FIXTURE_EXPORT


def test_telegram_mode_is_rejected_until_the_live_adapter_exists(tmp_path: Path) -> None:
    settings = AnalystSettings(source_mode="telegram", channel_id=-100123)

    with pytest.raises(SourceUnavailableError, match="source_mode 'telegram' is not available yet"):
        select_source(settings, export_dir=tmp_path)


def test_export_mode_requires_the_export_directory() -> None:
    with pytest.raises(ValueError, match="export_dir is required"):
        select_source(AnalystSettings())


def test_the_port_yields_the_same_observations_as_the_reader() -> None:
    through_the_port: list[SourceObservation] = list(select_source(AnalystSettings(), export_dir=FIXTURE_EXPORT).observe())
    from_the_reader = list(ExportObservationSource(FIXTURE_EXPORT).observe())

    assert through_the_port == from_the_reader
    assert len(from_the_reader) == 13


def test_select_profile_returns_the_first_channels_text_profile() -> None:
    profile = select_profile(AnalystSettings(channel_id=-100123))

    assert isinstance(profile, TelegramTextProfile)
    assert isinstance(profile, ChannelProfileProtocol)
    # one profile per call, each with recall of its own run
    assert select_profile(AnalystSettings()) is not profile


def test_source_profile_and_engine_compose_in_a_few_lines() -> None:
    settings = AnalystSettings()
    profile = select_profile(settings)
    engine = DealEngine()
    source = select_source(settings, export_dir=FIXTURE_EXPORT)
    window = MessageWindow(frozenset(observation.message_id for observation in source.observe()))

    results: list[Result] = []
    for observation in select_source(settings, export_dir=FIXTURE_EXPORT).observe():
        results.extend(engine.apply(profile.interpret(observation, window)))

    # the fixture export's thirteen messages through source → profile → engine
    assert [result.kind for result in results] == [
        "entry",
        "entry_resend",
        "exit",
        "take_change",
        "stop_change",
        "correction",
        "entry",
        "no_signal",
        "no_signal",
        "no_signal",
        "no_signal",
        "entry_resend",
        "exit",
        "exit",
        "no_signal",
    ]
    first = dicts(results)[0]
    assert first["deal"] == "1000pepe_l_25" and first["execution"] == "limit" and first["flags"] == ["U-LEVEL-ON-CHART"]
    correction = next(result for result in results if isinstance(result, CorrectionResult))
    assert correction.amends == 8702 and correction.stop is not None and correction.stop.price == "86230"
