"""End-to-end conversation tests through the student HTTP API."""
from __future__ import annotations

from tests.conftest import auth, new_session, send


def test_order_query_flow(client):
    session = new_session(client)
    data = send(client, session, "帮我查一下订单 ORD202601010001")
    assert data["intent"]["code"] == "order_query"
    assert data["taskState"]["status"] == "completed"
    assert "ORD202601010001" in data["reply"]
    assert data["references"][0]["sourceType"] == "business"


def test_order_query_disambiguation(client):
    session = new_session(client)
    first = send(client, session, "帮我查一下订单 ORD202601010099")
    assert "多笔订单" in first["reply"]
    assert first["taskState"]["status"] == "collecting"
    second = send(client, session, "70031")
    assert second["taskState"]["status"] == "completed"
    assert "ORD202601010099" in second["reply"]


def test_order_query_retry_then_fail(client):
    session = new_session(client)
    send(client, session, "帮我查一下订单 ORD202601019999")
    second = send(client, session, "帮我查一下订单 ORD202601019998")
    assert second["taskState"]["status"] == "failed"
    assert "连续两次" in second["reply"]


def test_course_consult_flow(client):
    session = new_session(client)
    first = send(client, session, "我想咨询春季课程")
    assert first["intent"]["code"] == "course_consult"
    assert "哪门课程" in first["reply"]
    second = send(client, session, "数学冲刺班")
    assert second["taskState"]["status"] == "completed"
    assert "高考数学冲刺班" in second["reply"]
    assert "2026 春季直播 1 班" in second["reply"]


def test_learning_progress_flow(client):
    session = new_session(client)
    data = send(client, session, "看看我的学习进度")
    assert data["intent"]["code"] == "learning_progress"
    assert data["taskState"]["status"] == "completed"
    assert "考勤" in data["reply"]
    assert "视频" in data["reply"]


def test_policy_faq_answer_has_citation(client):
    session = new_session(client)
    data = send(client, session, "退款多久能到账？")
    assert data["intent"]["code"] == "policy_faq"
    assert data["taskState"] is None
    assert data["references"]
    assert "来源" in data["reply"]


def test_kb_answer_falls_back_from_faq(client):
    session = new_session(client)
    data = send(client, session, "回放有效期")
    assert data["references"]
    assert data["references"][0]["sourceType"] in {"faq", "kb"}
    assert "没有找到" not in data["reply"]


def test_chitchat_reply_offers_entry_points(client):
    session = new_session(client)
    data = send(client, session, "你好")
    assert data["intent"]["code"] == "chitchat"
    assert "课程" in data["reply"]
    assert len(data["quickReplies"]) >= 2


def test_ambiguous_message_returns_clarify_options(client):
    session = new_session(client)
    data = send(client, session, "嗯嗯这个那个")
    assert data["intent"]["code"] == "clarify"
    assert data["clarifyOptions"]
    assert data["taskState"] is None


def test_handoff_creates_ticket_with_order_context(client):
    session = new_session(client)
    send(client, session, "我想申请退款")
    send(client, session, "ORD202601010001")
    data = send(client, session, "转人工")
    assert data["intent"]["code"] == "human_handoff"
    assert data["handoff"]["status"] == "created"
    assert data["handoff"]["ticketNo"].startswith("TK")


def test_business_object_cohort_message(client):
    session = new_session(client)
    response = client.post(
        f"/api/v1/cs/sessions/{session['sessionId']}/messages",
        json={"clientMessageId": "bo-cohort-1", "messageType": "business_object",
              "payload": {"objectType": "cohort", "objectId": 30001}},
        headers=auth(session["sessionToken"]),
    )
    data = response.json()["data"]
    assert data["intent"]["code"] == "learning_progress"
    assert data["taskState"]["status"] == "completed"
    assert "考勤" in data["reply"]


def test_switching_task_suspends_and_resumes(client):
    session = new_session(client)
    first = send(client, session, "我想咨询春季课程")
    assert first["taskState"]["status"] == "collecting"

    second = send(client, session, "看看我的学习进度")
    assert "学习进度" in second["reply"]
    assert "已回到之前的「course_consult」" in second["reply"]
    assert "哪门课程" in second["reply"]

    state = client.get(f"/api/v1/cs/sessions/{session['sessionId']}/state",
                       headers=auth(session["sessionToken"])).json()["data"]
    assert state["currentTask"]["taskType"] == "course_consult"
    assert state["taskStack"] == []
    assert state["currentTask"]["slots"]["__awaiting"] == "keyword"


def test_resumed_refund_keeps_awaiting_slot(client):
    session = new_session(client)
    send(client, session, "我想申请退款")
    send(client, session, "ORD202601010001")  # now waiting for refundType
    resumed = send(client, session, "看看我的学习进度")
    assert "请选择退款类型" in resumed["reply"]
    typed = send(client, session, "时间冲突")
    assert "退款原因" in typed["reply"]


def test_cancel_active_task_by_message(client):
    session = new_session(client)
    send(client, session, "我想申请退款")
    data = send(client, session, "取消")
    assert "已取消当前任务" in data["reply"]
    state = client.get(f"/api/v1/cs/sessions/{session['sessionId']}/state",
                       headers=auth(session["sessionToken"])).json()["data"]
    assert state["currentTask"] is None


def test_cancel_task_via_api(client):
    session = new_session(client)
    send(client, session, "我想申请退款")
    state = client.get(f"/api/v1/cs/sessions/{session['sessionId']}/state",
                       headers=auth(session["sessionToken"])).json()["data"]
    task_id = state["currentTask"]["taskId"]
    response = client.post(f"/api/v1/cs/sessions/{session['sessionId']}/tasks/{task_id}/cancel",
                           headers=auth(session["sessionToken"]))
    assert response.status_code == 200
    assert response.json()["data"]["status"] == "cancelled"
