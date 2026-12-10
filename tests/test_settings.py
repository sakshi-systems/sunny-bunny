import os
from pathlib import Path

import pytest
from pydantic import SecretStr, ValidationError

from analyst.config import AnalystSettings

SETTINGS_ENVIRONMENT_NAMES = {"ANALYST_SOURCE_MODE", "ANALYST_CHANNEL_ID", "ANALYST_TELEGRAM_BOT_TOKEN", "ANALYST_EXPORT_PATH", "ANALYST_CHARTS", "ANALYST_PROFILE"}
TOKEN = "123456789:AAH-test-token-not-a-real-one"
"""A Bot API token's shape — the id, a colon, the secret — and nothing real."""


@pytest.fixture(autouse=True)
def clear_settings_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in tuple(os.environ):
        if name.upper() in SETTINGS_ENVIRONMENT_NAMES:
            monkeypatch.delenv(name)


def select_mode(monkeypatch: pytest.MonkeyPatch, source_mode: str) -> None:
    """Put the environment in a source mode it can be read in: telegram needs its channel and its token."""
    monkeypatch.setenv("ANALYST_SOURCE_MODE", source_mode)
    if source_mode == "telegram":
        monkeypatch.setenv("ANALYST_CHANNEL_ID", "-100123")
        monkeypatch.setenv("ANALYST_TELEGRAM_BOT_TOKEN", TOKEN)


@pytest.mark.parametrize(
    ("source_mode", "channel_value", "token_value", "expected_mode", "expected_channel"),
    [
        (None, None, None, "export", None),
        ("export", None, None, "export", None),
        ("export", "-100123", None, "export", -100123),
        ("telegram", "123", TOKEN, "telegram", 123),
        ("telegram", "+123", TOKEN, "telegram", 123),
        ("telegram", "-100123", TOKEN, "telegram", -100123),
        ("telegram", "0", TOKEN, "telegram", 0),
        ("telegram", "@mozart_analyst_test", TOKEN, "telegram", "@mozart_analyst_test"),
        ("telegram", "@Mozart_Analyst_Test", TOKEN, "telegram", "@Mozart_Analyst_Test"),
        ("export", "@mozart_analyst_test", None, "export", "@mozart_analyst_test"),
        ("telegram", "@abcde", TOKEN, "telegram", "@abcde"),
    ],
)
def test_source_and_channel_selection(
    monkeypatch: pytest.MonkeyPatch,
    source_mode: str | None,
    channel_value: str | None,
    token_value: str | None,
    expected_mode: str,
    expected_channel: int | str | None,
) -> None:
    """``ANALYST_CHANNEL_ID`` is the channel's numeric chat id or its ``@username`` (Phase 7: the live
    source selects the channel by either); the export needs none of it."""
    if source_mode is not None:
        monkeypatch.setenv("ANALYST_SOURCE_MODE", source_mode)
    if channel_value is not None:
        monkeypatch.setenv("ANALYST_CHANNEL_ID", channel_value)
    if token_value is not None:
        monkeypatch.setenv("ANALYST_TELEGRAM_BOT_TOKEN", token_value)

    settings = AnalystSettings()

    assert settings.source_mode == expected_mode
    assert settings.channel_id == expected_channel


@pytest.mark.parametrize(
    ("source_mode", "channel_value", "token_value", "error_location", "error_type"),
    [
        ("unsupported", None, None, ("source_mode",), "literal_error"),
        ("", None, None, ("source_mode",), "literal_error"),
        ("telegram", None, TOKEN, (), "value_error"),
        ("telegram", None, None, (), "value_error"),
        ("telegram", "not-an-integer", TOKEN, ("channel_id", "int"), "int_parsing"),
        ("telegram", "1.5", TOKEN, ("channel_id", "int"), "int_parsing"),
        ("telegram", "", TOKEN, ("channel_id", "int"), "int_parsing"),
        ("export", "not-an-integer", None, ("channel_id", "int"), "int_parsing"),
        ("export", "", None, ("channel_id", "int"), "int_parsing"),
        ("telegram", "@ab", TOKEN, ("channel_id", "constrained-str"), "string_pattern_mismatch"),
        ("telegram", "@abcd", TOKEN, ("channel_id", "constrained-str"), "string_pattern_mismatch"),
        ("telegram", "@_starts_with_underscore", TOKEN, ("channel_id", "constrained-str"), "string_pattern_mismatch"),
        ("telegram", "@has-dash", TOKEN, ("channel_id", "constrained-str"), "string_pattern_mismatch"),
        ("telegram", "a_bare_name", TOKEN, ("channel_id", "int"), "int_parsing"),
    ],
)
def test_invalid_environment_is_rejected(
    monkeypatch: pytest.MonkeyPatch,
    source_mode: str,
    channel_value: str | None,
    token_value: str | None,
    error_location: tuple[str, ...],
    error_type: str,
) -> None:
    """A channel id is an integer or a ``@username`` — the ``@``, then 5–32 letters, digits or
    underscores, the first a letter; a name without the ``@`` is neither."""
    monkeypatch.setenv("ANALYST_SOURCE_MODE", source_mode)
    if channel_value is not None:
        monkeypatch.setenv("ANALYST_CHANNEL_ID", channel_value)
    if token_value is not None:
        monkeypatch.setenv("ANALYST_TELEGRAM_BOT_TOKEN", token_value)

    with pytest.raises(ValidationError) as exc_info:
        AnalystSettings()

    assert any(
        error["loc"] == error_location and error["type"] == error_type
        for error in exc_info.value.errors()
    )


