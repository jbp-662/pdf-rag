from pathlib import Path

import pytest
from pydantic import ValidationError

from pdf_rag.config import Settings


def test_defaults(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)  # make sure no real .env is read
    s = Settings()
    assert s.qdrant_url == "http://localhost:6333"
    assert s.raw_dir == Path("data/raw")


def test_env_override(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("PDF_RAG_QDRANT_URL", "http://qdrant:6333")
    monkeypatch.setenv("PDF_RAG_LOG_JSON", "true")
    s = Settings()
    assert s.qdrant_url == "http://qdrant:6333"
    assert s.log_json is True


def test_invalid_log_level_fails_fast(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("PDF_RAG_LOG_LEVEL", "LOUD")
    with pytest.raises(ValidationError):
        Settings()
