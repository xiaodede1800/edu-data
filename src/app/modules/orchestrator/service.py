"""Single-turn conversation orchestrator: intent → track → result."""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.errors import AppError
from app.db import dump_json, now_str
from app.modules.business.handoff import HandoffResult, HandoffService
from app.modules.edudata.client import get_edudata_client
from app.modules.edudata.models import EduDataError
from app.modules.intent.classifier import (
    TASK_INTENTS, IntentResult, classify, extract_entities, is_cancel, is_confirm,
)
from app.modules.retrieval.service import RetrievalService
from app.modules.taskflow.engine import TaskEngine, TaskTurn
from app.modules.taskflow.repository import TaskRepository
from app.observability.context import current_trace_id


@dataclass
class TurnResult:
    reply_text: str
    intent: dict[str, Any]
    task_state: dict[str, Any] | None = None
    references: list[dict[str, Any]] = field(default_factory=list)
    quick_replies: list[dict[str, Any]] = field(default_factory=list)
    actions: list[dict[str, Any]] = field(default_factory=list)
    handoff: dict[str, Any] | None = None
    clarify_options: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "reply": self.reply_text,
            "intent": self.intent,
            "taskState": self.task_state,
            "references": self.references,
            "quickReplies": self.quick_replies,
            "actions": self.actions,
            "handoff": self.handoff,
            "clarifyOptions": self.clarify_options,
        }


