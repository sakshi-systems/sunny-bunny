import os

import pytest
from pydantic import ValidationError

from analyst.config import AnalystSettings


@pytest.fixture(autouse=True)
def clear_settings_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in tuple(os.environ):
        if name.upper() in {
            "ANALYST_SOURCE_MODE",
            "ANALYST_CHANNEL_ID",
            "ANALYST_TELEGRAM_BOT_TOKEN",
        }:
            monkeypatch.delenv(name)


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
    if source_mode == "telegram":
        monkeypatch.setenv("ANALYST_TELEGRAM_BOT_TOKEN", "planted-channel-token")

    settings = AnalystSettings()

    assert settings.source_mode == expected_mode
    assert settings.channel_id == expected_channel
    expected_token = "planted-channel-token" if source_mode == "telegram" else None
    assert settings.telegram_bot_token == expected_token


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
    monkeypatch.setenv("ANALYST_TELEGRAM_BOT_TOKEN", "planted-live-token")
    live_settings = AnalystSettings()

    monkeypatch.setenv("ANALYST_SOURCE_MODE", "export")
    monkeypatch.delenv("ANALYST_CHANNEL_ID")
    monkeypatch.delenv("ANALYST_TELEGRAM_BOT_TOKEN")
    export_settings = AnalystSettings()

    assert live_settings.source_mode == "telegram"
    assert live_settings.channel_id == -100123
    assert live_settings.telegram_bot_token == "planted-live-token"
    assert export_settings.source_mode == "export"
    assert export_settings.channel_id is None
    assert export_settings.telegram_bot_token is None


def test_telegram_mode_requires_bot_token(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("ANALYST_SOURCE_MODE", "telegram")
    monkeypatch.setenv("ANALYST_CHANNEL_ID", "-100123")

    with pytest.raises(ValidationError) as exc_info:
        AnalystSettings()

    assert any(
        error["type"] == "value_error"
        and "ANALYST_TELEGRAM_BOT_TOKEN" in error["msg"]
        for error in exc_info.value.errors()
    )


def test_telegram_mode_loads_with_channel_and_token(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("ANALYST_SOURCE_MODE", "telegram")
    monkeypatch.setenv("ANALYST_CHANNEL_ID", "-100123")
    monkeypatch.setenv("ANALYST_TELEGRAM_BOT_TOKEN", "planted-bot-token")

    settings = AnalystSettings()

    assert settings.source_mode == "telegram"
    assert settings.channel_id == -100123
    assert settings.telegram_bot_token == "planted-bot-token"


def test_token_value_never_appears_in_validation_errors(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("ANALYST_SOURCE_MODE", "telegram")
    monkeypatch.setenv("ANALYST_TELEGRAM_BOT_TOKEN", "planted-secret-bot-token")

    with pytest.raises(ValidationError) as exc_info:
        AnalystSettings()

    assert "planted-secret-bot-token" not in str(exc_info.value)
    assert "planted-secret-bot-token" not in repr(exc_info.value)


def test_mtproto_mode_names_each_missing_var_and_never_values(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Sentinel values planted for every PROVIDED var; the missing
    # one is named by its ANALYST_* env name only, and no planted
    # value is ever echoed into the rendered error.
    sentinel_api_id = "424242"
    sentinel_api_hash = "planted-mtproto-api-hash"
    sentinel_session = "/planted/mtproto-session.string"
    full = {
        "ANALYST_CHANNEL_ID": "-1001234567890",
        "ANALYST_MTPROTO_API_ID": sentinel_api_id,
        "ANALYST_MTPROTO_API_HASH": sentinel_api_hash,
        "ANALYST_MTPROTO_SESSION": sentinel_session,
    }
    for missing in (
        "ANALYST_CHANNEL_ID",
        "ANALYST_MTPROTO_API_ID",
        "ANALYST_MTPROTO_API_HASH",
        "ANALYST_MTPROTO_SESSION",
    ):
        for name, value in full.items():
            monkeypatch.setenv(name, value)
        monkeypatch.setenv("ANALYST_SOURCE_MODE", "mtproto")
        monkeypatch.delenv(missing, raising=False)

        with pytest.raises(ValidationError) as exc_info:
            AnalystSettings()

        assert any(
            error["type"] == "value_error" and missing in error["msg"]
            for error in exc_info.value.errors()
        ), missing
        rendered = str(exc_info.value)
        assert sentinel_api_id not in rendered
        assert sentinel_api_hash not in rendered
        assert sentinel_session not in rendered
        assert "-1001234567890" not in rendered


def test_mtproto_mode_loads_with_all_four(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("ANALYST_SOURCE_MODE", "mtproto")
    monkeypatch.setenv("ANALYST_CHANNEL_ID", "-1001234567890")
    monkeypatch.setenv("ANALYST_MTPROTO_API_ID", "424242")
    monkeypatch.setenv("ANALYST_MTPROTO_API_HASH", "planted-mtproto-api-hash")
    monkeypatch.setenv("ANALYST_MTPROTO_SESSION", "/planted/mtproto-session")

    settings = AnalystSettings()

    assert settings.source_mode == "mtproto"
    assert settings.channel_id == -1001234567890
    assert settings.mtproto_api_id == 424242
    assert settings.mtproto_api_hash == "planted-mtproto-api-hash"
    assert settings.mtproto_session == "/planted/mtproto-session"

    # The export default keeps the mtproto surface unset (the
    # telegram branch's regression proof is the existing tests).
    monkeypatch.setenv("ANALYST_SOURCE_MODE", "export")
    monkeypatch.delenv("ANALYST_CHANNEL_ID", raising=False)
    for name in (
        "ANALYST_MTPROTO_API_ID",
        "ANALYST_MTPROTO_API_HASH",
        "ANALYST_MTPROTO_SESSION",
    ):
        monkeypatch.delenv(name, raising=False)
    default = AnalystSettings()

    assert default.source_mode == "export"
    assert default.channel_id is None
    assert default.mtproto_api_id is None
    assert default.mtproto_api_hash is None
    assert default.mtproto_session is None
