"""Student session/message APIs: creation, history, state, feedback, idempotency."""
from __future__ import annotations

import uuid

from tests.conftest import auth, new_session, send


def test_create_session_returns_welcome_and_token(client):
    session = new_session(client)
    assert session["sessionId"] > 0
    assert session["sessionNo"].startswith("CS")
    assert session["sessionToken"]
    assert session["status"] == "active"
    assert "课程助手" in session["welcomeMessage"]


def test_list_sessions(client):
    session = new_session(client)
    data = client.get("/api/v1/cs/sessions", headers=auth(session["sessionToken"])).json()["data"]
    assert data["total"] >= 1
    assert any(row["sessionId"] == session["sessionId"] for row in data["list"])


def test_get_session_detail(client):
    session = new_session(client)
    data = client.get(f"/api/v1/cs/sessions/{session['sessionId']}",
                      headers=auth(session["sessionToken"])).json()["data"]
    assert data["sessionNo"] == session["sessionNo"]
    assert data["handoffStatus"] == "none"


def test_welcome_message_is_persisted(client):
    session = new_session(client)
    data = client.get(f"/api/v1/cs/sessions/{session['sessionId']}/messages",
                      headers=auth(session["sessionToken"])).json()["data"]
    assert data["total"] == 1
    assert data["list"][0]["role"] == "assistant"
    assert data["list"][0]["quickReplies"]


def test_send_message_persists_user_and_assistant_turns(client):
    session = new_session(client)
    send(client, session, "你好")
    data = client.get(f"/api/v1/cs/sessions/{session['sessionId']}/messages",
                      headers=auth(session["sessionToken"])).json()["data"]
    assert data["total"] == 3
    assert [m["role"] for m in data["list"]] == ["assistant", "user", "assistant"]
    assert data["list"][1]["content"] == "你好"


def test_message_pagination(client):
    session = new_session(client)
    for text in ("你好", "在吗"):
        send(client, session, text)
    data = client.get(f"/api/v1/cs/sessions/{session['sessionId']}/messages?pageNo=2&pageSize=2",
                      headers=auth(session["sessionToken"])).json()["data"]
    assert data["total"] == 5
    assert data["pageNo"] == 2
    assert len(data["list"]) == 2


def test_empty_message_rejected(client):
    session = new_session(client)
    response = client.post(
        f"/api/v1/cs/sessions/{session['sessionId']}/messages",
        json={"clientMessageId": uuid.uuid4().hex, "messageType": "text", "content": "   "},
        headers=auth(session["sessionToken"]),
    )
    assert response.status_code == 422
    assert response.json()["code"] == "CS_VALIDATION_ERROR"


def test_too_long_message_rejected(client):
    session = new_session(client)
    response = client.post(
        f"/api/v1/cs/sessions/{session['sessionId']}/messages",
        json={"clientMessageId": uuid.uuid4().hex, "messageType": "text", "content": "x" * 2001},
        headers=auth(session["sessionToken"]),
    )
    assert response.status_code == 400
    assert response.json()["code"] == "CS_MESSAGE_TOO_LONG"


def test_unsupported_message_type_rejected(client):
    session = new_session(client)
    response = client.post(
        f"/api/v1/cs/sessions/{session['sessionId']}/messages",
        json={"clientMessageId": uuid.uuid4().hex, "messageType": "image", "content": "x"},
        headers=auth(session["sessionToken"]),
    )
    assert response.status_code == 400
    assert response.json()["code"] == "CS_INVALID_MESSAGE_TYPE"


def test_message_idempotency_returns_cached_turn(client):
    session = new_session(client)
    cid = uuid.uuid4().hex
    first = send(client, session, "帮我查一下订单 ORD202601010001", client_message_id=cid)
    second = send(client, session, "帮我查一下订单 ORD202601010001", client_message_id=cid)
    assert second["messageId"] == first["messageId"]
    assert second.get("idempotent") is True
    data = client.get(f"/api/v1/cs/sessions/{session['sessionId']}/messages",
                      headers=auth(session["sessionToken"])).json()["data"]
    assert data["total"] == 3  # welcome + user + assistant, no duplicate


