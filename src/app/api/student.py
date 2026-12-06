"""Student-facing session, message, SSE, state and feedback APIs."""
from __future__ import annotations

import json
import time
import uuid
from datetime import timedelta
from typing import Any

from fastapi import APIRouter, Depends, Header, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.deps import CurrentUser, client_ip, get_current_user, get_db
from app.api.envelope import ok
from app.api.errors import AppError
from app.config import get_settings
from app.db import dump_json, fetch_all, fetch_one, load_json, local_now, now_str
from app.modules.business.handoff import HandoffService
from app.modules.edudata.client import get_edudata_client
from app.modules.edudata.models import EduDataError
from app.modules.orchestrator.service import Orchestrator
from app.modules.session.tokens import SessionTokenService
from app.modules.taskflow.engine import TaskEngine
from app.modules.taskflow.repository import TaskRepository
from app.observability.context import current_trace_id
from app.observability.rate_limit import limiter

router = APIRouter(prefix="/api/v1/cs", tags=["student"])

WELCOME = "你好，我是课程助手，可以帮你查课程、订单、学习进度，或提交退款/工单。"
QUICK_REPLIES = ["课程咨询", "查订单", "学习进度", "退款/售后"]


class EntryContext(BaseModel):
    page: str | None = None
    seriesId: int | None = None
    cohortId: int | None = None
    orderId: int | None = None


class CreateSessionRequest(BaseModel):
    userId: int | None = None
    channel: str = "web_demo"
    entryContext: EntryContext | None = None


class SendMessageRequest(BaseModel):
    clientMessageId: str = Field(min_length=1, max_length=80)
    messageType: str = "text"
    content: str | None = None
    payload: dict[str, Any] | None = None


class FeedbackRequest(BaseModel):
    score: int = Field(ge=1, le=5)
    comment: str | None = Field(default=None, max_length=300)


class HandoffRequest(BaseModel):
    reason: str | None = None


def _map_edu_error(exc: EduDataError) -> AppError:
    mapping = {
        "USER_NOT_FOUND_OR_DISABLED": "CS_UNAUTHORIZED",
        "ORDER_NOT_FOUND": "CS_ORDER_NOT_FOUND",
        "COHORT_NOT_FOUND": "CS_COHORT_NOT_FOUND",
        "ORDER_ITEM_NOT_FOUND": "CS_ORDER_ITEM_NOT_FOUND",
        "ORDER_ITEM_NOT_REFUNDABLE": "CS_REFUND_NOT_ALLOWED",
        "REFUND_IN_PROGRESS": "CS_REFUND_IN_PROGRESS",
        "REFUND_AMOUNT_EXCEEDED": "CS_REFUND_AMOUNT_EXCEEDED",
        "STUDENT_MISMATCH": "CS_STUDENT_MISMATCH",
        "SERVICE_KEY_REQUIRED": "CS_SERVICE_AUTH_FAILED",
        "INVALID_SERVICE_KEY": "CS_SERVICE_AUTH_FAILED",
        "IDEMPOTENCY_CONFLICT": "CS_IDEMPOTENCY_CONFLICT",
        "CS_BUSINESS_API_TIMEOUT": "CS_BUSINESS_API_TIMEOUT",
    }
    return AppError(mapping.get(exc.code, "CS_BUSINESS_API_ERROR"), exc.message, {"upstreamCode": exc.code})


def _owned_session(db: Session, session_id: int, user_id: int, *, active: bool = False) -> dict[str, Any]:
    row = fetch_one(db, "SELECT * FROM cs_session WHERE id = :id AND user_id = :user_id AND yn = 1",
                    {"id": session_id, "user_id": user_id})
    if not row:
        raise AppError("CS_SESSION_NOT_FOUND")
    if active and row["status"] != "active":
        raise AppError("CS_SESSION_CLOSED")
    return row


