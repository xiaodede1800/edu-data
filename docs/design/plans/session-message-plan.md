# 会话与消息模块 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 实现学员会话的创建、鉴权、消息收发、流式响应、历史查询、状态查询、会话恢复、业务对象消息和满意度反馈，为意图/任务/检索模块提供稳定的会话外壳。

**Architecture:** 会话模块负责 HTTP 协议、鉴权、持久化和 SSE 事件封装；具体"理解与回复"通过 `MessageOrchestrator` 端口交给意图/任务/检索模块。消息先落库再处理；SSE 先发 `meta`，再按状态/来源/增量/动作事件输出，最后 `done` 或 `error`。

**Tech Stack:** Python 3.11+、FastAPI、SQLAlchemy 2.0、MySQL 8、SSE（`text/event-stream`）、pytest、httpx。

**Spec:** `docs/prd/PROJECT_PRD.md`（FR-1、FR-7、§10.2、AC-11/13/14/28/29/31）

## Global Constraints

- 学员身份只来自已认证上下文或白名单演示账号；不得由请求体覆盖。
- 消息必须携带 `clientMessageId`；同一会话内幂等。
- 文本上限 2000 字符；业务对象消息只接受白名单类型。
- 消息先落库成功再返回；落库失败不得返回成功。
- SSE 心跳 15 秒，单条消息最长 120 秒；断线重连不得重复执行业务写操作。
- 会话默认 30 天无活动过期；消息默认保留 180 天；逻辑删除 `yn`。

## Review Focus

- **跨用户会话**：sessionToken 必须绑定用户，不能通过改 sessionId 或请求体读他人会话；测试覆盖他人 sessionId、伪造 token、token 过期。
- **SSE 断线重连**：重连不得重复触发退款/工单；测试覆盖中途断开、重复 `clientMessageId`、`Last-Event-ID` 缺失。
- **消息落库失败**：必须返回明确错误且不产生"用户以为成功"的状态；测试覆盖数据库异常。
- **业务对象越权**：订单/退款/工单对象必须属于当前用户；测试覆盖他人对象、已删除对象、类型伪造。
- **会话恢复**：服务重启/执行中任务恢复后不得重复提交；测试覆盖执行中、确认中、已完成任务三种状态。

---

## 1. 模块边界

### 1.1 负责

- `POST /api/v1/cs/sessions`、`GET /sessions`、`GET /sessions/{id}`。
- `POST /sessions/{id}/token/refresh`、`POST /sessions/{id}/close`。
- 消息历史、非流式发送、SSE 流式发送。
- `clientMessageId` 幂等、消息长度/类型校验。
- 业务对象消息的校验与槽位提取入口。
- `GET /sessions/{id}/state`。
- 满意度反馈。
- 会话/消息持久化与恢复。
- SSE 事件协议、心跳、错误事件。

### 1.2 不负责

- 意图识别、任务状态机、检索、业务写操作（通过端口调用）。
- 知识库/模型配置。
- 管理端会话查看（属于 kb-admin/observability）。
- 具体业务对象是否存在/归属（调用 edudata-integration 校验）。

---

## 2. 对外接口

### 2.1 学员端 API

| 方法 | 路径 | 入参 | 返回 |
|---|---|---|---|
| POST | `/api/v1/cs/sessions` | `userId?`（仅演示白名单）、`channel`、`entryContext?`、`X-Demo-Access-Code?` | `sessionId`、`sessionNo`、`sessionToken`、`status`、`welcomeMessage`、`quickReplies` |
| GET | `/api/v1/cs/sessions` | `status?`、分页 | 当前用户会话列表 |
| GET | `/api/v1/cs/sessions/{id}` | — | 会话基本信息 |
| POST | `/api/v1/cs/sessions/{id}/token/refresh` | 已认证上下文 | 新 `sessionToken`、过期时间 |
| POST | `/api/v1/cs/sessions/{id}/close` | — | `status = closed` |
| GET | `/api/v1/cs/sessions/{id}/messages` | 分页 | 历史消息（不含内部提示词） |
| POST | `/api/v1/cs/sessions/{id}/messages` | `clientMessageId`、`messageType`、`content?`、`payload?` | 助手回复、意图、任务状态、引用、快捷回复 |
| POST | `/api/v1/cs/sessions/{id}/messages/stream` | 同上 | SSE 事件流 |
| GET | `/api/v1/cs/sessions/{id}/state` | — | 当前任务、槽位、任务栈、最近意图 |
| POST | `/api/v1/cs/sessions/{id}/feedback` | `score` 1–5、`comment?` | 反馈记录 |

