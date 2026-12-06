import os
from pathlib import Path

import pytest

from analyst.adapters.telegram import ExportObservationSource
from analyst.app import select_source
from analyst.config import AnalystSettings
from analyst.domain.channel import SourceObservation
from analyst.ports import SourceObservationProtocol, SourceUnavailableError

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
