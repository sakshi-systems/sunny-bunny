from typing import Literal, Self

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class AnalystSettings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="ANALYST_")

    source_mode: Literal["export", "telegram"] = "export"
    channel_id: int | None = None

    @model_validator(mode="after")
    def require_telegram_channel(self) -> Self:
        if self.source_mode == "telegram" and self.channel_id is None:
            raise ValueError("ANALYST_CHANNEL_ID is required when ANALYST_SOURCE_MODE is telegram")
        return self