### 2.2 SSE 事件

| 事件 | 时机 | 字段 |
|---|---|---|
| `meta` | 开始 | `sessionId`、`messageId`、`traceId` |
| `state` | 任务状态变化 | `taskId`、`taskType`、`status`、`slots`、`missingSlots` |
| `reference` | 命中来源 | `sourceType`（business/faq/kb）、`sourceId`、`title` |
| `delta` | 增量文本 | `text` |
| `action` | 业务动作结果 | `actionType`、`success`、`result` |
| `done` | 正常结束 | `finishReason`、`usage?` |
| `error` | 异常结束 | `code`、`message`、`retryable` |
| `ping` | 心跳 | — |

事件顺序：`meta` → 若干 `state`/`reference`/`delta`/`action` → `done`；异常时 `error` 后关闭。

### 2.3 内部端口

| 端口 | 方法 | 入参 | 返回 |
|---|---|---|---|
| `MessageOrchestrator` | `handle_turn` | `SessionContext`、`UserMessage` | `TurnResult` |
| `BusinessObjectValidator` | `validate_and_extract` | `user_id`、`object_type`、`object_id` | `ValidatedObject` 或 `not_found` |
| `SessionTokenService` | `issue` / `verify` / `refresh` | `user_id`、`session_id` | token / claims |
| `SessionRepository` | 创建/查询/更新/分页 | 数据对象 | 持久化结果 |

`TurnResult` 字段：`reply_text`、`intent`、`confidence`、`task_state`、`references`、`quick_replies`、`actions`、`stream_events`（可选）。

### 2.4 错误码

`CS_SESSION_NOT_FOUND`、`CS_SESSION_CLOSED`、`CS_UNAUTHORIZED`、`CS_FORBIDDEN`、`CS_MESSAGE_TOO_LONG`、`CS_DUPLICATE_MESSAGE`、`CS_INVALID_MESSAGE_TYPE`、`CS_INVALID_BUSINESS_OBJECT`、`CS_RATE_LIMITED`。

---

## 3. 数据与状态

### 3.1 表

| 表 | 关键字段 | 约束 |
|---|---|---|
| `cs_session` | `session_no`、`user_id`、`student_id`、`channel`、`status`、`handoff_status`、`current_task_id`、`context_summary`、`last_message_at`、`expires_at`、`yn` | `session_no` 唯一；`status ∈ active/closed/expired` |
| `cs_message` | `session_id`、`role`、`message_type`、`content`、`content_json`、`intent_code`、`confidence`、`task_id`、`trace_id`、`client_message_id`、`yn` | `(session_id, client_message_id)` 唯一 |
| `cs_feedback` | `session_id`、`message_id?`、`score`、`comment` | `score 1..5` |

### 3.2 状态

```text
active --用户关闭/超时--> closed
active --长期无活动--> expired
closed / expired 不可写入
```

### 3.3 恢复规则

- 客户端凭 `sessionId` + 有效 token 恢复。
- 服务重启后从持久化加载任务、槽位、栈；执行中任务先核对业务结果，再决定 completed/failed。
- 过期会话只读；历史查询允许，写入拒绝。

---

## 4. 文件结构

```text
cs_service/app/modules/session/
  api.py              # 学员端路由
  schemas.py          # 请求/响应模型
  repository.py       # cs_session/cs_message/cs_feedback 持久化
  service.py          # 会话创建、消息处理、恢复、反馈
  tokens.py           # sessionToken 签发/校验/刷新
  business_objects.py # 业务对象消息校验与槽位提取
  sse.py              # SSE 事件编码与心跳
  ports.py            # MessageOrchestrator 等端口定义
```

---

## 5. 任务分解

### Task 1: 会话创建、鉴权与 token

