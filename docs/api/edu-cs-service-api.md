# 教育智能客服系统 API 文档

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


## 1. 快速开始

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
SESSION=$(curl -s -X POST "$BASE_URL/api/v1/cs/sessions" \
  -H "Content-Type: application/json" \
  -H "X-Demo-Access-Code: DEMO-2026" \
  -d '{"userId":1001,"channel":"web_demo"}')

# 2) 发送消息
curl -s -X POST "$BASE_URL/api/v1/cs/sessions/100001/messages" \
  -H "Authorization: Bearer <sessionToken>" \
  -H "Content-Type: application/json" \
  -d '{"clientMessageId":"c-001","messageType":"text","content":"帮我查一下订单 ORD202601010001"}'
```

### 1.3 后台登录示例

```bash
curl -s -X POST "$BASE_URL/api/v1/cs/admin/auth/login" \
  -H "Content-Type: application/json" \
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


## 3. 认证与权限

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


## 4. 接口索引

| 分组 | 方法 | 路径 | 说明 | 认证 |
|------|------|------|------|------|
| 健康检查 | `GET` | `/health/live` | 存活探针 | 公开 |
| 健康检查 | `GET` | `/health/ready` | 就绪探针 | 公开 |
| 健康检查 | `GET` | `/health/version` | 版本信息 | 公开 |
| 健康检查 | `GET` | `/` | 服务首页 | 公开 |
| 学生会话 | `POST` | `/api/v1/cs/sessions` | 创建会话 | 演示/网关 |
| 学生会话 | `GET` | `/api/v1/cs/sessions` | 我的会话列表 | 会话 Token |
| 学生会话 | `GET` | `/api/v1/cs/sessions/{session_id}` | 会话详情 | 会话 Token |
| 学生会话 | `POST` | `/api/v1/cs/sessions/{session_id}/token/refresh` | 刷新会话 Token | 会话 Token |
| 学生会话 | `POST` | `/api/v1/cs/sessions/{session_id}/close` | 关闭会话 | 会话 Token |
| 学生消息 | `GET` | `/api/v1/cs/sessions/{session_id}/messages` | 消息历史 | 会话 Token |
| 学生消息 | `POST` | `/api/v1/cs/sessions/{session_id}/messages` | 发送消息（非流式） | 会话 Token |
| 学生消息 | `POST` | `/api/v1/cs/sessions/{session_id}/messages/stream` | 发送消息（SSE 流式） | 会话 Token |
| 学生消息 | `GET` | `/api/v1/cs/sessions/{session_id}/state` | 会话状态 | 会话 Token |
| 学生消息 | `POST` | `/api/v1/cs/sessions/{session_id}/tasks/{task_id}/cancel` | 取消任务 | 会话 Token |
| 学生消息 | `POST` | `/api/v1/cs/sessions/{session_id}/handoff` | 主动转人工 | 会话 Token |
| 学生消息 | `POST` | `/api/v1/cs/sessions/{session_id}/feedback` | 满意度反馈 | 会话 Token |
| 后台认证 | `POST` | `/api/v1/cs/admin/auth/login` | 后台登录 | 公开 |
| 后台认证 | `POST` | `/api/v1/cs/admin/auth/logout` | 后台登出 | 后台 JWT |
| 后台认证 | `GET` | `/api/v1/cs/admin/me` | 当前管理员 | 后台 JWT |
| 知识库分类 | `GET` | `/api/v1/cs/admin/kb/categories` | 分类列表 | 后台 JWT |
| 知识库分类 | `POST` | `/api/v1/cs/admin/kb/categories` | 新建分类 | 后台 JWT |
| 知识库分类 | `PUT` | `/api/v1/cs/admin/kb/categories/{category_id}` | 编辑分类 | 后台 JWT |
| 知识库分类 | `DELETE` | `/api/v1/cs/admin/kb/categories/{category_id}` | 删除分类 | 后台 JWT |
| 知识库文章 | `GET` | `/api/v1/cs/admin/kb/articles` | 文章列表 | 后台 JWT |
| 知识库文章 | `POST` | `/api/v1/cs/admin/kb/articles` | 新建文章 | 后台 JWT |
| 知识库文章 | `GET` | `/api/v1/cs/admin/kb/articles/{article_id}` | 文章详情 | 后台 JWT |
| 知识库文章 | `PUT` | `/api/v1/cs/admin/kb/articles/{article_id}` | 编辑文章 | 后台 JWT |
| 知识库文章 | `POST` | `/api/v1/cs/admin/kb/articles/{article_id}/submit` | 提交发布 | 后台 JWT |
| 知识库文章 | `POST` | `/api/v1/cs/admin/kb/articles/{article_id}/publish` | 发布文章 | 后台 JWT |
| 知识库文章 | `POST` | `/api/v1/cs/admin/kb/articles/{article_id}/offline` | 下架文章 | 后台 JWT |
| 知识库文章 | `GET` | `/api/v1/cs/admin/kb/articles/{article_id}/versions` | 文章版本列表 | 后台 JWT |
| 知识库文章 | `POST` | `/api/v1/cs/admin/kb/articles/{article_id}/rollback` | 回滚文章 | 后台 JWT |
| 知识库文章 | `POST` | `/api/v1/cs/admin/kb/articles/{article_id}/copy` | 复制文章 | 后台 JWT |
| FAQ 管理 | `GET` | `/api/v1/cs/admin/faqs` | FAQ 列表 | 后台 JWT |
| FAQ 管理 | `POST` | `/api/v1/cs/admin/faqs` | 新建 FAQ | 后台 JWT |
| FAQ 管理 | `GET` | `/api/v1/cs/admin/faqs/export` | 导出 FAQ CSV | 后台 JWT |
| FAQ 管理 | `GET` | `/api/v1/cs/admin/faqs/{faq_id}` | FAQ 详情 | 后台 JWT |
| FAQ 管理 | `PUT` | `/api/v1/cs/admin/faqs/{faq_id}` | 编辑 FAQ | 后台 JWT |
| FAQ 管理 | `DELETE` | `/api/v1/cs/admin/faqs/{faq_id}` | 删除 FAQ | 后台 JWT |
| FAQ 管理 | `POST` | `/api/v1/cs/admin/faqs/{faq_id}/publish` | 发布 FAQ | 后台 JWT |
| FAQ 管理 | `POST` | `/api/v1/cs/admin/faqs/{faq_id}/offline` | 下架 FAQ | 后台 JWT |
| FAQ 管理 | `POST` | `/api/v1/cs/admin/faqs/import` | 导入 FAQ CSV | 后台 JWT |
| 检索工具 | `POST` | `/api/v1/cs/admin/retrieval/test` | 执行检索测试 | 后台 JWT |
| 任务流程 | `GET` | `/api/v1/cs/admin/flows` | 流程列表 | 后台 JWT |
| 任务流程 | `POST` | `/api/v1/cs/admin/flows` | 新建流程草稿 | 后台 JWT |
| 任务流程 | `GET` | `/api/v1/cs/admin/flows/{flow_id}` | 流程详情 | 后台 JWT |
| 任务流程 | `PUT` | `/api/v1/cs/admin/flows/{flow_id}` | 编辑流程 | 后台 JWT |
| 任务流程 | `POST` | `/api/v1/cs/admin/flows/{flow_id}/publish` | 发布流程 | 后台 JWT |
| 任务流程 | `POST` | `/api/v1/cs/admin/flows/{flow_id}/rollback` | 回滚流程 | 后台 JWT |
| 任务流程 | `POST` | `/api/v1/cs/admin/flows/{flow_id}/test` | 测试流程 | 后台 JWT |
| 模型配置 | `GET` | `/api/v1/cs/admin/model-configs` | 模型配置列表 | 后台 JWT |
| 模型配置 | `PUT` | `/api/v1/cs/admin/model-configs` | 更新模型配置 | 后台 JWT |
| 模型配置 | `POST` | `/api/v1/cs/admin/model-configs/test` | 模型连通性测试 | 后台 JWT |
| 运营数据 | `GET` | `/api/v1/cs/admin/metrics/overview` | 指标概览 | 后台 JWT |
| 运营数据 | `GET` | `/api/v1/cs/admin/sessions` | 会话列表（脱敏） | 后台 JWT |
| 运营数据 | `GET` | `/api/v1/cs/admin/sessions/{session_id}/traces` | 会话轨迹 | 后台 JWT |
| 运营数据 | `DELETE` | `/api/v1/cs/admin/sessions/{session_id}` | 合规删除会话 | 后台 JWT |
| 运营数据 | `GET` | `/api/v1/cs/admin/handoffs` | 转人工记录 | 后台 JWT |
| 运营数据 | `GET` | `/api/v1/cs/admin/audit-logs` | 审计日志 | 后台 JWT |
| 后台账号 | `GET` | `/api/v1/cs/admin/users` | 后台账号列表 | 后台 JWT |
| 后台账号 | `POST` | `/api/v1/cs/admin/users` | 创建后台账号 | 后台 JWT |
| 后台账号 | `PUT` | `/api/v1/cs/admin/users/{user_id}` | 编辑后台账号 | 后台 JWT |


## 5. 接口详情

### 健康检查

#### 存活探针

`GET /health/live`

返回服务进程是否存活，不检查数据库。用于容器 liveness probe。

- **Operation ID**：`live_health_live_get`
- **标签**：health
- **认证**：公开（无需认证）
- **权限**：无需认证

**成功响应** `200 OK` · `application/json`

```json
{
  "code": 0,
  "message": "ok",
  "data": {
    "status": "up",
    "version": "0.1.0",
    "traceId": "tr_2f1c9a0b7d3e4c11"
  }
}
```

#### 就绪探针

`GET /health/ready`

检查数据库连接和核心表是否存在；失败时返回 `status=degraded`。

- **Operation ID**：`ready_health_ready_get`
- **标签**：health
- **认证**：公开（无需认证）
- **权限**：无需认证

**成功响应** `200 OK` · `application/json`

```json
{
  "code": 0,
  "message": "ok",
  "data": {
    "status": "ok",
    "checks": {
      "database": "up",
      "schema": "ok"
    }
  }
}
```

**说明**

- 成功时返回统一 envelope；数据库或核心表检查失败时返回 `{"status":"degraded","checks":{...}}`，不包含 `code/message`。

#### 版本信息

`GET /health/version`

返回服务版本、运行环境和数据库文件名。

- **Operation ID**：`version_health_version_get`
- **标签**：health
- **认证**：公开（无需认证）
- **权限**：无需认证

**成功响应** `200 OK` · `application/json`

```json
{
  "code": 0,
  "message": "ok",
  "data": {
    "version": "0.1.0",
    "env": "dev",
    "database": "edu_cs.db"
  }
}
```

#### 服务首页

`GET /`

返回服务名、Swagger 文档地址和健康检查地址。

- **Operation ID**：`index__get`
- **标签**：default
- **认证**：公开（无需认证）
- **权限**：无需认证

**响应** `200 OK` · `application/json`

```json
{
  "service": "edu-cs-service",
  "docs": "/docs",
  "health": "/health/live"
}
```

### 学生会话

#### 创建会话

`POST /api/v1/cs/sessions`

创建学员会话，校验用户在 edu-data 存在且启用，返回会话 token、欢迎语和快捷入口。

- **Operation ID**：`create_session_api_v1_cs_sessions_post`
- **标签**：student
- **认证**：演示模式：`X-Demo-Access-Code` + 白名单 `userId`；生产模式：受信网关 `X-User-Id`
- **权限**：演示白名单用户 / 受信网关身份
- **要求的请求头**：`X-Demo-Access-Code: DEMO-2026`（演示模式）；`X-User-Id`（生产模式）

**请求头**

| 请求头 | 必填 | 说明 |
|--------|------|------|
| `X-Demo-Access-Code` | 条件 | 演示模式创建会话必填；默认 `DEMO-2026`（由 `CS_DEMO_ACCESS_CODE` 配置）。 |
| `X-User-Id` | 条件 | 生产模式创建会话必填；受信网关注入的用户 ID。 |

**请求体** `application/json`

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `userId` | `integer (nullable)` | 否 | 用户 ID。演示模式下必须属于 `CS_DEMO_ALLOWED_USER_IDS` 白名单；生产模式忽略该字段，以受信网关身份为准。 |
| `channel` | `string` | 否 | 渠道标识，默认 `web_demo`。 |
| `entryContext` | `EntryContext (nullable)` | 否 | 入口上下文，用于欢迎语和初始槽位；对象会做存在性与归属校验，校验失败时忽略。 |

**请求示例**

```json
{
  "userId": 1001,
  "channel": "web_demo",
  "entryContext": {
    "page": "series_detail",
    "seriesId": 9001,
    "cohortId": 30001
  }
}
```

**成功响应** `200 OK` · `application/json`

```json
{
  "code": 0,
  "message": "ok",
  "data": {
    "sessionId": 100001,
    "sessionNo": "CS202612060001",
    "sessionToken": "eyJhbGciOiJIUzI1NiIs...",
    "status": "active",
    "welcomeMessage": "你好，我是课程助手，可以帮你查课程、订单、学习进度，或提交退款/工单。",
    "quickReplies": [
      "课程咨询",
      "查订单",
      "学习进度",
      "退款/售后"
    ]
  }
}
```

**错误响应**

| HTTP | 错误码 | 默认提示 | 可重试 |
|------|--------|----------|--------|
| 401 | `CS_UNAUTHORIZED` | 未登录或登录已失效 | 否 |
| 429 | `CS_RATE_LIMITED` | 请求过于频繁，请稍后再试 | 是 |
| 502 | `CS_BUSINESS_API_TIMEOUT` | 系统繁忙，请稍后再试 | 是 |
| 502 | `CS_BUSINESS_API_ERROR` | 系统繁忙，请稍后再试 | 否 |

**说明**

- 演示模式必须携带 `X-Demo-Access-Code`，且 `userId` 属于 `CS_DEMO_ALLOWED_USER_IDS`。
- 非演示模式忽略请求体 `userId`，从受信网关的 `X-User-Id` 读取身份。
- `entryContext` 中无效或不属于当前用户的对象会被忽略，不会导致建会话失败。

#### 我的会话列表

`GET /api/v1/cs/sessions`

分页查询当前用户的活跃/历史会话，按最近消息时间倒序。

- **Operation ID**：`list_sessions_api_v1_cs_sessions_get`
- **标签**：student
- **认证**：`Authorization: Bearer <sessionToken>`
- **权限**：会话所属学员

**路径 / 查询参数**

| 参数 | 位置 | 必填 | 说明 |
|------|------|------|------|
| `status` | Query | 否 | 状态过滤。 |
| `pageNo` | Query | 否 | 页码，从 1 开始，默认 1。 |
| `pageSize` | Query | 否 | 每页条数，默认 20，最大 100（转人工列表最大 50）。 |

**成功响应** `200 OK` · `application/json`

