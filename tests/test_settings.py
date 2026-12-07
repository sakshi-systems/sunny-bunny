"""``AnalystSettings`` through its public boundary: every variable read from the environment, validated, never printed when secret."""

import json
from collections.abc import Mapping

import pytest
from pydantic import SecretStr, ValidationError
from pydantic_core import ErrorDetails

from analyst.adapters.cli.main import describe_validation_error
from analyst.config import AnalystSettings
from analyst.config.settings import DEFAULT_TELEGRAM_API_BASE
from tests.settings_support import SETTINGS_VARIABLES, TOKEN, live_environment
from tests.settings_support import (
    clear_settings_environment as _clear_settings_environment,
)


@pytest.fixture(autouse=True)
def clear_settings_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    _clear_settings_environment(monkeypatch)


@pytest.mark.parametrize(
    ("engine", "model", "expected_engine", "expected_model"),
    [
        (None, None, "rapidocr", None),
        ("rapidocr", None, "rapidocr", None),
        ("none", None, "none", None),
        ("none", "/models/rec.onnx", "none", "/models/rec.onnx"),
        ("rapidocr", "models/rec.onnx", "rapidocr", "models/rec.onnx"),
        ("rapidocr", "", "rapidocr", None),
    ],
)
def test_chart_reader_selection(
    monkeypatch: pytest.MonkeyPatch,
    engine: str | None,
    model: str | None,
    expected_engine: str,
    expected_model: str | None,
) -> None:
    """The OCR engine and model path are optional settings with working defaults and no credentials."""
    if engine is not None:
        monkeypatch.setenv("ANALYST_OCR_ENGINE", engine)
    if model is not None:
        monkeypatch.setenv("ANALYST_OCR_MODEL_PATH", model)

    settings = AnalystSettings()

    assert settings.ocr_engine == expected_engine
    assert settings.ocr_model_path == expected_model


@pytest.mark.parametrize("engine", ["tesseract", "cloud", "RAPIDOCR", ""])
def test_an_unknown_ocr_engine_is_rejected(monkeypatch: pytest.MonkeyPatch, engine: str) -> None:
    monkeypatch.setenv("ANALYST_OCR_ENGINE", engine)

    with pytest.raises(ValidationError) as exc_info:
        AnalystSettings()

    assert any(error["loc"] == ("ocr_engine",) and error["type"] == "literal_error" for error in exc_info.value.errors())


@pytest.mark.parametrize(
    ("source_mode", "channel_value", "token", "expected_mode", "expected_channel", "expected_token"),
    [
        (None, None, None, "export", None, None),
        ("export", None, None, "export", None, None),
        ("export", "-100123", None, "export", -100123, None),
        ("export", None, "123:abc", "export", None, "123:abc"),
        ("telegram", "123", "123:abc", "telegram", 123, "123:abc"),
        ("telegram", "+123", "123:abc", "telegram", 123, "123:abc"),
        ("telegram", "-100123", "123:abc", "telegram", -100123, "123:abc"),
        ("telegram", "0", "123:abc", "telegram", 0, "123:abc"),
        ("telegram", "-100123", " 123:abc ", "telegram", -100123, "123:abc"),
        ("telegram", "-100123", " \t123:abc_0-A\r\n", "telegram", -100123, "123:abc_0-A"),
    ],
)
def test_source_channel_and_token_selection(
    monkeypatch: pytest.MonkeyPatch,
    source_mode: str | None,
    channel_value: str | None,
    token: str | None,
    expected_mode: str,
    expected_channel: int | None,
    expected_token: str | None,
) -> None:
    """The source mode, the channel id and the bot token come from the environment; the token is kept as a secret, its surrounding whitespace stripped."""
    if source_mode is not None:
        monkeypatch.setenv("ANALYST_SOURCE_MODE", source_mode)
    if channel_value is not None:
        monkeypatch.setenv("ANALYST_CHANNEL_ID", channel_value)
    if token is not None:
        monkeypatch.setenv("ANALYST_TELEGRAM_BOT_TOKEN", token)

    settings = AnalystSettings()

    assert settings.source_mode == expected_mode
    assert settings.channel_id == expected_channel
    assert (settings.telegram_bot_token.get_secret_value() if settings.telegram_bot_token is not None else None) == expected_token
    assert settings.telegram_api_base == DEFAULT_TELEGRAM_API_BASE == "https://api.telegram.org"


