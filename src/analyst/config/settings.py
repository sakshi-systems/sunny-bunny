from typing import Literal, Self

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class AnalystSettings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="ANALYST_")

    source_mode: Literal["export", "telegram", "mtproto"] = "export"
    channel_id: int | None = None
    telegram_bot_token: str | None = None
    mtproto_api_id: int | None = None
    mtproto_api_hash: str | None = None
    mtproto_session: str | None = None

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
        if self.source_mode == "mtproto":
            if self.channel_id is None:
                raise ValueError(
                    "ANALYST_CHANNEL_ID is required when ANALYST_SOURCE_MODE"
                    " is mtproto"
                )
            if self.mtproto_api_id is None:
                raise ValueError(
                    "ANALYST_MTPROTO_API_ID is required when"
                    " ANALYST_SOURCE_MODE is mtproto"
                )
            if self.mtproto_api_hash is None:
                raise ValueError(
                    "ANALYST_MTPROTO_API_HASH is required when"
                    " ANALYST_SOURCE_MODE is mtproto"
                )
            if self.mtproto_session is None:
                raise ValueError(
                    "ANALYST_MTPROTO_SESSION is required when"
                    " ANALYST_SOURCE_MODE is mtproto"
                )
        return self
