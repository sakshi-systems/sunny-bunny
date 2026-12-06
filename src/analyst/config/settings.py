from typing import Literal, Self

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

OcrEngine = Literal["rapidocr", "none"]
"""The chart-reading engines: RapidOCR's recogniser on ONNX runtime, or no chart reading at all."""


class AnalystSettings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="ANALYST_")

    source_mode: Literal["export", "telegram"] = "export"
    channel_id: int | None = None
    ocr_engine: OcrEngine = "rapidocr"
    """The chart reader's OCR engine; ``none`` leaves every chart-sourced price unread with its flag."""
    ocr_model_path: str | None = None
    """An alternative recognition model (an ``.onnx`` file) for the chart reader; the wheel's model by default."""

    @field_validator("ocr_model_path", mode="before")
    @classmethod
    def empty_model_path_is_none(cls, value: object) -> object:
        # an exported-but-empty variable means "unset", as an absent one does
        return None if isinstance(value, str) and not value.strip() else value

    @model_validator(mode="after")
    def require_telegram_channel(self) -> Self:
        if self.source_mode == "telegram" and self.channel_id is None:
            raise ValueError("ANALYST_CHANNEL_ID is required when ANALYST_SOURCE_MODE is telegram")
        return self
