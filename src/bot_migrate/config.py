"""Settings from the environment (and `.env` in the data directory)."""

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(extra="ignore")

    bot_token: SecretStr = SecretStr("")
    environment: str = "dev"
    # Monitoring is off while these are empty.
    hc_ping_key: SecretStr = SecretStr("")
    sentry_dsn: SecretStr = SecretStr("")
