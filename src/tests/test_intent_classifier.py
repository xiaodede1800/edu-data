"""Rule-based intent classification and entity extraction tests."""
from __future__ import annotations

import pytest

from app.modules.intent.classifier import (
    classify, extract_entities, is_cancel, is_confirm, route_for,
)


@pytest.mark.parametrize("text,expected", [
    ("我要退款", "refund_request"),
    ("帮我退费", "refund_request"),
    ("退款多久能到账？", "policy_faq"),
    ("转人工", "human_handoff"),
    ("帮我查一下订单 ORD202601010001", "order_query"),
    ("看看我的学习进度", "learning_progress"),
    ("我想咨询春季课程", "course_consult"),
    ("我想投诉，视频打不开", "ticket_create"),
    ("你好", "chitchat"),
])
def test_classify_core_intents(text, expected):
    assert classify(text).chosen == expected


def test_unknown_text_needs_clarification():
    result = classify("嗯嗯这个那个")
    assert result.chosen == "clarify"
    assert result.needs_clarification
    assert result.clarify_options


def test_refund_policy_is_not_a_refund_task():
    result = classify("退款政策是什么？")
    assert result.chosen == "policy_faq"
    assert result.route == "faq"


def test_negated_refund_is_not_refund_task():
    result = classify("我不需要退款，只想问下课程")
    assert result.chosen != "refund_request"


def test_order_number_entity_is_extracted():
    entities = extract_entities("订单号 ord202601010001 麻烦查一下")
    assert entities["orderNo"] == "ORD202601010001"


def test_refund_entities():
    entities = extract_entities("时间冲突，申请全额退款，金额 1000 元")
    assert entities["refundType"] == "schedule_conflict"
    assert entities["fullRefund"] is True
    assert entities["applyAmount"] == 1000.0


def test_ticket_type_entities():
    assert extract_entities("我要投诉")["ticketType"] == "complaint"
    assert extract_entities("售后问题")["ticketType"] == "after_sales"


def test_active_task_continuation_swallows_slot_text():
    result = classify("时间冲突", current_task_type="refund_request", current_task_status="collecting")
    assert result.chosen == "refund_request"
    assert result.route == "task"


def test_active_task_allows_explicit_switch():
    result = classify("看看我的学习进度", current_task_type="course_consult",
                      current_task_status="collecting")
    assert result.chosen == "learning_progress"


def test_handoff_is_never_swallowed_by_active_task():
    result = classify("转人工", current_task_type="course_consult", current_task_status="collecting")
    assert result.chosen == "human_handoff"
    assert result.route == "handoff"


def test_confirm_and_cancel_helpers():
    assert is_confirm("确认提交")
    assert is_confirm("好的，没问题")
    assert not is_confirm("确认取消")
    assert is_cancel("取消任务")
    assert is_cancel("先不办了")
    assert not is_cancel("继续")


def test_route_mapping():
    assert route_for("order_query") == "task"
    assert route_for("policy_faq") == "faq"
    assert route_for("kb_query") == "kb"
    assert route_for("human_handoff") == "handoff"
    assert route_for("chitchat") == "chitchat"
    assert route_for("clarify") == "clarify"
