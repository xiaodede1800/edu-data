"""Rule-first intent classification and routing.

The production design combines rules, a model classifier and a merge layer.
For the offline MVP, the rule layer is deterministic and the model is optional;
the result shape and merge thresholds match the implementation plan.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

INTENTS = {
    "course_consult", "order_query", "learning_progress", "refund_request",
    "ticket_create", "policy_faq", "kb_query", "human_handoff", "chitchat", "clarify",
}

TASK_INTENTS = {
    "course_consult": "course_consult",
    "order_query": "order_query",
    "learning_progress": "learning_progress",
    "refund_request": "refund_request",
    "ticket_create": "ticket_create",
}

ORDER_RE = re.compile(r"\b(?:ORD|ord)[A-Za-z0-9]{6,}\b")
COHORT_RE = re.compile(r"(?:cohort|班次)\s*[:：]?\s*(\d{4,})", re.I)
AMOUNT_RE = re.compile(r"(\d+(?:\.\d{1,2})?)\s*(?:元|块|人民币)")


@dataclass
class IntentResult:
    candidates: list[dict[str, Any]] = field(default_factory=list)
    chosen: str = "clarify"
    confidence: float = 0.0
    entities: dict[str, Any] = field(default_factory=dict)
    needs_clarification: bool = False
    clarify_options: list[str] = field(default_factory=list)
    rule_override_reason: str | None = None
    route: str = "clarify"

    def add(self, code: str, confidence: float, reason: str = "") -> None:
        self.candidates.append({"code": code, "confidence": round(confidence, 3), "reason": reason})


def _has_negation(text: str, keyword: str) -> bool:
    idx = text.find(keyword)
    if idx <= 0:
        return False
    prefix = text[max(0, idx - 4):idx]
    return any(word in prefix for word in ("不", "别", "无需", "不要", "不用"))


def extract_entities(text: str) -> dict[str, Any]:
    entities: dict[str, Any] = {}
    match = ORDER_RE.search(text)
    if match:
        entities["orderNo"] = match.group(0).upper()
    cohort = COHORT_RE.search(text)
    if cohort:
        entities["cohortId"] = int(cohort.group(1))
    if any(k in text for k in ("春季直播 1 班", "春季直播1班", "1 班", "一班")):
        entities["cohortKeyword"] = "春季直播 1 班"
    if any(k in text for k in ("春季直播 2 班", "春季直播2班", "2 班", "二班")):
        entities["cohortKeyword"] = "春季直播 2 班"
    if "时间冲突" in text:
        entities["refundType"] = "schedule_conflict"
    elif "不符合预期" in text or "课程不好" in text:
        entities["refundType"] = "course_unsatisfied"
    elif "重复购买" in text or "买重" in text:
        entities["refundType"] = "duplicate_purchase"
    elif "个人原因" in text:
        entities["refundType"] = "personal_reason"
    if "投诉" in text:
        entities["ticketType"] = "complaint"
    elif "退款" in text and "工单" in text:
        entities["ticketType"] = "refund"
    elif "售后" in text or "视频" in text or "打不开" in text:
        entities["ticketType"] = "after_sales"
    if "全额" in text or "全部退" in text:
        entities["fullRefund"] = True
    amounts = [float(x) for x in AMOUNT_RE.findall(text) if float(x) > 0]
    if amounts:
        entities["applyAmount"] = amounts[-1]
    return entities


def classify(text: str, current_task_type: str | None = None, current_task_status: str | None = None) -> IntentResult:
    normalized = re.sub(r"\s+", "", text or "")
    lower = normalized.lower()
    result = IntentResult()
    entities = extract_entities(text)
    result.entities = entities

    strong: list[tuple[str, float, str]] = []
    if any(k in normalized for k in ("转人工", "人工客服", "找人工", "要人工")):
        strong.append(("human_handoff", 0.96, "强关键词：人工"))
    refund_word = "退款" in normalized or "退费" in normalized or "退钱" in normalized
    refund_question = any(k in normalized for k in ("退款政策", "退费政策", "可以退吗", "能退吗", "怎么退", "如何退", "退款多久", "退费多久", "退款规则", "退费规则", "退款到账", "退费到账", "多久能到账"))
    refund_action = any(k in normalized for k in ("我要退款", "申请退款", "想退款", "帮我退", "要退费", "申请退费", "退钱", "全额退", "退款申请"))
    if refund_word and not _has_negation(normalized, "退款"):
        if refund_question and not refund_action:
            strong.append(("policy_faq", 0.86, "退款政策/FAQ 问句"))
        else:
            strong.append(("refund_request", 0.90, "强关键词：退款"))
    if "投诉" in normalized or "工单" in normalized or "视频打不开" in normalized or "无法播放" in normalized:
        strong.append(("ticket_create", 0.84, "强关键词：工单/投诉"))
    if entities.get("orderNo"):
        if "退款" not in normalized:
            strong.append(("order_query", 0.94, "规则命中订单号"))
        else:
            result.rule_override_reason = "订单号与退款关键词同时命中，由退款任务优先收集"
    if any(k in normalized for k in ("学习进度", "进度", "考勤", "作业", "考试")):
        strong.append(("learning_progress", 0.86, "强关键词：学习进度"))
    if any(k in normalized for k in ("课程", "名额", "春季", "冲刺班", "python", "雅思", "数学", "班次", "价格", "报名")):
        strong.append(("course_consult", 0.80, "课程关键词"))
    if any(k in normalized for k in ("订单", "支付", "付款")) and not entities.get("orderNo"):
        strong.append(("order_query", 0.78, "订单关键词"))
    if any(k in normalized for k in ("退款政策", "退费政策", "多久能到账", "发票", "回放", "换班", "可以退吗")):
        strong.append(("policy_faq", 0.72, "政策/FAQ 关键词"))
    if any(k in normalized for k in ("平台规则", "使用指南", "账号", "设备", "直播要求")):
        strong.append(("kb_query", 0.72, "知识库关键词"))

    # De-duplicate, keep best confidence per intent.
    best: dict[str, tuple[float, str]] = {}
    for code, conf, reason in strong:
        if code not in best or conf > best[code][0]:
            best[code] = (conf, reason)
    for code, (conf, reason) in sorted(best.items(), key=lambda x: -x[1][0]):
        result.add(code, conf, reason)

    # Multi-intent write operations must clarify.
    distinct_tasks = {c["code"] for c in result.candidates if c["code"] in TASK_INTENTS}
    if "refund_request" in distinct_tasks and ("ticket_create" in distinct_tasks or "human_handoff" in best):
        result.chosen = "clarify"
        result.confidence = max(c["confidence"] for c in result.candidates)
        result.needs_clarification = True
        result.clarify_options = ["先处理退款", "先提交投诉/工单", "转人工"]
        result.route = "clarify"
        return result

    # Continue an active task unless a new explicit task intent is present.
    # An order number while collecting a refund reason is a slot value, not a
    # request to switch to order_query.
    if current_task_type in TASK_INTENTS and current_task_status in {"collecting", "confirming", "suspended"}:
        top_task = result.candidates[0]["code"] if result.candidates else None
        explicit_switch = {
            "order_query": any(k in normalized for k in ("查订单", "订单查询", "查一下订单", "我的订单")),
            "refund_request": any(k in normalized for k in ("我要退款", "申请退款", "想退款", "帮我退")),
            "learning_progress": any(k in normalized for k in ("学习进度", "考勤", "作业", "考试")),
            "course_consult": any(k in normalized for k in ("课程咨询", "看看课程", "想了解课程", "还有名额", "春季班")),
            "ticket_create": any(k in normalized for k in ("工单", "投诉", "视频打不开", "无法播放")),
        }
        should_continue = (
            top_task != "human_handoff"
            and (
                not result.candidates
                or (top_task == current_task_type)
                or (top_task != current_task_type and not explicit_switch.get(top_task, False))
            )
        )
        # A very strong, explicit new task can switch; otherwise keep the current task.
        if should_continue:
            result.entities = entities
            result.chosen = current_task_type
            result.confidence = max(0.88, result.confidence if top_task == current_task_type else 0.88)
            result.needs_clarification = False
            result.route = "task"
            result.candidates = [{"code": current_task_type, "confidence": result.confidence, "reason": "继续当前任务"}]
            return result

    if result.candidates:
        top = result.candidates[0]
        result.chosen = top["code"]
        result.confidence = top["confidence"]
    elif any(k in normalized for k in ("你好", "在吗", "谢谢", "天气", "哈哈", "辛苦")):
        result.chosen = "chitchat"
        result.confidence = 0.62
        result.add("chitchat", 0.62, "寒暄/闲聊")
    else:
        result.chosen = "clarify"
        result.confidence = 0.3
        result.needs_clarification = True
        result.clarify_options = ["课程咨询", "查订单", "学习进度", "退款/售后"]

    if result.confidence < 0.5 and result.chosen not in {"chitchat"}:
        result.needs_clarification = True
        result.clarify_options = result.clarify_options or ["课程咨询", "查订单", "学习进度", "退款/售后"]
    if len(result.candidates) > 1:
        gap = result.candidates[0]["confidence"] - result.candidates[1]["confidence"]
        if gap < 0.15 and not result.needs_clarification:
            result.needs_clarification = True
            result.clarify_options = result.clarify_options or [c["code"] for c in result.candidates[:3]]

    result.route = route_for(result.chosen)
    return result


def route_for(intent: str) -> str:
    if intent in TASK_INTENTS:
        return "task"
    if intent == "policy_faq":
        return "faq"
    if intent == "kb_query":
        return "kb"
    if intent == "human_handoff":
        return "handoff"
    if intent == "chitchat":
        return "chitchat"
    return "clarify"


def is_confirm(text: str) -> bool:
    t = re.sub(r"\s+", "", text or "")
    return any(k in t for k in ("确认", "提交", "可以", "同意", "是的", "没问题", "好的")) and not any(
        k in t for k in ("取消", "不要", "不改", "别"))


def is_cancel(text: str) -> bool:
    t = re.sub(r"\s+", "", text or "")
    return any(k in t for k in ("取消", "不办了", "退出", "算了", "先不"))
