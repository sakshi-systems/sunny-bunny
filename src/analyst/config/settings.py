from pathlib import Path
from typing import Literal, Self

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class AnalystSettings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="ANALYST_")

    source_mode: Literal["export", "telegram"] = "export"
    channel_id: int | None = None
    export_path: Path | None = None

    @field_validator("export_path", mode="before")
    @classmethod
    def empty_export_path_is_unset(cls, value: object) -> object:
        # An empty ANALYST_EXPORT_PATH would otherwise reach pathlib, and Path("") is ".",
        # silently pointing the export reader at the working directory.
        if value == "":
            return None
        return value

    @model_validator(mode="after")
    def require_telegram_channel(self) -> Self:
        if self.source_mode == "telegram" and self.channel_id is None:
            raise ValueError("ANALYST_CHANNEL_ID is required when ANALYST_SOURCE_MODE is telegram")
        return self
