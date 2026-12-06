"""Trace context and lightweight spans."""
from __future__ import annotations

import re
import time
import uuid
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field
from typing import Any, Iterator

_trace_id: ContextVar[str | None] = ContextVar("cs_trace_id", default=None)
_session_id: ContextVar[int | None] = ContextVar("cs_session_id", default=None)
_user_id: ContextVar[int | None] = ContextVar("cs_user_id", default=None)
_TRACE_RE = re.compile(r"^[A-Za-z0-9_.:-]{8,80}$")


@dataclass
class TraceContext:
    trace_id: str
    span_id: str = field(default_factory=lambda: uuid.uuid4().hex[:8])


def new_trace_id() -> str:
    return f"tr_{uuid.uuid4().hex[:16]}"


def start_trace(request_id: str | None = None, session_id: int | None = None) -> TraceContext:
    trace = request_id if request_id and _TRACE_RE.match(request_id) else new_trace_id()
    _trace_id.set(trace)
    if session_id is not None:
        _session_id.set(session_id)
    return TraceContext(trace_id=trace)


def current_trace_id() -> str:
    value = _trace_id.get()
    if not value:
        value = new_trace_id()
        _trace_id.set(value)
    return value


def current_session_id() -> int | None:
    return _session_id.get()


def set_session_id(session_id: int | None) -> None:
    _session_id.set(session_id)


def current_user_id() -> int | None:
    return _user_id.get()


def set_user_id(user_id: int | None) -> None:
    _user_id.set(user_id)


def reset_trace() -> None:
    _trace_id.set(None)
    _session_id.set(None)
    _user_id.set(None)


@contextmanager
def start_span(name: str, attributes: dict[str, Any] | None = None) -> Iterator[dict[str, Any]]:
    started = time.perf_counter()
    result: dict[str, Any] = {"name": name, "attributes": attributes or {}, "duration_ms": 0}
    try:
        yield result
    finally:
        result["duration_ms"] = int((time.perf_counter() - started) * 1000)


def trace_headers() -> dict[str, str]:
    return {"X-Request-Id": current_trace_id()}
