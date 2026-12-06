"""Task engine unit tests: flow lookup, stack, cancellation and events."""
from __future__ import annotations

import pytest
from sqlalchemy import text

from app.api.errors import AppError
from app.modules.edudata.fake import FakeEduData
from app.modules.taskflow.engine import TaskEngine
from app.modules.taskflow.repository import TaskRepository
from tests.conftest import new_session


def _engine(client, db):
    session = new_session(client)
    return TaskEngine(db, FakeEduData()), int(session["sessionId"]), session


def test_start_task_requires_published_flow(client, db):
    engine, session_id, _ = _engine(client, db)
    with pytest.raises(AppError) as info:
        engine.start_task(session_id, 1001, "invoice_request", "我要开发票")
    assert info.value.code == "CS_FLOW_NOT_PUBLISHED"


def test_start_task_creates_event_and_session_link(client, db):
    engine, session_id, session = _engine(client, db)
    turn = engine.start_task(session_id, 1001, "course_consult", "我想咨询课程")
    assert turn.task["status"] == "collecting"
    repo = TaskRepository(db)
    assert repo.get_active_task(session_id)["id"] == turn.task["id"]
    events = db.execute(
        text("SELECT event_type FROM cs_task_event WHERE task_id = :id"),
        {"id": turn.task["id"]},
    ).all()
    assert "created" in [row[0] for row in events]
    assert session["sessionId"] == session_id


def test_suspend_and_resume_keeps_awaiting_slot(client, db):
    engine, session_id, _ = _engine(client, db)
    first = engine.start_task(session_id, 1001, "course_consult", "我想咨询课程")
    assert first.task["slots"]["__awaiting"] == "keyword"
    engine.suspend_current(first.task)

    order = engine.start_task(session_id, 1001, "order_query", "查订单", {"orderNo": "ORD202601010001"})
    assert order.task["status"] == "completed"

    resumed = engine.resume_top(session_id)
    assert resumed is not None
    assert resumed.task["task_type"] == "course_consult"
    assert resumed.task["status"] == "collecting"
    assert "哪门课程" in resumed.reply_text
    assert resumed.task["slots"]["__awaiting"] == "keyword"


def test_stack_limit_three(client, db):
    engine, session_id, _ = _engine(client, db)
    for _ in range(3):
        turn = engine.start_task(session_id, 1001, "course_consult", "我想咨询课程")
        engine.suspend_current(turn.task)
    fourth = engine.start_task(session_id, 1001, "course_consult", "我想咨询课程")
    with pytest.raises(AppError) as info:
        engine.suspend_current(fourth.task)
    assert info.value.code == "CS_TASK_STACK_FULL"


def test_cancel_executing_task_is_rejected(client, db):
    engine, session_id, _ = _engine(client, db)
    turn = engine.start_task(session_id, 1001, "course_consult", "我想咨询课程")
    db.execute(
        text("UPDATE cs_task_instance SET status = 'executing' WHERE id = :id"),
        {"id": turn.task["id"]},
    )
    with pytest.raises(AppError) as info:
        engine.cancel_task(turn.task["id"])
    assert info.value.code == "CS_TASK_NOT_CANCELLABLE"


def test_cancel_task_clears_session_current_task(client, db):
    engine, session_id, _ = _engine(client, db)
    turn = engine.start_task(session_id, 1001, "course_consult", "我想咨询课程")
    cancelled = engine.cancel_task(turn.task["id"])
    assert cancelled["status"] == "cancelled"
    repo = TaskRepository(db)
    assert repo.get_active_task(session_id) is None


def test_initial_entities_prefill_refund_type(client, db):
    engine, session_id, _ = _engine(client, db)
    turn = engine.start_task(session_id, 1001, "refund_request", "我要退款，时间冲突",
                             {"refundType": "schedule_conflict"})
    assert turn.task["slots"]["refundType"] == "schedule_conflict"
    assert "订单号" in turn.reply_text