def _new_session_no(db: Session) -> str:
    for _ in range(10):
        value = f"CS{local_now().strftime('%Y%m%d')}{uuid.uuid4().int % 10000:04d}"
        if not fetch_one(db, "SELECT id FROM cs_session WHERE session_no = :no", {"no": value}):
            return value
    raise AppError("CS_SESSION_NOT_FOUND", "会话编号生成失败")


def _issue_session_token(user_id: int, session_id: int) -> str:
    return SessionTokenService().issue(user_id, session_id)


@router.post("/sessions")
def create_session(payload: CreateSessionRequest, request: Request, db: Session = Depends(get_db),
                   x_demo_access_code: str | None = Header(default=None, alias="X-Demo-Access-Code"),
                   x_user_id: str | None = Header(default=None, alias="X-User-Id")):
    settings = get_settings()
    if settings.cs_demo_mode:
        if payload.userId not in settings.allowed_user_ids:
            raise AppError("CS_UNAUTHORIZED", "演示模式只允许白名单用户")
        if x_demo_access_code != settings.cs_demo_access_code:
            raise AppError("CS_UNAUTHORIZED", "演示访问码不正确")
        user_id = int(payload.userId)
    else:
        if not x_user_id:
            raise AppError("CS_UNAUTHORIZED", "缺少受信网关身份")
        try:
            user_id = int(x_user_id)
        except ValueError as exc:
            raise AppError("CS_UNAUTHORIZED", "用户身份无效") from exc

    if not limiter.check(f"session:{user_id}", settings.cs_rate_limit_sessions_per_minute, 60).allowed:
        raise AppError("CS_RATE_LIMITED")
    edudata = get_edudata_client()
    try:
        me = edudata.get_me(user_id)
    except EduDataError as exc:
        raise _map_edu_error(exc) from exc

    entry = payload.entryContext.model_dump(exclude_none=True) if payload.entryContext else None
    if entry:
        # Entry objects are validated like business object messages. Invalid ones
        # are ignored rather than failing the whole session creation.
        for key, obj_type in (("seriesId", "series"), ("cohortId", "cohort"), ("orderId", "order")):
            if entry.get(key) is not None:
                try:
                    edudata.validate_business_object(user_id, obj_type, entry[key])
                except EduDataError:
                    entry.pop(key, None)

    now = local_now()
    expires = now + timedelta(days=30)
    session_no = _new_session_no(db)
    db.execute(
        text(
            """
            INSERT INTO cs_session
              (session_no, user_id, student_id, channel, status, handoff_status,
               entry_context_json, context_summary, last_message_at, expires_at, yn, created_at, updated_at)
            VALUES
              (:session_no, :user_id, :student_id, :channel, 'active', 'none',
               :entry, '新会话', :now, :expires, 1, :now, :now)
            """
        ),
        {
            "session_no": session_no, "user_id": user_id, "student_id": me.get("studentId"),
            "channel": payload.channel, "entry": dump_json(entry) if entry else None,
            "now": now.strftime("%Y-%m-%d %H:%M:%S"), "expires": expires.strftime("%Y-%m-%d %H:%M:%S"),
        },
    )
    session_id = int(db.execute(text("SELECT last_insert_rowid()")).scalar_one())
    # Persist a welcome message so history and state are complete.
    db.execute(
        text(
            """
            INSERT INTO cs_message
              (session_id, role, message_type, content, intent_code, confidence, trace_id,
               references_json, suggestions_json, yn, created_at, updated_at)
            VALUES
              (:sid, 'assistant', 'text', :content, NULL, NULL, :trace, '[]', :suggestions, 1, :now, :now)
            """
        ),
        {"sid": session_id, "content": WELCOME, "trace": current_trace_id(),
         "suggestions": dump_json(QUICK_REPLIES), "now": now.strftime("%Y-%m-%d %H:%M:%S")},
    )
    token = _issue_session_token(user_id, session_id)
    db.commit()
    return ok({"sessionId": session_id, "sessionNo": session_no, "sessionToken": token,
               "status": "active", "welcomeMessage": WELCOME, "quickReplies": QUICK_REPLIES})


