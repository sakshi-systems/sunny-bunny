import re
from typing import Literal, Self

from pydantic import SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

OcrEngine = Literal["rapidocr", "none"]
"""The chart-reading engines: RapidOCR's recogniser on ONNX runtime, or no chart reading at all."""

DEFAULT_TELEGRAM_API_BASE = "https://api.telegram.org"

_BOT_TOKEN = re.compile(r"[0-9]+:[A-Za-z0-9_-]+")
"""A Bot API token's shape: the bot's numeric id, a colon, and the secret part."""


class AnalystSettings(BaseSettings):
    # a rejected value is a secret's shape as often as not: the printed error names the variable, never the input
    model_config = SettingsConfigDict(env_prefix="ANALYST_", hide_input_in_errors=True)

    source_mode: Literal["export", "telegram"] = "export"
    channel_id: int | None = None
    """The Telegram channel's id as the Bot API names it (``-100…`` for a channel); required when the source mode is ``telegram``."""
    telegram_bot_token: SecretStr | None = None
    """The token of the bot that receives the channel's posts, in the Bot API's shape (``<id>:<secret>``); required when the source mode is ``telegram``. Never printed."""
    telegram_api_base: str = DEFAULT_TELEGRAM_API_BASE
    """The Bot API's base URL; a relay or a mock server can stand in for Telegram's."""
    ocr_engine: OcrEngine = "rapidocr"
    """The chart reader's OCR engine; ``none`` leaves every chart-sourced price unread with its flag."""
    ocr_model_path: str | None = None
    """An alternative recognition model (an ``.onnx`` file) for the chart reader; the wheel's model by default."""

    @field_validator("ocr_model_path", "telegram_bot_token", mode="before")
    @classmethod
    def empty_is_unset(cls, value: object) -> object:
        # an exported-but-empty variable means "unset", as an absent one does
        return None if isinstance(value, str) and not value.strip() else value

    @field_validator("telegram_bot_token")
    @classmethod
    def token_is_the_bot_api_shape(cls, value: SecretStr | None) -> SecretStr | None:
        """Surrounding whitespace is stripped; anything else outside ``<id>:<secret>`` is refused by the variable's name alone.

        A token with a line ending or an inner space would reach the request URL, where the HTTP
        library refuses it in an error that quotes the whole URL.
        """
        if value is None:
            return None
        token = value.get_secret_value().strip()
        if _BOT_TOKEN.fullmatch(token) is None:
            raise ValueError("ANALYST_TELEGRAM_BOT_TOKEN must be a Bot API token: the bot's numeric id, a colon, then letters, digits, - or _")
        return SecretStr(token)

    @field_validator("telegram_api_base", mode="before")
    @classmethod
    def api_base_without_trailing_slash(cls, value: object) -> object:
        return value.rstrip("/") if isinstance(value, str) else value

    @field_validator("telegram_api_base")
    @classmethod
    def api_base_is_http(cls, value: str) -> str:
        if not value.startswith(("http://", "https://")):
            raise ValueError("ANALYST_TELEGRAM_API_BASE must be an http or https URL")
        return value

    @model_validator(mode="after")
    def require_telegram_source(self) -> Self:
        if self.source_mode == "telegram":
            if self.channel_id is None:
                raise ValueError("ANALYST_CHANNEL_ID is required when ANALYST_SOURCE_MODE is telegram")
            if self.telegram_bot_token is None:
                raise ValueError("ANALYST_TELEGRAM_BOT_TOKEN is required when ANALYST_SOURCE_MODE is telegram")
        return self
