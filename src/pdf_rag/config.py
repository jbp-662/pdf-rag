"""Application settings, read from environment variables or a local .env file.

All settings use the PDF_RAG_ prefix, e.g. PDF_RAG_QDRANT_URL. One typed object means a typo or a
wrong type fails at startup instead of deep inside the pipeline.
"""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="PDF_RAG_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Where source PDFs and intermediate files live. Raw PDFs are never committed.
    data_dir: Path = Path("data")

    # Vector database
    qdrant_url: str = "http://localhost:6333"
    qdrant_collection: str = "regulations"

    # Logging
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    log_json: bool = Field(
        default=False,
        description="JSON lines for machines (prod, CI); plain text for humans (local).",
    )

    @property
    def raw_dir(self) -> Path:
        return self.data_dir / "raw"


@lru_cache
def get_settings() -> Settings:
    """Build the settings once and reuse them; tests call get_settings.cache_clear()."""
    return Settings()