class Orchestrator:
    def __init__(self, db: Session, edudata=None) -> None:
        self.db = db
        self.edudata = edudata or get_edudata_client()
        self.task_repo = TaskRepository(db)
        self.task_engine = TaskEngine(db, self.edudata)
        self.retrieval = RetrievalService(db)
        self.handoff_service = HandoffService(db, self.edudata)

    def handle_turn(self, session: dict[str, Any], user_id: int, text: str,
                    business_object: dict[str, Any] | None = None,
                    message_id: int | None = None) -> TurnResult:
        started = time.perf_counter()
        active = self.task_repo.get_active_task(int(session["id"]))
        entities = extract_entities(text)

        if business_object:
            try:
                validated = self.edudata.validate_business_object(
                    user_id, str(business_object.get("objectType")), business_object.get("objectId"))
            except EduDataError as exc:
                raise AppError("CS_INVALID_BUSINESS_OBJECT", exc.message, {"upstreamCode": exc.code}) from exc
            object_type = validated["objectType"]
            if object_type == "order":
                entities["orderNo"] = validated.get("displayText")
            elif object_type == "cohort":
                entities["cohortId"] = validated.get("objectId")
            elif object_type == "series":
                entities["keyword"] = validated.get("displayText")

        intent = classify(text, active["task_type"] if active else None, active["status"] if active else None)

        # Business objects can start a read-only task when no task is active.
        if business_object and not active:
            object_type = business_object.get("objectType")
            if object_type == "order":
                intent.chosen, intent.confidence, intent.route = "order_query", 0.95, "task"
            elif object_type == "cohort":
                intent.chosen, intent.confidence, intent.route = "learning_progress", 0.95, "task"
            elif object_type == "series":
                intent.chosen, intent.confidence, intent.route = "course_consult", 0.95, "task"
            intent.needs_clarification = False
            intent.clarify_options = []

        if active and is_cancel(text) and not (active["status"] == "confirming" and intent.route == "task"):
            task = self.task_engine.cancel_task(int(active["id"]))
            reply = "已取消当前任务，未产生业务写入。"
            resumed = self.task_engine.resume_top(int(session["id"]))
            if resumed:
                reply += "\n\n" + resumed.reply_text
            result = TurnResult(reply, self._intent_dict(intent), self._state(resumed.task) if resumed else None,
                                quick_replies=resumed.quick_replies if resumed else [])
            self._log_intent(session, message_id, text, intent, started)
            return result

        if intent.route == "clarify" or intent.needs_clarification:
            options = intent.clarify_options or ["课程咨询", "查订单", "学习进度", "退款/售后", "转人工"]
            result = TurnResult(
                "我还需要确认一下你的需求。你可以选择下面的入口，也可以直接描述具体情况。",
                self._intent_dict(intent), clarify_options=options,
                quick_replies=[{"label": o, "send": o} for o in options],
            )
            self._log_intent(session, message_id, text, intent, started)
            return result

        if intent.route == "handoff":
            result = self._handoff(session, user_id, text, active)
            self._log_intent(session, message_id, text, intent, started)
            return result

        if intent.route == "task":
            result = self._run_task(session, user_id, active, intent, text, entities)
            self._log_intent(session, message_id, text, intent, started)
            return result

        if intent.route in {"faq", "kb"}:
            result = self._answer_retrieval(intent, text)
            self._log_intent(session, message_id, text, intent, started)
            return result

        # chitchat
        result = TurnResult(
            "我在的。今天有什么可以帮你？课程、订单、学习进度和售后问题都可以直接问我。",
            self._intent_dict(intent),
            quick_replies=[{"label": "课程咨询", "send": "想看看春季课程"},
                           {"label": "查订单", "send": "帮我查一下订单 ORD202601010001"},
                           {"label": "退款 / 售后", "send": "我想申请退款"}],
        )
        self._log_intent(session, message_id, text, intent, started)
        return result

    def _run_task(self, session: dict[str, Any], user_id: int, active: dict[str, Any] | None,
                  intent: IntentResult, text: str, entities: dict[str, Any]) -> TurnResult:
        task_type = intent.chosen if intent.chosen in TASK_INTENTS else intent.chosen
        if task_type not in TASK_INTENTS:
            task_type = "course_consult"
        if active:
            if active["status"] == "executing":
                slots = dict(active.get("slots", {}))
                slots["queued_intent"] = {"intent": task_type, "text": text[:200]}
                self.task_repo.update_task(int(active["id"]), queued_intent=slots["queued_intent"])
                return TurnResult(
                    "正在提交业务操作，请稍候。处理完成后我会先处理你刚才的新请求。",
                    self._intent_dict(intent), self._state(active),
                    quick_replies=[{"label": "稍后查看", "action": "wait"}],
                )
            if active["task_type"] != task_type:
                try:
                    self.task_engine.suspend_current(active)
                except AppError as exc:
                    return TurnResult(exc.message or "当前暂存任务已达上限。", self._intent_dict(intent),
                                      self._state(active))
                task_turn = self.task_engine.start_task(int(session["id"]), user_id, task_type, text, entities)
            else:
                task_turn = self.task_engine.handle_turn(active, user_id, text, entities)
        else:
            task_turn = self.task_engine.start_task(int(session["id"]), user_id, task_type, text, entities)
        return self._with_resume(session, task_turn, intent)

    def _with_resume(self, session: dict[str, Any], task_turn: TaskTurn, intent: IntentResult) -> TurnResult:
        state = task_turn.to_state()
        reply = task_turn.reply_text
        quick = task_turn.quick_replies
        if task_turn.status in {"completed", "cancelled", "failed"}:
            resumed = self.task_engine.resume_top(int(session["id"]))
            if resumed:
                reply += "\n\n" + resumed.reply_text
                quick = resumed.quick_replies
                state = resumed.to_state()
        return TurnResult(reply, self._intent_dict(intent), state, task_turn.references,
                          quick, task_turn.actions)

    def _answer_retrieval(self, intent: IntentResult, text: str) -> TurnResult:
        if intent.chosen == "policy_faq":
            hits = self.retrieval.search_faq(text)
            if not hits:
                hits = self.retrieval.search_kb(text, top_k=3)
            answer = self.retrieval.compose_faq_answer(text, hits)
        else:
            hits = self.retrieval.search_kb(text)
            answer = self.retrieval.compose_kb_answer(text, hits)
        quick = [{"label": "转人工", "send": "转人工"},
                 {"label": "查订单", "send": "帮我查一下订单 ORD202601010001"}]
        return TurnResult(answer.text, self._intent_dict(intent), None,
                          [h.to_dict() for h in hits], quick)

    def _handoff(self, session: dict[str, Any], user_id: int, text: str,
                 active: dict[str, Any] | None) -> TurnResult:
        result: HandoffResult = self.handoff_service.handoff(
            session, user_id, reason=text or "用户主动要求人工", task=active,
            ticket_type="refund" if active and active.get("task_type") == "refund_request" and active.get("slots", {}).get("refundId") else "after_sales",
        )
        if result.status == "created":
            reply = f"已为你创建售后工单，工单号 **{result.ticket_no}**。客服会结合对话摘要和订单信息跟进。"
            quick = [{"label": "结束会话", "action": "close"}]
        elif result.status == "no_ticket":
            reply = (f"已记录转人工请求。人工客服联系方式：{result.contact}。"
                     "如果方便，补充订单号后我可以为你创建售后工单。")
            quick = [{"label": "继续咨询", "action": "continue"}]
        else:
            reply = f"转人工请求已记录，但工单创建遇到问题。请通过人工客服联系：{result.contact or '平台客服'}"
            quick = [{"label": "继续咨询", "action": "continue"}]
        return TurnResult(reply, {"code": "human_handoff", "confidence": 0.95}, None,
                          quick_replies=quick, handoff=result.to_dict())

    def _state(self, task: dict[str, Any] | None) -> dict[str, Any] | None:
        if not task:
            return None
        return {
            "taskId": task["id"], "taskType": task["task_type"], "status": task["status"],
            "slots": task.get("slots", {}), "missingSlots": task.get("missing_slots", []),
            "confirmSummary": task.get("confirm_summary"),
        }

    @staticmethod
    def _intent_dict(intent: IntentResult) -> dict[str, Any]:
        return {"code": intent.chosen, "confidence": intent.confidence,
                "route": intent.route, "candidates": intent.candidates}

    def _log_intent(self, session: dict[str, Any], message_id: int | None, raw_text: str,
                    intent: IntentResult, started: float) -> None:
        self.db.execute(
            text(
                """
                INSERT INTO cs_intent_log
                  (session_id, message_id, raw_text, candidates_json, chosen_intent,
                   confidence, route, model, latency_ms, rule_override_reason, created_at)
                VALUES
                  (:session_id, :message_id, :raw_text, :candidates, :chosen,
                   :confidence, :route, :model, :latency, :reason, :created_at)
                """
            ),
            {
                "session_id": session["id"],
                "message_id": message_id,
                "raw_text": raw_text[:2000],
                "candidates": dump_json(intent.candidates),
                "chosen": intent.chosen,
                "confidence": intent.confidence,
                "route": intent.route,
                "model": "rules",
                "latency": int((time.perf_counter() - started) * 1000),
                "reason": intent.rule_override_reason,
                "created_at": now_str(),
            },
        )
