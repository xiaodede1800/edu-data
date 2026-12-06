#!/usr/bin/env python
"""Generate the full Markdown API reference from the FastAPI OpenAPI schema.

Usage:
    python scripts/generate_api_doc.py [output]

The default output is ../edu-data/docs/api/edu-cs-service-api.md relative to
the backend root. Endpoint paths, parameters and request schemas come from the
live OpenAPI document; descriptions and response examples are curated from the
PRD and the implementation.
"""
from __future__ import annotations

import json
import os
import sys
import tempfile
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault("CS_DB_PATH", str(Path(tempfile.gettempdir()) / "edu_cs_apidoc.db"))

from app.api.errors import ERRORS  # noqa: E402
from app.main import app  # noqa: E402

SPEC = app.openapi()
SCHEMAS = SPEC["components"]["schemas"]

# ---------------------------------------------------------------------------
# Documentation metadata
# ---------------------------------------------------------------------------
SESSION_ERRORS = ["CS_UNAUTHORIZED", "CS_SESSION_NOT_FOUND", "CS_SESSION_CLOSED", "CS_RATE_LIMITED"]
ADMIN_AUTH_ERRORS = ["CS_UNAUTHORIZED", "CS_FORBIDDEN"]

FIELD_DOCS = {
    "userId": "用户 ID。演示模式下必须属于 `CS_DEMO_ALLOWED_USER_IDS` 白名单；生产模式忽略该字段，以受信网关身份为准。",
    "channel": "渠道标识，默认 `web_demo`。",
    "entryContext": "入口上下文，用于欢迎语和初始槽位；对象会做存在性与归属校验，校验失败时忽略。",
    "page": "来源页面标识，如 `series_detail`、`order_detail`。",
    "seriesId": "课程系列 ID。",
    "cohortId": "班次 ID。",
    "orderId": "订单 ID。",
    "clientMessageId": "客户端消息唯一 ID，同一会话内唯一，用于消息幂等。",
    "messageType": "消息类型：`text`（文本）或 `business_object`（业务对象）。",
    "content": "文本消息内容；`text` 类型必填，最长 2000 字。",
    "payload": "业务对象消息载荷，`messageType=business_object` 时必填。",
    "score": "满意度评分，1–5 分。",
    "comment": "满意度评价文字，最多 300 字。",
    "reason": "转人工原因。",
    "username": "后台用户名。",
    "password": "后台密码。",
    "displayName": "后台账号显示名。",
    "role": "后台角色：`admin` / `operator` / `auditor`。",
    "eduStaffId": "可选，绑定 edu-data 职员 ID，用于 `X-Operator-User-Id` 审计。",
    "parentId": "父分类 ID；为空表示一级分类。",
    "categoryCode": "分类编码，全局唯一。",
    "categoryName": "分类名称。",
    "sortNo": "排序值，越小越靠前。",
    "categoryId": "知识分类 ID。",
    "title": "文章标题。",
    "summary": "文章摘要。",
    "contentMd": "Markdown 正文。",
    "tags": "文章标签数组。",
    "effectiveFrom": "生效开始时间，`YYYY-MM-DD`。",
    "effectiveTo": "生效结束时间，`YYYY-MM-DD`。",
    "question": "标准问题。",
    "answer": "标准答案。",
    "variants": "相似问法数组，保存时去重。",
    "priority": "优先级，数值越大越靠前。",
    "status": "状态。FAQ 可选 `draft` / `published` / `offline`。",
    "flowCode": "流程编码，全局唯一。",
    "flowName": "流程名称。",
    "intents": "流程绑定的意图编码数组。",
    "definition": "流程定义 JSON：`flowCode`、`flowName`、`intents`、`slots`、`steps`、`confirmPolicy`、`handoffPolicy`。",
    "writeOperation": "流程是否包含业务写操作；为 `true` 时发布要求配置确认策略。",
    "input": "流程测试输入文本。",
    "configKey": "模型配置键，如 `llm.chat.default`。",
    "provider": "模型供应商标识。",
    "baseUrl": "模型服务 Base URL。",
    "modelName": "模型名称。",
    "apiKey": "模型 API Key。仅写入，响应只返回掩码。",
    "params": "模型调用参数对象，如温度、最大输出 token。",
    "timeoutMs": "调用超时毫秒数。",
}

SCHEMA_FIELD_DOCS = {
    ("AdminUserUpdate", "status"): "账号状态：`active` / `disabled`。",
}

PARAM_DOCS = {
    "session_id": "会话 ID。",
    "task_id": "任务实例 ID。",
    "article_id": "知识库文章 ID。",
    "faq_id": "FAQ ID。",
    "flow_id": "任务流程 ID。",
    "category_id": "知识分类 ID。",
    "user_id": "后台账号 ID。",
    "status": "状态过滤。",
    "handoff": "转人工状态过滤：`none` / `pending` / `created` / `failed` / `no_ticket`。",
    "keyword": "关键词过滤。",
    "categoryId": "知识分类 ID 过滤。",
    "pageNo": "页码，从 1 开始，默认 1。",
    "pageSize": "每页条数，默认 20，最大 100（转人工列表最大 50）。",
    "days": "统计最近天数，1–90，默认 7。",
    "result": "审计结果过滤：`success` / `denied` / `partial`。",
    "authorization": "`Bearer <token>`。学生会话接口使用 sessionToken，后台接口使用后台 JWT。",
    "X-Demo-Access-Code": "演示模式创建会话必填；默认 `DEMO-2026`（由 `CS_DEMO_ACCESS_CODE` 配置）。",
    "X-User-Id": "生产模式创建会话必填；受信网关注入的用户 ID。",
}

EXAMPLE_VALUES = {
    "userId": 1001,
    "channel": "web_demo",
    "entryContext": {"page": "series_detail", "seriesId": 9001, "cohortId": 30001},
    "page": "series_detail",
    "seriesId": 9001,
    "cohortId": 30001,
    "orderId": 70001,
    "clientMessageId": "c-20261206-0001",
    "messageType": "text",
    "content": "帮我查一下订单 ORD202601010001",
    "payload": {"objectType": "cohort", "objectId": 30001, "displayText": "2026 春季直播 1 班"},
    "score": 5,
    "comment": "回答很清楚",
    "reason": "需要人工协助",
    "username": "jiangwan",
    "password": "demo2026",
    "displayName": "测试运营",
    "role": "operator",
    "eduStaffId": 90001,
    "parentId": None,
    "categoryCode": "demo_category",
    "categoryName": "演示分类",
    "sortNo": 10,
    "categoryId": 12,
    "title": "退款到账时效说明",
    "summary": "退款申请提交后的审批与到账时效。",
    "contentMd": "## 退款到账时效\n\n审批通过后，微信或支付宝一般 1–3 个工作日到账。",
    "tags": ["退款", "到账"],
    "effectiveFrom": None,
    "effectiveTo": None,
    "question": "退款多久能到账？",
    "answer": "审批通过后 1–3 个工作日到账，银行卡 3–7 个工作日。",
    "variants": ["退款几天到账", "退款什么时候到账"],
    "priority": 10,
    "status": "draft",
    "flowCode": "demo_flow",
    "flowName": "演示流程",
    "intents": ["chitchat"],
    "definition": {
        "flowCode": "demo_flow",
        "flowName": "演示流程",
        "intents": ["chitchat"],
        "slots": [],
        "steps": [{"type": "respond", "template": "你好，这里是演示流程。"}],
        "confirmPolicy": "none",
        "handoffPolicy": {"onFailure": "offer_ticket"},
    },
    "writeOperation": False,
    "input": "我要退款",
    "configKey": "llm.chat.default",
    "provider": "Anthropic",
    "baseUrl": "https://api.anthropic.com",
    "modelName": "claude-sonnet-5-5",
    "apiKey": "sk-demo-1234",
    "params": {"temperature": 0.2, "maxOutputTokens": 1024},
    "timeoutMs": 15000,
}