**Files:**
- Create: `cs_service/app/modules/session/api.py`
- Create: `cs_service/app/modules/session/service.py`
- Create: `cs_service/app/modules/session/tokens.py`
- Create: `cs_service/app/modules/session/repository.py`
- Test: `cs_service/tests/unit/session/test_create_session.py`

**Interfaces:**
- Consumes: `get_current_user()`、`get_settings()`、edu-data `get_me`
- Produces: `POST /sessions`；`SessionTokenService.issue/verify/refresh`；`SessionRepository.create/get/update`。

- [ ] **Step 1: 写测试**
  覆盖：合法创建返回 token/欢迎语；未知用户拒绝；停用用户拒绝；演示模式非白名单拒绝；access code 错误拒绝；生产模式请求体 userId 被忽略。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/unit/session/test_create_session.py -v`
- [ ] **Step 3: 实现创建与 token**
  token 使用签名载荷（user_id、session_id、exp、jti）；数据库只存 session；不在日志中输出 token。
- [ ] **Step 4: 运行测试确认通过**
  同一命令。
- [ ] **Step 5: 提交**
  `git commit -m "feat(session): add session creation and token auth"`

### Task 2: 会话列表、详情、刷新、关闭

**Files:**
- Modify: `cs_service/app/modules/session/api.py`
- Modify: `cs_service/app/modules/session/service.py`
- Test: `cs_service/tests/unit/session/test_session_lifecycle.py`

**Interfaces:**
- Produces: `GET /sessions`、`GET /sessions/{id}`、`POST /token/refresh`、`POST /close`。

- [ ] **Step 1: 写测试**
  覆盖：只返回当前用户会话；他人 sessionId 返回 404；关闭后不可发消息；刷新不改变任务状态；过期刷新规则。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/unit/session/test_session_lifecycle.py -v`
- [ ] **Step 3: 实现生命周期**
  所有查询带 user_id；关闭写 `closed_at` 等价字段；刷新校验原 token/认证上下文。
- [ ] **Step 4: 运行测试确认通过**
  同一命令。
- [ ] **Step 5: 提交**
  `git commit -m "feat(session): add session lifecycle endpoints"`

### Task 3: 消息持久化、幂等与历史

**Files:**
- Modify: `cs_service/app/modules/session/repository.py`
- Create: `cs_service/app/modules/session/messages.py`
- Test: `cs_service/tests/unit/session/test_messages.py`

**Interfaces:**
- Produces: `append_user_message`、`append_assistant_message`、`list_messages`、幂等检查。

- [ ] **Step 1: 写测试**
  覆盖：同一 clientMessageId 重复返回首次结果；不同内容同 key 返回 `CS_DUPLICATE_MESSAGE`；分页；逻辑删除不返回；超长文本拒绝。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/unit/session/test_messages.py -v`
- [ ] **Step 3: 实现消息仓储**
  先落库用户消息，再调用编排器，再落库助手消息；事务边界明确。
- [ ] **Step 4: 运行测试确认通过**
  同一命令。
- [ ] **Step 5: 提交**
  `git commit -m "feat(session): add message persistence and idempotency"`

### Task 4: 非流式消息处理与编排器端口

**Files:**
- Modify: `cs_service/app/modules/session/api.py`
- Create: `cs_service/app/modules/session/ports.py`
- Test: `cs_service/tests/unit/session/test_non_stream_message.py`

**Interfaces:**
- Consumes: `MessageOrchestrator.handle_turn`
- Produces: `POST /messages` 完整响应：`messageId`、`reply`、`intent`、`taskState`、`references`、`quickReplies`。

- [ ] **Step 1: 写测试**
  覆盖：正常回复；编排器异常返回统一错误；落库失败不返回成功；同一 clientMessageId 重放。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/unit/session/test_non_stream_message.py -v`
- [ ] **Step 3: 实现非流式处理**
  会话模块只负责协议与持久化；编排器由 fake 注入测试。
- [ ] **Step 4: 运行测试确认通过**
  同一命令。
- [ ] **Step 5: 提交**
  `git commit -m "feat(session): add non-stream message pipeline"`

### Task 5: SSE 流式协议

**Files:**
- Create: `cs_service/app/modules/session/sse.py`
- Modify: `cs_service/app/modules/session/api.py`
- Test: `cs_service/tests/unit/session/test_sse.py`