def test_telegram_mode_needs_the_bot_token_and_names_it(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Phase 7: the live source reads through the bot's token, so telegram mode without it fails
    validation — naming the variable — and the export needs none."""
    monkeypatch.setenv("ANALYST_SOURCE_MODE", "telegram")
    monkeypatch.setenv("ANALYST_CHANNEL_ID", "-100123")

    with pytest.raises(ValidationError) as exc_info:
        AnalystSettings()

    assert any(error["type"] == "value_error" and "ANALYST_TELEGRAM_BOT_TOKEN" in error["msg"] for error in exc_info.value.errors())

    monkeypatch.setenv("ANALYST_SOURCE_MODE", "export")
    settings = AnalystSettings()
    assert settings.telegram_bot_token is None


def test_telegram_mode_reports_each_missing_live_setting(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Neither the channel nor the token in the environment: both are named, in one failure."""
    monkeypatch.setenv("ANALYST_SOURCE_MODE", "telegram")

    with pytest.raises(ValidationError) as exc_info:
        AnalystSettings()

    (message,) = [error["msg"] for error in exc_info.value.errors()]
    assert "ANALYST_CHANNEL_ID" in message and "ANALYST_TELEGRAM_BOT_TOKEN" in message


def test_telegram_mode_constructs_with_the_token_and_the_channel(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    select_mode(monkeypatch, "telegram")

    settings = AnalystSettings()

    assert settings.source_mode == "telegram" and settings.channel_id == -100123
    assert isinstance(settings.telegram_bot_token, SecretStr)
    assert settings.telegram_bot_token.get_secret_value() == TOKEN


def test_the_token_is_masked_in_the_settings_repr_and_dump(monkeypatch: pytest.MonkeyPatch) -> None:
    """The token is a secret: the settings' ``repr``, ``str`` and ``model_dump`` show it masked, and only
    an explicit ``get_secret_value`` — the live composition's one read — gives it."""
    select_mode(monkeypatch, "telegram")

    settings = AnalystSettings()

    for shown in (repr(settings), str(settings), repr(settings.model_dump()), str(settings.model_dump())):
        assert TOKEN not in shown and "**********" in shown


def test_an_empty_token_is_no_token(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("ANALYST_SOURCE_MODE", "telegram")
    monkeypatch.setenv("ANALYST_CHANNEL_ID", "-100123")
    monkeypatch.setenv("ANALYST_TELEGRAM_BOT_TOKEN", "")

    with pytest.raises(ValidationError) as exc_info:
        AnalystSettings()

    assert any("ANALYST_TELEGRAM_BOT_TOKEN" in error["msg"] for error in exc_info.value.errors())


@pytest.mark.parametrize(
    ("environment", "names", "pydantic_shows_the_token"),
    [
        # A model-level failure (the channel) prints the whole input pydantic was given, the token's tail included.
        ({"ANALYST_SOURCE_MODE": "telegram", "ANALYST_TELEGRAM_BOT_TOKEN": TOKEN}, "ANALYST_CHANNEL_ID", True),
        ({"ANALYST_SOURCE_MODE": "telegram", "ANALYST_TELEGRAM_BOT_TOKEN": TOKEN, "ANALYST_CHANNEL_ID": "-100123", "ANALYST_CHARTS": "maybe"}, "charts", False),
    ],
)
def test_a_validation_failure_never_shows_the_token(
    monkeypatch: pytest.MonkeyPatch, environment: dict[str, str], names: str, pydantic_shows_the_token: bool
) -> None:
    """Pydantic's own error text quotes the values it was given — a model-level failure prints the whole
    input, the token's tail included; the CLI reports a failure without its inputs, and this is what it
    prints."""
    from analyst.adapters.cli.main import describe

    for name, value in environment.items():
        monkeypatch.setenv(name, value)

    with pytest.raises(ValidationError) as exc_info:
        AnalystSettings()

    assert (TOKEN[-12:] in str(exc_info.value)) is pydantic_shows_the_token
    message = describe(exc_info.value)
    assert names in message and TOKEN not in message and TOKEN[-12:] not in message


def test_environment_is_read_at_each_construction(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("ANALYST_SOURCE_MODE", "telegram")
    monkeypatch.setenv("ANALYST_CHANNEL_ID", "-100123")
    monkeypatch.setenv("ANALYST_TELEGRAM_BOT_TOKEN", TOKEN)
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
    monkeypatch.setenv("ANALYST_TELEGRAM_BOT_TOKEN", TOKEN)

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
