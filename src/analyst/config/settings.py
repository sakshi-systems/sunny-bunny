from typing import Literal, Self

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class AnalystSettings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="ANALYST_")

    source_mode: Literal["export", "telegram"] = "export"
    channel_id: int | None = None
    telegram_bot_token: str | None = None

    @model_validator(mode="after")
    def require_telegram_settings(self) -> Self:
        if self.source_mode == "telegram":
            if self.channel_id is None:
                raise ValueError(
                    "ANALYST_CHANNEL_ID is required when ANALYST_SOURCE_MODE"
                    " is telegram"
                )
            if self.telegram_bot_token is None:
                raise ValueError(
                    "ANALYST_TELEGRAM_BOT_TOKEN is required when"
                    " ANALYST_SOURCE_MODE is telegram"
                )
        return self
