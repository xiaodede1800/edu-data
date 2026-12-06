"""Configuration, database bootstrap and health endpoint tests."""
from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest
from pydantic import ValidationError

from app.config import Settings
from app.db import init_database


def test_health_live(client):
    response = client.get("/health/live")
    assert response.status_code == 200
    body = response.json()
    assert body["code"] == 0
    assert body["data"]["status"] == "up"
    assert body["data"]["traceId"]


def test_health_ready_reports_schema(client):
    response = client.get("/health/ready")
    assert response.status_code == 200
    data = response.json()["data"]
    assert data["status"] == "ok"
    assert data["checks"] == {"database": "up", "schema": "ok"}


def test_health_version(client):
    data = client.get("/health/version").json()["data"]
    assert data["env"] == "test"
    assert data["database"].endswith(".db")


def test_root_endpoint(client):
    body = client.get("/").json()
    assert body["service"] == "edu-cs-service"


def test_settings_rejects_invalid_env():
    with pytest.raises(ValidationError):
        Settings(cs_env="production")


def test_settings_rejects_invalid_edu_mode():
    with pytest.raises(ValidationError):
        Settings(edu_data_mode="sql")


def test_settings_rejects_invalid_llm_mode():
    with pytest.raises(ValidationError):
        Settings(cs_llm_mode="rule")


def test_settings_parses_lists_and_paths():
    settings = Settings(cs_demo_allowed_user_ids="1001,1002, 1003", cs_cors_origins="https://a.test, https://b.test")
    assert settings.allowed_user_ids == {1001, 1002, 1003}
    assert settings.cors_origins == ["https://a.test", "https://b.test"]
    assert settings.db_path().is_absolute()


def test_database_bootstrap_creates_seed(tmp_path):
    path = tmp_path / "seed.db"
    init_database(path, seed=True)
    conn = sqlite3.connect(path)
    tables = {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert "cs_session" in tables
    assert "cs_kb_article" in tables
    assert "cs_kb_chunk_fts" in tables
    count = conn.execute("SELECT COUNT(*) FROM cs_faq").fetchone()[0]
    assert count >= 10
    assert conn.execute("PRAGMA foreign_key_check").fetchall() == []
    conn.close()


def test_database_bootstrap_is_rerunnable(tmp_path):
    path = tmp_path / "rerun.db"
    init_database(path, seed=True)
    init_database(path, seed=True)
    conn = sqlite3.connect(path)
    assert conn.execute("SELECT COUNT(*) FROM cs_faq").fetchone()[0] >= 10
    conn.close()


def test_schema_file_exists():
    from app.config import get_settings
    assert get_settings().sql_path("schema.sql").exists()
    assert get_settings().sql_path("seed.sql").exists()
