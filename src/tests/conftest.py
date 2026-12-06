"""Shared pytest fixtures.

The suite runs against a throwaway SQLite database seeded with the same
schema/seed files used by the service, so API tests exercise real SQL rather
than mocks. Environment variables are set before importing the app so the
cached Settings object points at the test database.
"""
from __future__ import annotations

import os
import sys
import tempfile
import uuid
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
TEST_DB = Path(tempfile.gettempdir()) / "edu_cs_pytest" / "edu_cs_test.db"
TEST_DB.parent.mkdir(parents=True, exist_ok=True)

os.environ["CS_ENV"] = "test"
os.environ["CS_DB_PATH"] = str(TEST_DB)
os.environ["EDU_DATA_MODE"] = "fake"
os.environ["CS_LLM_MODE"] = "mock"
os.environ["CS_EMBEDDING_ENABLED"] = "false"

sys.path.insert(0, str(ROOT))

from fastapi.testclient import TestClient  # noqa: E402

from app.db import get_engine, init_database, init_engine, get_session_factory  # noqa: E402
from app.main import app  # noqa: E402
from app.modules.edudata.client import reset_edudata_client  # noqa: E402
from app.modules.llm.gateway import reset_llm_gateway  # noqa: E402
from app.observability.rate_limit import limiter  # noqa: E402

DEMO_CODE = "DEMO-2026"


def _fresh_database() -> None:
    """Reset the shared test DB without deleting the file.

    Windows keeps the SQLite file handle open after engine.dispose(), so
    unlinking raises WinError 32. Dropping every object and re-running the
    schema/seed scripts gives the same isolation without touching the file.
    """
    import sqlite3

    if TEST_DB.exists():
        conn = sqlite3.connect(str(TEST_DB), timeout=5)
        conn.execute("PRAGMA foreign_keys = OFF")
        objects = conn.execute(
            "SELECT type, name FROM sqlite_master WHERE name NOT LIKE 'sqlite_%'"
        ).fetchall()
        for obj_type, name in objects:
            keyword = {"table": "TABLE", "view": "VIEW", "trigger": "TRIGGER"}.get(obj_type)
            if not keyword:
                continue
            try:
                conn.execute(f'DROP {keyword} IF EXISTS "{name}"')
            except sqlite3.Error:
                pass
        conn.commit()
        conn.close()
    init_database(TEST_DB, seed=True)


@pytest.fixture()
def client():
    """Fresh seeded database + TestClient for each test."""
    limiter.reset()
    reset_edudata_client()
    reset_llm_gateway()
    try:
        get_engine().dispose()
    except Exception:  # noqa: BLE001 - engine may not exist yet
        pass
    _fresh_database()
    init_engine(TEST_DB)
    with TestClient(app) as test_client:
        yield test_client
    limiter.reset()
    reset_edudata_client()


@pytest.fixture()
def db():
    import sqlite3

    ready = False
    if TEST_DB.exists():
        try:
            with sqlite3.connect(TEST_DB) as conn:
                ready = conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table' AND name='cs_session'"
                ).fetchone() is not None
        except sqlite3.Error:
            ready = False
    if not ready:
        get_engine().dispose()
        init_database(TEST_DB, seed=True)
        init_engine(TEST_DB)
    factory = get_session_factory()
    session = factory()
    try:
        yield session
        session.commit()
    finally:
        session.close()


def new_session(client: TestClient, user_id: int = 1001) -> dict:
    response = client.post(
        "/api/v1/cs/sessions",
        json={"userId": user_id, "channel": "web_demo"},
        headers={"X-Demo-Access-Code": DEMO_CODE},
    )
    assert response.status_code == 200, response.text
    return response.json()["data"]


def auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def send(client: TestClient, session: dict, content: str, *, payload: dict | None = None,
         message_type: str = "text", client_message_id: str | None = None) -> dict:
    body = {
        "clientMessageId": client_message_id or uuid.uuid4().hex,
        "messageType": message_type,
        "content": content,
    }
    if payload is not None:
        body["payload"] = payload
    response = client.post(
        f"/api/v1/cs/sessions/{session['sessionId']}/messages",
        json=body,
        headers=auth(session["sessionToken"]),
    )
    assert response.status_code == 200, response.text
    return response.json()["data"]


def admin_login(client: TestClient, username: str = "jiangwan", password: str = "demo2026") -> dict:
    response = client.post("/api/v1/cs/admin/auth/login",
                           json={"username": username, "password": password})
    assert response.status_code == 200, response.text
    return response.json()["data"]


def admin_auth(client: TestClient, username: str = "jiangwan", password: str = "demo2026") -> dict:
    return auth(admin_login(client, username, password)["token"])
