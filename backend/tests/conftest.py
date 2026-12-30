"""Pytest configuration isolating tests to a temporary SQLite database and directories."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))


@pytest.fixture(autouse=True)
def isolated_env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    db_path = tmp_path / "test_agrimitra.db"
    uploads = tmp_path / "uploads"
    backups = tmp_path / "backups"
    knowledge = tmp_path / "knowledge"
    monkeypatch.setenv("DATABASE_PATH", str(db_path))
    monkeypatch.setenv("UPLOAD_DIRECTORY", str(uploads))
    monkeypatch.setenv("BACKUP_DIRECTORY", str(backups))
    monkeypatch.setenv("KNOWLEDGE_DIRECTORY", str(knowledge))
    monkeypatch.setenv("GEMINI_API_KEY", "")
    monkeypatch.setenv("GROQ_API_KEY", "")
    monkeypatch.setenv("DATA_GOV_IN_API_KEY", "")
    monkeypatch.setenv("SARVAM_ENABLED", "false")
    monkeypatch.setenv("SARVAM_API_KEY", "")

    from backend.app import config, database

    database.close_all_connections()
    config.reload_settings()
    database.run_migrations(db_path)
    yield tmp_path
    database.close_all_connections()