def test_duplicate_client_message_id_with_new_content_conflicts(client):
    session = new_session(client)
    cid = uuid.uuid4().hex
    send(client, session, "你好", client_message_id=cid)
    response = client.post(
        f"/api/v1/cs/sessions/{session['sessionId']}/messages",
        json={"clientMessageId": cid, "messageType": "text", "content": "换个说法"},
        headers=auth(session["sessionToken"]),
    )
    assert response.status_code == 409
    assert response.json()["code"] == "CS_DUPLICATE_MESSAGE"


def test_business_object_message_queries_order(client):
    session = new_session(client)
    data = client.post(
        f"/api/v1/cs/sessions/{session['sessionId']}/messages",
        json={
            "clientMessageId": uuid.uuid4().hex,
            "messageType": "business_object",
            "payload": {"objectType": "order", "objectId": 70001, "displayText": "订单卡片"},
        },
        headers=auth(session["sessionToken"]),
    ).json()["data"]
    assert data["intent"]["code"] == "order_query"
    assert data["taskState"]["taskType"] == "order_query"
    assert data["taskState"]["status"] == "completed"
    assert "ORD202601010001" in data["reply"]


def test_business_object_missing_id_is_rejected(client):
    session = new_session(client)
    response = client.post(
        f"/api/v1/cs/sessions/{session['sessionId']}/messages",
        json={"clientMessageId": uuid.uuid4().hex, "messageType": "business_object",
              "payload": {"objectType": "order"}},
        headers=auth(session["sessionToken"]),
    )
    assert response.status_code == 400
    assert response.json()["code"] == "CS_INVALID_BUSINESS_OBJECT"


def test_business_object_of_another_user_is_rejected(client):
    session = new_session(client, 1001)
    response = client.post(
        f"/api/v1/cs/sessions/{session['sessionId']}/messages",
        json={"clientMessageId": uuid.uuid4().hex, "messageType": "business_object",
              "payload": {"objectType": "order", "objectId": 70008}},
        headers=auth(session["sessionToken"]),
    )
    assert response.status_code == 400
    assert response.json()["code"] == "CS_INVALID_BUSINESS_OBJECT"


def test_session_state_reports_last_intent(client):
    session = new_session(client)
    send(client, session, "帮我查一下订单 ORD202601010001")
    data = client.get(f"/api/v1/cs/sessions/{session['sessionId']}/state",
                      headers=auth(session["sessionToken"])).json()["data"]
    assert data["lastIntent"]["code"] == "order_query"
    assert data["currentTask"] is None
    assert data["taskStack"] == []


def test_feedback_valid_score(client):
    session = new_session(client)
    response = client.post(f"/api/v1/cs/sessions/{session['sessionId']}/feedback",
                           json={"score": 5, "comment": "回答很清楚"},
                           headers=auth(session["sessionToken"]))
    assert response.status_code == 200
    assert response.json()["data"]["score"] == 5


def test_feedback_score_out_of_range(client):
    session = new_session(client)
    response = client.post(f"/api/v1/cs/sessions/{session['sessionId']}/feedback",
                           json={"score": 6}, headers=auth(session["sessionToken"]))
    assert response.status_code == 422


def test_handoff_without_order_records_request(client):
    session = new_session(client)
    data = client.post(f"/api/v1/cs/sessions/{session['sessionId']}/handoff",
                       json={"reason": "需要人工协助"},
                       headers=auth(session["sessionToken"])).json()["data"]
    assert data["status"] == "no_ticket"
    assert data["contact"]


def test_close_session_cancels_active_task(client):
    session = new_session(client)
    send(client, session, "我想申请退款")
    state = client.get(f"/api/v1/cs/sessions/{session['sessionId']}/state",
                       headers=auth(session["sessionToken"])).json()["data"]
    task_id = state["currentTask"]["taskId"]
    response = client.post(f"/api/v1/cs/sessions/{session['sessionId']}/close",
                           headers=auth(session["sessionToken"]))
    assert response.status_code == 200
    status = client.get(f"/api/v1/cs/sessions/{session['sessionId']}/state",
                        headers=auth(session["sessionToken"])).json()["data"]
    assert status["currentTask"] is None
    assert task_id > 0


def test_rate_limit_sessions(client):
    # Default limit is 5 sessions/minute per user.
    for _ in range(5):
        new_session(client)
    response = client.post("/api/v1/cs/sessions", json={"userId": 1001},
                           headers={"X-Demo-Access-Code": "DEMO-2026"})
    assert response.status_code == 429
    assert response.json()["code"] == "CS_RATE_LIMITED"