**Interfaces:**
- Produces: `POST /messages/stream`；事件编码器；心跳；断线重连；`Last-Event-ID` 处理。

- [ ] **Step 1: 写测试**
  覆盖：事件顺序；`delta` 增量；`done`；异常 `error`；心跳；客户端断开后停止生成；重连不重复写操作。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/unit/session/test_sse.py -v`
- [ ] **Step 3: 实现 SSE**
  使用 StreamingResponse；事件 id 递增；每 15 秒 ping；单条消息 120 秒超时。
- [ ] **Step 4: 运行测试确认通过**
  同一命令。
- [ ] **Step 5: 提交**
  `git commit -m "feat(session): add sse streaming protocol"`

### Task 6: 业务对象消息校验与槽位入口

**Files:**
- Create: `cs_service/app/modules/session/business_objects.py`
- Modify: `cs_service/app/modules/session/api.py`
- Test: `cs_service/tests/unit/session/test_business_objects.py`

**Interfaces:**
- Consumes: `BusinessObjectValidator.validate_and_extract`
- Produces: 校验后的对象 ID 与建议槽位；非法/越权返回 `CS_INVALID_BUSINESS_OBJECT`。

- [ ] **Step 1: 写测试**
  覆盖：合法 series/cohort/order/refund/ticket；他人 order 返回 not_found；非法类型；缺失 objectId；entryContext 同样校验。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/unit/session/test_business_objects.py -v`
- [ ] **Step 3: 实现校验入口**
  只做类型/必填/归属调用；不复制业务规则。
- [ ] **Step 4: 运行测试确认通过**
  同一命令。
- [ ] **Step 5: 提交**
  `git commit -m "feat(session): add business object message validation"`

### Task 7: 状态查询、恢复与满意度

**Files:**
- Modify: `cs_service/app/modules/session/api.py`
- Modify: `cs_service/app/modules/session/service.py`
- Create: `cs_service/app/modules/session/feedback.py`
- Test: `cs_service/tests/unit/session/test_state_and_recovery.py`
- Test: `cs_service/tests/unit/session/test_feedback.py`

**Interfaces:**
- Produces: `GET /state`；恢复流程；`POST /feedback`。

- [ ] **Step 1: 写测试**
  覆盖：状态返回当前任务/槽位/栈；服务重启恢复；执行中任务核对后不重复提交；反馈 1–5 与合法/非法分数。
- [ ] **Step 2: 运行测试确认失败**
  `pytest ... -v`
- [ ] **Step 3: 实现状态、恢复与反馈**
  状态从持久化读取；恢复时调用任务模块的 `reconcile` 端口；反馈幂等。
- [ ] **Step 4: 运行测试确认通过**
  同一命令。
- [ ] **Step 5: 提交**
  `git commit -m "feat(session): add state recovery and feedback"`

---

## 6. 验收映射

| AC | 本模块覆盖 |
|---|---|
| AC-11 业务对象消息 | Task 6 |
| AC-13 流式响应 | Task 5 |
| AC-14 会话恢复 | Task 2 / Task 7 |
| AC-28 满意度 | Task 7 |
| AC-29 非流式/历史/状态 | Task 3 / Task 4 / Task 7 |
| AC-31 演示权限 | Task 1 |

---

## 7. 风险与开放问题

| 风险 | 影响 | 对策 |
|---|---|---|
| SSE 连接占用资源 | 并发下降 | 心跳、超时、断开检测；水平扩展 |
| 消息落库与业务执行不一致 | 状态漂移 | 先落库用户消息；助手消息与任务状态同事务或事件补偿 |
| token 过期导致恢复失败 | 体验差 | refresh + 会话列表；AC-14 覆盖 |
| 业务对象越权 | 数据泄露 | 统一走 edudata 校验；不信任客户端对象归属 |
| 断线重连重复写 | 重复退款/工单 | 幂等键 + 任务状态核对 |

---

## 8. 提交策略

- 每个任务一次提交；前缀 `feat(session)` / `test(session)`。
- SSE 与幂等测试必须覆盖重放/断线场景。
- 不提交 token、真实会话数据。
