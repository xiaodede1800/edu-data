"""External call log writer."""
from __future__ import annotations

from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.db import now_str
from app.observability.context import current_trace_id


def record_api_call(
    db: Session,
    *,
    session_id: int | None,
    task_id: int | None,
    call_type: str,
    method: str,
    path: str,
    status_code: int | None,
    error_code: str | None,
    latency_ms: int,
    idempotency_key: str | None = None,
    provider: str | None = None,
    model_name: str | None = None,
    prompt_tokens: int | None = None,
    completion_tokens: int | None = None,
    degraded: bool = False,
) -> None:
    db.execute(
        text(
            """
            INSERT INTO cs_api_call_log
              (session_id, task_id, trace_id, call_type, method, path, status_code,
               error_code, latency_ms, idempotency_key, provider, model_name,
               prompt_tokens, completion_tokens, degraded, created_at)
            VALUES
              (:session_id, :task_id, :trace_id, :call_type, :method, :path, :status_code,
               :error_code, :latency_ms, :idempotency_key, :provider, :model_name,
               :prompt_tokens, :completion_tokens, :degraded, :created_at)
            """
        ),
        {
            "session_id": session_id,
            "task_id": task_id,
            "trace_id": current_trace_id(),
            "call_type": call_type,
            "method": method,
            "path": path,
            "status_code": status_code,
            "error_code": error_code,
            "latency_ms": max(0, latency_ms),
            "idempotency_key": idempotency_key,
            "provider": provider,
            "model_name": model_name,
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "degraded": 1 if degraded else 0,
            "created_at": now_str(),
        },
    )