```json
{
  "code": 0,
  "message": "ok",
  "data": {
    "list": [
      {
        "sessionId": 100001,
        "sessionNo": "CS202612060001",
        "channel": "web_demo",
        "status": "active",
        "handoffStatus": "none",
        "summary": "新会话",
        "lastMessageAt": "2026-12-06 10:20:00",
        "createdAt": "2026-12-06 10:18:00"
      }
    ],
    "pageNo": 1,
    "pageSize": 20,
    "total": 1
  }
}
```

**错误响应**

| HTTP | 错误码 | 默认提示 | 可重试 |
|------|--------|----------|--------|
| 401 | `CS_UNAUTHORIZED` | 未登录或登录已失效 | 否 |
| 404 | `CS_SESSION_NOT_FOUND` | 会话不存在或已失效 | 否 |
| 409 | `CS_SESSION_CLOSED` | 会话已结束，请新建会话 | 否 |
| 429 | `CS_RATE_LIMITED` | 请求过于频繁，请稍后再试 | 是 |

#### 会话详情

`GET /api/v1/cs/sessions/{session_id}`

查询当前用户某个会话的基本信息和过期时间。

- **Operation ID**：`get_session_api_v1_cs_sessions__session_id__get`
- **标签**：student
- **认证**：`Authorization: Bearer <sessionToken>`
- **权限**：会话所属学员

**路径 / 查询参数**

| 参数 | 位置 | 必填 | 说明 |
|------|------|------|------|
| `session_id` | Path | 是 | 会话 ID。 |

**成功响应** `200 OK` · `application/json`

```json
{
  "code": 0,
  "message": "ok",
  "data": {
    "sessionId": 100001,
    "sessionNo": "CS202612060001",
    "channel": "web_demo",
    "status": "active",
    "handoffStatus": "none",
    "summary": "新会话",
    "lastMessageAt": "2026-12-06 10:20:00",
    "createdAt": "2026-12-06 10:18:00",
    "expiresAt": "2027-01-05 10:18:00"
  }
}
```

**错误响应**

| HTTP | 错误码 | 默认提示 | 可重试 |
|------|--------|----------|--------|
| 401 | `CS_UNAUTHORIZED` | 未登录或登录已失效 | 否 |
| 404 | `CS_SESSION_NOT_FOUND` | 会话不存在或已失效 | 否 |
| 409 | `CS_SESSION_CLOSED` | 会话已结束，请新建会话 | 否 |
| 429 | `CS_RATE_LIMITED` | 请求过于频繁，请稍后再试 | 是 |

#### 刷新会话 Token

`POST /api/v1/cs/sessions/{session_id}/token/refresh`

为当前会话签发新的 sessionToken，不改变会话内容和任务状态。

- **Operation ID**：`refresh_token_api_v1_cs_sessions__session_id__token_refresh_post`
- **标签**：student
- **认证**：`Authorization: Bearer <sessionToken>`
- **权限**：会话所属学员

**路径 / 查询参数**

| 参数 | 位置 | 必填 | 说明 |
|------|------|------|------|
| `session_id` | Path | 是 | 会话 ID。 |

**成功响应** `200 OK` · `application/json`

```json
{
  "code": 0,
  "message": "ok",
  "data": {
    "sessionToken": "eyJhbGciOiJIUzI1NiIs...",
    "expiresIn": 86400
  }
}
```

**错误响应**

| HTTP | 错误码 | 默认提示 | 可重试 |
|------|--------|----------|--------|
| 401 | `CS_UNAUTHORIZED` | 未登录或登录已失效 | 否 |
| 404 | `CS_SESSION_NOT_FOUND` | 会话不存在或已失效 | 否 |
| 409 | `CS_SESSION_CLOSED` | 会话已结束，请新建会话 | 否 |
| 429 | `CS_RATE_LIMITED` | 请求过于频繁，请稍后再试 | 是 |

#### 关闭会话

`POST /api/v1/cs/sessions/{session_id}/close`

关闭会话；若存在收集/确认中的任务会先取消，执行中的任务拒绝关闭。

- **Operation ID**：`close_session_api_v1_cs_sessions__session_id__close_post`
- **标签**：student
- **认证**：`Authorization: Bearer <sessionToken>`
- **权限**：会话所属学员

**路径 / 查询参数**

| 参数 | 位置 | 必填 | 说明 |
|------|------|------|------|
| `session_id` | Path | 是 | 会话 ID。 |

**成功响应** `200 OK` · `application/json`

```json
{
  "code": 0,
  "message": "ok",
  "data": {
    "sessionId": 100001,
    "status": "closed"
  }
}
```

**错误响应**

| HTTP | 错误码 | 默认提示 | 可重试 |
|------|--------|----------|--------|
| 401 | `CS_UNAUTHORIZED` | 未登录或登录已失效 | 否 |
| 404 | `CS_SESSION_NOT_FOUND` | 会话不存在或已失效 | 否 |
| 409 | `CS_SESSION_CLOSED` | 会话已结束，请新建会话 | 否 |
| 409 | `CS_TASK_NOT_CANCELLABLE` | 任务正在执行，暂时不能取消 | 否 |

### 学生消息

#### 消息历史

`GET /api/v1/cs/sessions/{session_id}/messages`

按时间正序分页查询会话消息，包含意图、引用来源、快捷建议和 traceId。

- **Operation ID**：`list_messages_api_v1_cs_sessions__session_id__messages_get`
- **标签**：student
- **认证**：`Authorization: Bearer <sessionToken>`
- **权限**：会话所属学员

**路径 / 查询参数**

| 参数 | 位置 | 必填 | 说明 |
|------|------|------|------|
| `session_id` | Path | 是 | 会话 ID。 |
| `pageNo` | Query | 否 | 页码，从 1 开始，默认 1。 |
| `pageSize` | Query | 否 | 每页条数，默认 20，最大 100（转人工列表最大 50）。 |

**成功响应** `200 OK` · `application/json`

```json
{
  "code": 0,
  "message": "ok",
  "data": {
    "list": [
      {
        "messageId": 500001,
        "role": "assistant",
        "messageType": "text",
        "content": "你好，我是课程助手，可以帮你查课程、订单、学习进度，或提交退款/工单。",
        "contentJson": null,
        "intent": null,
        "confidence": null,
        "taskId": null,
        "traceId": "tr_2f1c9a0b7d3e4c11",
        "references": [],
        "quickReplies": [
          "课程咨询",
          "查订单"
        ],
        "createdAt": "2026-12-06 10:18:00"
      },
      {
        "messageId": 500002,
        "role": "user",
        "messageType": "text",
        "content": "帮我查一下订单 ORD202601010001",
        "contentJson": null,
        "intent": "order_query",
        "confidence": 0.94,
        "taskId": 600001,
        "traceId": "tr_2f1c9a0b7d3e4c11",
        "references": [],
        "quickReplies": [],
        "createdAt": "2026-12-06 10:19:00"
      }
    ],
    "pageNo": 1,
    "pageSize": 20,
    "total": 2
  }
}
```

**错误响应**

| HTTP | 错误码 | 默认提示 | 可重试 |
|------|--------|----------|--------|
| 401 | `CS_UNAUTHORIZED` | 未登录或登录已失效 | 否 |
| 404 | `CS_SESSION_NOT_FOUND` | 会话不存在或已失效 | 否 |
| 409 | `CS_SESSION_CLOSED` | 会话已结束，请新建会话 | 否 |
| 429 | `CS_RATE_LIMITED` | 请求过于频繁，请稍后再试 | 是 |

#### 发送消息（非流式）

`POST /api/v1/cs/sessions/{session_id}/messages`

发送文本或业务对象消息，完成意图识别、任务执行/检索，并持久化用户与助手消息。

- **Operation ID**：`send_message_api_v1_cs_sessions__session_id__messages_post`
- **标签**：student
- **认证**：`Authorization: Bearer <sessionToken>`
- **权限**：会话所属学员

**路径 / 查询参数**

| 参数 | 位置 | 必填 | 说明 |
|------|------|------|------|
| `session_id` | Path | 是 | 会话 ID。 |

**请求体** `application/json`

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `clientMessageId` | `string` | 是 | 客户端消息唯一 ID，同一会话内唯一，用于消息幂等。 |
| `messageType` | `string` | 否 | 消息类型：`text`（文本）或 `business_object`（业务对象）。 |
| `content` | `string (nullable)` | 否 | 文本消息内容；`text` 类型必填，最长 2000 字。 |
| `payload` | `object (nullable)` | 否 | 业务对象消息载荷，`messageType=business_object` 时必填。 |

**示例（文本消息）**

```json
{
  "clientMessageId": "c-20261206-0001",
  "messageType": "text",
  "content": "帮我查一下订单 ORD202601010001"
}
```

**示例（业务对象消息）**

```json
{
  "clientMessageId": "c-20261206-0002",
  "messageType": "business_object",
  "payload": {
    "objectType": "cohort",
    "objectId": 30001,
    "displayText": "2026 春季直播 1 班"
  }
}
```

**成功响应** `200 OK` · `application/json`

```json
{
  "code": 0,
  "message": "ok",
  "data": {
    "messageId": 500003,
    "reply": "查到订单 **ORD202601010001**，状态为「paid」。\n课程：高考数学冲刺班 · 2026 春季直播 1 班\n实付金额 ¥3999.00；支付时间 2026-11-28 21:06:42。",
    "intent": {
      "code": "order_query",
      "confidence": 0.94,
      "route": "task",
      "candidates": [
        {
          "code": "order_query",
          "confidence": 0.94,
          "reason": "规则命中订单号"
        }
      ]
    },
    "taskState": {
      "taskId": 600001,
      "taskType": "order_query",
      "status": "completed",
      "slots": {
        "orderNo": "ORD202601010001",
        "orderId": 70001
      },
      "missingSlots": [],
      "confirmSummary": null
    },
    "references": [
      {
        "sourceType": "business",
        "sourceId": "70001",
        "title": "订单 ORD202601010001",
        "snippet": "",
        "score": 0,
        "metadata": {}
      }
    ],
    "quickReplies": [],
    "actions": [],
    "handoff": null,
    "clarifyOptions": [],
    "traceId": "tr_9a1b2c3d4e5f6071"
  }
}
```

**错误响应**

| HTTP | 错误码 | 默认提示 | 可重试 |
|------|--------|----------|--------|
| 401 | `CS_UNAUTHORIZED` | 未登录或登录已失效 | 否 |
| 404 | `CS_SESSION_NOT_FOUND` | 会话不存在或已失效 | 否 |
| 409 | `CS_SESSION_CLOSED` | 会话已结束，请新建会话 | 否 |
| 429 | `CS_RATE_LIMITED` | 请求过于频繁，请稍后再试 | 是 |
| 400 | `CS_MESSAGE_TOO_LONG` | 消息不能超过 2000 字 | 否 |
| 409 | `CS_DUPLICATE_MESSAGE` | 重复消息且内容不一致 | 否 |
| 400 | `CS_INVALID_MESSAGE_TYPE` | 暂不支持这种消息类型 | 否 |
| 400 | `CS_INVALID_BUSINESS_OBJECT` | 业务对象无效或不属于当前用户 | 否 |
| 409 | `CS_TASK_STACK_FULL` | 当前暂存任务已达上限，请先完成或取消一个任务 | 否 |
| 502 | `CS_BUSINESS_API_ERROR` | 系统繁忙，请稍后再试 | 否 |

**说明**

- `clientMessageId` 相同且内容一致时返回缓存回复并带 `idempotent: true`；内容不一致返回 `CS_DUPLICATE_MESSAGE`。
- 业务对象类型仅支持 `series`、`cohort`、`order`、`refund_request`、`ticket`；订单/退款/工单必须属于当前用户。

#### 发送消息（SSE 流式）

`POST /api/v1/cs/sessions/{session_id}/messages/stream`

与发送消息相同，但以 `text/event-stream` 返回 `meta`、`state`、`reference`、`delta`、`action`、`done` 事件。

- **Operation ID**：`stream_message_api_v1_cs_sessions__session_id__messages_stream_post`
- **标签**：student
- **认证**：`Authorization: Bearer <sessionToken>`
- **权限**：会话所属学员

**路径 / 查询参数**

| 参数 | 位置 | 必填 | 说明 |
|------|------|------|------|
| `session_id` | Path | 是 | 会话 ID。 |

**请求体** `application/json`

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `clientMessageId` | `string` | 是 | 客户端消息唯一 ID，同一会话内唯一，用于消息幂等。 |
| `messageType` | `string` | 否 | 消息类型：`text`（文本）或 `business_object`（业务对象）。 |
| `content` | `string (nullable)` | 否 | 文本消息内容；`text` 类型必填，最长 2000 字。 |
| `payload` | `object (nullable)` | 否 | 业务对象消息载荷，`messageType=business_object` 时必填。 |

**请求示例**

```json
{
  "clientMessageId": "c-20261206-0001",
  "messageType": "text",
  "content": "帮我查一下订单 ORD202601010001",
  "payload": {
    "objectType": "cohort",
    "objectId": 30001,
    "displayText": "2026 春季直播 1 班"
  }
}
```

**响应** `200 OK` · `text/event-stream`

```text
event: meta
data: {"sessionId":100001,"messageId":500003,"traceId":"tr_9a1b2c3d4e5f6071"}

event: delta
data: {"text":"查到订单"}

event: done
data: {"finishReason":"stop","usage":{"promptTokens":0,"completionTokens":0}}
```