@router.get("/sessions")
def list_sessions(user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db),
                  status: str | None = None, pageNo: int = 1, pageSize: int = 20):
    pageNo = max(1, pageNo)
    pageSize = max(1, min(pageSize, 100))
    clause = "AND status = :status" if status else ""
    params = {"uid": user.user_id, "limit": pageSize, "offset": (pageNo - 1) * pageSize}
    if status:
        params["status"] = status
    rows = fetch_all(
        db,
        f"""SELECT id, session_no, channel, status, handoff_status, context_summary,
                   last_message_at, created_at
            FROM cs_session
            WHERE user_id = :uid AND yn = 1 {clause}
            ORDER BY last_message_at DESC, id DESC
            LIMIT :limit OFFSET :offset""",
        params,
    )
    total = fetch_one(db, f"SELECT COUNT(*) AS n FROM cs_session WHERE user_id = :uid AND yn = 1 {clause}", params)
    data = [{"sessionId": r["id"], "sessionNo": r["session_no"], "channel": r["channel"],
             "status": r["status"], "handoffStatus": r["handoff_status"],
             "summary": r["context_summary"], "lastMessageAt": r["last_message_at"],
             "createdAt": r["created_at"]} for r in rows]
    return ok({"list": data, "pageNo": pageNo, "pageSize": pageSize, "total": total["n"] if total else 0})


@router.get("/sessions/{session_id}")
def get_session(session_id: int, user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    row = _owned_session(db, session_id, user.user_id)
    return ok({"sessionId": row["id"], "sessionNo": row["session_no"], "channel": row["channel"],
               "status": row["status"], "handoffStatus": row["handoff_status"],
               "summary": row["context_summary"], "lastMessageAt": row["last_message_at"],
               "createdAt": row["created_at"], "expiresAt": row["expires_at"]})


@router.post("/sessions/{session_id}/token/refresh")
def refresh_token(session_id: int, user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db),
                  authorization: str | None = Header(default=None)):
    if user.session_id != session_id:
        raise AppError("CS_SESSION_NOT_FOUND")
    _owned_session(db, session_id, user.user_id)
    token = _issue_session_token(user.user_id, session_id)
    return ok({"sessionToken": token, "expiresIn": get_settings().cs_session_token_ttl_hours * 3600})


@router.get("/sessions/{session_id}/messages")
def list_messages(session_id: int, user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db),
                  pageNo: int = 1, pageSize: int = 20):
    _owned_session(db, session_id, user.user_id)
    pageNo = max(1, pageNo)
    pageSize = max(1, min(pageSize, 100))
    rows = fetch_all(
        db,
        """SELECT id, role, message_type, content, content_json, intent_code, confidence,
                  task_id, trace_id, references_json, suggestions_json, created_at
           FROM cs_message
           WHERE session_id = :sid AND yn = 1
           ORDER BY created_at ASC, id ASC
           LIMIT :limit OFFSET :offset""",
        {"sid": session_id, "limit": pageSize, "offset": (pageNo - 1) * pageSize},
    )
    total = fetch_one(db, "SELECT COUNT(*) AS n FROM cs_message WHERE session_id = :sid AND yn = 1",
                      {"sid": session_id})
    data = [{"messageId": r["id"], "role": r["role"], "messageType": r["message_type"],
             "content": r["content"], "contentJson": load_json(r["content_json"], None),
             "intent": r["intent_code"], "confidence": r["confidence"], "taskId": r["task_id"],
             "traceId": r["trace_id"], "references": load_json(r["references_json"], []),
             "quickReplies": load_json(r["suggestions_json"], []), "createdAt": r["created_at"]}
            for r in rows]
    return ok({"list": data, "pageNo": pageNo, "pageSize": pageSize, "total": total["n"] if total else 0})


