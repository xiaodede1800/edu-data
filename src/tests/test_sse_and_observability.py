"""SSE streaming and observability registry tests."""
from __future__ import annotations

from app.db import fetch_one
from app.observability import metrics
from app.observability.api_log import record_api_call
from tests.conftest import auth, new_session, send


def test_sse_stream_emits_protocol_events(client):
    session = new_session(client)
    with client.stream(
        "POST",
        f"/api/v1/cs/sessions/{session['sessionId']}/messages/stream",
        json={"clientMessageId": "sse-1", "messageType": "text", "content": "你好"},
        headers=auth(session["sessionToken"]),
    ) as response:
        assert response.status_code == 200
        assert response.headers["content-type"].startswith("text/event-stream")
        body = "".join(response.iter_text())

    assert "event: meta" in body
    assert "event: delta" in body
    assert "event: done" in body
    assert '"finishReason":"stop"' in body
    assert "id: 1" in body


def test_sse_stream_includes_task_state(client):
    session = new_session(client)
    with client.stream(
        "POST",
        f"/api/v1/cs/sessions/{session['sessionId']}/messages/stream",
        json={"clientMessageId": "sse-2", "messageType": "text",
              "content": "我想申请退款"},
        headers=auth(session["sessionToken"]),
    ) as response:
        body = "".join(response.iter_text())
    assert "event: state" in body
    assert '"taskType":"refund_request"' in body


def test_sse_persists_messages(client):
    session = new_session(client)
    with client.stream(
        "POST",
        f"/api/v1/cs/sessions/{session['sessionId']}/messages/stream",
        json={"clientMessageId": "sse-3", "messageType": "text", "content": "你好"},
        headers=auth(session["sessionToken"]),
    ) as response:
        "".join(response.iter_text())
    data = client.get(f"/api/v1/cs/sessions/{session['sessionId']}/messages",
                      headers=auth(session["sessionToken"])).json()["data"]
    assert data["total"] == 3


def test_api_call_log_writer(client, db):
    record_api_call(db, session_id=None, task_id=None, call_type="business_api", method="GET",
                    path="/api/v1/orders", status_code=200, error_code=None,
                    latency_ms=12, idempotency_key="k", provider="edu-data")
    db.commit()
    row = fetch_one(db, "SELECT * FROM cs_api_call_log WHERE path = '/api/v1/orders' ORDER BY id DESC LIMIT 1")
    assert row["call_type"] == "business_api"
    assert row["latency_ms"] == 12
    assert row["status_code"] == 200


def test_metrics_registry():
    metrics.reset()
    metrics.inc("messages_total")
    metrics.inc("messages_total", 2)
    metrics.inc("messages_total", intent="refund_request")
    metrics.observe("latency_ms", 12.5)
    snapshot = metrics.snapshot()
    assert snapshot["counters"]["messages_total"] == 3
    assert snapshot["counters"]["messages_total|intent=refund_request"] == 1
    assert snapshot["observations"]["latency_ms"] == [12.5]
    metrics.reset()
    assert metrics.snapshot() == {"counters": {}, "observations": {}}
