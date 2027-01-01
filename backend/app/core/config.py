from pathlib import Path
from typing import Literal

from pydantic import (
    AnyHttpUrl,
    Field,
    SecretStr,
    ValidationError,
    field_validator,
    model_validator,
)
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
    app_env: Literal["development", "test", "staging", "production"] = "development"
    database_url: SecretStr
    cors_origins: list[AnyHttpUrl]
    secret_key: SecretStr | None = None
    session_lifetime_seconds: int = Field(default=86400, ge=1, le=2592000)
    resume_storage_dir: Path = (
        Path(__file__).resolve().parents[3] / ".local" / "resumes"
    )
    resume_max_bytes: int = Field(default=5242880, ge=1024, le=25 * 1024 * 1024)
    resume_max_pages: int = Field(default=20, ge=1, le=100)
    resume_max_chars: int = Field(default=120000, ge=100, le=500000)
    resume_timeout_seconds: int = Field(default=10, ge=1, le=60)

    rag_embedding_provider: Literal["disabled", "local"] = "disabled"
    rag_embedding_model: str = Field(
        default="all-MiniLM-L6-v2", min_length=1, max_length=120
    )
    rag_dimensions: int = Field(default=384, ge=1, le=16000)
    rag_llm_provider: Literal["disabled", "local"] = "disabled"
    rag_metric: Literal["cosine", "l2"] = "cosine"
    rag_chunk_chars: int = Field(default=600, ge=32, le=5000)
    rag_overlap: int = Field(default=80, ge=0, le=1000)
    rag_top_k: int = Field(default=5, ge=1, le=20)
    rag_threshold: float = Field(default=0.38, ge=0, le=1)
    rag_context_tokens: int = Field(default=3000, ge=128, le=32000)

    @property
    def deployed(self) -> bool:
        return self.app_env in {"staging", "production"}

    @model_validator(mode="after")
    def validate_rag(self) -> "Settings":
        if self.deployed and (
            not self.postgres.username
            or not self.postgres.password
            or self.postgres.username == "postgres"
            or self.resume_storage_dir
            == Path(__file__).resolve().parents[3] / ".local" / "resumes"
            or self.resume_storage_dir.parent == self.resume_storage_dir
            or any(
                url.scheme != "https" or "*" in str(url) for url in self.cors_origins
            )
            or self.rag_embedding_provider != "local"
            or self.rag_llm_provider != "local"
            or self.rag_dimensions != 384
            or self.rag_embedding_model != "all-MiniLM-L6-v2"
        ):
            raise ValueError(
                "Deployment requires a database role, private storage, HTTPS origins and approved local models"
            )
        if self.rag_overlap * 2 >= self.rag_chunk_chars:
            raise ValueError("Overlap must be below half the chunk size")
        return self

    @field_validator("resume_storage_dir", mode="before")
    @classmethod
    def private_directory(cls, value: str | Path) -> Path:
        root = Path(__file__).resolve().parents[3]
        directory = Path(value) if value else root / ".local" / "resumes"
        if not directory.is_absolute() or directory.resolve().is_relative_to(
            (root / "frontend").resolve()
        ):
            raise ValueError("Use an absolute directory outside the frontend")
        return directory.resolve()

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
            "Invalid backend configuration. Check database, origins, session, resume and RAG settings."
        ) from None
