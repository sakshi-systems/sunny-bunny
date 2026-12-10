from pathlib import Path
from typing import Annotated, Literal, Self

from pydantic import SecretStr, StringConstraints, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ChannelUsername = Annotated[str, StringConstraints(pattern=r"^@[A-Za-z][A-Za-z0-9_]{4,31}$")]
"""A public channel's username as the Bot API shows it — ``@mozart_analyst_test``: the ``@``, then 5–32
letters, digits or underscores, the first a letter."""


class AnalystSettings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="ANALYST_")

    source_mode: Literal["export", "telegram"] = "export"
    channel_id: int | ChannelUsername | None = None
    """``ANALYST_CHANNEL_ID``: the channel whose posts the live source reads — its numeric chat id
        (``-100123…``) or its ``@username``; the saved export needs none. Required in telegram mode."""
    telegram_bot_token: SecretStr | None = None
    """``ANALYST_TELEGRAM_BOT_TOKEN``: the Bot API token of the bot that administers the channel (N4) — a
        secret, read from the environment and never from the repository. A ``SecretStr``, so the settings'
        ``repr`` and ``str`` mask it; only the live composition unwraps it. Required in telegram mode;
        the export needs none."""
    export_path: Path | None = None
    charts: Literal["on", "off"] = "on"
    """``ANALYST_CHARTS``: whether the composition reads the message's chart (``on``, the default — the
        prices are on the chart, O8) or leaves every chart level unresolved (``off``: the text alone)."""
    profile: Literal["mozart"] = "mozart"
    """``ANALYST_PROFILE``: the channel profile the composition selects — the first channel's, the only
        one built (architecture: a later channel supplies its own, selected by configuration)."""

    @field_validator("export_path", "telegram_bot_token", mode="before")
    @classmethod
    def an_empty_value_is_unset(cls, value: object) -> object:
        # An empty ANALYST_EXPORT_PATH would otherwise reach pathlib, and Path("") is ".",
        # silently pointing the export reader at the working directory; an empty token is no token.
        if value == "":
            return None
        return value

    @model_validator(mode="after")
    def require_the_live_settings(self) -> Self:
        """Telegram mode reads through the channel and the bot's token, and both are the environment's
        alone; each one the environment left out is named."""
        if self.source_mode != "telegram":
            return self
        missing = [
            name
            for name, value in (("ANALYST_CHANNEL_ID", self.channel_id), ("ANALYST_TELEGRAM_BOT_TOKEN", self.telegram_bot_token))
            if value is None
        ]
        if missing:
            plural = len(missing) > 1
            raise ValueError(f"{' and '.join(missing)} {'are' if plural else 'is'} required when ANALYST_SOURCE_MODE is telegram")
        return self
