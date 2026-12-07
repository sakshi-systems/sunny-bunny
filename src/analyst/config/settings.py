from typing import Literal, Self

from pydantic import SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

OcrEngine = Literal["rapidocr", "none"]
"""The chart-reading engines: RapidOCR's recogniser on ONNX runtime, or no chart reading at all."""

DEFAULT_TELEGRAM_API_BASE = "https://api.telegram.org"


class AnalystSettings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="ANALYST_")

    source_mode: Literal["export", "telegram"] = "export"
    channel_id: int | None = None
    """The Telegram channel's id as the Bot API names it (``-100…`` for a channel); required when the source mode is ``telegram``."""
    telegram_bot_token: SecretStr | None = None
    """The token of the bot that receives the channel's posts; required when the source mode is ``telegram``. Never printed."""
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