@pytest.mark.parametrize(
    ("source_mode", "channel_value", "token", "error_location", "error_type"),
    [
        ("unsupported", None, None, ("source_mode",), "literal_error"),
        ("", None, None, ("source_mode",), "literal_error"),
        ("telegram", None, "123:abc", (), "value_error"),
        ("telegram", "not-an-integer", "123:abc", ("channel_id",), "int_parsing"),
        ("telegram", "1.5", "123:abc", ("channel_id",), "int_parsing"),
        ("telegram", "", "123:abc", ("channel_id",), "int_parsing"),
        ("telegram", "-100123", None, (), "value_error"),
        ("telegram", "-100123", "", (), "value_error"),
        ("telegram", "-100123", "   ", (), "value_error"),
        ("export", "not-an-integer", None, ("channel_id",), "int_parsing"),
        ("export", "", None, ("channel_id",), "int_parsing"),
    ],
)
def test_invalid_environment_is_rejected(
    monkeypatch: pytest.MonkeyPatch,
    source_mode: str,
    channel_value: str | None,
    token: str | None,
    error_location: tuple[str, ...],
    error_type: str,
) -> None:
    """The live mode needs its channel id and its token; an absent, empty or blank token is no token."""
    monkeypatch.setenv("ANALYST_SOURCE_MODE", source_mode)
    if channel_value is not None:
        monkeypatch.setenv("ANALYST_CHANNEL_ID", channel_value)
    if token is not None:
        monkeypatch.setenv("ANALYST_TELEGRAM_BOT_TOKEN", token)

    with pytest.raises(ValidationError) as exc_info:
        AnalystSettings()

    assert any(
        error["loc"] == error_location and error["type"] == error_type
        for error in exc_info.value.errors()
    )


@pytest.mark.parametrize(
    ("channel_value", "token", "required"),
    [
        (None, "123:abc", "ANALYST_CHANNEL_ID is required when ANALYST_SOURCE_MODE is telegram"),
        ("-100123", None, "ANALYST_TELEGRAM_BOT_TOKEN is required when ANALYST_SOURCE_MODE is telegram"),
        ("-100123", "", "ANALYST_TELEGRAM_BOT_TOKEN is required when ANALYST_SOURCE_MODE is telegram"),
    ],
)
def test_a_missing_live_variable_is_named_by_its_own_variable(
    monkeypatch: pytest.MonkeyPatch,
    channel_value: str | None,
    token: str | None,
    required: str,
) -> None:
    monkeypatch.setenv("ANALYST_SOURCE_MODE", "telegram")
    if channel_value is not None:
        monkeypatch.setenv("ANALYST_CHANNEL_ID", channel_value)
    if token is not None:
        monkeypatch.setenv("ANALYST_TELEGRAM_BOT_TOKEN", token)

    with pytest.raises(ValidationError) as exc_info:
        AnalystSettings()

    messages = [error["msg"] for error in exc_info.value.errors()]
    assert any(required in message for message in messages), messages


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (None, "https://api.telegram.org"),
        ("https://api.telegram.org", "https://api.telegram.org"),
        ("https://api.telegram.org/", "https://api.telegram.org"),
        ("http://127.0.0.1:8081", "http://127.0.0.1:8081"),
        ("http://127.0.0.1:8081///", "http://127.0.0.1:8081"),
        ("https://bot.local:8443/tg", "https://bot.local:8443/tg"),
    ],
)
def test_the_api_base_defaults_to_telegram_and_loses_its_trailing_slashes(monkeypatch: pytest.MonkeyPatch, value: str | None, expected: str) -> None:
    if value is not None:
        monkeypatch.setenv("ANALYST_TELEGRAM_API_BASE", value)

    assert AnalystSettings().telegram_api_base == expected


@pytest.mark.parametrize("value", ["api.telegram.org", "ftp://telegram.local", "://", "https://", ""])
def test_an_api_base_that_is_not_an_http_url_is_rejected(monkeypatch: pytest.MonkeyPatch, value: str) -> None:
    monkeypatch.setenv("ANALYST_TELEGRAM_API_BASE", value)

    with pytest.raises(ValidationError) as exc_info:
        AnalystSettings()

    assert any(error["loc"] == ("telegram_api_base",) and error["type"] == "value_error" for error in exc_info.value.errors())


