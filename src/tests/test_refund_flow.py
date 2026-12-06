"""Refund task flow tests (multi-turn slot filling, validation, idempotency)."""
from __future__ import annotations

from tests.conftest import auth, new_session, send


def _start_refund(client, order_no: str = "ORD202601010001") -> tuple[dict, dict]:
    session = new_session(client)
    first = send(client, session, "我想申请退款")
    assert first["taskState"]["taskType"] == "refund_request"
    assert "订单号" in first["reply"]
    second = send(client, session, order_no)
    return session, second


def test_refund_full_flow(client):
    session, second = _start_refund(client)
    assert "退款原因类型" in second["reply"]

    third = send(client, session, "时间冲突")
    assert "退款原因" in third["reply"]

    fourth = send(client, session, "春季课程与校内安排冲突")
    assert "全额退款" in fourth["reply"]

    fifth = send(client, session, "全额退款")
    assert fifth["taskState"]["status"] == "confirming"
    assert "请确认退款申请" in fifth["reply"]
    assert fifth["taskState"]["confirmSummary"]["applyAmount"] == 3999.0

    sixth = send(client, session, "确认提交")
    assert sixth["taskState"]["status"] == "completed"
    assert "退款申请已提交" in sixth["reply"]
    assert sixth["actions"][0]["actionType"] == "refund.create"
    assert sixth["actions"][0]["success"] is True


def test_refund_partial_amount(client):
    session, _ = _start_refund(client)
    send(client, session, "个人原因")
    send(client, session, "最近时间安排有变化")
    data = send(client, session, "先退 1000 元")
    assert data["taskState"]["status"] == "confirming"
    assert data["taskState"]["confirmSummary"]["applyAmount"] == 1000.0


def test_refund_amount_over_limit_is_rejected(client):
    session, _ = _start_refund(client)
    send(client, session, "时间冲突")
    send(client, session, "校内课程冲突")
    data = send(client, session, "退 99999 元")
    assert data["taskState"]["status"] == "collecting"
    assert "必须在" in data["reply"]
    retry = send(client, session, "全额退款")
    assert retry["taskState"]["status"] == "confirming"


def test_refund_multi_item_order_requires_item_choice(client):
    session, data = _start_refund(client, "ORD202601010002")
    assert "包含多门课程" in data["reply"]
    assert data["taskState"]["status"] == "collecting"

    chosen = send(client, session, "71003")
    assert "退款原因类型" in chosen["reply"]
    assert chosen["taskState"]["slots"]["orderItemId"] == 71003


def test_refund_unpaid_item_is_rejected(client):
    session, data = _start_refund(client, "ORD202603080014")
    assert data["taskState"]["status"] == "failed"
    assert "不能退款" in data["reply"] or "未支付" in data["reply"]


def test_refund_unknown_order_fails(client):
    session, first = _start_refund(client, "ORD202601019999")
    assert first["taskState"]["status"] == "failed"
    assert "没查到" in first["reply"]


def test_refund_duplicate_after_submit_is_blocked(client):
    session, _ = _start_refund(client)
    send(client, session, "时间冲突")
    send(client, session, "校内课程冲突")
    send(client, session, "全额退款")
    send(client, session, "确认提交")

    session2 = new_session(client)
    send(client, session2, "我想申请退款")
    data = send(client, session2, "ORD202601010001")
    assert data["taskState"]["status"] == "failed"
    assert "处理中" in data["reply"]


def test_refund_cancel_before_confirm_writes_nothing(client):
    session, _ = _start_refund(client)
    data = send(client, session, "取消")
    assert "已取消当前任务" in data["reply"]
    state = client.get(f"/api/v1/cs/sessions/{session['sessionId']}/state",
                       headers=auth(session["sessionToken"])).json()["data"]
    assert state["currentTask"] is None
