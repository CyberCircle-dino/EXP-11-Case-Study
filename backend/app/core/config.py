from functools import lru_cache

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    database_url: str = "postgresql+psycopg://oliver:oliver@127.0.0.1:5432/oliver"
    api_config_encryption_key: SecretStr = SecretStr("")
    frontend_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]
    model_endpoint_allowlist: list[str] = []


@lru_cache
def get_settings() -> Settings:
    return Settings()
