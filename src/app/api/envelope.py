"""Uniform response envelope."""
from __future__ import annotations

from typing import Any


def ok(data: Any = None, message: str = "ok") -> dict[str, Any]:
    return {"code": 0, "message": message, "data": data}


def fail(code: str, message: str, data: Any = None, trace_id: str | None = None) -> dict[str, Any]:
    payload: dict[str, Any] = {"code": code, "message": message, "data": data}
    if trace_id:
        payload["traceId"] = trace_id
    return payload