# ---------------------------------------------------------------------------
# Endpoint catalogue. Paths are matched against the generated OpenAPI spec.
# ---------------------------------------------------------------------------
OPS: list[dict[str, Any]] = [
    # ---------------- health ----------------
    {
        "group": "健康检查", "method": "GET", "path": "/health/live", "title": "存活探针",
        "desc": "返回服务进程是否存活，不检查数据库。用于容器 liveness probe。",
        "auth": "public", "roles": "无需认证", "errors": [],
        "resp": {"status": "up", "version": "0.1.0", "traceId": "tr_2f1c9a0b7d3e4c11"},
    },
    {
        "group": "健康检查", "method": "GET", "path": "/health/ready", "title": "就绪探针",
        "desc": "检查数据库连接和核心表是否存在；失败时返回 `status=degraded`。",
        "auth": "public", "roles": "无需认证", "errors": [],
        "notes": ["成功时返回统一 envelope；数据库或核心表检查失败时返回 `{\"status\":\"degraded\",\"checks\":{...}}`，不包含 `code/message`。"],
        "resp": {"status": "ok", "checks": {"database": "up", "schema": "ok"}},
    },
    {
        "group": "健康检查", "method": "GET", "path": "/health/version", "title": "版本信息",
        "desc": "返回服务版本、运行环境和数据库文件名。",
        "auth": "public", "roles": "无需认证", "errors": [],
        "resp": {"version": "0.1.0", "env": "dev", "database": "edu_cs.db"},
    },
    {
        "group": "健康检查", "method": "GET", "path": "/", "title": "服务首页",
        "desc": "返回服务名、Swagger 文档地址和健康检查地址。",
        "auth": "public", "roles": "无需认证", "errors": [], "plain": True,
        "resp": {"service": "edu-cs-service", "docs": "/docs", "health": "/health/live"},
    },
    # ---------------- student sessions ----------------
    {
        "group": "学生会话", "method": "POST", "path": "/api/v1/cs/sessions", "title": "创建会话",
        "desc": "创建学员会话，校验用户在 edu-data 存在且启用，返回会话 token、欢迎语和快捷入口。",
        "auth": "demo", "roles": "演示白名单用户 / 受信网关身份",
        "errors": ["CS_UNAUTHORIZED", "CS_RATE_LIMITED", "CS_BUSINESS_API_TIMEOUT", "CS_BUSINESS_API_ERROR"],
        "notes": [
            "演示模式必须携带 `X-Demo-Access-Code`，且 `userId` 属于 `CS_DEMO_ALLOWED_USER_IDS`。",
            "非演示模式忽略请求体 `userId`，从受信网关的 `X-User-Id` 读取身份。",
            "`entryContext` 中无效或不属于当前用户的对象会被忽略，不会导致建会话失败。",
        ],
        "resp": {
            "sessionId": 100001,
            "sessionNo": "CS202612060001",
            "sessionToken": "eyJhbGciOiJIUzI1NiIs...",
            "status": "active",
            "welcomeMessage": "你好，我是课程助手，可以帮你查课程、订单、学习进度，或提交退款/工单。",
            "quickReplies": ["课程咨询", "查订单", "学习进度", "退款/售后"],
        },
    },
    {
        "group": "学生会话", "method": "GET", "path": "/api/v1/cs/sessions", "title": "我的会话列表",
        "desc": "分页查询当前用户的活跃/历史会话，按最近消息时间倒序。",
        "auth": "session", "roles": "会话所属学员", "errors": SESSION_ERRORS,
        "resp": {
            "list": [{
                "sessionId": 100001, "sessionNo": "CS202612060001", "channel": "web_demo",
                "status": "active", "handoffStatus": "none", "summary": "新会话",
                "lastMessageAt": "2026-12-06 10:20:00", "createdAt": "2026-12-06 10:18:00",
            }],
            "pageNo": 1, "pageSize": 20, "total": 1,
        },
    },
    {
        "group": "学生会话", "method": "GET", "path": "/api/v1/cs/sessions/{session_id}", "title": "会话详情",
        "desc": "查询当前用户某个会话的基本信息和过期时间。",
        "auth": "session", "roles": "会话所属学员", "errors": SESSION_ERRORS,
        "resp": {
            "sessionId": 100001, "sessionNo": "CS202612060001", "channel": "web_demo",
            "status": "active", "handoffStatus": "none", "summary": "新会话",
            "lastMessageAt": "2026-12-06 10:20:00", "createdAt": "2026-12-06 10:18:00",
            "expiresAt": "2027-01-05 10:18:00",
        },
    },
    {
        "group": "学生会话", "method": "POST", "path": "/api/v1/cs/sessions/{session_id}/token/refresh", "title": "刷新会话 Token",
        "desc": "为当前会话签发新的 sessionToken，不改变会话内容和任务状态。",
        "auth": "session", "roles": "会话所属学员", "errors": SESSION_ERRORS,
        "resp": {"sessionToken": "eyJhbGciOiJIUzI1NiIs...", "expiresIn": 86400},
    },
    {
        "group": "学生会话", "method": "POST", "path": "/api/v1/cs/sessions/{session_id}/close", "title": "关闭会话",
        "desc": "关闭会话；若存在收集/确认中的任务会先取消，执行中的任务拒绝关闭。",
        "auth": "session", "roles": "会话所属学员",
        "errors": ["CS_UNAUTHORIZED", "CS_SESSION_NOT_FOUND", "CS_SESSION_CLOSED", "CS_TASK_NOT_CANCELLABLE"],
        "resp": {"sessionId": 100001, "status": "closed"},
    },
    # ---------------- student messages ----------------
    {
        "group": "学生消息", "method": "GET", "path": "/api/v1/cs/sessions/{session_id}/messages", "title": "消息历史",
        "desc": "按时间正序分页查询会话消息，包含意图、引用来源、快捷建议和 traceId。",
        "auth": "session", "roles": "会话所属学员", "errors": SESSION_ERRORS,
        "resp": {
            "list": [
                {"messageId": 500001, "role": "assistant", "messageType": "text",
                 "content": "你好，我是课程助手，可以帮你查课程、订单、学习进度，或提交退款/工单。",
                 "contentJson": None, "intent": None, "confidence": None, "taskId": None,
                 "traceId": "tr_2f1c9a0b7d3e4c11", "references": [],
                 "quickReplies": ["课程咨询", "查订单"], "createdAt": "2026-12-06 10:18:00"},
                {"messageId": 500002, "role": "user", "messageType": "text",
                 "content": "帮我查一下订单 ORD202601010001", "contentJson": None,
                 "intent": "order_query", "confidence": 0.94, "taskId": 600001,
                 "traceId": "tr_2f1c9a0b7d3e4c11", "references": [],
                 "quickReplies": [], "createdAt": "2026-12-06 10:19:00"},
            ],
            "pageNo": 1, "pageSize": 20, "total": 2,
        },
    },
    {
        "group": "学生消息", "method": "POST", "path": "/api/v1/cs/sessions/{session_id}/messages", "title": "发送消息（非流式）",
        "desc": "发送文本或业务对象消息，完成意图识别、任务执行/检索，并持久化用户与助手消息。",
        "auth": "session", "roles": "会话所属学员",
        "errors": SESSION_ERRORS + [
            "CS_MESSAGE_TOO_LONG", "CS_DUPLICATE_MESSAGE", "CS_INVALID_MESSAGE_TYPE",
            "CS_INVALID_BUSINESS_OBJECT", "CS_TASK_STACK_FULL", "CS_BUSINESS_API_ERROR",
        ],
        "notes": [
            "`clientMessageId` 相同且内容一致时返回缓存回复并带 `idempotent: true`；内容不一致返回 `CS_DUPLICATE_MESSAGE`。",
            "业务对象类型仅支持 `series`、`cohort`、`order`、`refund_request`、`ticket`；订单/退款/工单必须属于当前用户。",
        ],
        "multi_examples": [
            ("文本消息", {"clientMessageId": "c-20261206-0001", "messageType": "text",
                       "content": "帮我查一下订单 ORD202601010001"}),
            ("业务对象消息", {"clientMessageId": "c-20261206-0002", "messageType": "business_object",
                         "payload": {"objectType": "cohort", "objectId": 30001,
                                     "displayText": "2026 春季直播 1 班"}}),
        ],
        "resp": {
            "messageId": 500003,
            "reply": "查到订单 **ORD202601010001**，状态为「paid」。\n课程：高考数学冲刺班 · 2026 春季直播 1 班\n实付金额 ¥3999.00；支付时间 2026-11-28 21:06:42。",
            "intent": {"code": "order_query", "confidence": 0.94, "route": "task",
                       "candidates": [{"code": "order_query", "confidence": 0.94, "reason": "规则命中订单号"}]},
            "taskState": {"taskId": 600001, "taskType": "order_query", "status": "completed",
                          "slots": {"orderNo": "ORD202601010001", "orderId": 70001},
                          "missingSlots": [], "confirmSummary": None},
            "references": [{"sourceType": "business", "sourceId": "70001",
                            "title": "订单 ORD202601010001", "snippet": "", "score": 0, "metadata": {}}],
            "quickReplies": [],
            "actions": [],
            "handoff": None,
            "clarifyOptions": [],
            "traceId": "tr_9a1b2c3d4e5f6071",
        },
    },
    {
        "group": "学生消息", "method": "POST", "path": "/api/v1/cs/sessions/{session_id}/messages/stream", "title": "发送消息（SSE 流式）",
        "desc": "与发送消息相同，但以 `text/event-stream` 返回 `meta`、`state`、`reference`、`delta`、`action`、`done` 事件。",
        "auth": "session", "roles": "会话所属学员",
        "errors": SESSION_ERRORS + ["CS_MESSAGE_TOO_LONG", "CS_DUPLICATE_MESSAGE", "CS_INVALID_MESSAGE_TYPE"],
        "sse": True,
        "notes": [
            "消息在流开始前已落库；流式只影响传输方式，不影响任务执行。",
            "当前 MVP 未实现 `Last-Event-ID` 断线续传，重连后请通过消息历史/状态接口恢复。",
        ],
        "resp": None,
    },
    {
        "group": "学生消息", "method": "GET", "path": "/api/v1/cs/sessions/{session_id}/state", "title": "会话状态",
        "desc": "查询当前任务、已填/缺失槽位、确认摘要、任务栈和最近一次意图。",
        "auth": "session", "roles": "会话所属学员", "errors": SESSION_ERRORS,
        "resp": {
            "sessionId": 100001, "status": "active",
            "currentTask": {"taskId": 600002, "taskType": "refund_request", "status": "collecting",
                            "slots": {"orderNo": "ORD202601010001", "refundType": "schedule_conflict"},
                            "missingSlots": ["refundReason", "applyAmount"], "confirmSummary": None},
            "taskStack": [{"taskId": 600001, "taskType": "order_query", "status": "suspended",
                           "stackPosition": 1}],
            "lastIntent": {"code": "refund_request", "confidence": 0.9, "route": "task"},
        },
    },
    {
        "group": "学生消息", "method": "POST", "path": "/api/v1/cs/sessions/{session_id}/tasks/{task_id}/cancel", "title": "取消任务",
        "desc": "取消收集/确认中的任务；执行中的任务不可取消。",
        "auth": "session", "roles": "会话所属学员",
        "errors": ["CS_UNAUTHORIZED", "CS_SESSION_NOT_FOUND", "CS_SESSION_CLOSED",
                   "CS_TASK_NOT_FOUND", "CS_TASK_NOT_CANCELLABLE"],
        "resp": {"taskId": 600002, "status": "cancelled"},
    },
    {
        "group": "学生消息", "method": "POST", "path": "/api/v1/cs/sessions/{session_id}/handoff", "title": "主动转人工",
        "desc": "记录转人工请求；有明确订单明细时创建 edu-data 工单，无订单明细时返回人工联系方式。",
        "auth": "session", "roles": "会话所属学员",
        "errors": ["CS_UNAUTHORIZED", "CS_SESSION_NOT_FOUND", "CS_SESSION_CLOSED",
                   "CS_BUSINESS_API_ERROR", "CS_SERVICE_AUTH_FAILED"],
        "notes": [
            "有订单上下文且创建成功：`status=created`，返回 `ticketNo`。",
            "无订单上下文：`status=no_ticket`，返回配置的 `handoff.contact`。",
            "创建失败：`status=failed`，返回可操作提示和人工联系方式。",
        ],
        "resp": {"status": "created", "ticketId": 80001, "ticketNo": "TK202612060001",
                 "contact": None, "reason": "需要人工协助",
                 "summary": "用户要求人工协助。原因：需要人工协助"},
    },
    {
        "group": "学生消息", "method": "POST", "path": "/api/v1/cs/sessions/{session_id}/feedback", "title": "满意度反馈",
        "desc": "提交 1–5 分满意度评分和可选评价。",
        "auth": "session", "roles": "会话所属学员",
        "errors": ["CS_UNAUTHORIZED", "CS_SESSION_NOT_FOUND", "CS_VALIDATION_ERROR"],
        "resp": {"sessionId": 100001, "score": 5},
    },
    # ---------------- admin auth ----------------
    {
        "group": "后台认证", "method": "POST", "path": "/api/v1/cs/admin/auth/login", "title": "后台登录",
        "desc": "用户名密码登录，成功返回 8 小时有效的后台 JWT。连续失败 5 次锁定 15 分钟。",
        "auth": "public", "roles": "公开",
        "errors": ["CS_ADMIN_LOGIN_FAILED", "CS_ACCOUNT_LOCKED"],
        "resp": {"token": "eyJhbGciOiJIUzI1NiIs...",
                 "admin": {"id": 1, "username": "jiangwan", "displayName": "姜晚", "role": "admin",
                           "status": "active", "eduStaffId": None, "lastLoginAt": "2026-12-06 10:00:00"}},
    },
    {
        "group": "后台认证", "method": "POST", "path": "/api/v1/cs/admin/auth/logout", "title": "后台登出",
        "desc": "客户端丢弃 JWT；服务端为无状态校验，返回登出确认。",
        "auth": "admin", "roles": "任意已登录后台账号", "errors": ADMIN_AUTH_ERRORS,
        "resp": {"loggedOut": True},
    },
    {
        "group": "后台认证", "method": "GET", "path": "/api/v1/cs/admin/me", "title": "当前管理员",
        "desc": "返回当前后台账号的资料、角色和最近登录时间。",
        "auth": "admin", "roles": "任意已登录后台账号", "errors": ADMIN_AUTH_ERRORS,
        "resp": {"id": 1, "username": "jiangwan", "displayName": "姜晚", "role": "admin",
                 "status": "active", "eduStaffId": None, "lastLoginAt": "2026-12-06 10:00:00"},
    },
    # ---------------- KB categories ----------------
    {
        "group": "知识库分类", "method": "GET", "path": "/api/v1/cs/admin/kb/categories", "title": "分类列表",
        "desc": "返回平台知识分类树（扁平列表），包含每个分类下的文章数量。",
        "auth": "admin", "roles": "admin / operator", "errors": ADMIN_AUTH_ERRORS,
        "resp": [{"id": 12, "parentId": None, "code": "refund", "name": "退款与售后",
                  "scope": "platform", "sortNo": 20, "count": 0}],
    },
    {
        "group": "知识库分类", "method": "POST", "path": "/api/v1/cs/admin/kb/categories", "title": "新建分类",
        "desc": "创建平台级知识分类。",
        "auth": "admin", "roles": "admin / operator",
        "errors": ADMIN_AUTH_ERRORS + ["CS_VALIDATION_ERROR"],
        "resp": {"id": 123},
    },
    {
        "group": "知识库分类", "method": "PUT", "path": "/api/v1/cs/admin/kb/categories/{category_id}", "title": "编辑分类",
        "desc": "更新分类编码、名称、父级和排序。",
        "auth": "admin", "roles": "admin / operator",
        "errors": ADMIN_AUTH_ERRORS + ["CS_VALIDATION_ERROR"],
        "resp": {"id": 12},
    },
    {
        "group": "知识库分类", "method": "DELETE", "path": "/api/v1/cs/admin/kb/categories/{category_id}", "title": "删除分类",
        "desc": "逻辑删除分类；存在子分类或文章时拒绝删除。",
        "auth": "admin", "roles": "admin / operator",
        "errors": ADMIN_AUTH_ERRORS + ["CS_VALIDATION_ERROR"],
        "resp": {"id": 12, "deleted": True},
    },
    # ---------------- KB articles ----------------
    {
        "group": "知识库文章", "method": "GET", "path": "/api/v1/cs/admin/kb/articles", "title": "文章列表",
        "desc": "分页查询知识库文章，支持状态、分类、关键词过滤。",
        "auth": "admin", "roles": "admin / operator", "errors": ADMIN_AUTH_ERRORS,
        "resp": {"list": [{
            "id": 301, "title": "退款申请的受理范围与到账时效", "summary": "退款规则说明",
            "categoryId": 121, "category": "退款流程", "contentMd": "## 受理范围\n...",
            "tags": ["退款", "时效"], "status": "published", "editStatus": "published",
            "scope": "platform", "currentVersionId": 1303, "effectiveFrom": None,
            "effectiveTo": None, "indexStatus": "indexed", "submittedAt": None,
            "lastPublishedAt": "2026-11-20 10:00:00", "updatedAt": "2026-11-20 10:00:00",
            "author": "姜晚", "yn": 1,
        }], "pageNo": 1, "pageSize": 20, "total": 1},
    },
    {
        "group": "知识库文章", "method": "POST", "path": "/api/v1/cs/admin/kb/articles", "title": "新建文章",
        "desc": "创建知识库草稿。正文使用 Markdown；新建后状态为 `draft`。",
        "auth": "admin", "roles": "admin / operator",
        "errors": ADMIN_AUTH_ERRORS + ["CS_VALIDATION_ERROR"],
        "resp": {"id": 311},
    },
    {
        "group": "知识库文章", "method": "GET", "path": "/api/v1/cs/admin/kb/articles/{article_id}", "title": "文章详情",
        "desc": "返回文章编辑内容、线上版本 ID 和发布状态。",
        "auth": "admin", "roles": "admin / operator",
        "errors": ADMIN_AUTH_ERRORS + ["CS_VALIDATION_ERROR"],
        "resp": {
            "id": 311, "title": "退款到账时效说明", "summary": "退款规则说明",
            "categoryId": 12, "category": "退款与售后", "contentMd": "## 退款到账时效\n...",
            "tags": ["退款"], "status": "draft", "editStatus": "draft", "scope": "platform",
            "currentVersionId": None, "effectiveFrom": None, "effectiveTo": None,
            "indexStatus": "pending", "submittedAt": None, "lastPublishedAt": None,
            "updatedAt": "2026-12-06 10:00:00", "author": "姜晚", "yn": 1,
        },
    },
    {
        "group": "知识库文章", "method": "PUT", "path": "/api/v1/cs/admin/kb/articles/{article_id}", "title": "编辑文章",
        "desc": "更新文章草稿字段；只传需要修改的字段。",
        "auth": "admin", "roles": "admin / operator",
        "errors": ADMIN_AUTH_ERRORS + ["CS_VALIDATION_ERROR"],
        "resp": {
            "id": 311, "title": "退款到账时效说明", "status": "published", "editStatus": "published",
            "currentVersionId": 1320, "indexStatus": "indexed", "updatedAt": "2026-12-06 10:05:00",
        },
    },
    {
        "group": "知识库文章", "method": "POST", "path": "/api/v1/cs/admin/kb/articles/{article_id}/submit", "title": "提交发布",
        "desc": "标记草稿已提交，等待管理员发布；不改变线上版本。",
        "auth": "admin", "roles": "admin / operator",
        "errors": ADMIN_AUTH_ERRORS + ["CS_VALIDATION_ERROR"],
        "resp": {"id": 311, "status": "submitted", "editStatus": "draft",
                 "submittedAt": "2026-12-06 10:06:00"},
    },
    {
        "group": "知识库文章", "method": "POST", "path": "/api/v1/cs/admin/kb/articles/{article_id}/publish", "title": "发布文章",
        "desc": "为当前草稿生成新版本，切换 `current_version_id` 并标记索引成功。",
        "auth": "admin", "roles": "admin",
        "errors": ADMIN_AUTH_ERRORS + ["CS_VALIDATION_ERROR"],
        "notes": ["标题和正文不能为空；发布成功后切换线上版本并更新索引状态。",
                  "当前 MVP 的发布流程不自动切分正文，检索命中依赖已有的 chunk 数据。"],
        "resp": {"id": 311, "versionId": 1320, "versionNo": 2, "indexStatus": "indexed"},
    },
    {
        "group": "知识库文章", "method": "POST", "path": "/api/v1/cs/admin/kb/articles/{article_id}/offline", "title": "下架文章",
        "desc": "将文章置为 `offline`，线上版本立即停止参与检索。",
        "auth": "admin", "roles": "admin",
        "errors": ADMIN_AUTH_ERRORS + ["CS_VALIDATION_ERROR"],
        "resp": {"id": 311, "status": "offline"},
    },
    {
        "group": "知识库文章", "method": "GET", "path": "/api/v1/cs/admin/kb/articles/{article_id}/versions", "title": "文章版本列表",
        "desc": "按版本号倒序返回历史版本。",
        "auth": "admin", "roles": "admin / operator",
        "errors": ADMIN_AUTH_ERRORS + ["CS_VALIDATION_ERROR"],
        "resp": [{"id": 1320, "versionNo": 2, "title": "退款到账时效说明",
                  "changeNote": "通过后台发布", "createdBy": 1, "createdAt": "2026-12-06 10:07:00"}],
    },
    {
        "group": "知识库文章", "method": "POST", "path": "/api/v1/cs/admin/kb/articles/{article_id}/rollback", "title": "回滚文章",
        "desc": "把 `current_version_id` 切换到指定历史版本。",
        "auth": "admin", "roles": "admin",
        "errors": ADMIN_AUTH_ERRORS + ["CS_VALIDATION_ERROR"],
        "request_example": {"versionId": 1303},
        "request_fields": [
            ("versionId", "integer", True, "要回滚到的文章版本 ID；必须属于当前文章。"),
        ],
        "resp": {"id": 311, "currentVersionId": 1303},
    },
    {
        "group": "知识库文章", "method": "POST", "path": "/api/v1/cs/admin/kb/articles/{article_id}/copy", "title": "复制文章",
        "desc": "复制文章为新草稿，标题追加“（副本）”。",
        "auth": "admin", "roles": "admin / operator",
        "errors": ADMIN_AUTH_ERRORS + ["CS_VALIDATION_ERROR"],
        "resp": {"id": 312},
    },
    # ---------------- FAQ ----------------
    {
        "group": "FAQ 管理", "method": "GET", "path": "/api/v1/cs/admin/faqs", "title": "FAQ 列表",
        "desc": "分页查询 FAQ，支持状态和关键词过滤。",
        "auth": "admin", "roles": "admin / operator", "errors": ADMIN_AUTH_ERRORS,
        "resp": {"list": [{
            "id": 802, "scope": "platform", "categoryId": 12, "question": "退款多久能到账？",
            "normalizedQuestion": "退款多久能到账", "answer": "审批通过后 1–3 个工作日到账。",
            "priority": 20, "status": "published", "effectiveFrom": None, "effectiveTo": None,
            "updatedAt": "2026-11-20 10:00:00", "variants": ["退款几天到账"],
        }], "pageNo": 1, "pageSize": 20, "total": 1},
    },
    {
        "group": "FAQ 管理", "method": "POST", "path": "/api/v1/cs/admin/faqs", "title": "新建 FAQ",
        "desc": "创建 FAQ 和相似问法；相似问法自动去重。",
        "auth": "admin", "roles": "admin / operator",
        "errors": ADMIN_AUTH_ERRORS + ["CS_VALIDATION_ERROR", "CS_KB_DUPLICATE"],
        "resp": {"id": 811},
    },
    {
        "group": "FAQ 管理", "method": "GET", "path": "/api/v1/cs/admin/faqs/export", "title": "导出 FAQ CSV",
        "desc": "导出全部 FAQ 为 CSV 文件（UTF-8 BOM，列：question/answer/variants/category/status）。",
        "auth": "admin", "roles": "admin / operator", "errors": ADMIN_AUTH_ERRORS,
        "csv": True, "resp": "question,answer,variants,category,status\n退款多久能到账？,\"1–3 个工作日\",退款几天到账,退款与售后,published\n",
    },
    {
        "group": "FAQ 管理", "method": "GET", "path": "/api/v1/cs/admin/faqs/{faq_id}", "title": "FAQ 详情",
        "desc": "返回 FAQ 内容及相似问法。",
        "auth": "admin", "roles": "admin / operator",
        "errors": ADMIN_AUTH_ERRORS + ["CS_VALIDATION_ERROR"],
        "resp": {"id": 811, "scope": "platform", "categoryId": 12, "question": "退款多久能到账？",
                 "normalizedQuestion": "退款多久能到账", "answer": "审批通过后 1–3 个工作日到账。",
                 "priority": 10, "status": "draft", "effectiveFrom": None, "effectiveTo": None,
                 "updatedAt": "2026-12-06 10:00:00", "variants": ["退款几天到账"]},
    },
    {
        "group": "FAQ 管理", "method": "PUT", "path": "/api/v1/cs/admin/faqs/{faq_id}", "title": "编辑 FAQ",
        "desc": "更新 FAQ 字段和相似问法；只传需要修改的字段。",
        "auth": "admin", "roles": "admin / operator",
        "errors": ADMIN_AUTH_ERRORS + ["CS_VALIDATION_ERROR", "CS_KB_DUPLICATE"],
        "resp": {"id": 811},
    },
    {
        "group": "FAQ 管理", "method": "DELETE", "path": "/api/v1/cs/admin/faqs/{faq_id}", "title": "删除 FAQ",
        "desc": "逻辑删除 FAQ 及其相似问法。",
        "auth": "admin", "roles": "admin / operator",
        "errors": ADMIN_AUTH_ERRORS + ["CS_VALIDATION_ERROR"],
        "resp": {"id": 811, "deleted": True},
    },
    {
        "group": "FAQ 管理", "method": "POST", "path": "/api/v1/cs/admin/faqs/{faq_id}/publish", "title": "发布 FAQ",
        "desc": "将 FAQ 置为 `published`，立即可被检索。",
        "auth": "admin", "roles": "admin",
        "errors": ADMIN_AUTH_ERRORS + ["CS_VALIDATION_ERROR"],
        "resp": {"id": 811, "status": "published"},
    },
    {
        "group": "FAQ 管理", "method": "POST", "path": "/api/v1/cs/admin/faqs/{faq_id}/offline", "title": "下架 FAQ",
        "desc": "将 FAQ 置为 `offline`，立即停止参与检索。",
        "auth": "admin", "roles": "admin",
        "errors": ADMIN_AUTH_ERRORS + ["CS_VALIDATION_ERROR"],
        "resp": {"id": 811, "status": "offline"},
    },
    {
        "group": "FAQ 管理", "method": "POST", "path": "/api/v1/cs/admin/faqs/import", "title": "导入 FAQ CSV",
        "desc": "上传 CSV 批量创建 FAQ 草稿；逐行返回成功数和失败原因。",
        "auth": "admin", "roles": "admin / operator",
        "errors": ADMIN_AUTH_ERRORS + ["CS_VALIDATION_ERROR"],
        "notes": ["CSV 必需列：`question`、`answer`、`category`；可选 `variants`、`status`。",
                  "分类按名称匹配，不存在时该行失败；不会静默丢弃。"],
        "resp": {"success": 1, "failed": [{"row": 3, "reason": "分类不存在：未知分类"}]},
    },
    # ---------------- retrieval ----------------
    {
        "group": "检索工具", "method": "POST", "path": "/api/v1/cs/admin/retrieval/test", "title": "执行检索测试",
        "desc": "输入问题，返回 Top N FAQ/知识库命中及分数；MVP 为 FTS/LIKE 检索，`degraded=true`。",
        "auth": "admin", "roles": "admin / operator / auditor",
        "errors": ADMIN_AUTH_ERRORS + ["CS_VALIDATION_ERROR"],
        "request_example": {"query": "退款多久能到账", "topK": 3},
        "request_fields": [
            ("query", "string", True, "检索问题，不能为空。"),
            ("topK", "integer", False, "返回条数，默认 5。"),
            ("status", "string", None, "可选状态过滤，透传到检索结果。"),
        ],
        "resp": {"query": "退款多久能到账", "degraded": True, "statusFilter": None,
                 "hits": [{"sourceType": "faq", "sourceId": "802", "title": "退款多久能到账？",
                           "snippet": "审批通过后 1–3 个工作日到账。", "score": 0.87,
                           "metadata": {"categoryId": 12}}]},
    },
    # ---------------- flows ----------------
    {
        "group": "任务流程", "method": "GET", "path": "/api/v1/cs/admin/flows", "title": "流程列表",
        "desc": "返回全部任务流程及当前版本定义。",
        "auth": "admin", "roles": "admin / operator", "errors": ADMIN_AUTH_ERRORS,
        "resp": [{"id": 1, "flowCode": "refund_request", "flowName": "退款申请",
                  "status": "published", "version": "v4", "intents": ["refund_request"],
                  "writeOperation": True, "updatedAt": "2026-11-20 10:00:00",
                  "definition": {"flowCode": "refund_request", "flowName": "退款申请",
                                 "slots": [{"code": "orderNo", "required": True,
                                            "prompt": "请提供需要退款的订单号"}]}}],
    },
    {
        "group": "任务流程", "method": "POST", "path": "/api/v1/cs/admin/flows", "title": "新建流程草稿",
        "desc": "创建流程定义和 v1 草稿版本；流程编码唯一。",
        "auth": "admin", "roles": "admin / operator",
        "errors": ADMIN_AUTH_ERRORS + ["CS_KB_DUPLICATE", "CS_VALIDATION_ERROR"],
        "resp": {"id": 7},
    },
    {
        "group": "任务流程", "method": "GET", "path": "/api/v1/cs/admin/flows/{flow_id}", "title": "流程详情",
        "desc": "返回流程元数据和最新版本定义。",
        "auth": "admin", "roles": "admin / operator",
        "errors": ADMIN_AUTH_ERRORS + ["CS_VALIDATION_ERROR"],
        "resp": {"id": 7, "flowCode": "demo_flow", "flowName": "演示流程",
                 "status": "draft", "writeOperation": False, "currentVersionId": 15,
                 "versionNo": 1, "definition": {"flowCode": "demo_flow", "flowName": "演示流程",
                                                "intents": ["chitchat"], "slots": [], "steps": []}},
    },
    {
        "group": "任务流程", "method": "PUT", "path": "/api/v1/cs/admin/flows/{flow_id}", "title": "编辑流程",
        "desc": "创建新的流程版本草稿；不影响已在执行中的任务。",
        "auth": "admin", "roles": "admin / operator",
        "errors": ADMIN_AUTH_ERRORS + ["CS_VALIDATION_ERROR"],
        "resp": {"id": 7, "versionNo": 2, "definition": {"flowCode": "demo_flow", "flowName": "演示流程 v2",
                                                        "intents": ["chitchat"], "slots": [], "steps": []}},
    },
    {
        "group": "任务流程", "method": "POST", "path": "/api/v1/cs/admin/flows/{flow_id}/publish", "title": "发布流程",
        "desc": "发布最新版本；校验 flowCode/flowName 和必填槽位话术。",
        "auth": "admin", "roles": "admin",
        "errors": ADMIN_AUTH_ERRORS + ["CS_FLOW_INVALID", "CS_VALIDATION_ERROR"],
        "resp": {"id": 7, "versionId": 16, "versionNo": 2, "status": "published"},
    },
    {
        "group": "任务流程", "method": "POST", "path": "/api/v1/cs/admin/flows/{flow_id}/rollback", "title": "回滚流程",
        "desc": "把流程当前版本切换为指定历史版本。",
        "auth": "admin", "roles": "admin",
        "errors": ADMIN_AUTH_ERRORS + ["CS_FLOW_INVALID", "CS_VALIDATION_ERROR"],
        "request_example": {"versionId": 1004},
        "request_fields": [
            ("versionId", "integer", True, "要回滚到的流程版本 ID；必须属于当前流程。"),
        ],
        "resp": {"id": 1, "currentVersionId": 1004, "versionNo": 4},
    },
    {
        "group": "任务流程", "method": "POST", "path": "/api/v1/cs/admin/flows/{flow_id}/test", "title": "测试流程",
        "desc": "以测试模式走一遍流程步骤，不调用真实业务写接口。",
        "auth": "admin", "roles": "admin / operator",
        "errors": ADMIN_AUTH_ERRORS + ["CS_VALIDATION_ERROR"],
        "resp": {"flowCode": "refund_request", "input": "我要退款", "mode": "test",
                 "steps": [{"name": "测试模式", "detail": "不调用真实写接口", "status": "ok", "ms": 0},
                           {"name": "创建退款申请", "detail": "refund.create", "status": "mock", "ms": 0}],
                 "wroteBusiness": False},
    },
    # ---------------- models ----------------
    {
        "group": "模型配置", "method": "GET", "path": "/api/v1/cs/admin/model-configs", "title": "模型配置列表",
        "desc": "返回聊天/embedding/rerank 配置；API Key 只返回掩码。",
        "auth": "admin", "roles": "admin", "errors": ADMIN_AUTH_ERRORS,
        "resp": [{"configKey": "llm.chat.default", "configType": "chat", "provider": "Anthropic",
                  "baseUrl": "https://api.anthropic.com", "modelName": "claude-sonnet-5-5",
                  "apiKeyMasked": "••••••••1234",
                  "params": {"temperature": 0.2}, "timeoutMs": 15000, "status": "active",
                  "lastTestStatus": "success", "lastTestLatencyMs": 320}],
    },
    {
        "group": "模型配置", "method": "PUT", "path": "/api/v1/cs/admin/model-configs", "title": "更新模型配置",
        "desc": "更新供应方、模型名、参数、超时、状态和密钥；密钥使用 Fernet 加密存储。",
        "auth": "admin", "roles": "admin",
        "errors": ADMIN_AUTH_ERRORS + ["CS_VALIDATION_ERROR"],
        "request_example": {"configKey": "llm.chat.default", "modelName": "claude-sonnet-5-5",
                            "apiKey": "sk-demo-1234", "timeoutMs": 15000,
                            "params": {"temperature": 0.2}},
        "request_fields": [
            ("configKey", "string", True, "模型配置键，必须已存在。"),
            ("provider", "string", False, "供应商标识。"),
            ("baseUrl", "string", False, "Base URL。"),
            ("modelName", "string", False, "模型名称。"),
            ("apiKey", "string", False, "API Key；仅写入，响应只返回掩码。"),
            ("params", "object", False, "调用参数。"),
            ("timeoutMs", "integer", False, "超时毫秒数。"),
            ("status", "string", False, "`active` / `disabled`。"),
        ],
        "resp": {"configKey": "llm.chat.default"},
    },
    {
        "group": "模型配置", "method": "POST", "path": "/api/v1/cs/admin/model-configs/test", "title": "模型连通性测试",
        "desc": "对指定模型配置发起最小连通性检查；mock 模式返回 connected=true。",
        "auth": "admin", "roles": "admin",
        "errors": ADMIN_AUTH_ERRORS + ["CS_VALIDATION_ERROR"],
        "request_example": {"configKey": "llm.chat.default"},
        "request_fields": [
            ("configKey", "string", False, "模型配置键，默认 `llm.chat.default`。"),
        ],
        "resp": {"configKey": "llm.chat.default", "connected": True, "model": "claude-sonnet-5-5"},
    },
    # ---------------- operations ----------------
    {
        "group": "运营数据", "method": "GET", "path": "/api/v1/cs/admin/metrics/overview", "title": "指标概览",
        "desc": "返回会话、消息、自动解决率、任务完成率、转人工率、延迟、CSAT、意图分布和趋势。",
        "auth": "admin", "roles": "admin / operator / auditor", "errors": ADMIN_AUTH_ERRORS,
        "resp": {"range": {"days": 7, "start": "2026-11-30", "end": "2026-12-06"},
                 "sessions": 1280, "messages": 8421, "activeUsers": 936,
                 "containment": 0.744, "taskCompletion": 0.861, "handoffRate": 0.118,
                 "firstTokenP95": 820, "e2eP95": 3100, "csat": 4.6, "faqHitRate": 0.83,
                 "trend": [{"date": "12-06", "sessions": 212}],
                 "intentDistribution": [{"name": "course_consult", "count": 512}],
                 "taskCompletionByType": [{"name": "refund_request", "pct": 76.4, "count": 148}],
                 "handoffReasons": [{"name": "用户主动要求人工", "count": 65}],
                 "recentHandoffs": [{"handoffNo": "HO-20261206-A1B2", "sessionId": 100001,
                                     "reason": "需要人工协助", "ticketNo": "TK202612060001",
                                     "status": "created", "createdAt": "2026-12-06 10:30:00"}]},
    },
    {
        "group": "运营数据", "method": "GET", "path": "/api/v1/cs/admin/sessions", "title": "会话列表（脱敏）",
        "desc": "分页查询全部会话，用户 ID 脱敏展示，支持状态、转人工状态和关键词过滤。",
        "auth": "admin", "roles": "admin / operator / auditor", "errors": ADMIN_AUTH_ERRORS,
        "resp": {"list": [{"sessionId": 100001, "sessionNo": "CS202612060001", "userId": 1001,
                           "user": "u001**", "channel": "web_demo", "status": "active",
                           "handoffStatus": "none", "intent": "order_query", "messageCount": 4,
                           "createdAt": "2026-12-06 10:18:00",
                           "lastMessageAt": "2026-12-06 10:20:00"}],
                 "pageNo": 1, "pageSize": 20, "total": 1},
    },
    {
        "group": "运营数据", "method": "GET", "path": "/api/v1/cs/admin/sessions/{session_id}/traces", "title": "会话轨迹",
        "desc": "返回脱敏消息、意图轨迹、任务和业务 API 调用日志，用于按会话排障。",
        "auth": "admin", "roles": "admin / operator / auditor",
        "errors": ADMIN_AUTH_ERRORS + ["CS_SESSION_NOT_FOUND"],
        "resp": {"session": {"sessionId": 100001, "sessionNo": "CS202612060001", "userId": 1001,
                             "status": "active", "handoffStatus": "none"},
                 "messages": [{"id": 500003, "role": "assistant",
                               "content": "查到订单 **ORD202601010001**...", "intent": "order_query",
                               "confidence": 0.94, "traceId": "tr_9a1b2c3d4e5f6071",
                               "createdAt": "2026-12-06 10:19:00"}],
                 "intents": [{"id": 1, "rawText": "帮我查一下订单 ORD202601010001",
                              "chosen": "order_query", "confidence": 0.94, "route": "task",
                              "latencyMs": 12}],
                 "tasks": [{"id": 600001, "type": "order_query", "status": "completed",
                            "slots": {"orderNo": "ORD202601010001"},
                            "createdAt": "2026-12-06 10:19:00"}],
                 "apiCalls": [{"method": "GET", "path": "/api/v1/orders", "statusCode": 200,
                               "latencyMs": 35, "errorCode": None}]},
    },
    {
        "group": "运营数据", "method": "DELETE", "path": "/api/v1/cs/admin/sessions/{session_id}", "title": "合规删除会话",
        "desc": "逻辑删除会话、消息和任务，保留审计日志。",
        "auth": "admin", "roles": "admin",
        "errors": ADMIN_AUTH_ERRORS + ["CS_SESSION_NOT_FOUND"],
        "resp": {"sessionId": 100001, "deleted": True},
    },
    {
        "group": "运营数据", "method": "GET", "path": "/api/v1/cs/admin/handoffs", "title": "转人工记录",
        "desc": "分页查询转人工记录，支持状态过滤。",
        "auth": "admin", "roles": "admin / operator / auditor", "errors": ADMIN_AUTH_ERRORS,
        "resp": [{"handoffNo": "HO-20261206-A1B2", "sessionId": 100001,
                  "reason": "需要人工协助", "ticketNo": "TK202612060001",
                  "status": "created", "summary": "用户要求人工协助。原因：需要人工协助",
                  "createdAt": "2026-12-06 10:30:00"}],
    },
    {
        "group": "运营数据", "method": "GET", "path": "/api/v1/cs/admin/audit-logs", "title": "审计日志",
        "desc": "分页查询后台审计日志，只读；支持成功/失败结果过滤。",
        "auth": "admin", "roles": "admin / auditor", "errors": ADMIN_AUTH_ERRORS,
        "resp": {"list": [{"auditNo": "A-20261206-1A2B", "adminUserId": 1,
                           "action": "发布 FAQ", "targetType": "faq", "targetId": "811",
                           "before": {"status": "draft"}, "after": {"status": "published"},
                           "result": "success", "errorMessage": None, "ip": "127.0.0.1",
                           "createdAt": "2026-12-06 10:10:00"}],
                 "pageNo": 1, "pageSize": 20, "total": 1},
    },
    # ---------------- admin users ----------------
    {
        "group": "后台账号", "method": "GET", "path": "/api/v1/cs/admin/users", "title": "后台账号列表",
        "desc": "返回全部后台账号（不含密码哈希）。",
        "auth": "admin", "roles": "admin", "errors": ADMIN_AUTH_ERRORS,
        "resp": [{"id": 1, "username": "jiangwan", "displayName": "姜晚", "role": "admin",
                  "status": "active", "eduStaffId": None, "lastLoginAt": "2026-12-06 10:00:00"}],
    },
    {
        "group": "后台账号", "method": "POST", "path": "/api/v1/cs/admin/users", "title": "创建后台账号",
        "desc": "创建 admin/operator/auditor 账号；用户名唯一。",
        "auth": "admin", "roles": "admin",
        "errors": ADMIN_AUTH_ERRORS + ["CS_KB_DUPLICATE", "CS_VALIDATION_ERROR"],
        "resp": {"id": 6},
    },
    {
        "group": "后台账号", "method": "PUT", "path": "/api/v1/cs/admin/users/{user_id}", "title": "编辑后台账号",
        "desc": "更新显示名、角色、状态、职员绑定或密码。",
        "auth": "admin", "roles": "admin",
        "errors": ADMIN_AUTH_ERRORS + ["CS_VALIDATION_ERROR"],
        "request_example": {"displayName": "测试运营改名", "role": "operator",
                            "status": "disabled", "password": "new-password-2026"},
        "resp": {"id": 6},
    },
]

