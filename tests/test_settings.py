import os
from pathlib import Path

import pytest
from pydantic import ValidationError

from analyst.config import AnalystSettings

SETTINGS_ENVIRONMENT_NAMES = {"ANALYST_SOURCE_MODE", "ANALYST_CHANNEL_ID", "ANALYST_EXPORT_PATH", "ANALYST_CHARTS", "ANALYST_PROFILE"}


@pytest.fixture(autouse=True)
def clear_settings_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in tuple(os.environ):
        if name.upper() in SETTINGS_ENVIRONMENT_NAMES:
            monkeypatch.delenv(name)


def select_mode(monkeypatch: pytest.MonkeyPatch, source_mode: str) -> None:
    monkeypatch.setenv("ANALYST_SOURCE_MODE", source_mode)
    if source_mode == "telegram":
        monkeypatch.setenv("ANALYST_CHANNEL_ID", "-100123")


@pytest.mark.parametrize(
    ("source_mode", "channel_value", "expected_mode", "expected_channel"),
    [
        (None, None, "export", None),
        ("export", None, "export", None),
        ("export", "-100123", "export", -100123),
        ("telegram", "123", "telegram", 123),
        ("telegram", "+123", "telegram", 123),
        ("telegram", "-100123", "telegram", -100123),
        ("telegram", "0", "telegram", 0),
    ],
)
def test_source_and_channel_selection(
    monkeypatch: pytest.MonkeyPatch,
    source_mode: str | None,
    channel_value: str | None,
    expected_mode: str,
    expected_channel: int | None,
) -> None:
    if source_mode is not None:
        monkeypatch.setenv("ANALYST_SOURCE_MODE", source_mode)
    if channel_value is not None:
        monkeypatch.setenv("ANALYST_CHANNEL_ID", channel_value)

    settings = AnalystSettings()

    assert settings.source_mode == expected_mode
    assert settings.channel_id == expected_channel


@pytest.mark.parametrize(
    ("source_mode", "channel_value", "error_location", "error_type"),
    [
        ("unsupported", None, ("source_mode",), "literal_error"),
        ("", None, ("source_mode",), "literal_error"),
        ("telegram", None, (), "value_error"),
        ("telegram", "not-an-integer", ("channel_id",), "int_parsing"),
        ("telegram", "1.5", ("channel_id",), "int_parsing"),
        ("telegram", "", ("channel_id",), "int_parsing"),
        ("export", "not-an-integer", ("channel_id",), "int_parsing"),
        ("export", "", ("channel_id",), "int_parsing"),
    ],
)
def test_invalid_environment_is_rejected(
    monkeypatch: pytest.MonkeyPatch,
    source_mode: str,
    channel_value: str | None,
    error_location: tuple[str, ...],
    error_type: str,
) -> None:
    monkeypatch.setenv("ANALYST_SOURCE_MODE", source_mode)
    if channel_value is not None:
        monkeypatch.setenv("ANALYST_CHANNEL_ID", channel_value)

    with pytest.raises(ValidationError) as exc_info:
        AnalystSettings()

    assert any(
        error["loc"] == error_location and error["type"] == error_type
        for error in exc_info.value.errors()
    )


def test_environment_is_read_at_each_construction(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("ANALYST_SOURCE_MODE", "telegram")
    monkeypatch.setenv("ANALYST_CHANNEL_ID", "-100123")
    live_settings = AnalystSettings()

    monkeypatch.setenv("ANALYST_SOURCE_MODE", "export")
    monkeypatch.delenv("ANALYST_CHANNEL_ID")
    export_settings = AnalystSettings()

    assert live_settings.source_mode == "telegram"
    assert live_settings.channel_id == -100123
    assert export_settings.source_mode == "export"
    assert export_settings.channel_id is None


@pytest.mark.parametrize("source_mode", ["export", "telegram"])
def test_export_path_is_optional_in_both_modes(
    monkeypatch: pytest.MonkeyPatch,
    source_mode: str,
) -> None:
    select_mode(monkeypatch, source_mode)

    settings = AnalystSettings()

    assert settings.export_path is None


@pytest.mark.parametrize("source_mode", ["export", "telegram"])
def test_export_path_is_read_from_environment(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    source_mode: str,
) -> None:
    select_mode(monkeypatch, source_mode)
    export_dir = tmp_path / "ChatExport_2026-11-02_sample"
    monkeypatch.setenv("ANALYST_EXPORT_PATH", str(export_dir))

    settings = AnalystSettings()

    assert isinstance(settings.export_path, Path)
    assert settings.export_path == export_dir


def test_export_path_is_kept_as_given(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv(
        "ANALYST_EXPORT_PATH", "reference/telegram-signals/ChatExport_2026-11-02_sample"
    )

    settings = AnalystSettings()

    assert settings.export_path is not None
    assert not settings.export_path.is_absolute()
    assert settings.export_path == Path("reference/telegram-signals/ChatExport_2026-11-02_sample")


@pytest.mark.parametrize("source_mode", ["export", "telegram"])
def test_empty_export_path_is_unset_rather_than_the_working_directory(
    monkeypatch: pytest.MonkeyPatch,
    source_mode: str,
) -> None:
    select_mode(monkeypatch, source_mode)
    monkeypatch.setenv("ANALYST_EXPORT_PATH", "")

    settings = AnalystSettings()

    assert settings.export_path is None


def test_export_path_does_not_relax_the_telegram_channel_requirement(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setenv("ANALYST_SOURCE_MODE", "telegram")
    monkeypatch.setenv("ANALYST_EXPORT_PATH", str(tmp_path))

    with pytest.raises(ValidationError) as exc_info:
        AnalystSettings()

    assert any(error["type"] == "value_error" for error in exc_info.value.errors())


# --- charts and profile (the composition's selection) -------------------------------------------------------------


@pytest.mark.parametrize(
    ("charts_value", "profile_value", "expected_charts", "expected_profile"),
    [
        (None, None, "on", "mozart"),
        ("on", "mozart", "on", "mozart"),
        ("off", None, "off", "mozart"),
    ],
)
def test_charts_and_profile_default_and_read_the_environment(
    monkeypatch: pytest.MonkeyPatch,
    charts_value: str | None,
    profile_value: str | None,
    expected_charts: str,
    expected_profile: str,
) -> None:
    """``ANALYST_CHARTS`` is ``on`` by default — the prices are on the chart (O8) — and ``ANALYST_PROFILE`` is
    the first channel's; the composition reads both (architecture: a source or provider choice is resolved
    once at composition)."""
    if charts_value is not None:
        monkeypatch.setenv("ANALYST_CHARTS", charts_value)
    if profile_value is not None:
        monkeypatch.setenv("ANALYST_PROFILE", profile_value)

    settings = AnalystSettings()

    assert settings.charts == expected_charts
    assert settings.profile == expected_profile


@pytest.mark.parametrize(
    ("name", "value", "location"),
    [
        ("ANALYST_CHARTS", "maybe", ("charts",)),
        ("ANALYST_CHARTS", "", ("charts",)),
        ("ANALYST_CHARTS", "ON", ("charts",)),
        ("ANALYST_PROFILE", "other", ("profile",)),
        ("ANALYST_PROFILE", "", ("profile",)),
    ],
)
def test_an_invalid_charts_or_profile_value_fails_validation(monkeypatch: pytest.MonkeyPatch, name: str, value: str, location: tuple[str, ...]) -> None:
    monkeypatch.setenv(name, value)

    with pytest.raises(ValidationError) as exc_info:
        AnalystSettings()

    assert any(error["loc"] == location and error["type"] == "literal_error" for error in exc_info.value.errors())
