"""Task flow engine for the five business tasks and handoff context.

The engine is driven by the published flow definition for prompts and required
slots, while task-specific orchestration (order lookup, eligibility, refund
creation) lives in small handlers below. This keeps the core loop generic while
making the MVP business rules explicit and testable.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

from sqlalchemy.orm import Session

from app.api.errors import AppError
from app.config import get_settings
from app.db import dump_json, now_str
from app.modules.edudata.client import get_edudata_client
from app.modules.edudata.models import EduDataError
from app.modules.intent.classifier import is_cancel, is_confirm
from app.modules.taskflow.repository import TaskRepository
from app.observability.context import current_trace_id

DEFAULT_PROMPTS = {
    "orderNo": "请提供订单号，例如 ORD202601010001。",
    "orderItemId": "这笔订单包含多门课程，请选择需要退款的课程。",
    "refundType": "请选择退款类型：时间冲突、课程不符合预期、个人原因或重复购买。",
    "refundReason": "请简单说明退款原因（2–200 字）。",
    "applyAmount": "本次可退金额为 ¥{refundable}，是否全额退款？也可以输入部分退款金额。",
    "cohortKeyword": "你想查看哪个班次的学习进度？",
    "cohortId": "请选择要查看的班次。",
    "keyword": "你想了解哪门课程？",
    "ticketType": "请选择工单类型：售后咨询、投诉反馈或退费申请。",
    "ticketContent": "请描述遇到的问题（5–1000 字）。",
    "priorityLevel": "是否紧急？默认按普通优先级处理。",
}

REFUND_TYPE_WORDS = {
    "时间冲突": "schedule_conflict",
    "冲突": "schedule_conflict",
    "不符合预期": "course_unsatisfied",
    "课程不好": "course_unsatisfied",
    "个人原因": "personal_reason",
    "不想学": "personal_reason",
    "重复购买": "duplicate_purchase",
    "买重": "duplicate_purchase",
}


def _to_float(text: str) -> float | None:
    match = re.search(r"(\d+(?:\.\d{1,2})?)", text.replace(",", ""))
    return float(match.group(1)) if match else None


@dataclass
class TaskTurn:
    task: dict[str, Any]
    reply_text: str
    quick_replies: list[dict[str, Any]] = field(default_factory=list)
    references: list[dict[str, Any]] = field(default_factory=list)
    actions: list[dict[str, Any]] = field(default_factory=list)

    @property
    def status(self) -> str:
        return self.task["status"]

    def to_state(self) -> dict[str, Any]:
        return {
            "taskId": self.task["id"],
            "taskType": self.task["task_type"],
            "status": self.task["status"],
            "slots": self.task.get("slots", {}),
            "missingSlots": self.task.get("missing_slots", []),
            "confirmSummary": self.task.get("confirm_summary"),
        }


class TaskEngine:
    def __init__(self, db: Session, edudata=None) -> None:
        self.db = db
        self.edudata = edudata or get_edudata_client()
        self.repo = TaskRepository(db)
        self.settings = get_settings()

    # ---------------- public ----------------
    def start_task(self, session_id: int, user_id: int, task_type: str,
                   text: str, entities: dict[str, Any] | None = None) -> TaskTurn:
        flow = self.repo.get_flow(task_type)
        if not flow:
            raise AppError("CS_FLOW_NOT_PUBLISHED", "该任务流程尚未发布")
        _flow_id, version_id, definition = flow
        required = [s["code"] for s in definition.get("slots", []) if s.get("required")]
        task = self.repo.create_task(session_id, task_type, version_id, required)
        self.repo.set_session_task(session_id, task["id"])
        slots = dict(entities or {})
        # Prefill safe slot values from the initial message; free text reasons are
        # deferred until the reason prompt to avoid capturing the whole sentence.
        for key in ("orderNo", "refundType", "cohortId", "cohortKeyword", "keyword", "ticketType"):
            if slots.get(key):
                task["slots"][key] = slots[key]
        if slots.get("fullRefund"):
            task["slots"]["__full_refund"] = True
        task = self.repo.update_task(task["id"], slots=task["slots"])
        return self._advance(task, user_id, text, entities or {}, initial=True, definition=definition)

    def handle_turn(self, task: dict[str, Any], user_id: int, text: str,
                    entities: dict[str, Any] | None = None) -> TaskTurn:
        flow = self.repo.get_flow(task["task_type"])
        definition = flow[2] if flow else {}
        return self._advance(task, user_id, text, entities or {}, initial=False, definition=definition)

    def cancel_task(self, task_id: int) -> dict[str, Any]:
        try:
            task = self.repo.cancel_task(task_id)
        except ValueError as exc:
            raise AppError("CS_TASK_NOT_CANCELLABLE", str(exc)) from exc
        self.repo.set_session_task(task["session_id"], None)
        return task

    def suspend_current(self, task: dict[str, Any]) -> dict[str, Any]:
        position = self.repo.max_stack_position(task["session_id"]) + 1
        if position > 3:
            raise AppError("CS_TASK_STACK_FULL")
        now = now_str()
        updated = self.repo.update_task(task["id"], status="suspended", stack_position=position,
                                        last_event_at=now)
        self.repo.add_event(task["id"], "suspended", {"stackPosition": position})
        return updated

    def resume_top(self, session_id: int) -> TaskTurn | None:
        stack = self.repo.get_stack(session_id)
        if not stack:
            return None
        task = stack[0]
        slots = dict(task.get("slots", {}))
        awaiting = slots.get("__awaiting")
        now = now_str()
        task = self.repo.update_task(task["id"], status="collecting", clear_stack=True,
                                     slots=slots, last_event_at=now)
        self.repo.add_event(task["id"], "resumed", {})
        self.repo.set_session_task(session_id, task["id"])
        missing = task.get("missing_slots", [])
        prompt_code = awaiting or (missing[0] if missing else None)
        if prompt_code:
            refundable = slots.get("refundableAmount")
            prompt = self._prompt(definition={}, code=prompt_code,
                                  refundable=f"{float(refundable):.2f}" if refundable is not None else "")
        else:
            prompt = "请继续补充相关信息，或回复「取消」退出。"
        return TaskTurn(task, f"已回到之前的「{task['task_type']}」任务。{prompt}",
                        quick_replies=[{"label": "取消任务", "action": "cancel"}])

    # ---------------- advance ----------------
    def _advance(self, task: dict[str, Any], user_id: int, text: str,
                 entities: dict[str, Any], *, initial: bool, definition: dict[str, Any]) -> TaskTurn:
        task["__required"] = [s["code"] for s in (definition or {}).get("slots", []) if s.get("required")]
        if is_cancel(text) and not initial:
            task = self.cancel_task(task["id"])
            return TaskTurn(task, "已取消当前任务，没有产生业务写入。")
        if task["task_type"] == "order_query":
            return self._advance_order(task, user_id, text, entities, definition)
        if task["task_type"] == "learning_progress":
            return self._advance_learning(task, user_id, text, entities, definition)
        if task["task_type"] == "course_consult":
            return self._advance_course(task, user_id, text, entities, definition)
        if task["task_type"] == "refund_request":
            return self._advance_refund(task, user_id, text, entities, definition)
        if task["task_type"] == "ticket_create":
            return self._advance_ticket(task, user_id, text, entities, definition)
        return TaskTurn(task, "暂时无法处理这个任务。")

    def _prompt(self, *, definition: dict[str, Any], code: str, **kwargs: Any) -> str:
        for slot in (definition or {}).get("slots", []):
            if slot.get("code") == code and slot.get("prompt"):
                return str(slot["prompt"]).format(**kwargs)
        return DEFAULT_PROMPTS.get(code, "请补充相关信息。").format(**kwargs)

    @staticmethod
    def _merge_slots(task: dict[str, Any]) -> list[str]:
        required = task.get("__required", [])
        return [x for x in required if task.get("slots", {}).get(x) in (None, "", [])]

    def _store(self, task: dict[str, Any], slots: dict[str, Any], missing: list[str] | None = None,
               status: str | None = None, result: Any = None, confirm: Any = None,
               stack_position: int | None = None, ended: bool = False) -> dict[str, Any]:
        now = now_str()
        if missing is None:
            required = task.get("__required", [])
            missing = [x for x in required if slots.get(x) in (None, "", [])] if required else task.get("missing_slots", [])
        task = self.repo.update_task(
            task["id"], status=status or task["status"], slots=slots,
            missing_slots=missing,
            result=result if result is not None else task.get("result"),
            confirm_summary=confirm if confirm is not None else task.get("confirm_summary"),
            stack_position=stack_position,
            ended_at=now if ended else None,
            last_event_at=now,
        )
        return task

    def _ask(self, task: dict[str, Any], slot: str, text: str,
             quick: list[dict[str, Any]] | None = None) -> TaskTurn:
        slots = dict(task.get("slots", {}))
        slots["__awaiting"] = slot
        task = self._store(task, slots)
        return TaskTurn(task, text, quick or [{"label": "取消任务", "action": "cancel"}])

    def _finish(self, task: dict[str, Any], reply: str, result: dict[str, Any],
                quick: list[dict[str, Any]] | None = None,
                references: list[dict[str, Any]] | None = None,
                actions: list[dict[str, Any]] | None = None) -> TaskTurn:
        slots = dict(task.get("slots", {}))
        slots.pop("__awaiting", None)
        task = self._store(task, slots, missing=[], status="completed", result=result, ended=True)
        self.repo.add_event(task["id"], "execute_succeeded", result)
        self.repo.set_session_task(task["session_id"], None)
        return TaskTurn(task, reply, quick or [], references or [], actions or [])

    def _fail(self, task: dict[str, Any], reply: str, result: dict[str, Any],
              quick: list[dict[str, Any]] | None = None) -> TaskTurn:
        slots = dict(task.get("slots", {}))
        slots.pop("__awaiting", None)
        task = self._store(task, slots, status="failed", result=result, ended=True)
        self.repo.add_event(task["id"], "execute_failed", result)
        self.repo.set_session_task(task["session_id"], None)
        return TaskTurn(task, reply, quick or [{"label": "转人工", "action": "handoff"},
                                                {"label": "重新开始", "action": "restart"}])

    # ---------------- order query ----------------
    def _advance_order(self, task, user_id, text, entities, definition):
        slots = dict(task.get("slots", {}))
        task["slots"] = slots
        if slots.get("__awaiting") == "orderNo" and entities.get("orderNo"):
            slots["orderNo"] = entities["orderNo"]
        order_no = slots.get("orderNo") or entities.get("orderNo")
        if not order_no:
            return self._ask(task, "orderNo", self._prompt(definition=definition, code="orderNo"))
        slots["orderNo"] = order_no
        candidates = slots.get("candidateOrderIds") or []
        if candidates:
            chosen = None
            for oid in candidates:
                if str(oid) in text or str(candidates.index(oid) + 1) in text:
                    chosen = oid
                    break
            if chosen is None:
                return self._ask(task, "orderNo", "请选择要查询的订单：\n" +
                                 "\n".join(f"{i + 1}. 订单 {oid}" for i, oid in enumerate(candidates)),
                                 [{"label": f"订单 {oid}", "send": str(oid)} for oid in candidates[:4]])
            slots.pop("candidateOrderIds", None)
            try:
                detail = self.edudata.get_order(user_id, int(chosen))
            except EduDataError as exc:
                return self._fail(task, f"订单详情查询失败：{exc.message}", {"error": exc.code})
            return self._finish_order_detail(task, detail)
        try:
            orders = self.edudata.list_my_orders(user_id, order_no=order_no)["list"]
        except EduDataError as exc:
            return self._fail(task, f"订单查询失败：{exc.message}", {"error": exc.code})
        if not orders:
            attempts = int(slots.get("__order_attempts", 0)) + 1
            slots["__order_attempts"] = attempts
            task = self._store(task, slots)
            if attempts >= 2:
                return self._fail(task, "连续两次没有查到这笔订单。请核对订单号，或转人工协助。",
                                  {"error": "ORDER_NOT_FOUND"})
            return self._ask(task, "orderNo", "没查到这笔订单，请核对订单号后再试，例如 ORD202601010001。")
        if len(orders) > 1:
            slots["candidateOrderIds"] = [o["id"] for o in orders]
            task = self._store(task, slots)
            lines = [f"{i + 1}. {o['orderNo']} · {o.get('institutionName', '')} · {o.get('statusCode', '')}"
                     for i, o in enumerate(orders)]
            return TaskTurn(task, "这个订单号命中了多笔订单，请选择：\n" + "\n".join(lines),
                            [{"label": f"订单 {o['id']}", "send": str(o["id"])} for o in orders[:4]])
        order = orders[0]
        try:
            detail = self.edudata.get_order(user_id, order["id"])
        except EduDataError as exc:
            return self._fail(task, f"订单详情查询失败：{exc.message}", {"error": exc.code})
        return self._finish_order_detail(task, detail)

    def _finish_order_detail(self, task, detail: dict[str, Any]) -> TaskTurn:
        item = (detail.get("items") or [{}])[0]
        amount = float(detail.get("paidAmount") or 0)
        reply = (f"查到订单 **{detail['orderNo']}**，状态为「{detail.get('statusCode')}」。\n"
                 f"课程：{item.get('seriesName', '—')} · {item.get('cohortName', '—')}\n"
                 f"实付金额 ¥{amount:.2f}；支付时间 {detail.get('paidAt') or '—'}。")
        refs = [{"sourceType": "business", "sourceId": str(detail["id"]), "title": f"订单 {detail['orderNo']}"}]
        return self._finish(task, reply, {"orderId": detail["id"], "orderNo": detail["orderNo"],
                                         "statusCode": detail.get("statusCode")}, references=refs)

    # ---------------- learning progress ----------------
    def _advance_learning(self, task, user_id, text, entities, definition):
        slots = dict(task.get("slots", {}))
        task["slots"] = slots
        keyword = slots.get("cohortKeyword") or entities.get("cohortKeyword") or (
            text if task.get("slots", {}).get("__awaiting") == "cohortId" else None)
        cohort_id = slots.get("cohortId") or entities.get("cohortId")
        if not cohort_id and slots.get("__awaiting") == "cohortId":
            numeric = _to_float(text)
            if numeric is not None:
                cohort_id = int(numeric)
        if not cohort_id:
            try:
                cohorts = self.edudata.list_my_cohorts(user_id, keyword=keyword)["list"]
            except EduDataError as exc:
                return self._fail(task, f"班次查询失败：{exc.message}", {"error": exc.code})
            if not cohorts:
                return self._fail(task, "没有查到你的班次报名记录，请核对班次名称，或转人工。",
                                  {"error": "COHORT_REL_NOT_FOUND"})
            if len(cohorts) > 1:
                slots["__awaiting"] = "cohortId"
                task = self._store(task, slots)
                lines = [f"{i + 1}. {c['seriesName']} · {c['cohortName']}（{c['status']}）"
                         for i, c in enumerate(cohorts[:5])]
                return TaskTurn(task, "找到多个班次，请选择：\n" + "\n".join(lines),
                                [{"label": c["cohortName"], "send": str(c["cohortId"])} for c in cohorts[:4]])
            cohort_id = cohorts[0]["cohortId"]
        slots["cohortId"] = int(cohort_id)
        try:
            progress = self.edudata.get_cohort_progress(user_id, int(cohort_id))
        except EduDataError as exc:
            return self._fail(task, f"学习进度查询失败：{exc.message}", {"error": exc.code})
        att = progress.get("attendance", {})
        video = progress.get("video", {})
        homework = progress.get("homework", {})
        exam = progress.get("exam", {})
        reply = (f"学习进度：考勤 {att.get('present', 0)}/{att.get('total', 0)} 课次，"
                 f"视频 {video.get('percent', 0)}%，作业 {homework.get('submitted', 0)}/{homework.get('total', 0)} 次，"
                 f"考试 {exam.get('participated', 0)}/{exam.get('total', 0)} 场。\n"
                 f"最近学习：{progress.get('recent', '暂无记录')}。")
        refs = [{"sourceType": "business", "sourceId": str(cohort_id), "title": f"班次 {cohort_id}"}]
        return self._finish(task, reply, {"cohortId": int(cohort_id), "progress": progress}, references=refs)

    # ---------------- course consult ----------------
    def _advance_course(self, task, user_id, text, entities, definition):
        slots = dict(task.get("slots", {}))
        task["slots"] = slots
        awaiting = slots.get("__awaiting")
        keyword = slots.get("keyword") or entities.get("keyword")
        if not keyword and awaiting == "keyword" and text.strip():
            keyword = text.strip()
        if not keyword and awaiting != "seriesId":
            return self._ask(task, "keyword", self._prompt(definition=definition, code="keyword"))
        if not keyword:
            keyword = text
        slots["keyword"] = keyword
        candidates = slots.get("candidateSeriesIds") or []
        if candidates and task.get("slots", {}).get("__awaiting") == "seriesId":
            chosen = None
            for sid in candidates:
                if str(sid) in text:
                    chosen = sid
                    break
            if chosen is None:
                return self._ask(task, "seriesId", "请选择课程：\n" +
                                 "\n".join(f"{i + 1}. 课程 {sid}" for i, sid in enumerate(candidates)),
                                 [{"label": f"课程 {sid}", "send": str(sid)} for sid in candidates[:4]])
            try:
                series = self.edudata.get_series(int(chosen), user_id)
                cohorts = self.edudata.list_cohorts(int(chosen), user_id)
            except EduDataError as exc:
                return self._fail(task, f"课程查询失败：{exc.message}", {"error": exc.code})
            return self._finish_course(task, series, cohorts)
        try:
            result = self.edudata.list_series(keyword=keyword)
        except EduDataError as exc:
            return self._fail(task, f"课程检索失败：{exc.message}", {"error": exc.code})
        rows = result.get("list", [])
        if not rows:
            return self._fail(task, "没有找到相关课程，可以换一个关键词，或转人工推荐。", {"error": "SERIES_NOT_FOUND"})
        if len(rows) == 1 or any(str(rows[0]["id"]) == text.strip() for _ in [0]):
            try:
                series = self.edudata.get_series(int(rows[0]["id"]), user_id)
                cohorts = self.edudata.list_cohorts(int(rows[0]["id"]), user_id)
            except EduDataError as exc:
                return self._fail(task, f"课程详情查询失败：{exc.message}", {"error": exc.code})
            return self._finish_course(task, series, cohorts)
        slots["candidateSeriesIds"] = [r["id"] for r in rows[:5]]
        slots["__awaiting"] = "seriesId"
        task = self._store(task, slots)
        lines = [f"{i + 1}. {r['title']} · {r.get('mode', '')} · {r.get('rating', '')} 分"
                 for i, r in enumerate(rows[:5])]
        return TaskTurn(task, "找到这些相关课程，请选择：\n" + "\n".join(lines),
                        [{"label": r["title"], "send": str(r["id"])} for r in rows[:4]])

    def _finish_course(self, task, series: dict[str, Any], cohorts: list[dict[str, Any]]) -> TaskTurn:
        lines = [f"**{series.get('title')}** · {series.get('mode')} · {series.get('rating')} 分",
                 series.get("tagline", "")]
        for c in cohorts[:3]:
            lines.append(f"· {c['name']}：{c['startDate']} 开班，¥{float(c['price']):.2f}，剩 {c['remaining']} 个名额")
        refs = [{"sourceType": "business", "sourceId": str(series["id"]), "title": f"课程 {series['title']}"}]
        return self._finish(task, "\n".join(lines), {"seriesId": series["id"], "cohorts": cohorts}, references=refs)

    # ---------------- refund ----------------
    def _advance_refund(self, task, user_id, text, entities, definition):
        slots = dict(task.get("slots", {}))
        task["slots"] = slots
        if task["status"] == "confirming":
            if is_confirm(text):
                return self._execute_refund(task, user_id)
            # Allow the user to edit amount/type/reason in the confirmation turn.
            if entities.get("applyAmount"):
                slots["applyAmount"] = float(entities["applyAmount"])
            if entities.get("refundType"):
                slots["refundType"] = entities["refundType"]
            if entities.get("refundType") or entities.get("applyAmount"):
                task = self._store(task, slots)
                return self._confirm_refund(task, definition)
            return TaskTurn(task, "请确认退款摘要：回复「确认提交」后提交，回复「取消」可退出。",
                            [{"label": "确认提交", "action": "confirm"},
                             {"label": "取消", "action": "cancel"}])

        awaiting = slots.get("__awaiting")
        if awaiting == "orderNo":
            if entities.get("orderNo"):
                slots["orderNo"] = entities["orderNo"]
            else:
                return self._ask(task, "orderNo", "请提供需要退款的订单号，例如 ORD202601010001。")
        if not slots.get("orderNo"):
            if entities.get("orderNo"):
                slots["orderNo"] = entities["orderNo"]
            else:
                return self._ask(task, "orderNo", self._prompt(definition=definition, code="orderNo"))
        if slots.get("candidateOrderIds"):
            chosen = None
            for oid in slots["candidateOrderIds"]:
                if str(oid) in text:
                    chosen = oid
                    break
            if chosen is None:
                return self._ask(task, "orderNo", "请选择订单：\n" + "\n".join(f"{i + 1}. 订单 {oid}" for i, oid in enumerate(slots["candidateOrderIds"])),
                                 [{"label": f"订单 {oid}", "send": str(oid)} for oid in slots["candidateOrderIds"][:4]])
            slots["orderId"] = chosen
            slots["orderResolved"] = True
            slots.pop("candidateOrderIds", None)
            try:
                detail = self.edudata.get_order(user_id, int(chosen))
            except EduDataError as exc:
                return self._fail(task, f"订单详情查询失败：{exc.message}", {"error": exc.code})
            items = detail.get("items") or []
            if not items:
                return self._fail(task, "订单没有可关联的课程明细。", {"error": "ORDER_ITEM_NOT_FOUND"})
            if len(items) > 1:
                slots["__awaiting"] = "orderItemId"
                task = self._store(task, slots)
                lines = [f"{i + 1}. {it['seriesName']} · {it['cohortName']} · ¥{float(it['payableAmount']):.2f}"
                         for i, it in enumerate(items)]
                return TaskTurn(task, "这笔订单包含多门课程，请选择要退款的课程：\n" + "\n".join(lines),
                                [{"label": it["seriesName"], "send": str(it["orderItemId"])} for it in items[:4]])
            slots["orderItemId"] = items[0]["orderItemId"]
            slots["studentId"] = items[0].get("studentId")
        if not slots.get("orderResolved"):
            try:
                orders = self.edudata.list_my_orders(user_id, order_no=slots["orderNo"])["list"]
            except EduDataError as exc:
                return self._fail(task, f"订单查询失败：{exc.message}", {"error": exc.code})
            if not orders:
                return self._fail(task, "没查到这笔订单，请核对订单号后再试。", {"error": "ORDER_NOT_FOUND"})
            if len(orders) > 1:
                slots["candidateOrderIds"] = [o["id"] for o in orders]
                task = self._store(task, slots)
                lines = [f"{i + 1}. {o['orderNo']} · {o.get('institutionName', '')}"
                         for i, o in enumerate(orders)]
                return TaskTurn(task, "这个订单号命中了多笔订单，请选择：\n" + "\n".join(lines),
                                [{"label": f"订单 {o['id']}", "send": str(o["id"])} for o in orders[:4]])
            slots["orderId"] = orders[0]["id"]
            slots["orderResolved"] = True
            detail = self.edudata.get_order(user_id, orders[0]["id"])
            items = detail.get("items") or []
            if not items:
                return self._fail(task, "订单没有可关联的课程明细。", {"error": "ORDER_ITEM_NOT_FOUND"})
            if len(items) > 1:
                slots["__awaiting"] = "orderItemId"
                task = self._store(task, slots)
                lines = [f"{i + 1}. {it['seriesName']} · {it['cohortName']} · ¥{float(it['payableAmount']):.2f}"
                         for i, it in enumerate(items)]
                return TaskTurn(task, "这笔订单包含多门课程，请选择要退款的课程：\n" + "\n".join(lines),
                                [{"label": it["seriesName"], "send": str(it["orderItemId"])} for it in items[:4]])
            slots["orderItemId"] = items[0]["orderItemId"] if items else None
            slots["studentId"] = items[0].get("studentId") if items else None
        if not slots.get("orderItemId"):
            item_choice = _to_float(text)
            if awaiting == "orderItemId" and item_choice is not None:
                slots["orderItemId"] = int(item_choice)
            else:
                return self._ask(task, "orderItemId", self._prompt(definition=definition, code="orderItemId"))
        if not slots.get("eligibility"):
            try:
                eligibility = self.edudata.get_refund_eligibility(user_id, int(slots["orderItemId"]))
            except EduDataError as exc:
                return self._fail(task, f"退款资格查询失败：{exc.message}", {"error": exc.code})
            slots["eligibility"] = eligibility
            if eligibility.get("hasPendingRefund"):
                return self._fail(task, "这笔订单明细已有退款申请在处理中，不需要重复提交。",
                                  {"error": "REFUND_IN_PROGRESS"})
            if eligibility.get("ineligibilityReason"):
                return self._fail(task, f"当前不能退款：{eligibility['ineligibilityReason']}。",
                                  {"error": "ORDER_ITEM_NOT_REFUNDABLE"})
            slots["refundableAmount"] = float(eligibility["refundableAmount"])
        if not slots.get("refundType"):
            if entities.get("refundType"):
                slots["refundType"] = entities["refundType"]
            else:
                for word, code in REFUND_TYPE_WORDS.items():
                    if word in text:
                        slots["refundType"] = code
                        break
            if not slots.get("refundType"):
                return self._ask(task, "refundType", self._prompt(definition=definition, code="refundType"))
        if not slots.get("refundReason"):
            if awaiting == "refundReason" and len(text.strip()) >= 2:
                slots["refundReason"] = text.strip()[:200]
            else:
                return self._ask(task, "refundReason", self._prompt(definition=definition, code="refundReason"))
        if slots.get("applyAmount") in (None, ""):
            if slots.get("__full_refund") or "全额" in text or "全部" in text:
                slots["applyAmount"] = slots["refundableAmount"]
            elif entities.get("applyAmount"):
                slots["applyAmount"] = float(entities["applyAmount"])
            else:
                return self._ask(task, "applyAmount",
                                 self._prompt(definition=definition, code="applyAmount",
                                              refundable=f"{slots['refundableAmount']:.2f}"),
                                 [{"label": "全额退款", "send": "全额退款"}])
        amount = float(slots["applyAmount"])
        if amount <= 0 or amount > float(slots["refundableAmount"]) + 1e-6:
            slots.pop("applyAmount", None)
            task = self._store(task, slots)
            return self._ask(task, "applyAmount", f"申请金额必须在 0–{slots['refundableAmount']:.2f} 元之间，请重新输入。")
        task = self._store(task, slots)
        return self._confirm_refund(task, definition)

    def _confirm_refund(self, task, definition) -> TaskTurn:
        slots = dict(task.get("slots", {}))
        summary = {
            "orderNo": slots.get("orderNo"),
            "orderItemId": slots.get("orderItemId"),
            "refundType": slots.get("refundType"),
            "refundReason": slots.get("refundReason"),
            "applyAmount": float(slots.get("applyAmount", 0)),
        }
        slots.pop("__awaiting", None)
        task = self._store(task, slots, status="confirming", confirm=summary, missing=[])
        self.repo.add_event(task["id"], "confirm_shown", summary)
        type_names = {"schedule_conflict": "时间冲突", "course_unsatisfied": "课程不符合预期",
                      "personal_reason": "个人原因", "duplicate_purchase": "重复购买"}
        reply = (f"请确认退款申请：\n订单 {summary['orderNo']}；退款类型：{type_names.get(summary['refundType'], summary['refundType'])}；"
                 f"原因：{summary['refundReason']}；申请金额 ¥{summary['applyAmount']:.2f}。\n"
                 "提交后由机构审批，预计 1–3 个工作日反馈。")
        return TaskTurn(task, reply,
                        [{"label": "确认提交", "action": "confirm"},
                         {"label": "取消", "action": "cancel"}])

    def _execute_refund(self, task, user_id) -> TaskTurn:
        slots = dict(task.get("slots", {}))
        task = self._store(task, slots, status="executing")
        self.repo.add_event(task["id"], "execute_started", {})
        key = f"refund:{task['session_id']}:{task['id']}:{slots.get('orderItemId')}"
        try:
            refund = self.edudata.create_refund_request(
                user_id=user_id, order_item_id=int(slots["orderItemId"]), idempotency_key=key,
                refund_type=str(slots["refundType"]), reason=str(slots["refundReason"]),
                amount=float(slots["applyAmount"]),
            )
        except EduDataError as exc:
            code = exc.code
            if code == "REFUND_IN_PROGRESS":
                return self._fail(task, "这笔订单明细已有退款申请在处理中，不需要重复提交。", {"error": code})
            if code == "REFUND_AMOUNT_EXCEEDED":
                return self._fail(task, "申请金额超过可退余额，请重新核对金额。", {"error": code})
            return self._fail(task, "提交退款申请时遇到问题，结果待确认。请稍后查询退款进度，不要重复提交。",
                              {"error": code})
        slots["refundId"] = refund.get("id")
        slots["refundNo"] = refund.get("refundNo")
        task = self._store(task, slots, status="completed", result=refund, ended=True)
        self.repo.add_event(task["id"], "execute_succeeded", refund)
        self.repo.set_session_task(task["session_id"], None)
        reply = (f"退款申请已提交。申请编号 **{refund.get('refundNo')}**，当前状态「{refund.get('statusName', '审核中')}」。"
                 "审批由机构完成，最终结果以机构通知为准。")
        return TaskTurn(task, reply,
                        [{"label": "查看退款进度", "action": "refund_status"},
                         {"label": "结束会话", "action": "close"}],
                        [{"sourceType": "business", "sourceId": str(refund.get("id")), "title": f"退款申请 {refund.get('refundNo')}"}],
                        [{"actionType": "refund.create", "success": True, "result": refund}])

    # ---------------- ticket ----------------
    def _advance_ticket(self, task, user_id, text, entities, definition):
        slots = dict(task.get("slots", {}))
        task["slots"] = slots
        awaiting = slots.get("__awaiting")
        if task["status"] == "confirming":
            if is_confirm(text):
                return self._execute_ticket(task, user_id)
            return TaskTurn(task, "请确认工单摘要：回复「确认提交」后创建工单，回复「取消」可退出。",
                            [{"label": "确认提交", "action": "confirm"},
                             {"label": "取消", "action": "cancel"}])
        if not slots.get("ticketType"):
            if entities.get("ticketType"):
                slots["ticketType"] = entities["ticketType"]
            elif "售后" in text:
                slots["ticketType"] = "after_sales"
            elif "投诉" in text:
                slots["ticketType"] = "complaint"
            elif "退款" in text or "退费" in text:
                slots["ticketType"] = "refund"
            else:
                return self._ask(task, "ticketType", self._prompt(definition=definition, code="ticketType"),
                                 [{"label": "售后咨询", "send": "售后咨询"},
                                  {"label": "投诉反馈", "send": "投诉反馈"},
                                  {"label": "退费申请", "send": "退费申请"}])
        if not slots.get("orderNo"):
            if entities.get("orderNo"):
                slots["orderNo"] = entities["orderNo"]
            else:
                return self._ask(task, "orderNo", "请提供相关订单号，例如 ORD202601010001。")
        if slots.get("candidateOrderIds"):
            chosen = None
            for oid in slots["candidateOrderIds"]:
                if str(oid) in text:
                    chosen = oid
                    break
            if chosen is None:
                return self._ask(task, "orderNo", "请选择订单：\n" + "\n".join(f"{i + 1}. 订单 {oid}" for i, oid in enumerate(slots["candidateOrderIds"])),
                                 [{"label": f"订单 {oid}", "send": str(oid)} for oid in slots["candidateOrderIds"][:4]])
            slots["orderId"] = chosen
            slots["orderResolved"] = True
            slots.pop("candidateOrderIds", None)
            try:
                detail = self.edudata.get_order(user_id, int(chosen))
            except EduDataError as exc:
                return self._fail(task, f"订单详情查询失败：{exc.message}", {"error": exc.code})
            items = detail.get("items") or []
            if not items:
                return self._fail(task, "订单没有可关联的课程明细。", {"error": "ORDER_ITEM_NOT_FOUND"})
            if len(items) > 1:
                slots["__awaiting"] = "orderItemId"
                task = self._store(task, slots)
                lines = [f"{i + 1}. {it['seriesName']} · {it['cohortName']} · ¥{float(it['payableAmount']):.2f}"
                         for i, it in enumerate(items)]
                return TaskTurn(task, "这笔订单包含多门课程，请选择要退款的课程：\n" + "\n".join(lines),
                                [{"label": it["seriesName"], "send": str(it["orderItemId"])} for it in items[:4]])
            slots["orderItemId"] = items[0]["orderItemId"]
            slots["studentId"] = items[0].get("studentId")
        if not slots.get("orderResolved"):
            try:
                orders = self.edudata.list_my_orders(user_id, order_no=slots["orderNo"])["list"]
            except EduDataError as exc:
                return self._fail(task, f"订单查询失败：{exc.message}", {"error": exc.code})
            if not orders:
                return self._fail(task, "没查到这笔订单，请核对订单号。", {"error": "ORDER_NOT_FOUND"})
            if len(orders) > 1:
                slots["candidateOrderIds"] = [o["id"] for o in orders]
                task = self._store(task, slots)
                return TaskTurn(task, "这个订单号命中了多笔订单，请选择：\n" +
                                "\n".join(f"{i + 1}. {o['orderNo']} · {o.get('institutionName', '')}" for i, o in enumerate(orders)),
                                [{"label": f"订单 {o['id']}", "send": str(o["id"])} for o in orders[:4]])
            detail = self.edudata.get_order(user_id, orders[0]["id"])
            items = detail.get("items") or []
            if not items:
                return self._fail(task, "订单没有可关联的课程明细。", {"error": "ORDER_ITEM_NOT_FOUND"})
            if len(items) > 1:
                slots["__awaiting"] = "orderItemId"
                slots["orderResolved"] = True
                slots["orderId"] = detail["id"]
                task = self._store(task, slots)
                return TaskTurn(task, "这笔订单包含多门课程，请选择关联课程：\n" +
                                "\n".join(f"{i + 1}. {it['seriesName']} · {it['cohortName']}" for i, it in enumerate(items)),
                                [{"label": it["seriesName"], "send": str(it["orderItemId"])} for it in items[:4]])
            slots["orderItemId"] = items[0]["orderItemId"]
            slots["studentId"] = items[0].get("studentId")
            slots["seriesName"] = items[0].get("seriesName")
            slots["orderResolved"] = True
        if not slots.get("orderItemId"):
            value = _to_float(text)
            if awaiting == "orderItemId" and value:
                slots["orderItemId"] = int(value)
            else:
                return self._ask(task, "orderItemId", "请选择需要关联的课程。")
        if not slots.get("ticketContent"):
            if awaiting == "ticketContent" and len(text.strip()) >= 5:
                slots["ticketContent"] = text.strip()[:1000]
            else:
                return self._ask(task, "ticketContent", self._prompt(definition=definition, code="ticketContent"))
        slots.setdefault("ticketTitle", f"{slots.get('ticketType', '售后')}-{slots.get('seriesName', '课程')}")
        if not slots.get("refundRequestId") and slots.get("ticketType") == "refund":
            try:
                refunds = self.edudata.list_refund_requests(user_id, order_item_id=int(slots["orderItemId"]))["list"]
                if refunds:
                    slots["refundRequestId"] = refunds[0]["id"]
            except EduDataError:
                pass
            if not slots.get("refundRequestId"):
                return self._fail(task, "退款类工单需要先生成退款申请。请先提交退款申请，再回来创建工单。",
                                  {"error": "MISSING_REFUND_REQUEST"},
                                  [{"label": "先申请退款", "action": "start_refund"},
                                   {"label": "转人工", "action": "handoff"}])
        summary = {
            "ticketType": slots.get("ticketType"),
            "orderNo": slots.get("orderNo"),
            "orderItemId": slots.get("orderItemId"),
            "title": slots.get("ticketTitle"),
            "content": slots.get("ticketContent"),
            "priority": slots.get("priorityLevel", "medium"),
        }
        slots.pop("__awaiting", None)
        task = self._store(task, slots, status="confirming", confirm=summary, missing=[])
        self.repo.add_event(task["id"], "confirm_shown", summary)
        return TaskTurn(task, f"请确认工单：类型 {summary['ticketType']}；关联订单 {summary['orderNo']}；"
                              f"标题 {summary['title']}；描述 {summary['content']}。",
                        [{"label": "确认提交", "action": "confirm"},
                         {"label": "取消", "action": "cancel"}])

    def _execute_ticket(self, task, user_id) -> TaskTurn:
        slots = dict(task.get("slots", {}))
        task = self._store(task, slots, status="executing")
        self.repo.add_event(task["id"], "execute_started", {})
        key = f"ticket:{task['session_id']}:{task['id']}:{slots.get('orderItemId')}"
        try:
            ticket = self.edudata.create_service_ticket(
                user_id=user_id, idempotency_key=key, ticket_type=str(slots["ticketType"]),
                source="customer_service", title=str(slots["ticketTitle"]),
                content=str(slots["ticketContent"]), student_id=int(slots["studentId"]),
                order_item_id=int(slots["orderItemId"]), refund_request_id=slots.get("refundRequestId"),
                service_key=self.settings.edu_data_service_key or "demo-service-key",
            )
        except EduDataError as exc:
            return self._fail(task, f"创建工单失败：{exc.message}", {"error": exc.code})
        slots["ticketId"] = ticket.get("id")
        slots["ticketNo"] = ticket.get("ticketNo")
        task = self._store(task, slots, status="completed", result=ticket, ended=True)
        self.repo.add_event(task["id"], "execute_succeeded", ticket)
        self.repo.set_session_task(task["session_id"], None)
        return TaskTurn(task, f"工单已创建，工单号 **{ticket.get('ticketNo')}**，当前状态「{ticket.get('statusName', '待处理')}」。",
                        [{"label": "查看工单状态", "action": "ticket_status"},
                         {"label": "结束会话", "action": "close"}],
                        [{"sourceType": "business", "sourceId": str(ticket.get("id")), "title": f"工单 {ticket.get('ticketNo')}"}],
                        [{"actionType": "ticket.create", "success": True, "result": ticket}])