def _validate_message(payload: SendMessageRequest) -> tuple[str, str | None, str | None]:
    if payload.messageType not in {"text", "business_object"}:
        raise AppError("CS_INVALID_MESSAGE_TYPE")
    if payload.messageType == "text":
        content = (payload.content or "").strip()
        if not content:
            raise AppError("CS_VALIDATION_ERROR", "消息内容不能为空")
        if len(content) > 2000:
            raise AppError("CS_MESSAGE_TOO_LONG")
        return content, None, None
    if not payload.payload:
        raise AppError("CS_INVALID_BUSINESS_OBJECT", "业务对象消息缺少 payload")
    object_type = payload.payload.get("objectType")
    if object_type not in {"series", "cohort", "order", "refund_request", "ticket"}:
        raise AppError("CS_INVALID_BUSINESS_OBJECT")
    if payload.payload.get("objectId") is None:
        raise AppError("CS_INVALID_BUSINESS_OBJECT", "业务对象缺少 objectId")
    display = payload.payload.get("displayText") or object_type
    return display, dump_json(payload.payload), object_type


def _existing_response(db: Session, session_id: int, client_message_id: str,
                       content: str | None, content_json: str | None) -> dict[str, Any] | None:
    existing = fetch_one(
        db,
        "SELECT * FROM cs_message WHERE session_id = :sid AND client_message_id = :cid AND yn = 1",
        {"sid": session_id, "cid": client_message_id},
    )
    if not existing:
        return None
    same = (existing["content"] or "") == (content or "") and (existing["content_json"] or None) == (content_json or None)
    if not same:
        raise AppError("CS_DUPLICATE_MESSAGE")
    assistant = fetch_one(
        db,
        """SELECT * FROM cs_message
           WHERE session_id = :sid AND role = 'assistant' AND id > :mid AND yn = 1
           ORDER BY id ASC LIMIT 1""",
        {"sid": session_id, "mid": existing["id"]},
    )
    if not assistant:
        return {"messageId": existing["id"], "reply": "这条消息已经处理过了。", "intent": None,
                "taskState": None, "references": [], "quickReplies": []}
    return {
        "messageId": assistant["id"], "reply": assistant["content"],
        "intent": {"code": assistant["intent_code"], "confidence": assistant["confidence"]},
        "taskState": None,
        "references": load_json(assistant["references_json"], []),
        "quickReplies": load_json(assistant["suggestions_json"], []),
        "idempotent": True,
    }