完整的 SSE 事件顺序与字段见[第 6 章 SSE 协议](#6-sse-协议)。

**错误响应**

| HTTP | 错误码 | 默认提示 | 可重试 |
|------|--------|----------|--------|
| 401 | `CS_UNAUTHORIZED` | 未登录或登录已失效 | 否 |
| 404 | `CS_SESSION_NOT_FOUND` | 会话不存在或已失效 | 否 |
| 409 | `CS_SESSION_CLOSED` | 会话已结束，请新建会话 | 否 |
| 429 | `CS_RATE_LIMITED` | 请求过于频繁，请稍后再试 | 是 |
| 400 | `CS_MESSAGE_TOO_LONG` | 消息不能超过 2000 字 | 否 |
| 409 | `CS_DUPLICATE_MESSAGE` | 重复消息且内容不一致 | 否 |
| 400 | `CS_INVALID_MESSAGE_TYPE` | 暂不支持这种消息类型 | 否 |

**说明**

- 消息在流开始前已落库；流式只影响传输方式，不影响任务执行。
- 当前 MVP 未实现 `Last-Event-ID` 断线续传，重连后请通过消息历史/状态接口恢复。

#### 会话状态

`GET /api/v1/cs/sessions/{session_id}/state`

查询当前任务、已填/缺失槽位、确认摘要、任务栈和最近一次意图。

- **Operation ID**：`session_state_api_v1_cs_sessions__session_id__state_get`
- **标签**：student
- **认证**：`Authorization: Bearer <sessionToken>`
- **权限**：会话所属学员

**路径 / 查询参数**

| 参数 | 位置 | 必填 | 说明 |
|------|------|------|------|
| `session_id` | Path | 是 | 会话 ID。 |

**成功响应** `200 OK` · `application/json`

```json
{
  "code": 0,
  "message": "ok",
  "data": {
    "sessionId": 100001,
    "status": "active",
    "currentTask": {
      "taskId": 600002,
      "taskType": "refund_request",
      "status": "collecting",
      "slots": {
        "orderNo": "ORD202601010001",
        "refundType": "schedule_conflict"
      },
      "missingSlots": [
        "refundReason",
        "applyAmount"
      ],
      "confirmSummary": null
    },
    "taskStack": [
      {
        "taskId": 600001,
        "taskType": "order_query",
        "status": "suspended",
        "stackPosition": 1
      }
    ],
    "lastIntent": {
      "code": "refund_request",
      "confidence": 0.9,
      "route": "task"
    }
  }
}
```

**错误响应**

| HTTP | 错误码 | 默认提示 | 可重试 |
|------|--------|----------|--------|
| 401 | `CS_UNAUTHORIZED` | 未登录或登录已失效 | 否 |
| 404 | `CS_SESSION_NOT_FOUND` | 会话不存在或已失效 | 否 |
| 409 | `CS_SESSION_CLOSED` | 会话已结束，请新建会话 | 否 |
| 429 | `CS_RATE_LIMITED` | 请求过于频繁，请稍后再试 | 是 |

#### 取消任务

`POST /api/v1/cs/sessions/{session_id}/tasks/{task_id}/cancel`

取消收集/确认中的任务；执行中的任务不可取消。

- **Operation ID**：`cancel_task_api_v1_cs_sessions__session_id__tasks__task_id__cancel_post`
- **标签**：student
- **认证**：`Authorization: Bearer <sessionToken>`
- **权限**：会话所属学员

**路径 / 查询参数**

| 参数 | 位置 | 必填 | 说明 |
|------|------|------|------|
| `session_id` | Path | 是 | 会话 ID。 |
| `task_id` | Path | 是 | 任务实例 ID。 |

**成功响应** `200 OK` · `application/json`

```json
{
  "code": 0,
  "message": "ok",
  "data": {
    "taskId": 600002,
    "status": "cancelled"
  }
}
```

**错误响应**

| HTTP | 错误码 | 默认提示 | 可重试 |
|------|--------|----------|--------|
| 401 | `CS_UNAUTHORIZED` | 未登录或登录已失效 | 否 |
| 404 | `CS_SESSION_NOT_FOUND` | 会话不存在或已失效 | 否 |
| 409 | `CS_SESSION_CLOSED` | 会话已结束，请新建会话 | 否 |
| 404 | `CS_TASK_NOT_FOUND` | 任务不存在 | 否 |
| 409 | `CS_TASK_NOT_CANCELLABLE` | 任务正在执行，暂时不能取消 | 否 |

#### 主动转人工

`POST /api/v1/cs/sessions/{session_id}/handoff`

记录转人工请求；有明确订单明细时创建 edu-data 工单，无订单明细时返回人工联系方式。

- **Operation ID**：`handoff_api_v1_cs_sessions__session_id__handoff_post`
- **标签**：student
- **认证**：`Authorization: Bearer <sessionToken>`
- **权限**：会话所属学员

**路径 / 查询参数**

| 参数 | 位置 | 必填 | 说明 |
|------|------|------|------|
| `session_id` | Path | 是 | 会话 ID。 |

**请求体** `application/json`

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `reason` | `string (nullable)` | 否 | 转人工原因。 |

**请求示例**

```json
{
  "reason": "需要人工协助"
}
```

**成功响应** `200 OK` · `application/json`

```json
{
  "code": 0,
  "message": "ok",
  "data": {
    "status": "created",
    "ticketId": 80001,
    "ticketNo": "TK202612060001",
    "contact": null,
    "reason": "需要人工协助",
    "summary": "用户要求人工协助。原因：需要人工协助"
  }
}
```

**错误响应**

| HTTP | 错误码 | 默认提示 | 可重试 |
|------|--------|----------|--------|
| 401 | `CS_UNAUTHORIZED` | 未登录或登录已失效 | 否 |
| 404 | `CS_SESSION_NOT_FOUND` | 会话不存在或已失效 | 否 |
| 409 | `CS_SESSION_CLOSED` | 会话已结束，请新建会话 | 否 |
| 502 | `CS_BUSINESS_API_ERROR` | 系统繁忙，请稍后再试 | 否 |
| 502 | `CS_SERVICE_AUTH_FAILED` | 系统暂时无法代提交，请稍后再试 | 否 |

**说明**

- 有订单上下文且创建成功：`status=created`，返回 `ticketNo`。
- 无订单上下文：`status=no_ticket`，返回配置的 `handoff.contact`。
- 创建失败：`status=failed`，返回可操作提示和人工联系方式。

#### 满意度反馈

`POST /api/v1/cs/sessions/{session_id}/feedback`

提交 1–5 分满意度评分和可选评价。

- **Operation ID**：`feedback_api_v1_cs_sessions__session_id__feedback_post`
- **标签**：student
- **认证**：`Authorization: Bearer <sessionToken>`
- **权限**：会话所属学员

**路径 / 查询参数**

| 参数 | 位置 | 必填 | 说明 |
|------|------|------|------|
| `session_id` | Path | 是 | 会话 ID。 |

**请求体** `application/json`

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `score` | `integer` | 是 | 满意度评分，1–5 分。 |
| `comment` | `string (nullable)` | 否 | 满意度评价文字，最多 300 字。 |

**请求示例**

```json
{
  "score": 5,
  "comment": "回答很清楚"
}
```

**成功响应** `200 OK` · `application/json`

```json
{
  "code": 0,
  "message": "ok",
  "data": {
    "sessionId": 100001,
    "score": 5
  }
}
```

**错误响应**

| HTTP | 错误码 | 默认提示 | 可重试 |
|------|--------|----------|--------|
| 401 | `CS_UNAUTHORIZED` | 未登录或登录已失效 | 否 |
| 404 | `CS_SESSION_NOT_FOUND` | 会话不存在或已失效 | 否 |
| 422 | `CS_VALIDATION_ERROR` | 请求参数校验失败 | 否 |

### 后台认证

#### 后台登录

`POST /api/v1/cs/admin/auth/login`

用户名密码登录，成功返回 8 小时有效的后台 JWT。连续失败 5 次锁定 15 分钟。

- **Operation ID**：`login_api_v1_cs_admin_auth_login_post`
- **标签**：admin
- **认证**：公开（无需认证）
- **权限**：公开

**请求体** `application/json`

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `username` | `string` | 是 | 后台用户名。 |
| `password` | `string` | 是 | 后台密码。 |

**请求示例**

```json
{
  "username": "jiangwan",
  "password": "demo2026"
}
```

**成功响应** `200 OK` · `application/json`

```json
{
  "code": 0,
  "message": "ok",
  "data": {
    "token": "eyJhbGciOiJIUzI1NiIs...",
    "admin": {
      "id": 1,
      "username": "jiangwan",
      "displayName": "姜晚",
      "role": "admin",
      "status": "active",
      "eduStaffId": null,
      "lastLoginAt": "2026-12-06 10:00:00"
    }
  }
}
```

**错误响应**

| HTTP | 错误码 | 默认提示 | 可重试 |
|------|--------|----------|--------|
| 401 | `CS_ADMIN_LOGIN_FAILED` | 用户名或密码不正确 | 否 |
| 423 | `CS_ACCOUNT_LOCKED` | 账号暂时锁定，请稍后再试 | 否 |

#### 后台登出

`POST /api/v1/cs/admin/auth/logout`

客户端丢弃 JWT；服务端为无状态校验，返回登出确认。

- **Operation ID**：`logout_api_v1_cs_admin_auth_logout_post`
- **标签**：admin
- **认证**：`Authorization: Bearer <admin JWT>`
- **权限**：任意已登录后台账号

**成功响应** `200 OK` · `application/json`

```json
{
  "code": 0,
  "message": "ok",
  "data": {
    "loggedOut": true
  }
}
```

**错误响应**

| HTTP | 错误码 | 默认提示 | 可重试 |
|------|--------|----------|--------|
| 401 | `CS_UNAUTHORIZED` | 未登录或登录已失效 | 否 |
| 403 | `CS_FORBIDDEN` | 没有权限执行该操作 | 否 |

#### 当前管理员

`GET /api/v1/cs/admin/me`

返回当前后台账号的资料、角色和最近登录时间。

- **Operation ID**：`me_api_v1_cs_admin_me_get`
- **标签**：admin
- **认证**：`Authorization: Bearer <admin JWT>`
- **权限**：任意已登录后台账号

**成功响应** `200 OK` · `application/json`

```json
{
  "code": 0,
  "message": "ok",
  "data": {
    "id": 1,
    "username": "jiangwan",
    "displayName": "姜晚",
    "role": "admin",
    "status": "active",
    "eduStaffId": null,
    "lastLoginAt": "2026-12-06 10:00:00"
  }
}
```

**错误响应**

| HTTP | 错误码 | 默认提示 | 可重试 |
|------|--------|----------|--------|
| 401 | `CS_UNAUTHORIZED` | 未登录或登录已失效 | 否 |
| 403 | `CS_FORBIDDEN` | 没有权限执行该操作 | 否 |

### 知识库分类

#### 分类列表

`GET /api/v1/cs/admin/kb/categories`

返回平台知识分类树（扁平列表），包含每个分类下的文章数量。

- **Operation ID**：`list_categories_api_v1_cs_admin_kb_categories_get`
- **标签**：admin
- **认证**：`Authorization: Bearer <admin JWT>`
- **权限**：admin / operator

**成功响应** `200 OK` · `application/json`

```json
{
  "code": 0,
  "message": "ok",
  "data": [
    {
      "id": 12,
      "parentId": null,
      "code": "refund",
      "name": "退款与售后",
      "scope": "platform",
      "sortNo": 20,
      "count": 0
    }
  ]
}
```

**错误响应**

| HTTP | 错误码 | 默认提示 | 可重试 |
|------|--------|----------|--------|
| 401 | `CS_UNAUTHORIZED` | 未登录或登录已失效 | 否 |
| 403 | `CS_FORBIDDEN` | 没有权限执行该操作 | 否 |

#### 新建分类

`POST /api/v1/cs/admin/kb/categories`

创建平台级知识分类。

- **Operation ID**：`create_category_api_v1_cs_admin_kb_categories_post`
- **标签**：admin
- **认证**：`Authorization: Bearer <admin JWT>`
- **权限**：admin / operator

**请求体** `application/json`

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `parentId` | `integer (nullable)` | 否 | 父分类 ID；为空表示一级分类。 |
| `categoryCode` | `string` | 是 | 分类编码，全局唯一。 |
| `categoryName` | `string` | 是 | 分类名称。 |
| `sortNo` | `integer` | 否 | 排序值，越小越靠前。 |

**请求示例**

```json
{
  "parentId": null,
  "categoryCode": "demo_category",
  "categoryName": "演示分类",
  "sortNo": 10
}
```

**成功响应** `200 OK` · `application/json`

```json
{
  "code": 0,
  "message": "ok",
  "data": {
    "id": 123
  }
}
```

**错误响应**

| HTTP | 错误码 | 默认提示 | 可重试 |
|------|--------|----------|--------|
| 401 | `CS_UNAUTHORIZED` | 未登录或登录已失效 | 否 |
| 403 | `CS_FORBIDDEN` | 没有权限执行该操作 | 否 |
| 422 | `CS_VALIDATION_ERROR` | 请求参数校验失败 | 否 |

#### 编辑分类

`PUT /api/v1/cs/admin/kb/categories/{category_id}`

更新分类编码、名称、父级和排序。

- **Operation ID**：`update_category_api_v1_cs_admin_kb_categories__category_id__put`
- **标签**：admin
- **认证**：`Authorization: Bearer <admin JWT>`
- **权限**：admin / operator

**路径 / 查询参数**

| 参数 | 位置 | 必填 | 说明 |
|------|------|------|------|
| `category_id` | Path | 是 | 知识分类 ID。 |

**请求体** `application/json`

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `parentId` | `integer (nullable)` | 否 | 父分类 ID；为空表示一级分类。 |
| `categoryCode` | `string` | 是 | 分类编码，全局唯一。 |
| `categoryName` | `string` | 是 | 分类名称。 |
| `sortNo` | `integer` | 否 | 排序值，越小越靠前。 |

**请求示例**

```json
{
  "parentId": null,
  "categoryCode": "demo_category",
  "categoryName": "演示分类",
  "sortNo": 10
}
```

**成功响应** `200 OK` · `application/json`

```json
{
  "code": 0,
  "message": "ok",
  "data": {
    "id": 12
  }
}
```

**错误响应**

| HTTP | 错误码 | 默认提示 | 可重试 |
|------|--------|----------|--------|
| 401 | `CS_UNAUTHORIZED` | 未登录或登录已失效 | 否 |
| 403 | `CS_FORBIDDEN` | 没有权限执行该操作 | 否 |
| 422 | `CS_VALIDATION_ERROR` | 请求参数校验失败 | 否 |

#### 删除分类

`DELETE /api/v1/cs/admin/kb/categories/{category_id}`

逻辑删除分类；存在子分类或文章时拒绝删除。

- **Operation ID**：`delete_category_api_v1_cs_admin_kb_categories__category_id__delete`
- **标签**：admin
- **认证**：`Authorization: Bearer <admin JWT>`
- **权限**：admin / operator

**路径 / 查询参数**

| 参数 | 位置 | 必填 | 说明 |
|------|------|------|------|
| `category_id` | Path | 是 | 知识分类 ID。 |

**成功响应** `200 OK` · `application/json`

```json
{
  "code": 0,
  "message": "ok",
  "data": {
    "id": 12,
    "deleted": true
  }
}
```

**错误响应**

| HTTP | 错误码 | 默认提示 | 可重试 |
|------|--------|----------|--------|
| 401 | `CS_UNAUTHORIZED` | 未登录或登录已失效 | 否 |
| 403 | `CS_FORBIDDEN` | 没有权限执行该操作 | 否 |
| 422 | `CS_VALIDATION_ERROR` | 请求参数校验失败 | 否 |

### 知识库文章

#### 文章列表

`GET /api/v1/cs/admin/kb/articles`

分页查询知识库文章，支持状态、分类、关键词过滤。

- **Operation ID**：`list_articles_api_v1_cs_admin_kb_articles_get`
- **标签**：admin
- **认证**：`Authorization: Bearer <admin JWT>`
- **权限**：admin / operator

**路径 / 查询参数**

| 参数 | 位置 | 必填 | 说明 |
|------|------|------|------|
| `status` | Query | 否 | 状态过滤。 |
| `categoryId` | Query | 否 | 知识分类 ID 过滤。 |
| `keyword` | Query | 否 | 关键词过滤。 |
| `pageNo` | Query | 否 | 页码，从 1 开始，默认 1。 |
| `pageSize` | Query | 否 | 每页条数，默认 20，最大 100（转人工列表最大 50）。 |

**成功响应** `200 OK` · `application/json`

```json
{
  "code": 0,
  "message": "ok",
  "data": {
    "list": [
      {
        "id": 301,
        "title": "退款申请的受理范围与到账时效",
        "summary": "退款规则说明",
        "categoryId": 121,
        "category": "退款流程",
        "contentMd": "## 受理范围\n...",
        "tags": [
          "退款",
          "时效"
        ],
        "status": "published",
        "editStatus": "published",
        "scope": "platform",
        "currentVersionId": 1303,
        "effectiveFrom": null,
        "effectiveTo": null,
        "indexStatus": "indexed",
        "submittedAt": null,
        "lastPublishedAt": "2026-11-20 10:00:00",
        "updatedAt": "2026-11-20 10:00:00",
        "author": "姜晚",
        "yn": 1
      }
    ],
    "pageNo": 1,
    "pageSize": 20,
    "total": 1
  }
}
```

**错误响应**

| HTTP | 错误码 | 默认提示 | 可重试 |
|------|--------|----------|--------|
| 401 | `CS_UNAUTHORIZED` | 未登录或登录已失效 | 否 |
| 403 | `CS_FORBIDDEN` | 没有权限执行该操作 | 否 |

#### 新建文章

`POST /api/v1/cs/admin/kb/articles`

创建知识库草稿。正文使用 Markdown；新建后状态为 `draft`。

- **Operation ID**：`create_article_api_v1_cs_admin_kb_articles_post`
- **标签**：admin
- **认证**：`Authorization: Bearer <admin JWT>`
- **权限**：admin / operator

**请求体** `application/json`

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `categoryId` | `integer` | 是 | 知识分类 ID。 |
| `title` | `string` | 是 | 文章标题。 |
| `summary` | `string (nullable)` | 否 | 文章摘要。 |
| `contentMd` | `string` | 否 | Markdown 正文。 |
| `tags` | `array<string>` | 否 | 文章标签数组。 |
| `effectiveFrom` | `string (nullable)` | 否 | 生效开始时间，`YYYY-MM-DD`。 |
| `effectiveTo` | `string (nullable)` | 否 | 生效结束时间，`YYYY-MM-DD`。 |

**请求示例**

```json
{
  "categoryId": 12,
  "title": "退款到账时效说明",
  "summary": "退款申请提交后的审批与到账时效。",
  "contentMd": "## 退款到账时效\n\n审批通过后，微信或支付宝一般 1–3 个工作日到账。",
  "tags": [
    "退款",
    "到账"
  ],
  "effectiveFrom": null,
  "effectiveTo": null
}
```

**成功响应** `200 OK` · `application/json`

```json
{
  "code": 0,
  "message": "ok",
  "data": {
    "id": 311
  }
}
```

**错误响应**

| HTTP | 错误码 | 默认提示 | 可重试 |
|------|--------|----------|--------|
| 401 | `CS_UNAUTHORIZED` | 未登录或登录已失效 | 否 |
| 403 | `CS_FORBIDDEN` | 没有权限执行该操作 | 否 |
| 422 | `CS_VALIDATION_ERROR` | 请求参数校验失败 | 否 |

#### 文章详情

`GET /api/v1/cs/admin/kb/articles/{article_id}`

返回文章编辑内容、线上版本 ID 和发布状态。

- **Operation ID**：`get_article_api_v1_cs_admin_kb_articles__article_id__get`
- **标签**：admin
- **认证**：`Authorization: Bearer <admin JWT>`
- **权限**：admin / operator

**路径 / 查询参数**

| 参数 | 位置 | 必填 | 说明 |
|------|------|------|------|
| `article_id` | Path | 是 | 知识库文章 ID。 |

**成功响应** `200 OK` · `application/json`

```json
{
  "code": 0,
  "message": "ok",
  "data": {
    "id": 311,
    "title": "退款到账时效说明",
    "summary": "退款规则说明",
    "categoryId": 12,
    "category": "退款与售后",
    "contentMd": "## 退款到账时效\n...",
    "tags": [
      "退款"
    ],
    "status": "draft",
    "editStatus": "draft",
    "scope": "platform",
    "currentVersionId": null,
    "effectiveFrom": null,
    "effectiveTo": null,
    "indexStatus": "pending",
    "submittedAt": null,
    "lastPublishedAt": null,
    "updatedAt": "2026-12-06 10:00:00",
    "author": "姜晚",
    "yn": 1
  }
}
```

**错误响应**

| HTTP | 错误码 | 默认提示 | 可重试 |
|------|--------|----------|--------|
| 401 | `CS_UNAUTHORIZED` | 未登录或登录已失效 | 否 |
| 403 | `CS_FORBIDDEN` | 没有权限执行该操作 | 否 |
| 422 | `CS_VALIDATION_ERROR` | 请求参数校验失败 | 否 |

#### 编辑文章

`PUT /api/v1/cs/admin/kb/articles/{article_id}`

更新文章草稿字段；只传需要修改的字段。

- **Operation ID**：`update_article_api_v1_cs_admin_kb_articles__article_id__put`
- **标签**：admin
- **认证**：`Authorization: Bearer <admin JWT>`
- **权限**：admin / operator

**路径 / 查询参数**

| 参数 | 位置 | 必填 | 说明 |
|------|------|------|------|
| `article_id` | Path | 是 | 知识库文章 ID。 |

**请求体** `application/json`

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `categoryId` | `integer (nullable)` | 否 | 知识分类 ID。 |
| `title` | `string (nullable)` | 否 | 文章标题。 |
| `summary` | `string (nullable)` | 否 | 文章摘要。 |
| `contentMd` | `string (nullable)` | 否 | Markdown 正文。 |
| `tags` | `array<string> (nullable)` | 否 | 文章标签数组。 |
| `effectiveFrom` | `string (nullable)` | 否 | 生效开始时间，`YYYY-MM-DD`。 |
| `effectiveTo` | `string (nullable)` | 否 | 生效结束时间，`YYYY-MM-DD`。 |

**请求示例**

```json
{
  "categoryId": 12,
  "title": "退款到账时效说明",
  "summary": "退款申请提交后的审批与到账时效。",
  "contentMd": "## 退款到账时效\n\n审批通过后，微信或支付宝一般 1–3 个工作日到账。",
  "tags": [
    "退款",
    "到账"
  ],
  "effectiveFrom": null,
  "effectiveTo": null
}
```

**成功响应** `200 OK` · `application/json`

```json
{
  "code": 0,
  "message": "ok",
  "data": {
    "id": 311,
    "title": "退款到账时效说明",
    "status": "published",
    "editStatus": "published",
    "currentVersionId": 1320,
    "indexStatus": "indexed",
    "updatedAt": "2026-12-06 10:05:00"
  }
}
```

**错误响应**

| HTTP | 错误码 | 默认提示 | 可重试 |
|------|--------|----------|--------|
| 401 | `CS_UNAUTHORIZED` | 未登录或登录已失效 | 否 |
| 403 | `CS_FORBIDDEN` | 没有权限执行该操作 | 否 |
| 422 | `CS_VALIDATION_ERROR` | 请求参数校验失败 | 否 |

#### 提交发布

`POST /api/v1/cs/admin/kb/articles/{article_id}/submit`

标记草稿已提交，等待管理员发布；不改变线上版本。

- **Operation ID**：`submit_article_api_v1_cs_admin_kb_articles__article_id__submit_post`
- **标签**：admin
- **认证**：`Authorization: Bearer <admin JWT>`
- **权限**：admin / operator

**路径 / 查询参数**

| 参数 | 位置 | 必填 | 说明 |
|------|------|------|------|
| `article_id` | Path | 是 | 知识库文章 ID。 |

**成功响应** `200 OK` · `application/json`

```json
{
  "code": 0,
  "message": "ok",
  "data": {
    "id": 311,
    "status": "submitted",
    "editStatus": "draft",
    "submittedAt": "2026-12-06 10:06:00"
  }
}
```

**错误响应**

| HTTP | 错误码 | 默认提示 | 可重试 |
|------|--------|----------|--------|
| 401 | `CS_UNAUTHORIZED` | 未登录或登录已失效 | 否 |
| 403 | `CS_FORBIDDEN` | 没有权限执行该操作 | 否 |
| 422 | `CS_VALIDATION_ERROR` | 请求参数校验失败 | 否 |

#### 发布文章

`POST /api/v1/cs/admin/kb/articles/{article_id}/publish`

为当前草稿生成新版本，切换 `current_version_id` 并标记索引成功。

- **Operation ID**：`publish_article_api_v1_cs_admin_kb_articles__article_id__publish_post`
- **标签**：admin
- **认证**：`Authorization: Bearer <admin JWT>`
- **权限**：admin

**路径 / 查询参数**

| 参数 | 位置 | 必填 | 说明 |
|------|------|------|------|
| `article_id` | Path | 是 | 知识库文章 ID。 |

**成功响应** `200 OK` · `application/json`

```json
{
  "code": 0,
  "message": "ok",
  "data": {
    "id": 311,
    "versionId": 1320,
    "versionNo": 2,
    "indexStatus": "indexed"
  }
}
```

**错误响应**

| HTTP | 错误码 | 默认提示 | 可重试 |
|------|--------|----------|--------|
| 401 | `CS_UNAUTHORIZED` | 未登录或登录已失效 | 否 |
| 403 | `CS_FORBIDDEN` | 没有权限执行该操作 | 否 |
| 422 | `CS_VALIDATION_ERROR` | 请求参数校验失败 | 否 |

**说明**

- 标题和正文不能为空；发布成功后切换线上版本并更新索引状态。
- 当前 MVP 的发布流程不自动切分正文，检索命中依赖已有的 chunk 数据。

#### 下架文章

`POST /api/v1/cs/admin/kb/articles/{article_id}/offline`

将文章置为 `offline`，线上版本立即停止参与检索。

- **Operation ID**：`offline_article_api_v1_cs_admin_kb_articles__article_id__offline_post`
- **标签**：admin
- **认证**：`Authorization: Bearer <admin JWT>`
- **权限**：admin

**路径 / 查询参数**

| 参数 | 位置 | 必填 | 说明 |
|------|------|------|------|
| `article_id` | Path | 是 | 知识库文章 ID。 |

**成功响应** `200 OK` · `application/json`

```json
{
  "code": 0,
  "message": "ok",
  "data": {
    "id": 311,
    "status": "offline"
  }
}
```

**错误响应**

| HTTP | 错误码 | 默认提示 | 可重试 |
|------|--------|----------|--------|
| 401 | `CS_UNAUTHORIZED` | 未登录或登录已失效 | 否 |
| 403 | `CS_FORBIDDEN` | 没有权限执行该操作 | 否 |
| 422 | `CS_VALIDATION_ERROR` | 请求参数校验失败 | 否 |

#### 文章版本列表

`GET /api/v1/cs/admin/kb/articles/{article_id}/versions`

按版本号倒序返回历史版本。

- **Operation ID**：`article_versions_api_v1_cs_admin_kb_articles__article_id__versions_get`
- **标签**：admin
- **认证**：`Authorization: Bearer <admin JWT>`
- **权限**：admin / operator

**路径 / 查询参数**

| 参数 | 位置 | 必填 | 说明 |
|------|------|------|------|
| `article_id` | Path | 是 | 知识库文章 ID。 |

**成功响应** `200 OK` · `application/json`

```json
{
  "code": 0,
  "message": "ok",
  "data": [
    {
      "id": 1320,
      "versionNo": 2,
      "title": "退款到账时效说明",
      "changeNote": "通过后台发布",
      "createdBy": 1,
      "createdAt": "2026-12-06 10:07:00"
    }
  ]
}
```

**错误响应**

| HTTP | 错误码 | 默认提示 | 可重试 |
|------|--------|----------|--------|
| 401 | `CS_UNAUTHORIZED` | 未登录或登录已失效 | 否 |
| 403 | `CS_FORBIDDEN` | 没有权限执行该操作 | 否 |
| 422 | `CS_VALIDATION_ERROR` | 请求参数校验失败 | 否 |

#### 回滚文章

`POST /api/v1/cs/admin/kb/articles/{article_id}/rollback`

把 `current_version_id` 切换到指定历史版本。

- **Operation ID**：`rollback_article_api_v1_cs_admin_kb_articles__article_id__rollback_post`
- **标签**：admin
- **认证**：`Authorization: Bearer <admin JWT>`
- **权限**：admin

**路径 / 查询参数**

| 参数 | 位置 | 必填 | 说明 |
|------|------|------|------|
| `article_id` | Path | 是 | 知识库文章 ID。 |

**请求体** `application/json`

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `versionId` | `integer` | 是 | 要回滚到的文章版本 ID；必须属于当前文章。 |

**请求示例**

```json
{
  "versionId": 1303
}
```

**成功响应** `200 OK` · `application/json`

```json
{
  "code": 0,
  "message": "ok",
  "data": {
    "id": 311,
    "currentVersionId": 1303
  }
}
```

**错误响应**

| HTTP | 错误码 | 默认提示 | 可重试 |
|------|--------|----------|--------|
| 401 | `CS_UNAUTHORIZED` | 未登录或登录已失效 | 否 |
| 403 | `CS_FORBIDDEN` | 没有权限执行该操作 | 否 |
| 422 | `CS_VALIDATION_ERROR` | 请求参数校验失败 | 否 |

#### 复制文章

`POST /api/v1/cs/admin/kb/articles/{article_id}/copy`

复制文章为新草稿，标题追加“（副本）”。

- **Operation ID**：`copy_article_api_v1_cs_admin_kb_articles__article_id__copy_post`
- **标签**：admin
- **认证**：`Authorization: Bearer <admin JWT>`
- **权限**：admin / operator

**路径 / 查询参数**

| 参数 | 位置 | 必填 | 说明 |
|------|------|------|------|
| `article_id` | Path | 是 | 知识库文章 ID。 |

**成功响应** `200 OK` · `application/json`

```json
{
  "code": 0,
  "message": "ok",
  "data": {
    "id": 312
  }
}
```

**错误响应**

| HTTP | 错误码 | 默认提示 | 可重试 |
|------|--------|----------|--------|
| 401 | `CS_UNAUTHORIZED` | 未登录或登录已失效 | 否 |
| 403 | `CS_FORBIDDEN` | 没有权限执行该操作 | 否 |
| 422 | `CS_VALIDATION_ERROR` | 请求参数校验失败 | 否 |

### FAQ 管理

#### FAQ 列表

`GET /api/v1/cs/admin/faqs`

分页查询 FAQ，支持状态和关键词过滤。

- **Operation ID**：`list_faqs_api_v1_cs_admin_faqs_get`
- **标签**：admin
- **认证**：`Authorization: Bearer <admin JWT>`
- **权限**：admin / operator

**路径 / 查询参数**

| 参数 | 位置 | 必填 | 说明 |
|------|------|------|------|
| `status` | Query | 否 | 状态过滤。 |
| `keyword` | Query | 否 | 关键词过滤。 |
| `pageNo` | Query | 否 | 页码，从 1 开始，默认 1。 |
| `pageSize` | Query | 否 | 每页条数，默认 20，最大 100（转人工列表最大 50）。 |

**成功响应** `200 OK` · `application/json`

```json
{
  "code": 0,
  "message": "ok",
  "data": {
    "list": [
      {
        "id": 802,
        "scope": "platform",
        "categoryId": 12,
        "question": "退款多久能到账？",
        "normalizedQuestion": "退款多久能到账",
        "answer": "审批通过后 1–3 个工作日到账。",
        "priority": 20,
        "status": "published",
        "effectiveFrom": null,
        "effectiveTo": null,
        "updatedAt": "2026-11-20 10:00:00",
        "variants": [
          "退款几天到账"
        ]
      }
    ],
    "pageNo": 1,
    "pageSize": 20,
    "total": 1
  }
}
```

**错误响应**

| HTTP | 错误码 | 默认提示 | 可重试 |
|------|--------|----------|--------|
| 401 | `CS_UNAUTHORIZED` | 未登录或登录已失效 | 否 |
| 403 | `CS_FORBIDDEN` | 没有权限执行该操作 | 否 |

#### 新建 FAQ

`POST /api/v1/cs/admin/faqs`

创建 FAQ 和相似问法；相似问法自动去重。

- **Operation ID**：`create_faq_api_v1_cs_admin_faqs_post`
- **标签**：admin
- **认证**：`Authorization: Bearer <admin JWT>`
- **权限**：admin / operator

**请求体** `application/json`

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `categoryId` | `integer` | 是 | 知识分类 ID。 |
| `question` | `string` | 是 | 标准问题。 |
| `answer` | `string` | 是 | 标准答案。 |
| `variants` | `array<string>` | 否 | 相似问法数组，保存时去重。 |
| `priority` | `integer` | 否 | 优先级，数值越大越靠前。 |
| `status` | `string` | 否 | 状态。FAQ 可选 `draft` / `published` / `offline`。 |
| `effectiveFrom` | `string (nullable)` | 否 | 生效开始时间，`YYYY-MM-DD`。 |
| `effectiveTo` | `string (nullable)` | 否 | 生效结束时间，`YYYY-MM-DD`。 |

**请求示例**

```json
{
  "categoryId": 12,
  "question": "退款多久能到账？",
  "answer": "审批通过后 1–3 个工作日到账，银行卡 3–7 个工作日。",
  "variants": [
    "退款几天到账",
    "退款什么时候到账"
  ],
  "priority": 10,
  "status": "draft",
  "effectiveFrom": null,
  "effectiveTo": null
}
```

**成功响应** `200 OK` · `application/json`

```json
{
  "code": 0,
  "message": "ok",
  "data": {
    "id": 811
  }
}
```

**错误响应**

| HTTP | 错误码 | 默认提示 | 可重试 |
|------|--------|----------|--------|
| 401 | `CS_UNAUTHORIZED` | 未登录或登录已失效 | 否 |
| 403 | `CS_FORBIDDEN` | 没有权限执行该操作 | 否 |
| 422 | `CS_VALIDATION_ERROR` | 请求参数校验失败 | 否 |
| 409 | `CS_KB_DUPLICATE` | 知识库或 FAQ 已存在 | 否 |

#### 导出 FAQ CSV

`GET /api/v1/cs/admin/faqs/export`

导出全部 FAQ 为 CSV 文件（UTF-8 BOM，列：question/answer/variants/category/status）。

- **Operation ID**：`export_faqs_api_v1_cs_admin_faqs_export_get`
- **标签**：admin
- **认证**：`Authorization: Bearer <admin JWT>`
- **权限**：admin / operator

**响应** `200 OK` · `text/csv; charset=utf-8`

```csv
question,answer,variants,category,status
退款多久能到账？,1–3 个工作日,退款几天到账,退款与售后,published
```

**错误响应**

| HTTP | 错误码 | 默认提示 | 可重试 |
|------|--------|----------|--------|
| 401 | `CS_UNAUTHORIZED` | 未登录或登录已失效 | 否 |
| 403 | `CS_FORBIDDEN` | 没有权限执行该操作 | 否 |

#### FAQ 详情

`GET /api/v1/cs/admin/faqs/{faq_id}`

返回 FAQ 内容及相似问法。

- **Operation ID**：`get_faq_api_v1_cs_admin_faqs__faq_id__get`
- **标签**：admin
- **认证**：`Authorization: Bearer <admin JWT>`
- **权限**：admin / operator

**路径 / 查询参数**

| 参数 | 位置 | 必填 | 说明 |
|------|------|------|------|
| `faq_id` | Path | 是 | FAQ ID。 |

**成功响应** `200 OK` · `application/json`

```json
{
  "code": 0,
  "message": "ok",
  "data": {
    "id": 811,
    "scope": "platform",
    "categoryId": 12,
    "question": "退款多久能到账？",
    "normalizedQuestion": "退款多久能到账",
    "answer": "审批通过后 1–3 个工作日到账。",
    "priority": 10,
    "status": "draft",
    "effectiveFrom": null,
    "effectiveTo": null,
    "updatedAt": "2026-12-06 10:00:00",
    "variants": [
      "退款几天到账"
    ]
  }
}
```

**错误响应**

| HTTP | 错误码 | 默认提示 | 可重试 |
|------|--------|----------|--------|
| 401 | `CS_UNAUTHORIZED` | 未登录或登录已失效 | 否 |
| 403 | `CS_FORBIDDEN` | 没有权限执行该操作 | 否 |
| 422 | `CS_VALIDATION_ERROR` | 请求参数校验失败 | 否 |

#### 编辑 FAQ

`PUT /api/v1/cs/admin/faqs/{faq_id}`

更新 FAQ 字段和相似问法；只传需要修改的字段。

- **Operation ID**：`update_faq_api_v1_cs_admin_faqs__faq_id__put`
- **标签**：admin
- **认证**：`Authorization: Bearer <admin JWT>`
- **权限**：admin / operator

**路径 / 查询参数**

| 参数 | 位置 | 必填 | 说明 |
|------|------|------|------|
| `faq_id` | Path | 是 | FAQ ID。 |

**请求体** `application/json`

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `categoryId` | `integer (nullable)` | 否 | 知识分类 ID。 |
| `question` | `string (nullable)` | 否 | 标准问题。 |
| `answer` | `string (nullable)` | 否 | 标准答案。 |
| `variants` | `array<string> (nullable)` | 否 | 相似问法数组，保存时去重。 |
| `priority` | `integer (nullable)` | 否 | 优先级，数值越大越靠前。 |
| `status` | `string (nullable)` | 否 | 状态。FAQ 可选 `draft` / `published` / `offline`。 |
| `effectiveFrom` | `string (nullable)` | 否 | 生效开始时间，`YYYY-MM-DD`。 |
| `effectiveTo` | `string (nullable)` | 否 | 生效结束时间，`YYYY-MM-DD`。 |

**请求示例**

```json
{
  "categoryId": 12,
  "question": "退款多久能到账？",
  "answer": "审批通过后 1–3 个工作日到账，银行卡 3–7 个工作日。",
  "variants": [
    "退款几天到账",
    "退款什么时候到账"
  ],
  "priority": 10,
  "status": "draft",
  "effectiveFrom": null,
  "effectiveTo": null
}
```

**成功响应** `200 OK` · `application/json`

```json
{
  "code": 0,
  "message": "ok",
  "data": {
    "id": 811
  }
}
```

**错误响应**

| HTTP | 错误码 | 默认提示 | 可重试 |
|------|--------|----------|--------|
| 401 | `CS_UNAUTHORIZED` | 未登录或登录已失效 | 否 |
| 403 | `CS_FORBIDDEN` | 没有权限执行该操作 | 否 |
| 422 | `CS_VALIDATION_ERROR` | 请求参数校验失败 | 否 |
| 409 | `CS_KB_DUPLICATE` | 知识库或 FAQ 已存在 | 否 |

#### 删除 FAQ

`DELETE /api/v1/cs/admin/faqs/{faq_id}`

逻辑删除 FAQ 及其相似问法。

- **Operation ID**：`delete_faq_api_v1_cs_admin_faqs__faq_id__delete`
- **标签**：admin
- **认证**：`Authorization: Bearer <admin JWT>`
- **权限**：admin / operator

**路径 / 查询参数**

| 参数 | 位置 | 必填 | 说明 |
|------|------|------|------|
| `faq_id` | Path | 是 | FAQ ID。 |

**成功响应** `200 OK` · `application/json`

```json
{
  "code": 0,
  "message": "ok",
  "data": {
    "id": 811,
    "deleted": true
  }
}
```

**错误响应**

| HTTP | 错误码 | 默认提示 | 可重试 |
|------|--------|----------|--------|
| 401 | `CS_UNAUTHORIZED` | 未登录或登录已失效 | 否 |
| 403 | `CS_FORBIDDEN` | 没有权限执行该操作 | 否 |
| 422 | `CS_VALIDATION_ERROR` | 请求参数校验失败 | 否 |

#### 发布 FAQ

`POST /api/v1/cs/admin/faqs/{faq_id}/publish`

将 FAQ 置为 `published`，立即可被检索。

- **Operation ID**：`publish_faq_api_v1_cs_admin_faqs__faq_id__publish_post`
- **标签**：admin
- **认证**：`Authorization: Bearer <admin JWT>`
- **权限**：admin

**路径 / 查询参数**

| 参数 | 位置 | 必填 | 说明 |
|------|------|------|------|
| `faq_id` | Path | 是 | FAQ ID。 |

**成功响应** `200 OK` · `application/json`

```json
{
  "code": 0,
  "message": "ok",
  "data": {
    "id": 811,
    "status": "published"
  }
}
```

**错误响应**

| HTTP | 错误码 | 默认提示 | 可重试 |
|------|--------|----------|--------|
| 401 | `CS_UNAUTHORIZED` | 未登录或登录已失效 | 否 |
| 403 | `CS_FORBIDDEN` | 没有权限执行该操作 | 否 |
| 422 | `CS_VALIDATION_ERROR` | 请求参数校验失败 | 否 |

#### 下架 FAQ

`POST /api/v1/cs/admin/faqs/{faq_id}/offline`

将 FAQ 置为 `offline`，立即停止参与检索。

- **Operation ID**：`offline_faq_api_v1_cs_admin_faqs__faq_id__offline_post`
- **标签**：admin
- **认证**：`Authorization: Bearer <admin JWT>`
- **权限**：admin

**路径 / 查询参数**

| 参数 | 位置 | 必填 | 说明 |
|------|------|------|------|
| `faq_id` | Path | 是 | FAQ ID。 |

**成功响应** `200 OK` · `application/json`

```json
{
  "code": 0,
  "message": "ok",
  "data": {
    "id": 811,
    "status": "offline"
  }
}
```

**错误响应**

| HTTP | 错误码 | 默认提示 | 可重试 |
|------|--------|----------|--------|
| 401 | `CS_UNAUTHORIZED` | 未登录或登录已失效 | 否 |
| 403 | `CS_FORBIDDEN` | 没有权限执行该操作 | 否 |
| 422 | `CS_VALIDATION_ERROR` | 请求参数校验失败 | 否 |

#### 导入 FAQ CSV

`POST /api/v1/cs/admin/faqs/import`

上传 CSV 批量创建 FAQ 草稿；逐行返回成功数和失败原因。

- **Operation ID**：`import_faqs_api_v1_cs_admin_faqs_import_post`
- **标签**：admin
- **认证**：`Authorization: Bearer <admin JWT>`
- **权限**：admin / operator

**请求体** `multipart/form-data`

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `file` | `string/binary` | 是 | CSV 文件，UTF-8 编码，列见上方说明。 |

```bash
curl -X POST "$BASE_URL/api/v1/cs/admin/faqs/import" \
  -H "Authorization: Bearer $ADMIN_TOKEN" \
  -F "file=@faqs.csv;type=text/csv"
```

**成功响应** `200 OK` · `application/json`

```json
{
  "code": 0,
  "message": "ok",
  "data": {
    "success": 1,
    "failed": [
      {
        "row": 3,
        "reason": "分类不存在：未知分类"
      }
    ]
  }
}
```

**错误响应**

| HTTP | 错误码 | 默认提示 | 可重试 |
|------|--------|----------|--------|
| 401 | `CS_UNAUTHORIZED` | 未登录或登录已失效 | 否 |
| 403 | `CS_FORBIDDEN` | 没有权限执行该操作 | 否 |
| 422 | `CS_VALIDATION_ERROR` | 请求参数校验失败 | 否 |

**说明**

- CSV 必需列：`question`、`answer`、`category`；可选 `variants`、`status`。
- 分类按名称匹配，不存在时该行失败；不会静默丢弃。

### 检索工具

#### 执行检索测试

`POST /api/v1/cs/admin/retrieval/test`

输入问题，返回 Top N FAQ/知识库命中及分数；MVP 为 FTS/LIKE 检索，`degraded=true`。

- **Operation ID**：`retrieval_test_api_v1_cs_admin_retrieval_test_post`
- **标签**：admin
- **认证**：`Authorization: Bearer <admin JWT>`
- **权限**：admin / operator / auditor

**请求体** `application/json`

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `query` | `string` | 是 | 检索问题，不能为空。 |
| `topK` | `integer` | 否 | 返回条数，默认 5。 |
| `status` | `string` | 否 | 可选状态过滤，透传到检索结果。 |

**请求示例**

```json
{
  "query": "退款多久能到账",
  "topK": 3
}
```

**成功响应** `200 OK` · `application/json`

```json
{
  "code": 0,
  "message": "ok",
  "data": {
    "query": "退款多久能到账",
    "degraded": true,
    "statusFilter": null,
    "hits": [
      {
        "sourceType": "faq",
        "sourceId": "802",
        "title": "退款多久能到账？",
        "snippet": "审批通过后 1–3 个工作日到账。",
        "score": 0.87,
        "metadata": {
          "categoryId": 12
        }
      }
    ]
  }
}
```

**错误响应**

| HTTP | 错误码 | 默认提示 | 可重试 |
|------|--------|----------|--------|
| 401 | `CS_UNAUTHORIZED` | 未登录或登录已失效 | 否 |
| 403 | `CS_FORBIDDEN` | 没有权限执行该操作 | 否 |
| 422 | `CS_VALIDATION_ERROR` | 请求参数校验失败 | 否 |

### 任务流程

#### 流程列表

`GET /api/v1/cs/admin/flows`

返回全部任务流程及当前版本定义。

- **Operation ID**：`list_flows_api_v1_cs_admin_flows_get`
- **标签**：admin
- **认证**：`Authorization: Bearer <admin JWT>`
- **权限**：admin / operator

**成功响应** `200 OK` · `application/json`

```json
{
  "code": 0,
  "message": "ok",
  "data": [
    {
      "id": 1,
      "flowCode": "refund_request",
      "flowName": "退款申请",
      "status": "published",
      "version": "v4",
      "intents": [
        "refund_request"
      ],
      "writeOperation": true,
      "updatedAt": "2026-11-20 10:00:00",
      "definition": {
        "flowCode": "refund_request",
        "flowName": "退款申请",
        "slots": [
          {
            "code": "orderNo",
            "required": true,
            "prompt": "请提供需要退款的订单号"
          }
        ]
      }
    }
  ]
}
```

**错误响应**

| HTTP | 错误码 | 默认提示 | 可重试 |
|------|--------|----------|--------|
| 401 | `CS_UNAUTHORIZED` | 未登录或登录已失效 | 否 |
| 403 | `CS_FORBIDDEN` | 没有权限执行该操作 | 否 |

#### 新建流程草稿

`POST /api/v1/cs/admin/flows`

创建流程定义和 v1 草稿版本；流程编码唯一。

- **Operation ID**：`create_flow_api_v1_cs_admin_flows_post`
- **标签**：admin
- **认证**：`Authorization: Bearer <admin JWT>`
- **权限**：admin / operator

**请求体** `application/json`

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `flowCode` | `string` | 是 | 流程编码，全局唯一。 |
| `flowName` | `string` | 是 | 流程名称。 |
| `intents` | `array<string>` | 否 | 流程绑定的意图编码数组。 |
| `definition` | `object (nullable)` | 否 | 流程定义 JSON：`flowCode`、`flowName`、`intents`、`slots`、`steps`、`confirmPolicy`、`handoffPolicy`。 |
| `writeOperation` | `boolean` | 否 | 流程是否包含业务写操作；为 `true` 时发布要求配置确认策略。 |

**请求示例**

```json
{
  "flowCode": "demo_flow",
  "flowName": "演示流程",
  "intents": [
    "chitchat"
  ],
  "definition": {
    "flowCode": "demo_flow",
    "flowName": "演示流程",
    "intents": [
      "chitchat"
    ],
    "slots": [],
    "steps": [
      {
        "type": "respond",
        "template": "你好，这里是演示流程。"
      }
    ],
    "confirmPolicy": "none",
    "handoffPolicy": {
      "onFailure": "offer_ticket"
    }
  },
  "writeOperation": false
}
```

**成功响应** `200 OK` · `application/json`

```json
{
  "code": 0,
  "message": "ok",
  "data": {
    "id": 7
  }
}
```

**错误响应**

| HTTP | 错误码 | 默认提示 | 可重试 |
|------|--------|----------|--------|
| 401 | `CS_UNAUTHORIZED` | 未登录或登录已失效 | 否 |
| 403 | `CS_FORBIDDEN` | 没有权限执行该操作 | 否 |
| 409 | `CS_KB_DUPLICATE` | 知识库或 FAQ 已存在 | 否 |
| 422 | `CS_VALIDATION_ERROR` | 请求参数校验失败 | 否 |

#### 流程详情

`GET /api/v1/cs/admin/flows/{flow_id}`

返回流程元数据和最新版本定义。

- **Operation ID**：`get_flow_api_v1_cs_admin_flows__flow_id__get`
- **标签**：admin
- **认证**：`Authorization: Bearer <admin JWT>`
- **权限**：admin / operator

**路径 / 查询参数**

| 参数 | 位置 | 必填 | 说明 |
|------|------|------|------|
| `flow_id` | Path | 是 | 任务流程 ID。 |

**成功响应** `200 OK` · `application/json`

```json
{
  "code": 0,
  "message": "ok",
  "data": {
    "id": 7,
    "flowCode": "demo_flow",
    "flowName": "演示流程",
    "status": "draft",
    "writeOperation": false,
    "currentVersionId": 15,
    "versionNo": 1,
    "definition": {
      "flowCode": "demo_flow",
      "flowName": "演示流程",
      "intents": [
        "chitchat"
      ],
      "slots": [],
      "steps": []
    }
  }
}
```

**错误响应**

| HTTP | 错误码 | 默认提示 | 可重试 |
|------|--------|----------|--------|
| 401 | `CS_UNAUTHORIZED` | 未登录或登录已失效 | 否 |
| 403 | `CS_FORBIDDEN` | 没有权限执行该操作 | 否 |
| 422 | `CS_VALIDATION_ERROR` | 请求参数校验失败 | 否 |

#### 编辑流程

`PUT /api/v1/cs/admin/flows/{flow_id}`

创建新的流程版本草稿；不影响已在执行中的任务。

- **Operation ID**：`update_flow_api_v1_cs_admin_flows__flow_id__put`
- **标签**：admin
- **认证**：`Authorization: Bearer <admin JWT>`
- **权限**：admin / operator

**路径 / 查询参数**

| 参数 | 位置 | 必填 | 说明 |
|------|------|------|------|
| `flow_id` | Path | 是 | 任务流程 ID。 |

**请求体** `application/json`

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `flowName` | `string (nullable)` | 否 | 流程名称。 |
| `intents` | `array<string> (nullable)` | 否 | 流程绑定的意图编码数组。 |
| `definition` | `object (nullable)` | 否 | 流程定义 JSON：`flowCode`、`flowName`、`intents`、`slots`、`steps`、`confirmPolicy`、`handoffPolicy`。 |
| `writeOperation` | `boolean (nullable)` | 否 | 流程是否包含业务写操作；为 `true` 时发布要求配置确认策略。 |

**请求示例**

```json
{
  "flowName": "演示流程",
  "intents": [
    "chitchat"
  ],
  "definition": {
    "flowCode": "demo_flow",
    "flowName": "演示流程",
    "intents": [
      "chitchat"
    ],
    "slots": [],
    "steps": [
      {
        "type": "respond",
        "template": "你好，这里是演示流程。"
      }
    ],
    "confirmPolicy": "none",
    "handoffPolicy": {
      "onFailure": "offer_ticket"
    }
  },
  "writeOperation": false
}
```

**成功响应** `200 OK` · `application/json`

```json
{
  "code": 0,
  "message": "ok",
  "data": {
    "id": 7,
    "versionNo": 2,
    "definition": {
      "flowCode": "demo_flow",
      "flowName": "演示流程 v2",
      "intents": [
        "chitchat"
      ],
      "slots": [],
      "steps": []
    }
  }
}
```

**错误响应**

| HTTP | 错误码 | 默认提示 | 可重试 |
|------|--------|----------|--------|
| 401 | `CS_UNAUTHORIZED` | 未登录或登录已失效 | 否 |
| 403 | `CS_FORBIDDEN` | 没有权限执行该操作 | 否 |
| 422 | `CS_VALIDATION_ERROR` | 请求参数校验失败 | 否 |

#### 发布流程

`POST /api/v1/cs/admin/flows/{flow_id}/publish`

发布最新版本；校验 flowCode/flowName 和必填槽位话术。

- **Operation ID**：`publish_flow_api_v1_cs_admin_flows__flow_id__publish_post`
- **标签**：admin
- **认证**：`Authorization: Bearer <admin JWT>`
- **权限**：admin

**路径 / 查询参数**

| 参数 | 位置 | 必填 | 说明 |
|------|------|------|------|
| `flow_id` | Path | 是 | 任务流程 ID。 |

**成功响应** `200 OK` · `application/json`

```json
{
  "code": 0,
  "message": "ok",
  "data": {
    "id": 7,
    "versionId": 16,
    "versionNo": 2,
    "status": "published"
  }
}
```

**错误响应**

| HTTP | 错误码 | 默认提示 | 可重试 |
|------|--------|----------|--------|
| 401 | `CS_UNAUTHORIZED` | 未登录或登录已失效 | 否 |
| 403 | `CS_FORBIDDEN` | 没有权限执行该操作 | 否 |
| 400 | `CS_FLOW_INVALID` | 流程定义校验失败 | 否 |
| 422 | `CS_VALIDATION_ERROR` | 请求参数校验失败 | 否 |

#### 回滚流程

`POST /api/v1/cs/admin/flows/{flow_id}/rollback`

把流程当前版本切换为指定历史版本。

- **Operation ID**：`rollback_flow_api_v1_cs_admin_flows__flow_id__rollback_post`
- **标签**：admin
- **认证**：`Authorization: Bearer <admin JWT>`
- **权限**：admin

**路径 / 查询参数**

| 参数 | 位置 | 必填 | 说明 |
|------|------|------|------|
| `flow_id` | Path | 是 | 任务流程 ID。 |

**请求体** `application/json`

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `versionId` | `integer` | 是 | 要回滚到的流程版本 ID；必须属于当前流程。 |

**请求示例**

```json
{
  "versionId": 1004
}
```

**成功响应** `200 OK` · `application/json`

```json
{
  "code": 0,
  "message": "ok",
  "data": {
    "id": 1,
    "currentVersionId": 1004,
    "versionNo": 4
  }
}
```

**错误响应**

| HTTP | 错误码 | 默认提示 | 可重试 |
|------|--------|----------|--------|
| 401 | `CS_UNAUTHORIZED` | 未登录或登录已失效 | 否 |
| 403 | `CS_FORBIDDEN` | 没有权限执行该操作 | 否 |
| 400 | `CS_FLOW_INVALID` | 流程定义校验失败 | 否 |
| 422 | `CS_VALIDATION_ERROR` | 请求参数校验失败 | 否 |

#### 测试流程

`POST /api/v1/cs/admin/flows/{flow_id}/test`

以测试模式走一遍流程步骤，不调用真实业务写接口。

- **Operation ID**：`test_flow_api_v1_cs_admin_flows__flow_id__test_post`
- **标签**：admin
- **认证**：`Authorization: Bearer <admin JWT>`
- **权限**：admin / operator

**路径 / 查询参数**

| 参数 | 位置 | 必填 | 说明 |
|------|------|------|------|
| `flow_id` | Path | 是 | 任务流程 ID。 |

**请求体** `application/json`

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `input` | `string` | 否 | 流程测试输入文本。 |

**请求示例**

```json
{
  "input": "我要退款"
}
```

**成功响应** `200 OK` · `application/json`

```json
{
  "code": 0,
  "message": "ok",
  "data": {
    "flowCode": "refund_request",
    "input": "我要退款",
    "mode": "test",
    "steps": [
      {
        "name": "测试模式",
        "detail": "不调用真实写接口",
        "status": "ok",
        "ms": 0
      },
      {
        "name": "创建退款申请",
        "detail": "refund.create",
        "status": "mock",
        "ms": 0
      }
    ],
    "wroteBusiness": false
  }
}
```

**错误响应**

| HTTP | 错误码 | 默认提示 | 可重试 |
|------|--------|----------|--------|
| 401 | `CS_UNAUTHORIZED` | 未登录或登录已失效 | 否 |
| 403 | `CS_FORBIDDEN` | 没有权限执行该操作 | 否 |
| 422 | `CS_VALIDATION_ERROR` | 请求参数校验失败 | 否 |

### 模型配置

#### 模型配置列表

`GET /api/v1/cs/admin/model-configs`

返回聊天/embedding/rerank 配置；API Key 只返回掩码。

- **Operation ID**：`list_model_configs_api_v1_cs_admin_model_configs_get`
- **标签**：admin
- **认证**：`Authorization: Bearer <admin JWT>`
- **权限**：admin

**成功响应** `200 OK` · `application/json`

```json
{
  "code": 0,
  "message": "ok",
  "data": [
    {
      "configKey": "llm.chat.default",
      "configType": "chat",
      "provider": "Anthropic",
      "baseUrl": "https://api.anthropic.com",
      "modelName": "claude-sonnet-5-5",
      "apiKeyMasked": "••••••••1234",
      "params": {
        "temperature": 0.2
      },
      "timeoutMs": 15000,
      "status": "active",
      "lastTestStatus": "success",
      "lastTestLatencyMs": 320
    }
  ]
}
```

**错误响应**

| HTTP | 错误码 | 默认提示 | 可重试 |
|------|--------|----------|--------|
| 401 | `CS_UNAUTHORIZED` | 未登录或登录已失效 | 否 |
| 403 | `CS_FORBIDDEN` | 没有权限执行该操作 | 否 |

#### 更新模型配置

`PUT /api/v1/cs/admin/model-configs`

更新供应方、模型名、参数、超时、状态和密钥；密钥使用 Fernet 加密存储。

- **Operation ID**：`update_model_config_api_v1_cs_admin_model_configs_put`
- **标签**：admin
- **认证**：`Authorization: Bearer <admin JWT>`
- **权限**：admin

**请求体** `application/json`

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `configKey` | `string` | 是 | 模型配置键，必须已存在。 |
| `provider` | `string` | 否 | 供应商标识。 |
| `baseUrl` | `string` | 否 | Base URL。 |
| `modelName` | `string` | 否 | 模型名称。 |
| `apiKey` | `string` | 否 | API Key；仅写入，响应只返回掩码。 |
| `params` | `object` | 否 | 调用参数。 |
| `timeoutMs` | `integer` | 否 | 超时毫秒数。 |
| `status` | `string` | 否 | `active` / `disabled`。 |

**请求示例**

```json
{
  "configKey": "llm.chat.default",
  "modelName": "claude-sonnet-5-5",
  "apiKey": "sk-demo-1234",
  "timeoutMs": 15000,
  "params": {
    "temperature": 0.2
  }
}
```

**成功响应** `200 OK` · `application/json`

```json
{
  "code": 0,
  "message": "ok",
  "data": {
    "configKey": "llm.chat.default"
  }
}
```

**错误响应**

| HTTP | 错误码 | 默认提示 | 可重试 |
|------|--------|----------|--------|
| 401 | `CS_UNAUTHORIZED` | 未登录或登录已失效 | 否 |
| 403 | `CS_FORBIDDEN` | 没有权限执行该操作 | 否 |
| 422 | `CS_VALIDATION_ERROR` | 请求参数校验失败 | 否 |

#### 模型连通性测试

`POST /api/v1/cs/admin/model-configs/test`

对指定模型配置发起最小连通性检查；mock 模式返回 connected=true。

- **Operation ID**：`test_model_config_api_v1_cs_admin_model_configs_test_post`
- **标签**：admin
- **认证**：`Authorization: Bearer <admin JWT>`
- **权限**：admin

**请求体** `application/json`

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `configKey` | `string` | 否 | 模型配置键，默认 `llm.chat.default`。 |

**请求示例**

```json
{
  "configKey": "llm.chat.default"
}
```

**成功响应** `200 OK` · `application/json`

```json
{
  "code": 0,
  "message": "ok",
  "data": {
    "configKey": "llm.chat.default",
    "connected": true,
    "model": "claude-sonnet-5-5"
  }
}
```

**错误响应**

| HTTP | 错误码 | 默认提示 | 可重试 |
|------|--------|----------|--------|
| 401 | `CS_UNAUTHORIZED` | 未登录或登录已失效 | 否 |
| 403 | `CS_FORBIDDEN` | 没有权限执行该操作 | 否 |
| 422 | `CS_VALIDATION_ERROR` | 请求参数校验失败 | 否 |

### 运营数据

#### 指标概览

`GET /api/v1/cs/admin/metrics/overview`

返回会话、消息、自动解决率、任务完成率、转人工率、延迟、CSAT、意图分布和趋势。

- **Operation ID**：`metrics_overview_api_v1_cs_admin_metrics_overview_get`
- **标签**：admin
- **认证**：`Authorization: Bearer <admin JWT>`
- **权限**：admin / operator / auditor

**路径 / 查询参数**

| 参数 | 位置 | 必填 | 说明 |
|------|------|------|------|
| `days` | Query | 否 | 统计最近天数，1–90，默认 7。 |

**成功响应** `200 OK` · `application/json`

```json
{
  "code": 0,
  "message": "ok",
  "data": {
    "range": {
      "days": 7,
      "start": "2026-11-30",
      "end": "2026-12-06"
    },
    "sessions": 1280,
    "messages": 8421,
    "activeUsers": 936,
    "containment": 0.744,
    "taskCompletion": 0.861,
    "handoffRate": 0.118,
    "firstTokenP95": 820,
    "e2eP95": 3100,
    "csat": 4.6,
    "faqHitRate": 0.83,
    "trend": [
      {
        "date": "12-06",
        "sessions": 212
      }
    ],
    "intentDistribution": [
      {
        "name": "course_consult",
        "count": 512
      }
    ],
    "taskCompletionByType": [
      {
        "name": "refund_request",
        "pct": 76.4,
        "count": 148
      }
    ],
    "handoffReasons": [
      {
        "name": "用户主动要求人工",
        "count": 65
      }
    ],
    "recentHandoffs": [
      {
        "handoffNo": "HO-20261206-A1B2",
        "sessionId": 100001,
        "reason": "需要人工协助",
        "ticketNo": "TK202612060001",
        "status": "created",
        "createdAt": "2026-12-06 10:30:00"
      }
    ]
  }
}
```

**错误响应**

| HTTP | 错误码 | 默认提示 | 可重试 |
|------|--------|----------|--------|
| 401 | `CS_UNAUTHORIZED` | 未登录或登录已失效 | 否 |
| 403 | `CS_FORBIDDEN` | 没有权限执行该操作 | 否 |

#### 会话列表（脱敏）

`GET /api/v1/cs/admin/sessions`

分页查询全部会话，用户 ID 脱敏展示，支持状态、转人工状态和关键词过滤。

- **Operation ID**：`admin_sessions_api_v1_cs_admin_sessions_get`
- **标签**：admin
- **认证**：`Authorization: Bearer <admin JWT>`
- **权限**：admin / operator / auditor

**路径 / 查询参数**

| 参数 | 位置 | 必填 | 说明 |
|------|------|------|------|
| `status` | Query | 否 | 状态过滤。 |
| `handoff` | Query | 否 | 转人工状态过滤：`none` / `pending` / `created` / `failed` / `no_ticket`。 |
| `keyword` | Query | 否 | 关键词过滤。 |
| `pageNo` | Query | 否 | 页码，从 1 开始，默认 1。 |
| `pageSize` | Query | 否 | 每页条数，默认 20，最大 100（转人工列表最大 50）。 |

**成功响应** `200 OK` · `application/json`

```json
{
  "code": 0,
  "message": "ok",
  "data": {
    "list": [
      {
        "sessionId": 100001,
        "sessionNo": "CS202612060001",
        "userId": 1001,
        "user": "u001**",
        "channel": "web_demo",
        "status": "active",
        "handoffStatus": "none",
        "intent": "order_query",
        "messageCount": 4,
        "createdAt": "2026-12-06 10:18:00",
        "lastMessageAt": "2026-12-06 10:20:00"
      }
    ],
    "pageNo": 1,
    "pageSize": 20,
    "total": 1
  }
}
```

**错误响应**

| HTTP | 错误码 | 默认提示 | 可重试 |
|------|--------|----------|--------|
| 401 | `CS_UNAUTHORIZED` | 未登录或登录已失效 | 否 |
| 403 | `CS_FORBIDDEN` | 没有权限执行该操作 | 否 |

#### 会话轨迹

`GET /api/v1/cs/admin/sessions/{session_id}/traces`

返回脱敏消息、意图轨迹、任务和业务 API 调用日志，用于按会话排障。

- **Operation ID**：`session_traces_api_v1_cs_admin_sessions__session_id__traces_get`
- **标签**：admin
- **认证**：`Authorization: Bearer <admin JWT>`
- **权限**：admin / operator / auditor

**路径 / 查询参数**

| 参数 | 位置 | 必填 | 说明 |
|------|------|------|------|
| `session_id` | Path | 是 | 会话 ID。 |

**成功响应** `200 OK` · `application/json`

```json
{
  "code": 0,
  "message": "ok",
  "data": {
    "session": {
      "sessionId": 100001,
      "sessionNo": "CS202612060001",
      "userId": 1001,
      "status": "active",
      "handoffStatus": "none"
    },
    "messages": [
      {
        "id": 500003,
        "role": "assistant",
        "content": "查到订单 **ORD202601010001**...",
        "intent": "order_query",
        "confidence": 0.94,
        "traceId": "tr_9a1b2c3d4e5f6071",
        "createdAt": "2026-12-06 10:19:00"
      }
    ],
    "intents": [
      {
        "id": 1,
        "rawText": "帮我查一下订单 ORD202601010001",
        "chosen": "order_query",
        "confidence": 0.94,
        "route": "task",
        "latencyMs": 12
      }
    ],
    "tasks": [
      {
        "id": 600001,
        "type": "order_query",
        "status": "completed",
        "slots": {
          "orderNo": "ORD202601010001"
        },
        "createdAt": "2026-12-06 10:19:00"
      }
    ],
    "apiCalls": [
      {
        "method": "GET",
        "path": "/api/v1/orders",
        "statusCode": 200,
        "latencyMs": 35,
        "errorCode": null
      }
    ]
  }
}
```

**错误响应**

| HTTP | 错误码 | 默认提示 | 可重试 |
|------|--------|----------|--------|
| 401 | `CS_UNAUTHORIZED` | 未登录或登录已失效 | 否 |
| 403 | `CS_FORBIDDEN` | 没有权限执行该操作 | 否 |
| 404 | `CS_SESSION_NOT_FOUND` | 会话不存在或已失效 | 否 |

#### 合规删除会话

`DELETE /api/v1/cs/admin/sessions/{session_id}`

逻辑删除会话、消息和任务，保留审计日志。

- **Operation ID**：`delete_session_api_v1_cs_admin_sessions__session_id__delete`
- **标签**：admin
- **认证**：`Authorization: Bearer <admin JWT>`
- **权限**：admin

**路径 / 查询参数**

| 参数 | 位置 | 必填 | 说明 |
|------|------|------|------|
| `session_id` | Path | 是 | 会话 ID。 |

**成功响应** `200 OK` · `application/json`

```json
{
  "code": 0,
  "message": "ok",
  "data": {
    "sessionId": 100001,
    "deleted": true
  }
}
```

**错误响应**

| HTTP | 错误码 | 默认提示 | 可重试 |
|------|--------|----------|--------|
| 401 | `CS_UNAUTHORIZED` | 未登录或登录已失效 | 否 |
| 403 | `CS_FORBIDDEN` | 没有权限执行该操作 | 否 |
| 404 | `CS_SESSION_NOT_FOUND` | 会话不存在或已失效 | 否 |

#### 转人工记录

`GET /api/v1/cs/admin/handoffs`

分页查询转人工记录，支持状态过滤。

- **Operation ID**：`list_handoffs_api_v1_cs_admin_handoffs_get`
- **标签**：admin
- **认证**：`Authorization: Bearer <admin JWT>`
- **权限**：admin / operator / auditor

**路径 / 查询参数**

| 参数 | 位置 | 必填 | 说明 |
|------|------|------|------|
| `status` | Query | 否 | 状态过滤。 |
| `pageNo` | Query | 否 | 页码，从 1 开始，默认 1。 |
| `pageSize` | Query | 否 | 每页条数，默认 20，最大 100（转人工列表最大 50）。 |

**成功响应** `200 OK` · `application/json`

```json
{
  "code": 0,
  "message": "ok",
  "data": [
    {
      "handoffNo": "HO-20261206-A1B2",
      "sessionId": 100001,
      "reason": "需要人工协助",
      "ticketNo": "TK202612060001",
      "status": "created",
      "summary": "用户要求人工协助。原因：需要人工协助",
      "createdAt": "2026-12-06 10:30:00"
    }
  ]
}
```

**错误响应**

| HTTP | 错误码 | 默认提示 | 可重试 |
|------|--------|----------|--------|
| 401 | `CS_UNAUTHORIZED` | 未登录或登录已失效 | 否 |
| 403 | `CS_FORBIDDEN` | 没有权限执行该操作 | 否 |

#### 审计日志

`GET /api/v1/cs/admin/audit-logs`

分页查询后台审计日志，只读；支持成功/失败结果过滤。

- **Operation ID**：`list_audit_api_v1_cs_admin_audit_logs_get`
- **标签**：admin
- **认证**：`Authorization: Bearer <admin JWT>`
- **权限**：admin / auditor

**路径 / 查询参数**

| 参数 | 位置 | 必填 | 说明 |
|------|------|------|------|
| `result` | Query | 否 | 审计结果过滤：`success` / `denied` / `partial`。 |
| `pageNo` | Query | 否 | 页码，从 1 开始，默认 1。 |
| `pageSize` | Query | 否 | 每页条数，默认 20，最大 100（转人工列表最大 50）。 |

**成功响应** `200 OK` · `application/json`

```json
{
  "code": 0,
  "message": "ok",
  "data": {
    "list": [
      {
        "auditNo": "A-20261206-1A2B",
        "adminUserId": 1,
        "action": "发布 FAQ",
        "targetType": "faq",
        "targetId": "811",
        "before": {
          "status": "draft"
        },
        "after": {
          "status": "published"
        },
        "result": "success",
        "errorMessage": null,
        "ip": "127.0.0.1",
        "createdAt": "2026-12-06 10:10:00"
      }
    ],
    "pageNo": 1,
    "pageSize": 20,
    "total": 1
  }
}
```

**错误响应**

| HTTP | 错误码 | 默认提示 | 可重试 |
|------|--------|----------|--------|
| 401 | `CS_UNAUTHORIZED` | 未登录或登录已失效 | 否 |
| 403 | `CS_FORBIDDEN` | 没有权限执行该操作 | 否 |

### 后台账号

#### 后台账号列表

`GET /api/v1/cs/admin/users`

返回全部后台账号（不含密码哈希）。

- **Operation ID**：`list_admin_users_api_v1_cs_admin_users_get`
- **标签**：admin
- **认证**：`Authorization: Bearer <admin JWT>`
- **权限**：admin

**成功响应** `200 OK` · `application/json`

```json
{
  "code": 0,
  "message": "ok",
  "data": [
    {
      "id": 1,
      "username": "jiangwan",
      "displayName": "姜晚",
      "role": "admin",
      "status": "active",
      "eduStaffId": null,
      "lastLoginAt": "2026-12-06 10:00:00"
    }
  ]
}
```

**错误响应**

| HTTP | 错误码 | 默认提示 | 可重试 |
|------|--------|----------|--------|
| 401 | `CS_UNAUTHORIZED` | 未登录或登录已失效 | 否 |
| 403 | `CS_FORBIDDEN` | 没有权限执行该操作 | 否 |

#### 创建后台账号

`POST /api/v1/cs/admin/users`

创建 admin/operator/auditor 账号；用户名唯一。

- **Operation ID**：`create_admin_user_api_v1_cs_admin_users_post`
- **标签**：admin
- **认证**：`Authorization: Bearer <admin JWT>`
- **权限**：admin

**请求体** `application/json`

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `username` | `string` | 是 | 后台用户名。 |
| `displayName` | `string` | 是 | 后台账号显示名。 |
| `role` | `string` | 否 | 后台角色：`admin` / `operator` / `auditor`。 |
| `password` | `string` | 否 | 后台密码。 |
| `eduStaffId` | `integer (nullable)` | 否 | 可选，绑定 edu-data 职员 ID，用于 `X-Operator-User-Id` 审计。 |

**请求示例**

```json
{
  "username": "jiangwan",
  "displayName": "测试运营",
  "role": "operator",
  "password": "demo2026",
  "eduStaffId": 90001
}
```

**成功响应** `200 OK` · `application/json`

```json
{
  "code": 0,
  "message": "ok",
  "data": {
    "id": 6
  }
}
```

**错误响应**

| HTTP | 错误码 | 默认提示 | 可重试 |
|------|--------|----------|--------|
| 401 | `CS_UNAUTHORIZED` | 未登录或登录已失效 | 否 |
| 403 | `CS_FORBIDDEN` | 没有权限执行该操作 | 否 |
| 409 | `CS_KB_DUPLICATE` | 知识库或 FAQ 已存在 | 否 |
| 422 | `CS_VALIDATION_ERROR` | 请求参数校验失败 | 否 |

#### 编辑后台账号

`PUT /api/v1/cs/admin/users/{user_id}`

更新显示名、角色、状态、职员绑定或密码。

- **Operation ID**：`update_admin_user_api_v1_cs_admin_users__user_id__put`
- **标签**：admin
- **认证**：`Authorization: Bearer <admin JWT>`
- **权限**：admin

**路径 / 查询参数**

| 参数 | 位置 | 必填 | 说明 |
|------|------|------|------|
| `user_id` | Path | 是 | 后台账号 ID。 |

**请求体** `application/json`

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `displayName` | `string (nullable)` | 否 | 后台账号显示名。 |
| `role` | `string (nullable)` | 否 | 后台角色：`admin` / `operator` / `auditor`。 |
| `password` | `string (nullable)` | 否 | 后台密码。 |
| `status` | `string (nullable)` | 否 | 账号状态：`active` / `disabled`。 |
| `eduStaffId` | `integer (nullable)` | 否 | 可选，绑定 edu-data 职员 ID，用于 `X-Operator-User-Id` 审计。 |

**请求示例**

```json
{
  "displayName": "测试运营改名",
  "role": "operator",
  "status": "disabled",
  "password": "new-password-2026"
}
```

**成功响应** `200 OK` · `application/json`

```json
{
  "code": 0,
  "message": "ok",
  "data": {
    "id": 6
  }
}
```

**错误响应**

| HTTP | 错误码 | 默认提示 | 可重试 |
|------|--------|----------|--------|
| 401 | `CS_UNAUTHORIZED` | 未登录或登录已失效 | 否 |
| 403 | `CS_FORBIDDEN` | 没有权限执行该操作 | 否 |
| 422 | `CS_VALIDATION_ERROR` | 请求参数校验失败 | 否 |


## 6. SSE 协议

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



## 7. 数据模型

以下为响应中复用到的数据结构。请求体模型在各接口下自动列出；所有成功响应都包在 `ApiEnvelope<T>` 中。

### 7.1 通用包装

#### `ApiEnvelope<T>`

| 字段 | 类型 | 说明 |
|------|------|------|
| `code` | `integer` | `0` 表示成功；非 0 时为业务错误码字符串。 |
| `message` | `string` | 成功为 `ok`，失败为可读错误信息。 |
| `data` | `T \| null` | 业务数据；错误时为 `null` 或错误详情。 |
| `traceId` | `string` | 错误响应或需要排障时返回的链路 ID。 |

#### `Page<T>`

| 字段 | 类型 | 说明 |
|------|------|------|
| `list` | `array<T>` | 当前页数据。 |
| `pageNo` | `integer` | 页码，从 1 开始。 |
| `pageSize` | `integer` | 每页条数。 |
| `total` | `integer` | 总条数。 |

### 7.2 SessionSummary

| 字段 | 类型 | 说明 |
|------|------|------|
| `sessionId` | `integer` | 会话 ID。 |
| `sessionNo` | `string` | 会话编号。 |
| `channel` | `string` | 渠道标识。 |
| `status` | `string` | `active` / `closed` / `expired`。 |
| `handoffStatus` | `string` | `none` / `pending` / `created` / `failed` / `no_ticket`。 |
| `summary` | `string` | 会话摘要。 |
| `lastMessageAt` | `string` | 最后消息时间。 |
| `createdAt` | `string` | 创建时间。 |

### 7.3 SessionDetail

| 字段 | 类型 | 说明 |
|------|------|------|
| `sessionId / sessionNo / channel / status / handoffStatus / summary` | `—` | 同 `SessionSummary`。 |
| `lastMessageAt / createdAt` | `string` | 最后消息时间 / 创建时间。 |
| `expiresAt` | `string` | 会话过期时间（默认 30 天）。 |

### 7.4 Message

| 字段 | 类型 | 说明 |
|------|------|------|
| `messageId` | `integer` | 消息 ID。 |
| `role` | `string` | `user` / `assistant` / `system` / `tool`。 |
| `messageType` | `string` | `text` / `business_object`。 |
| `content` | `string` | 文本内容或业务对象展示文本。 |
| `contentJson` | `object \| null` | 业务对象消息的原始 payload。 |
| `intent` | `string \| null` | 消息对应意图编码。 |
| `confidence` | `number \| null` | 意图置信度。 |
| `taskId` | `integer \| null` | 关联任务 ID。 |
| `traceId` | `string` | 链路 ID。 |
| `references` | `array<RetrievalReference>` | 引用来源。 |
| `quickReplies` | `array<string \| object>` | 快捷建议。 |
| `createdAt` | `string` | 创建时间。 |

### 7.5 IntentResult

| 字段 | 类型 | 说明 |
|------|------|------|
| `code` | `string` | 最终意图编码。 |
| `confidence` | `number` | 最终置信度。 |
| `route` | `string` | `task` / `faq` / `kb` / `handoff` / `chitchat` / `clarify`。 |
| `candidates` | `array<object>` | 候选意图及规则原因。 |

### 7.6 TaskState

| 字段 | 类型 | 说明 |
|------|------|------|
| `taskId` | `integer` | 任务实例 ID。 |
| `taskType` | `string` | `order_query` / `learning_progress` / `course_consult` / `refund_request` / `ticket_create`。 |
| `status` | `string` | `collecting` / `confirming` / `executing` / `completed` / `failed` / `suspended` / `cancelled`。 |
| `slots` | `object` | 已收集槽位。 |
| `missingSlots` | `array<string>` | 缺失的必填槽位。 |
| `confirmSummary` | `object \| null` | 确认摘要（退款/工单）。 |

### 7.7 RetrievalReference

| 字段 | 类型 | 说明 |
|------|------|------|
| `sourceType` | `string` | `business` / `faq` / `kb`。 |
| `sourceId` | `string` | 来源对象 ID。 |
| `title` | `string` | 来源标题。 |
| `snippet` | `string` | 命中片段（FAQ/KB）。 |
| `score` | `number` | 相关度分数。 |
| `metadata` | `object` | 分类、标题路径等附加信息。 |

### 7.8 HandoffResult

| 字段 | 类型 | 说明 |
|------|------|------|
| `status` | `string` | `created` / `no_ticket` / `failed`。 |
| `ticketId` | `integer \| null` | edu-data 工单 ID。 |
| `ticketNo` | `string \| null` | 工单编号。 |
| `contact` | `string \| null` | 无工单场景的人工联系方式。 |
| `reason` | `string \| null` | 转人工原因。 |
| `summary` | `string \| null` | 对话摘要/失败说明。 |

### 7.9 AdminUser

| 字段 | 类型 | 说明 |
|------|------|------|
| `id` | `integer` | 后台账号 ID。 |
| `username` | `string` | 登录用户名。 |
| `displayName` | `string` | 显示名。 |
| `role` | `string` | `admin` / `operator` / `auditor`。 |
| `status` | `string` | `active` / `disabled`。 |
| `eduStaffId` | `integer \| null` | 绑定的 edu-data 职员 ID。 |
| `lastLoginAt` | `string \| null` | 最近登录时间。 |

### 7.10 Category

| 字段 | 类型 | 说明 |
|------|------|------|
| `id / parentId` | `integer \| null` | 分类 ID / 父分类 ID。 |
| `code` | `string` | 分类编码。 |
| `name` | `string` | 分类名称。 |
| `scope` | `string` | 首版固定 `platform`。 |
| `sortNo` | `integer` | 排序值。 |
| `count` | `integer` | 分类下文章数量。 |

### 7.11 Article

| 字段 | 类型 | 说明 |
|------|------|------|
| `id` | `integer` | 文章 ID。 |
| `title / summary / contentMd` | `string` | 标题 / 摘要 / Markdown 正文。 |
| `categoryId / category` | `integer / string` | 分类 ID / 分类名。 |
| `tags` | `array<string>` | 标签。 |
| `status / editStatus` | `string` | 展示状态 / 编辑状态。 |
| `scope` | `string` | 首版固定 `platform`。 |
| `currentVersionId` | `integer \| null` | 当前线上版本 ID。 |
| `effectiveFrom / effectiveTo` | `string \| null` | 生效/失效日期。 |
| `indexStatus` | `string` | `pending` / `indexed` / `error`。 |
| `submittedAt / lastPublishedAt / updatedAt` | `string \| null` | 提交/发布/更新时间。 |
| `author` | `string \| null` | 最后编辑人。 |
| `yn` | `integer` | 逻辑删除标记。 |

### 7.12 ArticleVersion

| 字段 | 类型 | 说明 |
|------|------|------|
| `id` | `integer` | 版本 ID。 |
| `versionNo` | `integer` | 版本号。 |
| `title` | `string` | 版本标题。 |
| `changeNote` | `string` | 变更说明。 |
| `createdBy` | `integer` | 创建人 ID。 |
| `createdAt` | `string` | 创建时间。 |

### 7.13 Faq

| 字段 | 类型 | 说明 |
|------|------|------|
| `id` | `integer` | FAQ ID。 |
| `scope` | `string` | 首版固定 `platform`。 |
| `categoryId` | `integer` | 分类 ID。 |
| `question / answer` | `string` | 标准问题 / 答案。 |
| `normalizedQuestion` | `string` | 归一化问题。 |
| `priority` | `integer` | 优先级。 |
| `status` | `string` | `draft` / `published` / `offline`。 |
| `effectiveFrom / effectiveTo` | `string \| null` | 生效/失效日期。 |
| `updatedAt` | `string` | 更新时间。 |
| `variants` | `array<string>` | 相似问法。 |

### 7.14 Flow

| 字段 | 类型 | 说明 |
|------|------|------|
| `id` | `integer` | 流程 ID。 |
| `flowCode / flowName` | `string` | 流程编码 / 名称。 |
| `status` | `string` | `draft` / `published` / `offline`。 |
| `version` | `string` | 当前版本展示值，如 `v4`。 |
| `intents` | `array<string>` | 绑定意图。 |
| `writeOperation` | `boolean` | 是否含写操作。 |
| `definition` | `object` | 流程定义 JSON。 |
| `currentVersionId / versionNo` | `integer` | 当前版本 ID / 版本号。 |

### 7.15 ModelConfig

| 字段 | 类型 | 说明 |
|------|------|------|
| `configKey / configType` | `string` | 配置键 / 类型（chat、embedding、rerank）。 |
| `provider / baseUrl / modelName` | `string` | 供应商 / Base URL / 模型名。 |
| `apiKeyMasked` | `string` | 掩码后的密钥。 |
| `params` | `object` | 调用参数。 |
| `timeoutMs` | `integer` | 超时毫秒数。 |
| `status` | `string` | `active` / `disabled`。 |
| `lastTestStatus / lastTestLatencyMs` | `string / integer` | 最近连通性测试结果。 |

### 7.16 MetricsOverview

| 字段 | 类型 | 说明 |
|------|------|------|
| `range` | `object` | `days`、`start`、`end`。 |
| `sessions / messages / activeUsers` | `integer` | 会话数 / 消息数 / 活跃用户数。 |
| `containment / taskCompletion / handoffRate` | `number` | 自动解决率 / 任务完成率 / 转人工率。 |
| `firstTokenP95 / e2eP95` | `number` | 首字与端到端 P95（毫秒）。 |
| `csat / faqHitRate` | `number` | 满意度均值 / FAQ 命中率。 |
| `trend / intentDistribution / taskCompletionByType / handoffReasons / recentHandoffs` | `array` | 趋势与分布数据。 |


## 8. 枚举与状态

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


## 9. 错误码

完整错误码注册表如下。`HTTP` 为默认状态码；业务错误可能使用 HTTP 200，请以 `code` 为准。

| 错误码 | HTTP | 默认提示 | 可重试 |
|--------|------|----------|--------|
| `CS_UNAUTHORIZED` | 401 | 未登录或登录已失效 | 否 |
| `CS_FORBIDDEN` | 403 | 没有权限执行该操作 | 否 |
| `CS_ACCOUNT_LOCKED` | 423 | 账号暂时锁定，请稍后再试 | 否 |
| `CS_ADMIN_LOGIN_FAILED` | 401 | 用户名或密码不正确 | 否 |
| `CS_RATE_LIMITED` | 429 | 请求过于频繁，请稍后再试 | 是 |
| `CS_VALIDATION_ERROR` | 422 | 请求参数校验失败 | 否 |
| `CS_SESSION_NOT_FOUND` | 404 | 会话不存在或已失效 | 否 |
| `CS_SESSION_CLOSED` | 409 | 会话已结束，请新建会话 | 否 |
| `CS_MESSAGE_TOO_LONG` | 400 | 消息不能超过 2000 字 | 否 |
| `CS_DUPLICATE_MESSAGE` | 409 | 重复消息且内容不一致 | 否 |
| `CS_INVALID_MESSAGE_TYPE` | 400 | 暂不支持这种消息类型 | 否 |
| `CS_INVALID_BUSINESS_OBJECT` | 400 | 业务对象无效或不属于当前用户 | 否 |
| `CS_TASK_NOT_FOUND` | 404 | 任务不存在 | 否 |
| `CS_TASK_NOT_CANCELLABLE` | 409 | 任务正在执行，暂时不能取消 | 否 |
| `CS_TASK_STACK_FULL` | 409 | 当前暂存任务已达上限，请先完成或取消一个任务 | 否 |
| `CS_ORDER_NOT_FOUND` | 200 | 没查到这笔订单，请核对订单号 | 否 |
| `CS_COHORT_NOT_FOUND` | 200 | 没查到这个班次 | 否 |
| `CS_ORDER_ITEM_NOT_FOUND` | 200 | 没找到这笔订单明细 | 否 |
| `CS_TICKET_NOT_FOUND` | 200 | 没查到这个工单 | 否 |
| `CS_REFUND_NOT_ALLOWED` | 200 | 该课程当前不可退款 | 否 |
| `CS_REFUND_IN_PROGRESS` | 200 | 该订单已有退款申请在处理中 | 否 |
| `CS_REFUND_AMOUNT_EXCEEDED` | 200 | 申请金额超过可退余额 | 否 |
| `CS_REFUND_REQUIRED` | 200 | 退款类工单需要先生成退款申请 | 否 |
| `CS_STUDENT_MISMATCH` | 200 | 学员信息与订单不匹配 | 否 |
| `CS_BUSINESS_API_TIMEOUT` | 502 | 系统繁忙，请稍后再试 | 是 |
| `CS_BUSINESS_API_ERROR` | 502 | 系统繁忙，请稍后再试 | 否 |
| `CS_SERVICE_AUTH_FAILED` | 502 | 系统暂时无法代提交，请稍后再试 | 否 |
| `CS_IDEMPOTENCY_CONFLICT` | 409 | 请求重复且内容不一致 | 否 |
| `CS_LLM_TIMEOUT` | 504 | 回答生成超时，请稍后再试 | 是 |
| `CS_LLM_UNAVAILABLE` | 503 | 回答服务暂时不可用 | 否 |
| `CS_LLM_INVALID_OUTPUT` | 502 | 回答服务返回了无法识别的结果 | 否 |
| `CS_KB_DUPLICATE` | 409 | 知识库或 FAQ 已存在 | 否 |
| `CS_FLOW_INVALID` | 400 | 流程定义校验失败 | 否 |
| `CS_FLOW_NOT_PUBLISHED` | 409 | 流程尚未发布 | 否 |
| `CS_FILE_INVALID` | 400 | 导入文件格式错误 | 否 |
| `CS_INTERNAL_ERROR` | 500 | 系统内部错误 | 否 |

### 9.1 edu-data 错误码映射

客服服务把上游错误映射为 `CS_*` 错误码，不直接向学员透传内部错误码：

| edu-data 错误码 | 客服错误码 | 用户提示方向 |
|-----------------|------------|--------------|
| `USER_NOT_FOUND_OR_DISABLED` | `CS_UNAUTHORIZED` | 账号不可用，请重新登录 |
| `ORDER_NOT_FOUND` | `CS_ORDER_NOT_FOUND` | 没查到订单，请核对订单号 |
| `COHORT_NOT_FOUND` / `COHORT_REL_NOT_FOUND` | `CS_COHORT_NOT_FOUND` | 没查到这个班次 |
| `ORDER_ITEM_NOT_FOUND` | `CS_ORDER_ITEM_NOT_FOUND` | 没找到订单明细 |
| `ORDER_ITEM_NOT_REFUNDABLE` | `CS_REFUND_NOT_ALLOWED` | 该课程当前不可退款 |
| `REFUND_IN_PROGRESS` | `CS_REFUND_IN_PROGRESS` | 已有退款申请在处理中 |
| `REFUND_AMOUNT_EXCEEDED` | `CS_REFUND_AMOUNT_EXCEEDED` | 申请金额超过可退余额 |
| `STUDENT_MISMATCH` | `CS_STUDENT_MISMATCH` | 学员信息与订单不匹配 |
| `SERVICE_KEY_REQUIRED` / `INVALID_SERVICE_KEY` | `CS_SERVICE_AUTH_FAILED` | 系统暂时无法代提交 |
| `IDEMPOTENCY_CONFLICT` | `CS_IDEMPOTENCY_CONFLICT` | 请求重复且内容不一致 |
| 5xx / 超时 | `CS_BUSINESS_API_TIMEOUT` / `CS_BUSINESS_API_ERROR` | 系统繁忙，请稍后再试 |


## 10. 与 PRD 的对应关系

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
