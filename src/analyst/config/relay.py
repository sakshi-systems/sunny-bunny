from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class RelaySettings(BaseSettings):
    """What the live relay needs, read from the process environment.

    `session` is the stored session's path without the `.session` suffix.
    `media_root` is the one directory live photos land in.
    """

    model_config = SettingsConfigDict(env_prefix="ANALYST_TELEGRAM_")

    api_id: int
    api_hash: str
    session: Path
    media_root: Path
