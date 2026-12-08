import os
from pathlib import Path

import pytest
from pydantic import ValidationError

from analyst.config import AnalystSettings, RelaySettings

FIELDS = {
    "api_id": "ANALYST_TELEGRAM_API_ID",
    "api_hash": "ANALYST_TELEGRAM_API_HASH",
    "session": "ANALYST_TELEGRAM_SESSION",
    "media_root": "ANALYST_TELEGRAM_MEDIA_ROOT",
}
VALUES = {
    "ANALYST_TELEGRAM_API_ID": "12345",
    "ANALYST_TELEGRAM_API_HASH": "hash",
    "ANALYST_TELEGRAM_SESSION": "/tmp/session",
    "ANALYST_TELEGRAM_MEDIA_ROOT": "/tmp/media",
}


@pytest.fixture(autouse=True)
def clear_settings_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in tuple(os.environ):
        if name.upper().startswith("ANALYST_TELEGRAM_") or name.upper() in {
            "ANALYST_SOURCE_MODE",
            "ANALYST_CHANNEL_ID",
        }:
            monkeypatch.delenv(name)


def set_all(monkeypatch: pytest.MonkeyPatch) -> None:
    for name, value in VALUES.items():
        monkeypatch.setenv(name, value)


def test_all_four_set_reads_an_int_and_two_paths(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    set_all(monkeypatch)

    settings = RelaySettings()  # pyright: ignore[reportCallIssue]

    assert settings.api_id == 12345
    assert isinstance(settings.api_id, int)
    assert settings.api_hash == "hash"
    assert settings.session == Path("/tmp/session")
    assert settings.media_root == Path("/tmp/media")


@pytest.mark.parametrize("field", sorted(FIELDS))
def test_each_missing_field_is_rejected_at_its_location(
    monkeypatch: pytest.MonkeyPatch, field: str
) -> None:
    set_all(monkeypatch)
    monkeypatch.delenv(FIELDS[field])

    with pytest.raises(ValidationError) as exc_info:
        RelaySettings()  # pyright: ignore[reportCallIssue]

    assert any(error["loc"] == (field,) for error in exc_info.value.errors())


def test_invalid_api_id_is_an_integer_parsing_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    set_all(monkeypatch)
    monkeypatch.setenv("ANALYST_TELEGRAM_API_ID", "abc")

    with pytest.raises(ValidationError) as exc_info:
        RelaySettings()  # pyright: ignore[reportCallIssue]

    assert any(
        error["loc"] == ("api_id",) and error["type"] == "int_parsing"
        for error in exc_info.value.errors()
    )


def test_relay_variables_do_not_disturb_the_analyst_settings(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    set_all(monkeypatch)
    monkeypatch.setenv("ANALYST_SOURCE_MODE", "telegram")
    monkeypatch.setenv("ANALYST_CHANNEL_ID", "-100123")

    settings = AnalystSettings()

    assert settings.source_mode == "telegram"
    assert settings.channel_id == -100123