# Add defaults to every catalogue entry.
for _op in OPS:
    _op.setdefault("notes", [])
    _op.setdefault("errors", [])
    _op.setdefault("request_example", None)
    _op.setdefault("request_fields", None)
    _op.setdefault("multi_examples", None)
    _op.setdefault("sse", False)
    _op.setdefault("csv", False)
    _op.setdefault("plain", False)
    _op.setdefault("resp", None)

SPEC_PATHS = {
    (method.upper(), path): (path, method.lower(), operation)
    for path, operations in SPEC["paths"].items()
    for method, operation in operations.items()
    if method.lower() in {"get", "post", "put", "delete", "patch"}
}
CATALOG_KEYS = {(op["method"], op["path"]) for op in OPS}
MISSING = sorted(set(SPEC_PATHS) - CATALOG_KEYS)
EXTRA = sorted(CATALOG_KEYS - set(SPEC_PATHS))
if MISSING or EXTRA:
    raise SystemExit(f"API catalogue is out of sync. missing={MISSING} extra={EXTRA}")

# ---------------------------------------------------------------------------
# Schema helpers
# ---------------------------------------------------------------------------
def resolve(schema: dict[str, Any]) -> tuple[str | None, dict[str, Any]]:
    ref = schema.get("$ref")
    if ref:
        name = ref.rsplit("/", 1)[-1]
        return name, SCHEMAS.get(name, {})
    return None, schema


