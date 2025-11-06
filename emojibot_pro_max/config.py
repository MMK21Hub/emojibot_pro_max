from pydantic import PostgresDsn
from pydantic_settings import BaseSettings
from pydantic_settings import SettingsConfigDict


class SlackConfig(BaseSettings):
    bot_token: str
    user_token: str
    signing_secret: str
    app_token: str | None = None
    heartbeat_channel: str | None = None
    client_id: str
    client_secret: str
    redirect_uri: str
    xoxc_token: str
    xoxd_token: str


class Config(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_nested_delimiter="__", extra="ignore"
    )
    slack: SlackConfig
    environment: str = "development"
    port: int = 3000


config = Config()  # type: ignore
