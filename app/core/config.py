from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_env: str = "development"
    debug: bool = False
    app_name: str = "Klocky API"
    api_v1_prefix: str = "/api/v1"
    database_url: str = "postgresql+psycopg://postgres:postgres@localhost:5432/klocky"
    redis_url: str = "redis://localhost:6379/0"
    secret_key: str = Field(default="change-me-development-key-32-bytes", min_length=32)
    access_token_ttl_minutes: int = 15
    preauth_token_ttl_minutes: int = 10
    refresh_token_ttl_days: int = 14
    password_reset_ttl_minutes: int = 30
    mfa_challenge_ttl_minutes: int = 5
    rate_limit_window_seconds: int = 60
    rate_limit_login: int = 5
    rate_limit_mfa: int = 5
    rate_limit_refresh: int = 10
    rate_limit_password_reset: int = 5
    rate_limit_report_export: int = 10
    default_timezone: str = "UTC"
    first_superuser_email: str = "admin@klocky.local"
    first_superuser_password: str = "ChangeMe123!"
    first_superuser_employee_code: str = "ADM-001"
    log_level: str = "INFO"


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
