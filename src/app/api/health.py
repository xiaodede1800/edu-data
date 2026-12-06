"""Health endpoints."""
from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.envelope import ok
from app.config import get_settings
from app.db import get_db
from app.observability.context import current_trace_id

router = APIRouter(prefix="/health", tags=["health"])
VERSION = "0.1.0"


@router.get("/live")
def live():
    return ok({"status": "up", "version": VERSION, "traceId": current_trace_id()})


@router.get("/ready")
def ready(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
        session_table = db.execute(text("SELECT name FROM sqlite_master WHERE type='table' AND name='cs_session'")).first()
        if not session_table:
            return {"status": "degraded", "checks": {"database": "up", "schema": "missing"}}
        return ok({"status": "ok", "checks": {"database": "up", "schema": "ok"}})
    except Exception as exc:  # noqa: BLE001
        return {"status": "degraded", "checks": {"database": "down", "error": type(exc).__name__}}


@router.get("/version")
def version():
    settings = get_settings()
    return ok({"version": VERSION, "env": settings.cs_env, "database": settings.db_path().name})
