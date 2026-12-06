"""Persistence for task instances, events, flow versions and the task stack."""
from __future__ import annotations

from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.db import dump_json, fetch_all, fetch_one, load_json, now_str
from app.observability.context import current_trace_id


class TaskRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_flow(self, flow_code: str) -> tuple[int, int, dict[str, Any]] | None:
        row = fetch_one(
            self.db,
            """
            SELECT d.id AS flow_id, d.current_version_id AS version_id, v.definition_json
            FROM cs_flow_definition d
            JOIN cs_flow_version v ON v.id = d.current_version_id
            WHERE d.flow_code = :code AND d.status = 'published' AND d.yn = 1
            """,
            {"code": flow_code},
        )
        if not row:
            return None
        return int(row["flow_id"]), int(row["version_id"]), load_json(row["definition_json"], {})

    def get_task(self, task_id: int) -> dict[str, Any] | None:
        row = fetch_one(self.db, "SELECT * FROM cs_task_instance WHERE id = :id AND yn = 1", {"id": task_id})
        if row:
            row["slots"] = load_json(row.get("slots_json"), {})
            row["missing_slots"] = load_json(row.get("missing_slots_json"), [])
            row["result"] = load_json(row.get("result_json"), None)
            row["confirm_summary"] = load_json(row.get("confirm_summary_json"), None)
            row["queued_intent"] = load_json(row.get("queued_intent_json"), None)
        return row

    def get_active_task(self, session_id: int) -> dict[str, Any] | None:
        row = fetch_one(
            self.db,
            """
            SELECT * FROM cs_task_instance
            WHERE session_id = :sid AND status IN ('collecting','confirming','executing') AND yn = 1
            ORDER BY id DESC LIMIT 1
            """,
            {"sid": session_id},
        )
        return self.get_task(int(row["id"])) if row else None

    def get_stack(self, session_id: int) -> list[dict[str, Any]]:
        rows = fetch_all(
            self.db,
            """
            SELECT id FROM cs_task_instance
            WHERE session_id = :sid AND status = 'suspended' AND yn = 1
            ORDER BY stack_position DESC
            """,
            {"sid": session_id},
        )
        return [self.get_task(int(r["id"])) for r in rows if r.get("id")]

    def create_task(self, session_id: int, task_type: str, flow_version_id: int,
                    missing_slots: list[str] | None = None) -> dict[str, Any]:
        now = now_str()
        self.db.execute(
            text(
                """
                INSERT INTO cs_task_instance
                  (session_id, task_type, flow_version_id, status, slots_json, missing_slots_json,
                   started_at, last_event_at, yn, created_at, updated_at)
                VALUES
                  (:session_id, :task_type, :flow_version_id, 'collecting', '{}', :missing,
                   :now, :now, 1, :now, :now)
                """
            ),
            {
                "session_id": session_id,
                "task_type": task_type,
                "flow_version_id": flow_version_id,
                "missing": dump_json(missing_slots or []),
                "now": now,
            },
        )
        task_id = int(self.db.execute(text("SELECT last_insert_rowid()")).scalar_one())
        self.add_event(task_id, "created", {"taskType": task_type, "flowVersionId": flow_version_id})
        return self.get_task(task_id)  # type: ignore[return-value]

    def update_task(
        self,
        task_id: int,
        *,
        status: str | None = None,
        slots: dict[str, Any] | None = None,
        missing_slots: list[str] | None = None,
        result: Any = None,
        confirm_summary: Any = None,
        stack_position: int | None = None,
        clear_stack: bool = False,
        ended_at: str | None = None,
        last_event_at: str | None = None,
        queued_intent: Any = None,
    ) -> dict[str, Any]:
        fields = ["updated_at = :now"]
        params: dict[str, Any] = {"id": task_id, "now": now_str()}
        if status is not None:
            fields.append("status = :status")
            params["status"] = status
        if slots is not None:
            fields.append("slots_json = :slots")
            params["slots"] = dump_json(slots)
        if missing_slots is not None:
            fields.append("missing_slots_json = :missing")
            params["missing"] = dump_json(missing_slots)
        if result is not None:
            fields.append("result_json = :result")
            params["result"] = dump_json(result)
        if confirm_summary is not None:
            fields.append("confirm_summary_json = :confirm")
            params["confirm"] = dump_json(confirm_summary)
        if clear_stack:
            fields.append("stack_position = NULL")
        elif stack_position is not None:
            fields.append("stack_position = :stack_position")
            params["stack_position"] = stack_position
        if ended_at is not None:
            fields.append("ended_at = :ended_at")
            params["ended_at"] = ended_at
        if last_event_at is not None:
            fields.append("last_event_at = :last_event")
            params["last_event"] = last_event_at
        if queued_intent is not None:
            fields.append("queued_intent_json = :queued")
            params["queued"] = dump_json(queued_intent)
        self.db.execute(
            text(f"UPDATE cs_task_instance SET {', '.join(fields)} WHERE id = :id"),
            params,
        )
        return self.get_task(task_id)  # type: ignore[return-value]

    def add_event(self, task_id: int, event_type: str, payload: dict[str, Any] | None = None) -> None:
        self.db.execute(
            text(
                """
                INSERT INTO cs_task_event (task_id, event_type, payload_json, trace_id, created_at)
                VALUES (:task_id, :event_type, :payload, :trace, :now)
                """
            ),
            {
                "task_id": task_id,
                "event_type": event_type,
                "payload": dump_json(payload or {}),
                "trace": current_trace_id(),
                "now": now_str(),
            },
        )

    def set_session_task(self, session_id: int, task_id: int | None) -> None:
        self.db.execute(
            text("UPDATE cs_session SET current_task_id = :task_id, updated_at = :now WHERE id = :sid"),
            {"task_id": task_id, "now": now_str(), "sid": session_id},
        )

    def max_stack_position(self, session_id: int) -> int:
        row = fetch_one(
            self.db,
            """
            SELECT MAX(stack_position) AS max_pos FROM cs_task_instance
            WHERE session_id = :sid AND status = 'suspended' AND yn = 1
            """,
            {"sid": session_id},
        )
        return int(row["max_pos"] or 0) if row else 0

    def cancel_task(self, task_id: int, reason: str = "user_cancelled") -> dict[str, Any]:
        task = self.get_task(task_id)
        if not task:
            raise ValueError("task not found")
        if task["status"] == "executing":
            raise ValueError("task is executing")
        now = now_str()
        self.update_task(task_id, status="cancelled", clear_stack=True, ended_at=now, last_event_at=now)
        self.add_event(task_id, "cancelled", {"reason": reason})
        return self.get_task(task_id)  # type: ignore[return-value]