def type_label(schema: dict[str, Any]) -> str:
    if "$ref" in schema:
        return schema["$ref"].rsplit("/", 1)[-1]
    if "anyOf" in schema:
        labels = []
        for item in schema["anyOf"]:
            if item.get("type") == "null":
                continue
            labels.append(type_label(item))
        label = " | ".join(dict.fromkeys(labels)) or "null"
        return f"{label} (nullable)" if any(x.get("type") == "null" for x in schema["anyOf"]) else label
    kind = schema.get("type", "object")
    if kind == "array":
        return f"array<{type_label(schema.get('items', {}))}>"
    if schema.get("enum"):
        return "enum"
    fmt = schema.get("format")
    return f"{kind}/{fmt}" if fmt else kind


def field_table(name: str) -> str:
    _, schema = resolve({"$ref": f"#/components/schemas/{name}"})
    props = schema.get("properties", {})
    required = set(schema.get("required", []))
    if not props:
        return "_自由格式 JSON 对象。_\n"
    lines = ["| 字段 | 类型 | 必填 | 说明 |", "|------|------|------|------|"]
    for field, prop in props.items():
        desc = SCHEMA_FIELD_DOCS.get((name, field),
                                     FIELD_DOCS.get(field, prop.get("description", "")))
        if prop.get("enum"):
            desc = f"{desc} 可选值：{', '.join(f'`{v}`' for v in prop['enum'])}。".strip()
        lines.append(f"| `{field}` | `{type_label(prop)}` | {'是' if field in required else '否'} | {desc} |")
    return "\n".join(lines)


