from pathlib import Path
from typing import Literal

from pydantic import AnyHttpUrl, Field, SecretStr, ValidationError, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict, SettingsError
from sqlalchemy.engine import URL, make_url
from sqlalchemy.exc import ArgumentError


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parents[2] / ".env",
        env_file_encoding="utf-8",
        extra="ignore",  # Compose reads its own variables from the same file.
        hide_input_in_errors=True,
    )
    app_env: Literal["development", "test", "production"] = "development"
    database_url: SecretStr
    cors_origins: list[AnyHttpUrl]
    secret_key: SecretStr | None = None
    session_lifetime_seconds: int = Field(default=86400, ge=1, le=2592000)

    @field_validator("database_url")
    @classmethod
    def require_postgres(cls, value: SecretStr) -> SecretStr:
        try:
            url = make_url(value.get_secret_value())
        except (ArgumentError, ValueError):
            raise ValueError("Invalid database URL") from None
        if (
            url.drivername not in {"postgresql", "postgresql+psycopg"}
            or not url.host
            or not url.database
            or (url.port is not None and not 1 <= url.port <= 65535)
        ):
            raise ValueError("Expected a PostgreSQL host and database")
        return value

    @property
    def postgres(self) -> URL:
        return make_url(self.database_url.get_secret_value()).set(
            drivername="postgresql+psycopg"
        )

    @field_validator("cors_origins")
    @classmethod
    def origins_only(cls, origins: list[AnyHttpUrl]) -> list[AnyHttpUrl]:
        if not origins or any(
            url.username or url.password or url.path != "/" or url.query or url.fragment
            for url in origins
        ):
            raise ValueError(
                "Provide explicit HTTP origins without paths or credentials"
            )
        return origins


def load_settings() -> Settings:
    try:
        return Settings()
    except (ValidationError, SettingsError):
        raise RuntimeError(
            "Invalid backend configuration. Check APP_ENV, DATABASE_URL, CORS_ORIGINS and SESSION_LIFETIME_SECONDS."
        ) from None