def test_environment_is_read_at_each_construction(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("ANALYST_SOURCE_MODE", "telegram")
    monkeypatch.setenv("ANALYST_CHANNEL_ID", "-100123")
    monkeypatch.setenv("ANALYST_TELEGRAM_BOT_TOKEN", TOKEN)
    live_settings = AnalystSettings()

    monkeypatch.setenv("ANALYST_SOURCE_MODE", "export")
    monkeypatch.delenv("ANALYST_CHANNEL_ID")
    monkeypatch.delenv("ANALYST_TELEGRAM_BOT_TOKEN")
    export_settings = AnalystSettings()

    assert live_settings.source_mode == "telegram"
    assert live_settings.channel_id == -100123
    assert isinstance(live_settings.telegram_bot_token, SecretStr)
    assert live_settings.telegram_bot_token.get_secret_value() == TOKEN
    assert export_settings.source_mode == "export"
    assert export_settings.channel_id is None
    assert export_settings.telegram_bot_token is None


def test_the_token_is_a_secret_that_no_printed_form_carries(monkeypatch: pytest.MonkeyPatch) -> None:
    """``repr``, ``str``, the JSON dump, the Python dump and a rejected environment: none of them shows the token."""
    monkeypatch.setenv("ANALYST_SOURCE_MODE", "telegram")
    monkeypatch.setenv("ANALYST_CHANNEL_ID", "-100123")
    monkeypatch.setenv("ANALYST_TELEGRAM_BOT_TOKEN", TOKEN)
    settings = AnalystSettings()

    printed = [
        repr(settings),
        str(settings),
        settings.model_dump_json(),
        json.dumps(settings.model_dump(mode="json")),
        repr(settings.telegram_bot_token),
        str(settings.telegram_bot_token),
    ]
    for text in printed:
        assert TOKEN not in text
        assert TOKEN.split(":", 1)[1] not in text
    assert json.loads(settings.model_dump_json())["telegram_bot_token"] == "**********"

    monkeypatch.setenv("ANALYST_CHANNEL_ID", "not-an-integer")
    with pytest.raises(ValidationError) as exc_info:
        AnalystSettings()

    rejected = str(exc_info.value) + json.dumps(exc_info.value.errors(), default=str)
    assert TOKEN not in rejected


def test_the_settings_variables_are_the_ones_the_tests_clear() -> None:
    """Every variable the settings read is in the test fixture's list, so no test inherits one from the shell."""
    names = {name for name in AnalystSettings.model_fields if name != "model_config"}
    expected = {"source_mode", "channel_id", "telegram_bot_token", "telegram_api_base", "ocr_engine", "ocr_model_path"}
    assert names == expected
    assert SETTINGS_VARIABLES == frozenset(f"ANALYST_{name.upper()}" for name in names)


# -- the token's shape (B1) ------------------------------------------------------------------------------------


OUTSIDE_THE_SHAPE = [
    "123:abc\rDEF",  # a .env line's CR
    "123:abc\nDEF",  # a .env line's LF
    "123:abc DEF",  # a copy-paste's inner space
    "123:abc\tDEF",
    "123:",  # no secret part
    ":abc",  # no id
    "123",  # no colon
    "123:abc:def",
    "abc:def",  # the id is numeric
    "123:абс",  # letters, digits, - and _ only
]
"""Tokens the Bot API's shape refuses: ``<id>:<[A-Za-z0-9_-]+>``."""


@pytest.mark.parametrize("token", OUTSIDE_THE_SHAPE)
def test_a_token_outside_the_bot_api_shape_is_refused_by_its_variables_name_alone(monkeypatch: pytest.MonkeyPatch, token: str) -> None:
    """The settings refuse the token naming only the variable: not in the message, not in the printed error, not in the error record."""
    live_environment(monkeypatch, token=token)

    with pytest.raises(ValidationError) as exc_info:
        AnalystSettings()

    errors = exc_info.value.errors(include_input=False)  # the record as a printer should read it: pydantic's own `input` field is the caller's to drop
    assert [(error["loc"], error["type"]) for error in errors] == [(("telegram_bot_token",), "value_error")]
    assert errors[0]["msg"] == (
        "Value error, ANALYST_TELEGRAM_BOT_TOKEN must be a Bot API token: the bot's numeric id, a colon, then letters, digits, - or _"
    )
    rejected = str(exc_info.value) + repr(exc_info.value) + json.dumps(errors, default=str) + describe_validation_error(exc_info.value)
    id_part, _, secret = token.partition(":")
    for part in (token, token.strip(), secret.strip(), id_part.strip(), repr(token)[1:-1], repr(secret.strip())[1:-1]):
        assert not part or part not in rejected, (part, rejected)


def test_the_record_the_description_is_built_from_carries_no_rejected_input(monkeypatch: pytest.MonkeyPatch) -> None:
    """``describe_validation_error`` reads pydantic's record without its ``input``: the rejected token is dropped where the record is read, not only left out of the printed line."""
    live_environment(monkeypatch, token="123456:abc DEF")

    with pytest.raises(ValidationError) as exc_info:
        AnalystSettings()

    read: list[Mapping[str, object]] = []
    errors = exc_info.value.errors

    def recording(**options: bool) -> list[ErrorDetails]:
        record = errors(**options)
        read.extend(record)
        return record

    exc_info.value.errors = recording  # type: ignore[method-assign]
    described = describe_validation_error(exc_info.value)

    assert "ANALYST_TELEGRAM_BOT_TOKEN" in described and "123456" not in described
    assert read, "the description read no record"
    assert all("input" not in error for error in read), read


def test_a_well_formed_token_is_still_required_only_in_the_live_mode(monkeypatch: pytest.MonkeyPatch) -> None:
    """The shape is checked whenever a token is given; whether one is required stays the source mode's question."""
    monkeypatch.setenv("ANALYST_TELEGRAM_BOT_TOKEN", "123:abc DEF")

    with pytest.raises(ValidationError, match="ANALYST_TELEGRAM_BOT_TOKEN must be a Bot API token"):
        AnalystSettings()  # export mode, token given but malformed: refused

    monkeypatch.delenv("ANALYST_TELEGRAM_BOT_TOKEN")
    assert AnalystSettings().telegram_bot_token is None  # export mode, no token: fine