def example_for_schema(schema: dict[str, Any]) -> Any:
    if "$ref" in schema:
        name = schema["$ref"].rsplit("/", 1)[-1]
        return example_for_schema(SCHEMAS.get(name, {}))
    if "anyOf" in schema:
        for item in schema["anyOf"]:
            if item.get("type") != "null":
                return example_for_schema(item)
        return None
    kind = schema.get("type")
    if kind == "object" or "properties" in schema:
        result = {}
        for field, prop in schema.get("properties", {}).items():
            result[field] = FIELD_EXAMPLES.get(field, example_for_schema(prop))
        return result
    if kind == "array":
        return [example_for_schema(schema.get("items", {}))]
    if "default" in schema:
        return schema["default"]
    return {"string": "string", "integer": 0, "number": 0.0, "boolean": False}.get(kind, None)


FIELD_EXAMPLES = dict(EXAMPLE_VALUES)
FIELD_EXAMPLES.update({
    "definition": EXAMPLE_VALUES["definition"],
    "params": EXAMPLE_VALUES["params"],
    "payload": EXAMPLE_VALUES["payload"],
})


def request_body_block(method: str, path: str, operation: dict[str, Any], meta: dict[str, Any]) -> str:
    body = operation.get("requestBody")
    if not body:
        return ""
    content = body.get("content", {})
    media_type = next(iter(content), "application/json")
    schema = content[media_type].get("schema", {})
    if "anyOf" in schema:
        schema = next((item for item in schema["anyOf"] if item.get("type") != "null"), schema)
    lines = [f"**请求体** `{media_type}`", ""]
    ref_name, resolved = resolve(schema)
    if media_type.startswith("multipart/"):
        lines += [
            "| 字段 | 类型 | 必填 | 说明 |",
            "|------|------|------|------|",
            "| `file` | `string/binary` | 是 | CSV 文件，UTF-8 编码，列见上方说明。 |",
            "",
            "```bash",
            f"curl -X {method.upper()} \"$BASE_URL{path}\" \\",
            '  -H "Authorization: Bearer $ADMIN_TOKEN" \\',
            '  -F "file=@faqs.csv;type=text/csv"',
            "```",
            "",
        ]
        return "\n".join(lines)
    if ref_name:
        lines.append(field_table(ref_name))
        lines.append("")
    elif not resolved.get("properties"):
        if meta["request_fields"]:
            lines += ["| 字段 | 类型 | 必填 | 说明 |", "|------|------|------|------|"]
            for name, typ, required, desc in meta["request_fields"]:
                lines.append(f"| `{name}` | `{typ}` | {'是' if required else '否'} | {desc} |")
            lines.append("")
        else:
            lines.append("_自由格式 JSON 对象，字段由业务约定决定。_\n")
    else:
        lines.append(field_table_from_schema(resolved))
        lines.append("")
    if meta["multi_examples"]:
        for label, payload in meta["multi_examples"]:
            lines += [f"**示例（{label}）**", "", "```json",
                      json.dumps(payload, ensure_ascii=False, indent=2), "```", ""]
    else:
        example = meta["request_example"] or example_for_schema(schema)
        lines += ["**请求示例**", "", "```json", json.dumps(example, ensure_ascii=False, indent=2), "```", ""]
    return "\n".join(lines)


def field_table_from_schema(schema: dict[str, Any]) -> str:
    props = schema.get("properties", {})
    required = set(schema.get("required", []))
    lines = ["| 字段 | 类型 | 必填 | 说明 |", "|------|------|------|------|"]
    for field, prop in props.items():
        desc = FIELD_DOCS.get(field, prop.get("description", ""))
        lines.append(f"| `{field}` | `{type_label(prop)}` | {'是' if field in required else '否'} | {desc} |")
    return "\n".join(lines)


def param_table(operation: dict[str, Any]) -> str:
    rows = []
    for param in operation.get("parameters", []):
        if param["name"] == "authorization" or param["in"] == "header":
            continue
        schema = param.get("schema", {})
        desc = PARAM_DOCS.get(param["name"], param.get("description", ""))
        extra = []
        if "default" in schema and "默认" not in desc:
            extra.append(f"默认 `{schema['default']}`")
        if "minimum" in schema or "maximum" in schema:
            extra.append(f"范围 `{schema.get('minimum', '')}`–`{schema.get('maximum', '')}`")
        if extra:
            desc = f"{desc}（{'；'.join(extra)}）" if desc else "；".join(extra)
        rows.append(f"| `{param['name']}` | {param['in'].title()} | {'是' if param.get('required') else '否'} | {desc} |")
    if not rows:
        return ""
    return "\n".join(["| 参数 | 位置 | 必填 | 说明 |", "|------|------|------|------|", *rows])


