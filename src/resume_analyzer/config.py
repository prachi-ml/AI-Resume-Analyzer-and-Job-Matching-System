"""Environment-based application settings."""

from functools import lru_cache
from typing import Literal

from pydantic import AnyHttpUrl, Field, PostgresDsn, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Validated configuration loaded from environment variables and `.env`."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_prefix="RESUME_ANALYZER_",
        extra="ignore",
    )

    environment: Literal["development", "testing", "production"] = "development"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
    database_url: SecretStr | None = Field(default=None, repr=False)
    ollama_base_url: AnyHttpUrl = "http://localhost:11434"
    ollama_model: str = Field(default="qwen2.5:7b", min_length=1)
    sentence_transformer_model: str = Field(
        default="sentence-transformers/all-MiniLM-L6-v2",
        min_length=1,
    )
    max_upload_size_bytes: int = Field(default=10 * 1024 * 1024, gt=0)
    max_job_description_chars: int = Field(default=50_000, gt=0)

    @field_validator("database_url", mode="before")
    @classmethod
    def validate_database_url(cls, value: object) -> SecretStr | None:
        if value is None:
            return None
        if isinstance(value, SecretStr):
            value = value.get_secret_value()
        if not isinstance(value, str):
            raise ValueError("database_url must be a valid PostgreSQL URL")

        try:
            parsed_url = PostgresDsn(value)
        except (TypeError, ValueError) as error:
            raise ValueError("database_url must be a valid PostgreSQL URL") from error
        return SecretStr(str(parsed_url))


@lru_cache
def get_settings() -> Settings:
    """Return the process-wide settings instance."""
    return Settings()
