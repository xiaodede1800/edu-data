"""Service ticket task flow tests."""
from __future__ import annotations

from tests.conftest import new_session, send


def test_complaint_ticket_full_flow(client):
    session = new_session(client)
    first = send(client, session, "我想投诉，视频打不开")
    assert first["intent"]["code"] == "ticket_create"
    assert "订单号" in first["reply"]

    second = send(client, session, "ORD202601010001")
    assert "遇到的问题" in second["reply"]

    third = send(client, session, "春季课程的视频一直打不开，麻烦尽快处理")
    assert third["taskState"]["status"] == "confirming"
    assert "请确认工单" in third["reply"]

    fourth = send(client, session, "确认提交")
    assert fourth["taskState"]["status"] == "completed"
    assert "工单已创建" in fourth["reply"]
    assert fourth["actions"][0]["actionType"] == "ticket.create"


def test_ticket_asks_for_type_first(client):
    session = new_session(client)
    first = send(client, session, "我要提交工单")
    assert "工单类型" in first["reply"]
    second = send(client, session, "售后咨询")
    assert "订单号" in second["reply"]


def test_ticket_multi_item_order_requires_course_choice(client):
    session = new_session(client)
    send(client, session, "我想投诉，无法播放")
    second = send(client, session, "ORD202601010002")
    assert "包含多门课程" in second["reply"]
    third = send(client, session, "71002")
    assert "遇到的问题" in third["reply"]


def test_ticket_cancel_before_confirm(client):
    session = new_session(client)
    send(client, session, "我想投诉，视频打不开")
    send(client, session, "ORD202601010001")
    data = send(client, session, "取消")
    assert "已取消当前任务" in data["reply"]