def header_table(operation: dict[str, Any]) -> str:
    rows = []
    for param in operation.get("parameters", []):
        if param["in"] != "header" or param["name"] == "authorization":
            continue
        desc = PARAM_DOCS.get(param["name"], param.get("description", ""))
        required = "条件" if param["name"] in {"X-Demo-Access-Code", "X-User-Id"} else (
            "是" if param.get("required") else "否")
        rows.append(f"| `{param['name']}` | {required} | {desc} |")
    if not rows:
        return ""
    return "\n".join(["| 请求头 | 必填 | 说明 |", "|--------|------|------|", *rows])


def error_table(codes: list[str]) -> str:
    if not codes:
        return "_无特定业务错误；仍可能返回通用 401/422/500。_\n"
    lines = ["| HTTP | 错误码 | 默认提示 | 可重试 |", "|------|--------|----------|--------|"]
    for code in dict.fromkeys(codes):
        spec = ERRORS.get(code)
        if spec:
            lines.append(f"| {spec.http_status} | `{code}` | {spec.message} | {'是' if spec.retryable else '否'} |")
        else:
            lines.append(f"| 500 | `{code}` | 系统内部错误 | 否 |")
    return "\n".join(lines)


def envelope(data: Any, code: int = 0) -> str:
    payload = {"code": code, "message": "ok" if code == 0 else "error", "data": data}
    return json.dumps(payload, ensure_ascii=False, indent=2)


def auth_label(meta: dict[str, Any]) -> str:
    return {
        "public": "公开（无需认证）",
        "demo": "演示模式：`X-Demo-Access-Code` + 白名单 `userId`；生产模式：受信网关 `X-User-Id`",
        "session": "`Authorization: Bearer <sessionToken>`",
        "admin": "`Authorization: Bearer <admin JWT>`",
    }[meta["auth"]]


def endpoint_section(meta: dict[str, Any]) -> str:
    method = meta["method"]
    path = meta["path"]
    path_, _, operation = SPEC_PATHS[(method, path)]
    lines = [
        f"#### {meta['title']}",
        "",
        f"`{method} {path}`",
        "",
        meta["desc"],
        "",
        f"- **Operation ID**：`{operation.get('operationId')}`",
        f"- **标签**：{', '.join(operation.get('tags') or ['default'])}",
        f"- **认证**：{auth_label(meta)}",
        f"- **权限**：{meta['roles']}",
    ]
    if meta["auth"] == "demo":
        lines.append("- **要求的请求头**：`X-Demo-Access-Code: DEMO-2026`（演示模式）；`X-User-Id`（生产模式）")
    lines.append("")
    params = param_table(operation)
    if params:
        lines += ["**路径 / 查询参数**", "", params, ""]
    headers = header_table(operation)
    if headers:
        lines += ["**请求头**", "", headers, ""]
    body = request_body_block(method, path, operation, meta)
    if body:
        lines.append(body)
    if meta["sse"]:
        lines += [
            "**响应** `200 OK` · `text/event-stream`",
            "",
            "```text",
            "event: meta",
            'data: {"sessionId":100001,"messageId":500003,"traceId":"tr_9a1b2c3d4e5f6071"}',
            "",
            "event: delta",
            'data: {"text":"查到订单"}',
            "",
            "event: done",
            'data: {"finishReason":"stop","usage":{"promptTokens":0,"completionTokens":0}}',
            "```",
            "",
            "完整的 SSE 事件顺序与字段见[第 6 章 SSE 协议](#6-sse-协议)。",
            "",
        ]
    elif meta["csv"]:
        lines += [
            "**响应** `200 OK` · `text/csv; charset=utf-8`",
            "",
            "```csv",
            "question,answer,variants,category,status",
            "退款多久能到账？,1–3 个工作日,退款几天到账,退款与售后,published",
            "```",
            "",
        ]
    elif meta["plain"]:
        lines += ["**响应** `200 OK` · `application/json`", "",
                  "```json", json.dumps(meta["resp"], ensure_ascii=False, indent=2), "```", ""]
    else:
        lines += ["**成功响应** `200 OK` · `application/json`", "",
                  "```json", envelope(meta["resp"]), "```", ""]
    if meta["errors"]:
        lines += ["**错误响应**", "", error_table(meta["errors"]), ""]
    if meta["notes"]:
        lines += ["**说明**", ""]
        lines += [f"- {note}" for note in meta["notes"]]
        lines.append("")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Response models (documented separately because the MVP returns envelopes)
# ---------------------------------------------------------------------------
RESPONSE_MODELS: dict[str, list[tuple[str, str, str]]] = {
    "ApiEnvelope<T>": [
        ("code", "integer", "`0` 表示成功；非 0 时为业务错误码字符串。"),
        ("message", "string", "成功为 `ok`，失败为可读错误信息。"),
        ("data", "T | null", "业务数据；错误时为 `null` 或错误详情。"),
        ("traceId", "string", "错误响应或需要排障时返回的链路 ID。"),
    ],
    "Page<T>": [
        ("list", "array<T>", "当前页数据。"),
        ("pageNo", "integer", "页码，从 1 开始。"),
        ("pageSize", "integer", "每页条数。"),
        ("total", "integer", "总条数。"),
    ],
    "SessionSummary": [
        ("sessionId", "integer", "会话 ID。"),
        ("sessionNo", "string", "会话编号。"),
        ("channel", "string", "渠道标识。"),
        ("status", "string", "`active` / `closed` / `expired`。"),
        ("handoffStatus", "string", "`none` / `pending` / `created` / `failed` / `no_ticket`。"),
        ("summary", "string", "会话摘要。"),
        ("lastMessageAt", "string", "最后消息时间。"),
        ("createdAt", "string", "创建时间。"),
    ],
    "SessionDetail": [
        ("sessionId / sessionNo / channel / status / handoffStatus / summary", "—", "同 `SessionSummary`。"),
        ("lastMessageAt / createdAt", "string", "最后消息时间 / 创建时间。"),
        ("expiresAt", "string", "会话过期时间（默认 30 天）。"),
    ],
    "Message": [
        ("messageId", "integer", "消息 ID。"),
        ("role", "string", "`user` / `assistant` / `system` / `tool`。"),
        ("messageType", "string", "`text` / `business_object`。"),
        ("content", "string", "文本内容或业务对象展示文本。"),
        ("contentJson", "object | null", "业务对象消息的原始 payload。"),
        ("intent", "string | null", "消息对应意图编码。"),
        ("confidence", "number | null", "意图置信度。"),
        ("taskId", "integer | null", "关联任务 ID。"),
        ("traceId", "string", "链路 ID。"),
        ("references", "array<RetrievalReference>", "引用来源。"),
        ("quickReplies", "array<string | object>", "快捷建议。"),
        ("createdAt", "string", "创建时间。"),
    ],
    "IntentResult": [
        ("code", "string", "最终意图编码。"),
        ("confidence", "number", "最终置信度。"),
        ("route", "string", "`task` / `faq` / `kb` / `handoff` / `chitchat` / `clarify`。"),
        ("candidates", "array<object>", "候选意图及规则原因。"),
    ],
    "TaskState": [
        ("taskId", "integer", "任务实例 ID。"),
        ("taskType", "string", "`order_query` / `learning_progress` / `course_consult` / `refund_request` / `ticket_create`。"),
        ("status", "string", "`collecting` / `confirming` / `executing` / `completed` / `failed` / `suspended` / `cancelled`。"),
        ("slots", "object", "已收集槽位。"),
        ("missingSlots", "array<string>", "缺失的必填槽位。"),
        ("confirmSummary", "object | null", "确认摘要（退款/工单）。"),
    ],
    "RetrievalReference": [
        ("sourceType", "string", "`business` / `faq` / `kb`。"),
        ("sourceId", "string", "来源对象 ID。"),
        ("title", "string", "来源标题。"),
        ("snippet", "string", "命中片段（FAQ/KB）。"),
        ("score", "number", "相关度分数。"),
        ("metadata", "object", "分类、标题路径等附加信息。"),
    ],
    "HandoffResult": [
        ("status", "string", "`created` / `no_ticket` / `failed`。"),
        ("ticketId", "integer | null", "edu-data 工单 ID。"),
        ("ticketNo", "string | null", "工单编号。"),
        ("contact", "string | null", "无工单场景的人工联系方式。"),
        ("reason", "string | null", "转人工原因。"),
        ("summary", "string | null", "对话摘要/失败说明。"),
    ],
    "AdminUser": [
        ("id", "integer", "后台账号 ID。"),
        ("username", "string", "登录用户名。"),
        ("displayName", "string", "显示名。"),
        ("role", "string", "`admin` / `operator` / `auditor`。"),
        ("status", "string", "`active` / `disabled`。"),
        ("eduStaffId", "integer | null", "绑定的 edu-data 职员 ID。"),
        ("lastLoginAt", "string | null", "最近登录时间。"),
    ],
    "Category": [
        ("id / parentId", "integer | null", "分类 ID / 父分类 ID。"),
        ("code", "string", "分类编码。"),
        ("name", "string", "分类名称。"),
        ("scope", "string", "首版固定 `platform`。"),
        ("sortNo", "integer", "排序值。"),
        ("count", "integer", "分类下文章数量。"),
    ],
    "Article": [
        ("id", "integer", "文章 ID。"),
        ("title / summary / contentMd", "string", "标题 / 摘要 / Markdown 正文。"),
        ("categoryId / category", "integer / string", "分类 ID / 分类名。"),
        ("tags", "array<string>", "标签。"),
        ("status / editStatus", "string", "展示状态 / 编辑状态。"),
        ("scope", "string", "首版固定 `platform`。"),
        ("currentVersionId", "integer | null", "当前线上版本 ID。"),
        ("effectiveFrom / effectiveTo", "string | null", "生效/失效日期。"),
        ("indexStatus", "string", "`pending` / `indexed` / `error`。"),
        ("submittedAt / lastPublishedAt / updatedAt", "string | null", "提交/发布/更新时间。"),
        ("author", "string | null", "最后编辑人。"),
        ("yn", "integer", "逻辑删除标记。"),
    ],
    "ArticleVersion": [
        ("id", "integer", "版本 ID。"),
        ("versionNo", "integer", "版本号。"),
        ("title", "string", "版本标题。"),
        ("changeNote", "string", "变更说明。"),
        ("createdBy", "integer", "创建人 ID。"),
        ("createdAt", "string", "创建时间。"),
    ],
    "Faq": [
        ("id", "integer", "FAQ ID。"),
        ("scope", "string", "首版固定 `platform`。"),
        ("categoryId", "integer", "分类 ID。"),
        ("question / answer", "string", "标准问题 / 答案。"),
        ("normalizedQuestion", "string", "归一化问题。"),
        ("priority", "integer", "优先级。"),
        ("status", "string", "`draft` / `published` / `offline`。"),
        ("effectiveFrom / effectiveTo", "string | null", "生效/失效日期。"),
        ("updatedAt", "string", "更新时间。"),
        ("variants", "array<string>", "相似问法。"),
    ],
    "Flow": [
        ("id", "integer", "流程 ID。"),
        ("flowCode / flowName", "string", "流程编码 / 名称。"),
        ("status", "string", "`draft` / `published` / `offline`。"),
        ("version", "string", "当前版本展示值，如 `v4`。"),
        ("intents", "array<string>", "绑定意图。"),
        ("writeOperation", "boolean", "是否含写操作。"),
        ("definition", "object", "流程定义 JSON。"),
        ("currentVersionId / versionNo", "integer", "当前版本 ID / 版本号。"),
    ],
    "ModelConfig": [
        ("configKey / configType", "string", "配置键 / 类型（chat、embedding、rerank）。"),
        ("provider / baseUrl / modelName", "string", "供应商 / Base URL / 模型名。"),
        ("apiKeyMasked", "string", "掩码后的密钥。"),
        ("params", "object", "调用参数。"),
        ("timeoutMs", "integer", "超时毫秒数。"),
        ("status", "string", "`active` / `disabled`。"),
        ("lastTestStatus / lastTestLatencyMs", "string / integer", "最近连通性测试结果。"),
    ],
    "MetricsOverview": [
        ("range", "object", "`days`、`start`、`end`。"),
        ("sessions / messages / activeUsers", "integer", "会话数 / 消息数 / 活跃用户数。"),
        ("containment / taskCompletion / handoffRate", "number", "自动解决率 / 任务完成率 / 转人工率。"),
        ("firstTokenP95 / e2eP95", "number", "首字与端到端 P95（毫秒）。"),
        ("csat / faqHitRate", "number", "满意度均值 / FAQ 命中率。"),
        ("trend / intentDistribution / taskCompletionByType / handoffReasons / recentHandoffs", "array", "趋势与分布数据。"),
    ],
}