def _persist_and_orchestrate(db: Session, session: dict[str, Any], user_id: int,
                             payload: SendMessageRequest) -> tuple[dict[str, Any], dict[str, Any], str]:
    content, content_json, object_type = _validate_message(payload)
    cached = _existing_response(db, int(session["id"]), payload.clientMessageId, content, content_json)
    if cached is not None:
        return cached, {}, content
    if not limiter.check(f"msg:{session['id']}", get_settings().cs_rate_limit_messages_per_minute, 60).allowed:
        raise AppError("CS_RATE_LIMITED")
    trace = current_trace_id()
    now = now_str()
    db.execute(
        text(
            """
            INSERT INTO cs_message
              (session_id, role, message_type, content, content_json, trace_id, client_message_id,
               references_json, suggestions_json, yn, created_at, updated_at)
            VALUES
              (:sid, 'user', :mtype, :content, :content_json, :trace, :cid,
               '[]', '[]', 1, :now, :now)
            """
        ),
        {"sid": session["id"], "mtype": payload.messageType, "content": content,
         "content_json": content_json, "trace": trace, "cid": payload.clientMessageId, "now": now},
    )
    user_message_id = int(db.execute(text("SELECT last_insert_rowid()")).scalar_one())
    db.commit()

    business_object = payload.payload if payload.messageType == "business_object" else None
    orchestrator = Orchestrator(db)
    result = orchestrator.handle_turn(session, user_id, content, business_object=business_object,
                                      message_id=user_message_id)
    task_id = (result.task_state or {}).get("taskId")
    db.execute(
        text("UPDATE cs_message SET intent_code = :intent, confidence = :confidence WHERE id = :id"),
        {"intent": result.intent.get("code"), "confidence": result.intent.get("confidence"),
         "id": user_message_id},
    )
    db.execute(
        text(
            """
            INSERT INTO cs_message
              (session_id, role, message_type, content, intent_code, confidence, task_id, trace_id,
               references_json, suggestions_json, yn, created_at, updated_at)
            VALUES
              (:sid, 'assistant', 'text', :content, :intent, :confidence, :task_id, :trace,
               :refs, :suggestions, 1, :now, :now)
            """
        ),
        {"sid": session["id"], "content": result.reply_text, "intent": result.intent.get("code"),
         "confidence": result.intent.get("confidence"), "task_id": task_id, "trace": trace,
         "refs": dump_json(result.references), "suggestions": dump_json(result.quick_replies),
         "now": now_str()},
    )
    assistant_id = int(db.execute(text("SELECT last_insert_rowid()")).scalar_one())
    handoff_status = (result.handoff or {}).get("status")
    db.execute(
        text("UPDATE cs_session SET last_message_at = :now, updated_at = :now WHERE id = :sid"),
        {"now": now_str(), "sid": session["id"]},
    )
    if handoff_status:
        db.execute(text("UPDATE cs_session SET handoff_status = :status WHERE id = :sid"),
                   {"status": handoff_status, "sid": session["id"]})
    db.commit()
    response = {
        "messageId": assistant_id,
        "reply": result.reply_text,
        "intent": result.intent,
        "taskState": result.task_state,
        "references": result.references,
        "quickReplies": result.quick_replies,
        "actions": result.actions,
        "handoff": result.handoff,
        "clarifyOptions": result.clarify_options,
        "traceId": trace,
    }
    return response, result.to_dict(), content


