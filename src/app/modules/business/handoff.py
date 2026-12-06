"""Handoff to human: create a ticket when order context exists, else no_ticket."""
from __future__ import annotations

import uuid
from dataclasses import dataclass
from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import fetch_one, load_json, now_str
from app.modules.edudata.client import get_edudata_client
from app.modules.edudata.models import EduDataError
from app.observability.context import current_trace_id


@dataclass
class HandoffResult:
    status: str
    ticket_id: int | None = None
    ticket_no: str | None = None
    contact: str | None = None
    reason: str | None = None
    summary: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {"status": self.status, "ticketId": self.ticket_id, "ticketNo": self.ticket_no,
                "contact": self.contact, "reason": self.reason, "summary": self.summary}


class HandoffService:
    def __init__(self, db: Session, edudata=None) -> None:
        self.db = db
        self.edudata = edudata or get_edudata_client()
        self.settings = get_settings()

    def _contact(self) -> str:
        row = fetch_one(self.db, "SELECT config_value_json FROM cs_system_config WHERE config_key = 'handoff.contact'")
        if row:
            value = load_json(row["config_value_json"], None)
            if isinstance(value, str) and value:
                return value
        return self.edudata.handoff_contact()

    def _find_order_context(self, user_id: int, task: dict[str, Any] | None) -> tuple[int | None, int | None, str | None, str | None]:
        slots = (task or {}).get("slots", {})
        order_item_id = slots.get("orderItemId")
        student_id = slots.get("studentId")
        order_no = slots.get("orderNo")
        series_name = slots.get("seriesName")
        if order_item_id and student_id:
            return int(order_item_id), int(student_id), order_no, series_name
        try:
            orders = self.edudata.list_my_orders(user_id)["list"]
        except EduDataError:
            return None, None, order_no, series_name
        if len(orders) == 1 and len(orders[0].get("items", [])) == 1:
            item = orders[0]["items"][0]
            return int(item["orderItemId"]), int(item["studentId"]), orders[0]["orderNo"], item.get("seriesName")
        return None, None, order_no, series_name

    def _insert_record(self, session_id: int, task_id: int | None, reason: str, result: HandoffResult,
                       summary: str) -> None:
        handoff_no = f"HO-{now_str()[:10].replace('-', '')}-{uuid.uuid4().hex[:4].upper()}"
        self.db.execute(
            text(
                """
                INSERT INTO cs_handoff_record
                  (handoff_no, session_id, task_id, reason, ticket_id, ticket_no, ticket_type,
                   status, summary, trace_id, created_at)
                VALUES
                  (:handoff_no, :session_id, :task_id, :reason, :ticket_id, :ticket_no, :ticket_type,
                   :status, :summary, :trace_id, :created_at)
                """
            ),
            {
                "handoff_no": handoff_no,
                "session_id": session_id,
                "task_id": task_id,
                "reason": reason[:200],
                "ticket_id": result.ticket_id,
                "ticket_no": result.ticket_no,
                "ticket_type": "after_sales" if result.ticket_id else None,
                "status": result.status,
                "summary": summary[:1000],
                "trace_id": current_trace_id(),
                "created_at": now_str(),
            },
        )
        self.db.execute(
            text("UPDATE cs_session SET handoff_status = :status, updated_at = :now WHERE id = :sid"),
            {"status": result.status, "now": now_str(), "sid": session_id},
        )

    def handoff(self, session: dict[str, Any], user_id: int, reason: str,
                task: dict[str, Any] | None = None, ticket_type: str = "after_sales") -> HandoffResult:
        task_id = task.get("id") if task else None
        order_item_id, student_id, order_no, series_name = self._find_order_context(user_id, task)
        if not order_item_id or not student_id:
            contact = self._contact()
            result = HandoffResult("no_ticket", contact=contact, reason=reason,
                                   summary="没有可关联的订单明细，返回人工联系方式。")
            self._insert_record(session["id"], task_id, reason, result, result.summary or reason)
            return result
        if ticket_type == "refund":
            # A refund ticket must reference an existing refund request.
            try:
                refunds = self.edudata.list_refund_requests(user_id, order_item_id=order_item_id)["list"]
            except EduDataError:
                refunds = []
            if not refunds:
                return HandoffResult("failed", reason="退款类工单缺少退款申请",
                                     summary="退款申请未创建，未创建退款类工单。")
        title = f"售后咨询-{(series_name or '课程')[:24]}"
        summary = f"用户要求人工协助。原因：{reason[:180]}"
        try:
            ticket = self.edudata.create_service_ticket(
                user_id=user_id,
                idempotency_key=f"handoff:{session['id']}:{task_id or 0}",
                ticket_type=ticket_type,
                source="customer_service",
                title=title,
                content=summary,
                student_id=student_id,
                order_item_id=order_item_id,
                service_key=self.settings.edu_data_service_key or "demo-service-key",
            )
        except EduDataError as exc:
            contact = self._contact()
            result = HandoffResult("failed", contact=contact, reason=exc.message,
                                   summary=f"工单创建失败：{exc.code}")
            self._insert_record(session["id"], task_id, reason, result, result.summary or reason)
            return result
        result = HandoffResult("created", ticket_id=ticket.get("id"), ticket_no=ticket.get("ticketNo"),
                               reason=reason, summary=summary)
        self._insert_record(session["id"], task_id, reason, result, summary)
        return result