def models_section() -> str:
    lines = ["## 7. 数据模型", "",
             "以下为响应中复用到的数据结构。请求体模型在各接口下自动列出；所有成功响应都包在 `ApiEnvelope<T>` 中。", ""]
    lines += ["### 7.1 通用包装", "", "#### `ApiEnvelope<T>`", "",
              "| 字段 | 类型 | 说明 |", "|------|------|------|"]
    for name, typ, desc in RESPONSE_MODELS["ApiEnvelope<T>"]:
        lines.append(f"| `{name}` | `{typ.replace('|', chr(92) + '|')}` | {desc} |")
    lines += ["", "#### `Page<T>`", "", "| 字段 | 类型 | 说明 |", "|------|------|------|"]
    for name, typ, desc in RESPONSE_MODELS["Page<T>"]:
        lines.append(f"| `{name}` | `{typ.replace('|', chr(92) + '|')}` | {desc} |")
    lines.append("")
    number = 2
    for model, fields in RESPONSE_MODELS.items():
        if model in {"ApiEnvelope<T>", "Page<T>"}:
            continue
        lines += [f"### 7.{number} {model}", "", "| 字段 | 类型 | 说明 |", "|------|------|------|"]
        for name, typ, desc in fields:
            lines.append(f"| `{name}` | `{typ.replace('|', chr(92) + '|')}` | {desc} |")
        lines.append("")
        number += 1
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Static sections
# ---------------------------------------------------------------------------
def header_section() -> str:
    return """# 教育智能客服系统 API 文档

| 项目 | 内容 |
|------|------|
| 服务名称 | `edu-cs-service` |
| 文档版本 | v1.0 |
| API 版本 | OpenAPI 3.1.0 |
| 基础路径 | `/api/v1/cs`（管理端为 `/api/v1/cs/admin`） |
| 文档生成方式 | 由 FastAPI OpenAPI 规范 + 业务元数据生成 |
| 生成脚本 | `src/scripts/generate_api_doc.py` |
| 数据环境 | SQLite（MVP）；生产目标 MySQL 8 |
| 最后更新 | 2026-12-06 |

> 本文档与 `GET /openapi.json`、`/docs` 保持一致；路径、参数和请求体模型来自运行时 OpenAPI，
> 业务说明、权限矩阵和响应示例来自 `PROJECT_PRD.md` 与后端实现。

## 目录

- [1. 快速开始](#1-快速开始)
- [2. 通用约定](#2-通用约定)
- [3. 认证与权限](#3-认证与权限)
- [4. 接口索引](#4-接口索引)
- [5. 接口详情](#5-接口详情)
- [6. SSE 协议](#6-sse-协议)
- [7. 数据模型](#7-数据模型)
- [8. 枚举与状态](#8-枚举与状态)
- [9. 错误码](#9-错误码)
- [10. 与 PRD 的对应关系](#10-与-prd-的对应关系)
- [11. 变更记录](#11-变更记录)
"""


def overview_section() -> str:
    return """## 1. 快速开始

### 1.1 启动服务

```bash
cd src
pip install -e .
cp .env.example .env
python scripts/init_db.py
uvicorn app.main:app --reload --port 8000
```

- Swagger UI：`http://127.0.0.1:8000/docs`
- OpenAPI JSON：`http://127.0.0.1:8000/openapi.json`
- 健康检查：`GET /health/live`、`GET /health/ready`

### 1.2 学生会话示例

```bash
BASE_URL=http://127.0.0.1:8000

# 1) 创建会话（演示模式）
SESSION=$(curl -s -X POST "$BASE_URL/api/v1/cs/sessions" \\
  -H "Content-Type: application/json" \\
  -H "X-Demo-Access-Code: DEMO-2026" \\
  -d '{"userId":1001,"channel":"web_demo"}')

# 2) 发送消息
curl -s -X POST "$BASE_URL/api/v1/cs/sessions/100001/messages" \\
  -H "Authorization: Bearer <sessionToken>" \\
  -H "Content-Type: application/json" \\
  -d '{"clientMessageId":"c-001","messageType":"text","content":"帮我查一下订单 ORD202601010001"}'
```

### 1.3 后台登录示例

```bash
curl -s -X POST "$BASE_URL/api/v1/cs/admin/auth/login" \\
  -H "Content-Type: application/json" \\
  -d '{"username":"jiangwan","password":"demo2026"}'
```

演示后台账号：`jiangwan`（admin）、`suye`（operator）、`guqing`（auditor），密码均为 `demo2026`。

## 2. 通用约定

### 2.1 基础地址与请求头

| Header | 必填 | 说明 |
|--------|------|------|
| `Authorization` | 学生会话/后台接口必填 | `Bearer <token>`：学生会话使用 `sessionToken`，后台使用登录返回的 JWT。 |
| `Content-Type` | 有 JSON 请求体时必填 | `application/json`；FAQ 导入为 `multipart/form-data`。 |
| `X-Request-Id` | 否 | 客户端链路 ID，8–80 位字母数字/`_.:-`；合法时透传，否则服务端生成。 |
| `X-Demo-Access-Code` | 演示模式创建会话必填 | 默认 `DEMO-2026`。 |
| `X-User-Id` | 生产模式创建会话必填 | 受信网关注入的 `sys_user.id`；客服服务不信任请求体中的 `userId`。 |

响应头 `X-Request-Id` 返回本次请求的 traceId。

### 2.2 响应结构

成功：

```json
{
  "code": 0,
  "message": "ok",
  "data": {}
}
```

失败：

```json
{
  "code": "CS_SESSION_NOT_FOUND",
  "message": "会话不存在或已失效",
  "data": null,
  "traceId": "tr_2f1c9a0b7d3e4c11"
}
```

- `code=0` 表示成功；非 0 为字符串错误码（见[第 9 章](#9-错误码)）。
- 业务错误可能使用 HTTP 200（例如订单未查到）或 4xx/5xx；以 `code` 为准，同时参考 HTTP 状态。
- 参数校验失败统一返回 `CS_VALIDATION_ERROR`（HTTP 422），`data.errors` 为字段错误数组。

### 2.3 分页

| 参数 | 默认 | 上限 | 说明 |
|------|------|------|------|
| `pageNo` | 1 | — | 页码，从 1 开始。 |
| `pageSize` | 20 | 100 | 每页条数；转人工列表上限 50。 |

分页响应统一为 `{list, pageNo, pageSize, total}`。

### 2.4 时间、金额与编码

- 时间：`Asia/Shanghai`，格式 `YYYY-MM-DD HH:mm:ss`；日期 `YYYY-MM-DD`。
- 金额：JSON number，语义保留两位小数。
- 编码：UTF-8；FAQ 导出 CSV 带 BOM，便于 Excel 打开。
- 业务 ID：订单号 `ORD...`、退款编号 `RF...`、工单号 `TK...`、会话号 `CS...`、转人工编号 `HO-...`。

### 2.5 幂等与限流

- 消息幂等：`clientMessageId` 在同一会话内唯一；重复且内容一致返回缓存回复，内容不一致返回 `CS_DUPLICATE_MESSAGE`。
- 退款/工单写操作：任务确认后生成幂等键，重复提交不会重复创建。
- 限流：单会话 30 条消息/分钟；单用户 5 个会话/分钟；超限返回 `CS_RATE_LIMITED`（HTTP 429）。

### 2.6 错误处理建议

1. 401：刷新/重新获取 token；仍失败则重新登录。
2. 403：当前后台角色无权执行该操作，不要重试。
3. 409：会话关闭、重复消息或任务冲突，按 `code` 提示用户。
4. 429：按 `Retry-After`/提示等待后重试。
5. 5xx：读接口可有限重试；写接口不要自动重试，先查询业务结果。
"""


def auth_section() -> str:
    return """## 3. 认证与权限

### 3.1 学生端

| 模式 | 创建会话 | 后续请求 |
|------|----------|----------|
| 演示模式（`CS_DEMO_MODE=true`） | 请求体 `userId` 必须在白名单内，且携带 `X-Demo-Access-Code` | `Authorization: Bearer <sessionToken>` |
| 生产模式 | `X-User-Id` 由受信网关注入；请求体 `userId` 被忽略 | 同上；token 绑定 `userId + sessionId` |

- sessionToken 默认 24 小时有效，可通过 `POST /sessions/{sessionId}/token/refresh` 刷新。
- token 只能访问绑定的会话；跨用户/跨会话访问返回 `CS_SESSION_NOT_FOUND`（不泄露存在性）。
- 创建会话时必须通过 edu-data `GET /me` 校验用户存在且启用。

### 3.2 管理端

后台 JWT 默认 8 小时有效，claims 包含 `admin_id` 与 `role`。角色权限：

| 能力 | admin | operator | auditor |
|------|-------|----------|---------|
| 登录、查看自己 | ✅ | ✅ | ✅ |
| KB 分类/文章查看、新建、编辑、提交、复制 | ✅ | ✅ | ❌ |
| KB 文章发布、下架、回滚 | ✅ | ❌ | ❌ |
| FAQ 查看、新建、编辑、删除、导入、导出 | ✅ | ✅ | ❌ |
| FAQ 发布、下架 | ✅ | ❌ | ❌ |
| 检索测试 | ✅ | ✅ | ✅ |
| 流程查看、新建、编辑、测试 | ✅ | ✅ | ❌ |
| 流程发布、回滚 | ✅ | ❌ | ❌ |
| 模型配置查看、更新、测试 | ✅ | ❌ | ❌ |
| 指标、会话轨迹、转人工记录 | ✅ | ✅ | ✅ |
| 审计日志 | ✅ | ❌ | ✅ |
| 后台账号管理 | ✅ | ❌ | ❌ |
| 合规删除会话 | ✅ | ❌ | ❌ |

登录失败 5 次锁定 15 分钟（可配置），锁定期间即使密码正确也返回 `CS_ACCOUNT_LOCKED`（HTTP 423）。
"""


def index_section() -> str:
    groups: dict[str, list[dict[str, Any]]] = {}
    for op in OPS:
        groups.setdefault(op["group"], []).append(op)
    lines = ["## 4. 接口索引", "", "| 分组 | 方法 | 路径 | 说明 | 认证 |", "|------|------|------|------|------|"]
    for group, items in groups.items():
        for op in items:
            auth = {"public": "公开", "demo": "演示/网关", "session": "会话 Token", "admin": "后台 JWT"}[op["auth"]]
            lines.append(f"| {group} | `{op['method']}` | `{op['path']}` | {op['title']} | {auth} |")
    lines.append("")
    return "\n".join(lines)


