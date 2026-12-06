"""Admin audit log writer and query helper."""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.db import dump_json, now_str
from app.observability.context import current_trace_id
from app.observability.logging import log_event


def _audit_no() -> str:
    return f"A-{datetime.now().strftime('%Y%m%d')}-{uuid.uuid4().hex[:4].upper()}"


def audit(
    db: Session,
    *,
    admin_user_id: int | None,
    action: str,
    target_type: str,
    target_id: str | None = None,
    before: Any = None,
    after: Any = None,
    result: str = "success",
    error_message: str | None = None,
    ip: str | None = None,
    user_agent: str | None = None,
) -> str:
    audit_no = _audit_no()
    db.execute(
        text(
            """
            INSERT INTO cs_admin_audit_log
              (audit_no, admin_user_id, action, target_type, target_id,
               before_json, after_json, result, error_message, ip, user_agent, created_at)
            VALUES
              (:audit_no, :admin_user_id, :action, :target_type, :target_id,
               :before_json, :after_json, :result, :error_message, :ip, :user_agent, :created_at)
            """
        ),
        {
            "audit_no": audit_no,
            "admin_user_id": admin_user_id,
            "action": action,
            "target_type": target_type,
            "target_id": target_id,
            "before_json": dump_json(before) if before is not None else None,
            "after_json": dump_json(after) if after is not None else None,
            "result": result,
            "error_message": error_message,
            "ip": ip,
            "user_agent": user_agent,
            "created_at": now_str(),
        },
    )
    log_event("info", "admin.audit", {"auditNo": audit_no, "action": action, "result": result, "traceId": current_trace_id()})
    return audit_no


def query_audit(
    db: Session,
    *,
    limit: int = 20,
    offset: int = 0,
    result: str | None = None,
    admin_user_id: int | None = None,
) -> list[dict[str, Any]]:
    clauses = ["1=1"]
    params: dict[str, Any] = {"limit": limit, "offset": offset}
    if result:
        clauses.append("result = :result")
        params["result"] = result
    if admin_user_id is not None:
        clauses.append("admin_user_id = :admin_user_id")
        params["admin_user_id"] = admin_user_id
    rows = db.execute(
        text(
            f"""
            SELECT * FROM cs_admin_audit_log
            WHERE {' AND '.join(clauses)}
            ORDER BY created_at DESC, id DESC
            LIMIT :limit OFFSET :offset
            """
        ),
        params,
    ).all()
    return [dict(row._mapping) for row in rows]