@router.post("/sessions/{session_id}/messages")
def send_message(session_id: int, payload: SendMessageRequest,
                 user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    if user.session_id != session_id:
        raise AppError("CS_SESSION_NOT_FOUND")
    session = _owned_session(db, session_id, user.user_id, active=True)
    response, _result, _ = _persist_and_orchestrate(db, session, user.user_id, payload)
    return ok(response)


def _sse(event: str, data: dict[str, Any], event_id: int | None = None) -> str:
    lines = []
    if event_id is not None:
        lines.append(f"id: {event_id}")
    lines.append(f"event: {event}")
    lines.append("data: " + json.dumps(data, ensure_ascii=False, separators=(",", ":")))
    return "\n".join(lines) + "\n\n"


@router.post("/sessions/{session_id}/messages/stream")
def stream_message(session_id: int, payload: SendMessageRequest,
                   user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    if user.session_id != session_id:
        raise AppError("CS_SESSION_NOT_FOUND")
    session = _owned_session(db, session_id, user.user_id, active=True)
    response, result, _ = _persist_and_orchestrate(db, session, user.user_id, payload)

    def gen():
        event_id = 1
        yield _sse("meta", {"sessionId": session_id, "messageId": response["messageId"],
                            "traceId": response["traceId"]}, event_id)
        event_id += 1
        if response.get("taskState"):
            yield _sse("state", response["taskState"], event_id)
            event_id += 1
        for ref in response.get("references", []):
            yield _sse("reference", ref, event_id)
            event_id += 1
        text = response.get("reply", "")
        for i in range(0, len(text), 18):
            yield _sse("delta", {"text": text[i:i + 18]}, event_id)
            event_id += 1
        for action in response.get("actions", []):
            yield _sse("action", action, event_id)
            event_id += 1
        yield _sse("done", {"finishReason": "stop", "usage": {"promptTokens": 0, "completionTokens": 0}}, event_id)

    return StreamingResponse(gen(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@router.get("/sessions/{session_id}/state")
def session_state(session_id: int, user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    _owned_session(db, session_id, user.user_id)
    repo = TaskRepository(db)
    active = repo.get_active_task(session_id)
    stack = repo.get_stack(session_id)
    last_intent = fetch_one(
        db, """SELECT chosen_intent, confidence, route FROM cs_intent_log
               WHERE session_id = :sid ORDER BY id DESC LIMIT 1""", {"sid": session_id})
    task_stack = [{"taskId": t["id"], "taskType": t["task_type"], "status": t["status"],
                   "stackPosition": t.get("stack_position")} for t in stack]
    return ok({
        "sessionId": session_id,
        "status": "active",
        "currentTask": None if not active else {
            "taskId": active["id"], "taskType": active["task_type"], "status": active["status"],
            "slots": active.get("slots", {}), "missingSlots": active.get("missing_slots", []),
            "confirmSummary": active.get("confirm_summary"),
        },
        "taskStack": task_stack,
        "lastIntent": None if not last_intent else {"code": last_intent["chosen_intent"],
                                                     "confidence": last_intent["confidence"],
                                                     "route": last_intent["route"]},
    })


@router.post("/sessions/{session_id}/tasks/{task_id}/cancel")
def cancel_task(session_id: int, task_id: int, user: CurrentUser = Depends(get_current_user),
                db: Session = Depends(get_db)):
    _owned_session(db, session_id, user.user_id, active=True)
    task = fetch_one(db, "SELECT * FROM cs_task_instance WHERE id = :id AND session_id = :sid AND yn = 1",
                     {"id": task_id, "sid": session_id})
    if not task:
        raise AppError("CS_TASK_NOT_FOUND")
    if task["status"] == "executing":
        raise AppError("CS_TASK_NOT_CANCELLABLE")
    engine = TaskEngine(db)
    try:
        task = engine.cancel_task(task_id)
    except AppError:
        raise
    db.commit()
    return ok({"taskId": task["id"], "status": task["status"]})


@router.post("/sessions/{session_id}/handoff")
def handoff(session_id: int, payload: HandoffRequest | None = None,
            user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    session = _owned_session(db, session_id, user.user_id, active=True)
    active = TaskRepository(db).get_active_task(session_id)
    reason = (payload.reason if payload else None) or "用户主动要求人工"
    result = HandoffService(db, get_edudata_client()).handoff(session, user.user_id, reason, active)
    db.commit()
    return ok(result.to_dict())


@router.post("/sessions/{session_id}/feedback")
def feedback(session_id: int, payload: FeedbackRequest,
             user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    _owned_session(db, session_id, user.user_id)
    db.execute(
        text("""INSERT INTO cs_feedback (session_id, score, comment, yn, created_at)
                VALUES (:sid, :score, :comment, 1, :now)"""),
        {"sid": session_id, "score": payload.score, "comment": payload.comment, "now": now_str()},
    )
    db.commit()
    return ok({"sessionId": session_id, "score": payload.score})


@router.post("/sessions/{session_id}/close")
def close_session(session_id: int, user: CurrentUser = Depends(get_current_user),
                  db: Session = Depends(get_db)):
    session = _owned_session(db, session_id, user.user_id, active=True)
    active = TaskRepository(db).get_active_task(session_id)
    if active and active["status"] == "executing":
        raise AppError("CS_TASK_NOT_CANCELLABLE", "任务正在执行，请稍后再关闭会话")
    if active:
        TaskEngine(db).cancel_task(int(active["id"]))
    db.execute(
        text("UPDATE cs_session SET status = 'closed', closed_at = :now, updated_at = :now, current_task_id = NULL WHERE id = :sid"),
        {"now": now_str(), "sid": session_id},
    )
    db.commit()
    return ok({"sessionId": session_id, "status": "closed"})