def grouped_endpoints_section() -> str:
    lines = ["## 5. 接口详情", ""]
    groups: dict[str, list[dict[str, Any]]] = {}
    for op in OPS:
        groups.setdefault(op["group"], []).append(op)
    for group, items in groups.items():
        lines += [f"### {group}", ""]
        for op in items:
            lines.append(endpoint_section(op))
    return "\n".join(lines)


def sse_section() -> str:
    return """## 6. SSE 协议

流式接口：`POST /api/v1/cs/sessions/{session_id}/messages/stream`

### 6.1 事件顺序

正常：`meta` → 若干 `state` / `reference` / `delta` / `action` → `done`

| 事件 | 时机 | 字段 |
|------|------|------|
| `meta` | 流开始 | `sessionId`、`messageId`、`traceId` |
| `state` | 有任务状态 | `taskId`、`taskType`、`status`、`slots`、`missingSlots`、`confirmSummary` |
| `reference` | 有引用来源 | `sourceType`、`sourceId`、`title`、`snippet`、`score`、`metadata` |
| `delta` | 增量文本 | `text` |
| `action` | 业务动作结果 | `actionType`、`success`、`result` |
| `done` | 正常结束 | `finishReason`、`usage` |
| `error` | 异常结束 | `code`、`message`、`retryable` |

### 6.2 示例

```text
event: meta
data: {"sessionId":100001,"messageId":500003,"traceId":"tr_9a1b2c3d4e5f6071"}

event: state
data: {"taskId":600002,"taskType":"refund_request","status":"collecting","slots":{"orderNo":"ORD202601010001"},"missingSlots":["refundType"],"confirmSummary":null}

event: delta
data: {"text":"请选择退款类型"}

event: done
data: {"finishReason":"stop","usage":{"promptTokens":0,"completionTokens":0}}
```

### 6.3 客户端处理建议

- 以 `event` 字段分发；`delta.text` 追加展示。
- 收到 `state` 时更新任务/槽位面板，收到 `reference` 时渲染引用来源。
- 收到 `done` 才把消息标记为完成；连接中断时通过消息历史和状态接口恢复。
- 当前 MVP 未实现 `Last-Event-ID` 续传与 15 秒心跳，服务端一次性生成事件流；生产接入需在网关层处理超时与重连。

"""


def enums_section() -> str:
    return """## 8. 枚举与状态

### 8.1 会话

| 字段 | 取值 |
|------|------|
| `status` | `active` / `closed` / `expired` |
| `handoffStatus` | `none` / `pending` / `created` / `failed` / `no_ticket` |
| `channel` | 默认 `web_demo`；接入方可自定义 |

### 8.2 任务

| 字段 | 取值 |
|------|------|
| `taskType` | `order_query` / `learning_progress` / `course_consult` / `refund_request` / `ticket_create` |
| `status` | `collecting` / `confirming` / `executing` / `completed` / `failed` / `suspended` / `cancelled` |
| 栈上限 | 3 个暂存任务 |

### 8.3 业务任务

| 字段 | 取值 |
|------|------|
| 退款类型 `refundType` | `personal_reason` / `course_unsatisfied` / `schedule_conflict` / `duplicate_purchase` |
| 退款状态 | `pending` / `approved` / `rejected` / `refunded`（以 edu-data 为准） |
| 工单类型 `ticketType` | `after_sales` / `complaint` / `refund` |
| 工单状态 | `pending` / `in_progress` / `closed`（以 edu-data 为准） |
| 工单优先级 | `low` / `medium` / `high`（`urgent` 仅客服侧） |

### 8.4 内容与后台

| 字段 | 取值 |
|------|------|
| 文章 `editStatus` | `draft` / `published` / `offline` |
| 文章 `indexStatus` | `pending` / `indexed` / `error` |
| FAQ `status` | `draft` / `published` / `offline` |
| 流程 `status` | `draft` / `published` / `offline` |
| 后台角色 | `admin` / `operator` / `auditor` |
| 后台账号状态 | `active` / `disabled` |
| 模型配置类型 | `chat` / `embedding` / `rerank` |
"""


def errors_section() -> str:
    lines = ["## 9. 错误码", "",
             "完整错误码注册表如下。`HTTP` 为默认状态码；业务错误可能使用 HTTP 200，请以 `code` 为准。", "",
             "| 错误码 | HTTP | 默认提示 | 可重试 |", "|--------|------|----------|--------|"]
    for code, spec in ERRORS.items():
        lines.append(f"| `{code}` | {spec.http_status} | {spec.message} | {'是' if spec.retryable else '否'} |")
    lines += ["", "### 9.1 edu-data 错误码映射", "",
              "客服服务把上游错误映射为 `CS_*` 错误码，不直接向学员透传内部错误码：", "",
              "| edu-data 错误码 | 客服错误码 | 用户提示方向 |",
              "|-----------------|------------|--------------|",
              "| `USER_NOT_FOUND_OR_DISABLED` | `CS_UNAUTHORIZED` | 账号不可用，请重新登录 |",
              "| `ORDER_NOT_FOUND` | `CS_ORDER_NOT_FOUND` | 没查到订单，请核对订单号 |",
              "| `COHORT_NOT_FOUND` / `COHORT_REL_NOT_FOUND` | `CS_COHORT_NOT_FOUND` | 没查到这个班次 |",
              "| `ORDER_ITEM_NOT_FOUND` | `CS_ORDER_ITEM_NOT_FOUND` | 没找到订单明细 |",
              "| `ORDER_ITEM_NOT_REFUNDABLE` | `CS_REFUND_NOT_ALLOWED` | 该课程当前不可退款 |",
              "| `REFUND_IN_PROGRESS` | `CS_REFUND_IN_PROGRESS` | 已有退款申请在处理中 |",
              "| `REFUND_AMOUNT_EXCEEDED` | `CS_REFUND_AMOUNT_EXCEEDED` | 申请金额超过可退余额 |",
              "| `STUDENT_MISMATCH` | `CS_STUDENT_MISMATCH` | 学员信息与订单不匹配 |",
              "| `SERVICE_KEY_REQUIRED` / `INVALID_SERVICE_KEY` | `CS_SERVICE_AUTH_FAILED` | 系统暂时无法代提交 |",
              "| `IDEMPOTENCY_CONFLICT` | `CS_IDEMPOTENCY_CONFLICT` | 请求重复且内容不一致 |",
              "| 5xx / 超时 | `CS_BUSINESS_API_TIMEOUT` / `CS_BUSINESS_API_ERROR` | 系统繁忙，请稍后再试 |",
              ""]
    return "\n".join(lines)


def prd_section() -> str:
    return """## 10. 与 PRD 的对应关系

| PRD 能力 / AC | 对应接口 |
|---------------|----------|
| AC-01 课程咨询 | `POST /api/v1/cs/sessions/{session_id}/messages`（`course_consult` 任务） |
| AC-02/03 订单查询与越权 | `POST /messages` 文本或 `business_object`；`GET /state` |
| AC-04 学习进度 | `POST /messages`（`learning_progress`）；`GET /state` |
| AC-05/06/33 退款申请与不可退/累计退款 | 退款任务流 + edu-data `refund-eligibility`，对客户端只暴露消息与任务状态 |
| AC-07/08 工单提交与退款类工单 | `POST /messages`（`ticket_create`）；`POST /handoff` |
| AC-09/10/11 流程切换、取消、业务对象 | `GET /state`、`POST /tasks/{task_id}/cancel`、`business_object` 消息 |
| AC-12 意图澄清 | `POST /messages` 返回 `clarifyOptions` |
| AC-13 流式响应 | `POST /messages/stream`（SSE） |
| AC-14 会话恢复 | `GET /sessions`、`GET /sessions/{session_id}`、`POST /token/refresh`、`GET /state` |
| AC-15 闲聊兜底 | `POST /messages`（`chitchat`） |
| AC-16/17 转人工 | `POST /handoff`；`GET /api/v1/cs/admin/handoffs` |
| AC-18/19 FAQ 与知识库无命中 | `POST /api/v1/cs/admin/retrieval/test`；学生消息的 `references` / 无命中话术 |
| AC-20 配置新增流程 | `POST /api/v1/cs/admin/flows` + `POST /api/v1/cs/admin/flows/{flow_id}/publish` |
| AC-23 后台权限 | 管理端 RBAC（见第 3.2 节） |
| AC-24 后台审计 | `GET /api/v1/cs/admin/audit-logs` |
| AC-25 限流 | `CS_RATE_LIMITED` |
| AC-27 可观测 | `GET /api/v1/cs/admin/sessions/{session_id}/traces`、`traceId` |
| AC-28 满意度 | `POST /api/v1/cs/sessions/{session_id}/feedback` |
| AC-29 非流式/历史/状态 | `POST /messages`、`GET /messages`、`GET /state` |
| AC-31 演示权限 | 创建会话的演示码与白名单校验 |
| AC-34 同号订单 | 订单查询多候选消息与 `GET /state` 槽位 |

### 10.1 自动化测试覆盖

当前后端测试套件 **171 个用例全部通过**（2026-12-06，pytest 9.2.0 / Python 3.13.7）：

| 接口/能力域 | 测试文件 | 用例数 |
|-------------|----------|--------|
| 健康检查、配置与建库 | `tests/test_health_config.py` | 11 |
| 认证、会话归属、后台 RBAC | `tests/test_auth.py` | 20 |
| 学生会话、消息、幂等、状态 | `tests/test_session_api.py` | 20 |
| 意图识别与实体抽取 | `tests/test_intent_classifier.py` | 20 |
| 对话编排（订单/课程/进度/FAQ/转人工） | `tests/test_conversation.py` | 15 |
| 退款任务流 | `tests/test_refund_flow.py` | 8 |
| 工单任务流 | `tests/test_ticket_flow.py` | 4 |
| 任务引擎（栈/恢复/取消） | `tests/test_taskflow_engine.py` | 7 |
| FAQ/知识库检索 | `tests/test_retrieval.py` | 11 |
| 后台 KB/FAQ/流程/模型/指标/审计/账号 | `tests/test_admin_api.py` | 20 |
| 脱敏、密钥、审计、限流、trace | `tests/test_security_observability.py` | 13 |
| SSE 协议与指标/调用日志 | `tests/test_sse_and_observability.py` | 5 |
| fake edu-data 契约 | `tests/test_edudata_fake.py` | 17 |
| **合计** | — | **171** |

完整结果与已知限制见 `edu-data/docs/test/backend/UNIT_TEST_REPORT.md`。

## 11. 变更记录

| 版本 | 日期 | 说明 |
|------|------|------|
| v1.0 | 2026-12-06 | 基于 OpenAPI 3.1.0 生成完整接口文档；覆盖健康检查、学生端、管理端、SSE、数据模型与错误码。 |

---

> 本文档由 `src/scripts/generate_api_doc.py` 生成。接口变更后请重新运行脚本，确保路径、参数与请求体模型同步。
"""


# ---------------------------------------------------------------------------
# Assemble
# ---------------------------------------------------------------------------
def build() -> str:
    parts = [
        header_section(),
        overview_section(),
        auth_section(),
        index_section(),
        grouped_endpoints_section(),
        sse_section(),
        models_section(),
        enums_section(),
        errors_section(),
        prd_section(),
    ]
    return "\n\n".join(parts)


def main() -> int:
    if len(sys.argv) > 1:
        output = Path(sys.argv[1])
    elif (ROOT.parent / "docs").exists():
        output = ROOT.parent / "docs" / "api" / "edu-cs-service-api.md"
    else:
        output = ROOT.parent / "edu-data" / "docs" / "api" / "edu-cs-service-api.md"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(build(), encoding="utf-8")
    print(f"wrote {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
