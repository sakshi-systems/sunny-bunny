from pathlib import Path
from typing import Literal, Self

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class AnalystSettings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="ANALYST_")

    source_mode: Literal["export", "telegram"] = "export"
    channel_id: int | None = None
    export_path: Path | None = None
    charts: Literal["on", "off"] = "on"
    """``ANALYST_CHARTS``: whether the composition reads the message's chart (``on``, the default — the
        prices are on the chart, O8) or leaves every chart level unresolved (``off``: the text alone)."""
    profile: Literal["mozart"] = "mozart"
    """``ANALYST_PROFILE``: the channel profile the composition selects — the first channel's, the only
        one built (architecture: a later channel supplies its own, selected by configuration)."""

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
