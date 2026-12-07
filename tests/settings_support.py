"""The settings environment the tests share: the variables each test file clears, and the live one.

``SETTINGS_VARIABLES`` is every ``ANALYST_*`` variable the settings read, so a test's autouse
fixture clears the process environment of all of them; ``live_environment`` sets the live source
mode with a fake token and a test channel id. Nothing here reaches Telegram: the token is a
made-up string and no test opens a socket.
"""

from __future__ import annotations

import os

import pytest

SETTINGS_VARIABLES = frozenset(
    {
        "ANALYST_SOURCE_MODE",
        "ANALYST_CHANNEL_ID",
        "ANALYST_TELEGRAM_BOT_TOKEN",
        "ANALYST_TELEGRAM_API_BASE",
        "ANALYST_OCR_ENGINE",
        "ANALYST_OCR_MODEL_PATH",
    }
)
"""Every environment variable ``AnalystSettings`` reads."""

TOKEN = "123456789:AAE-fake-token-for-the-tests-only"
"""A made-up Bot API token in the real format (``<id>:<secret>``)."""
CHANNEL = -1001234567890
"""The test channel's id as the Bot API names a channel (``-100…``)."""


def clear_settings_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    """Removes every settings variable from the process environment for one test."""
    for name in tuple(os.environ):
        if name.upper() in SETTINGS_VARIABLES:
            monkeypatch.delenv(name)


def live_environment(monkeypatch: pytest.MonkeyPatch, *, token: str = TOKEN, channel: int | str = CHANNEL) -> None:
    """Sets the live source mode: ``telegram``, the channel id and the bot token."""
    monkeypatch.setenv("ANALYST_SOURCE_MODE", "telegram")
    monkeypatch.setenv("ANALYST_CHANNEL_ID", str(channel))
    monkeypatch.setenv("ANALYST_TELEGRAM_BOT_TOKEN", token)
