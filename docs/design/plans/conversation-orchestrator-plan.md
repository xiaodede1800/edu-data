# 对话编排模块 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 实现单条用户消息的端到端编排：组装上下文、调用意图识别、按轨道分发到任务/检索/闲聊/转人工/澄清、汇总回复与状态，并写入意图轨迹与任务事件。

**Architecture:** 编排器是 session 模块 `MessageOrchestrator` 端口的实现，只做"协调"不做具体业务：从会话/任务/消息仓储加载上下文，调用 intent-routing 得到路由决策，按 track 调用 task-flow、retrieval、chitchat 或 handoff，最后组装统一 `TurnResult` 返回给 session 模块持久化与输出。

**Tech Stack:** Python 3.11+、pydantic、pytest、fake 依赖。

**Spec:** `docs/prd/PROJECT_PRD.md`（FR-1～FR-6、§7.1 主链路、AC-01～17/29/30）

## Global Constraints

- 编排器不直接访问 edu-data 数据库，不直接写业务表；只调用端口。
- 每条用户消息只产生一个最终 `TurnResult`；重试/重放不得重复执行写操作。
- 上下文必须包含当前任务、槽位、任务栈、最近消息、入口上下文；不得丢失已确认信息。
- 执行中的写任务不得被新意图中断；新意图进入队列。
- 回复只能来自：任务结果、检索回答、闲聊模板/模型、澄清话术；不得凭空生成业务事实。
- traceId 必须贯穿意图、检索、任务、模型、业务 API 与持久化。

## Review Focus

- **轨道分发错配**：意图判定为任务但编排器走了检索，或反之；测试覆盖每个 track 与任务类型。
- **上下文丢失**：多轮中丢失已填槽位/已选订单/当前任务；测试覆盖切换、恢复、压缩后继续。
- **重放重复写**：同一 `clientMessageId` 重试导致重复退款/工单；测试覆盖执行中重放、完成后重放。
- **执行中排队**：退款执行中用户发起订单查询，新意图不能丢也不能打断写；测试覆盖排队与后续处理。
- **回复来源冲突**：任务结果与检索回答同时存在时，必须只采用权威来源；测试覆盖业务数据与 FAQ 冲突。

---

## 1. 模块边界

### 1.1 负责

- 组装 `TurnContext`。
- 调用意图分类与路由。
- 按 `track` 分发：
  - `task` → task-flow 引擎（创建/恢复/推进）。
  - `faq`/`kb` → retrieval 检索与回答组装。
  - `chitchat` → 闲聊回复。
  - `handoff` → business-flows 转人工。
  - `clarify` → 澄清话术。
- 汇总 `TurnResult`：回复、意图、任务状态、引用、快捷回复、动作。
- 写入意图轨迹、任务事件。
- 上下文摘要/压缩。

### 1.2 不负责

- 会话/消息持久化与 SSE 编码（session）。
- 意图识别算法（intent-routing）。
- 检索算法（retrieval）。
- 任务状态机（task-flow）。
- 业务规则与写操作（business-flows）。

---

## 2. 对外接口

### 2.1 编排器端口

| 方法 | 入参 | 返回 |
|---|---|---|
| `handle_turn` | `session_id`、`user_message`、`trace_context` | `TurnResult` |

`TurnResult` 字段：`reply_text`、`intent`、`confidence`、`task_state`、`references`、`quick_replies`、`actions`、`stream_events`（可选）。

### 2.2 上下文

`TurnContext` 字段：

| 字段 | 说明 |
|---|---|
| `session` | 会话 ID、用户 ID、状态、handoff_status |
| `current_task` | 任务 ID、类型、状态、槽位、缺失槽位 |
| `task_stack` | 栈中任务摘要（LIFO） |
| `recent_messages` | 最近 N 条消息（压缩后） |
| `entry_context` | 来源页面/课程/班次 |
| `user_profile` | 昵称/学员身份（脱敏） |
| `trace` | traceId/span |

### 2.3 轨道结果

| track | 产出 |
|---|---|
| `task` | `TaskTurnResult(task_state, reply_text, quick_replies, actions)` |
| `faq`/`kb` | `Answer(text, citations, no_hit, degraded)` |
| `chitchat` | `ChitchatResult(text, guide_replies)` |
| `handoff` | `HandoffResult(status, ticket_no?, contact?)` |
| `clarify` | `ClarifyResult(text, options)` |

### 2.4 依赖端口

| 端口 | 提供方 |
|---|---|
| `IntentClassifier` / `IntentRouter` | intent-routing |
| `FlowEngine` | task-flow-engine |
| `RetrievalService` | retrieval |
| `ChitchatResponder` | intent-routing |
| `HandoffService` | business-flows |
| `LLMGateway` | llm-gateway（摘要/闲聊可选） |
| `SessionStateReader` | session |
| `IntentLogRepository` | intent-routing |
| `TaskEventRepository` | task-flow-engine |

---

## 3. 数据与状态

| 数据 | 归属 | 说明 |
|---|---|---|
| `cs_intent_log` | intent-routing | 编排器调用写入 |
| `cs_task_instance`/`cs_task_event` | task-flow-engine | 编排器通过引擎读写 |
| `cs_session.context_summary` | session | 摘要压缩写回 |
| `TurnContext`/`TurnResult` | 内存对象 | 不持久化完整原文以外的敏感信息 |

### 3.1 上下文压缩

- 超过 `llm.max_context_tokens` 的 70% 时触发摘要。
- 保留：最近 6 轮消息、当前任务槽位、已确认摘要、用户明确偏好。
- 摘要不得丢失槽位/订单号/班次/确认状态。
- 压缩失败保留原上下文并记录告警，不阻塞回复。

---

## 4. 文件结构

```text
cs_service/app/modules/orchestrator/
  api.py              # MessageOrchestrator 实现
  context.py          # TurnContext 组装
  dispatcher.py       # track 分发
  compress.py         # 上下文摘要/压缩
  result.py           # TurnResult 组装
  tracks/
    task.py
    retrieval.py
    chitchat.py
    handoff.py
    clarify.py
```

---

## 5. 任务分解

### Task 1: 上下文组装

**Files:**
- Create: `cs_service/app/modules/orchestrator/context.py`
- Test: `cs_service/tests/unit/orchestrator/test_context.py`

**Interfaces:**
- Consumes: session 状态、task 状态、消息历史、entryContext
- Produces: `TurnContext`；缺失字段的空态；脱敏用户信息。

- [ ] **Step 1: 写测试**
  覆盖：新会话无任务；有当前任务/栈；最近消息截断；entryContext 非法；用户信息脱敏。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/unit/orchestrator/test_context.py -v`
- [ ] **Step 3: 实现上下文组装**
  只读；不修改持久化；空态明确。
- [ ] **Step 4: 运行测试确认通过**
  同一命令。
- [ ] **Step 5: 提交**
  `git commit -m "feat(orchestrator): add turn context assembly"`

### Task 2: 轨道分发骨架

**Files:**
- Create: `cs_service/app/modules/orchestrator/dispatcher.py`
- Create: `cs_service/app/modules/orchestrator/result.py`
- Test: `cs_service/tests/unit/orchestrator/test_dispatcher.py`

**Interfaces:**
- Consumes: `IntentRouter.route`、`RouteDecision`
- Produces: `dispatch(decision, context) -> TrackResult`；未知 track 拒绝；`TurnResult` 组装。

- [ ] **Step 1: 写测试**
  覆盖：六个 track 分发；未知 track；空结果；异常转换；结果字段完整。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/unit/orchestrator/test_dispatcher.py -v`
- [ ] **Step 3: 实现分发**
  使用注册表；不在此处实现 track 逻辑。
- [ ] **Step 4: 运行测试确认通过**
  同一命令。
- [ ] **Step 5: 提交**
  `git commit -m "feat(orchestrator): add track dispatcher"`

### Task 3: 任务轨道

**Files:**
- Create: `cs_service/app/modules/orchestrator/tracks/task.py`
- Test: `cs_service/tests/unit/orchestrator/test_task_track.py`

**Interfaces:**
- Consumes: `FlowEngine.start_task/handle_turn/resume_task`
- Produces: `TaskTurnResult`；执行中排队；任务完成/取消。

- [ ] **Step 1: 写测试**
  覆盖：新任务；继续任务；执行中排队；任务完成；任务失败；切换/恢复。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/unit/orchestrator/test_task_track.py -v`
- [ ] **Step 3: 实现任务轨道**
  只调用引擎；不复制状态机；执行中不并发写。
- [ ] **Step 4: 运行测试确认通过**
  同一命令。
- [ ] **Step 5: 提交**
  `git commit -m "feat(orchestrator): add task track"`

### Task 4: 检索轨道与回答

**Files:**
- Create: `cs_service/app/modules/orchestrator/tracks/retrieval.py`
- Test: `cs_service/tests/unit/orchestrator/test_retrieval_track.py`

**Interfaces:**
- Consumes: `RetrievalService.search_faq/search_kb/compose_*`
- Produces: `Answer` → `TurnResult`；引用、无命中、降级。

- [ ] **Step 1: 写测试**
  覆盖：FAQ 命中；KB 命中；无命中；降级；引用透传；冲突时业务优先。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/unit/orchestrator/test_retrieval_track.py -v`
- [ ] **Step 3: 实现检索轨道**
  只调用检索；不生成业务事实；引用必须透传。
- [ ] **Step 4: 运行测试确认通过**
  同一命令。
- [ ] **Step 5: 提交**
  `git commit -m "feat(orchestrator): add retrieval track"`

### Task 5: 闲聊、澄清与转人工轨道

**Files:**
- Create: `cs_service/app/modules/orchestrator/tracks/chitchat.py`
- Create: `cs_service/app/modules/orchestrator/tracks/clarify.py`
- Create: `cs_service/app/modules/orchestrator/tracks/handoff.py`
- Test: `cs_service/tests/unit/orchestrator/test_other_tracks.py`

**Interfaces:**
- Consumes: `ChitchatResponder`、`HandoffService`
- Produces: 闲聊回复、澄清选项、转人工结果。

- [ ] **Step 1: 写测试**
  覆盖：闲聊；澄清；转人工有订单/无订单；转人工失败；结果字段完整。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/unit/orchestrator/test_other_tracks.py -v`
- [ ] **Step 3: 实现三个轨道**
  不重复业务逻辑；转人工结果透传。
- [ ] **Step 4: 运行测试确认通过**
  同一命令。
- [ ] **Step 5: 提交**
  `git commit -m "feat(orchestrator): add chitchat clarify and handoff tracks"`

### Task 6: 轨迹写入与结果持久化协作

**Files:**
- Modify: `cs_service/app/modules/orchestrator/result.py`
- Test: `cs_service/tests/unit/orchestrator/test_turn_result.py`

**Interfaces:**
- Consumes: `IntentLogRepository`、`TaskEventRepository`
- Produces: 意图轨迹、任务事件、`TurnResult`；失败补偿。

- [ ] **Step 1: 写测试**
  覆盖：轨迹字段；任务事件；写入失败不影响回复但记录告警；重放不重复写事件。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/unit/orchestrator/test_turn_result.py -v`
- [ ] **Step 3: 实现结果协作**
  轨迹与回复解耦；失败不阻断用户回复；记录 trace。
- [ ] **Step 4: 运行测试确认通过**
  同一命令。
- [ ] **Step 5: 提交**
  `git commit -m "feat(orchestrator): add intent logging and task events"`

### Task 7: 上下文压缩

**Files:**
- Create: `cs_service/app/modules/orchestrator/compress.py`
- Test: `cs_service/tests/unit/orchestrator/test_compress.py`

**Interfaces:**
- Consumes: `LLMGateway.complete_text`、session 摘要
- Produces: `maybe_compress(context) -> TurnContext`；保留槽位/确认状态。

- [ ] **Step 1: 写测试**
  覆盖：未超阈值不压缩；超阈值压缩；槽位/任务状态保留；模型失败保留原上下文；摘要写回。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/unit/orchestrator/test_compress.py -v`
- [ ] **Step 3: 实现压缩**
  只压缩历史消息，不压缩当前任务槽位；失败告警。
- [ ] **Step 4: 运行测试确认通过**
  同一命令。
- [ ] **Step 5: 提交**
  `git commit -m "feat(orchestrator): add context compression"`

### Task 8: 端到端编排验收

**Files:**
- Create: `cs_service/tests/acceptance/test_orchestrator_acceptance.py`

**Interfaces:**
- Produces: AC-01～17、29、30 的编排级验收。

- [ ] **Step 1: 写测试**
  覆盖：课程咨询、订单、学习、退款、工单、闲聊、澄清、转人工、切换、执行中排队、重放。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/acceptance/test_orchestrator_acceptance.py -v`
- [ ] **Step 3: 补齐 fake 依赖**
  不调用真实外部服务。
- [ ] **Step 4: 运行测试确认通过**
  同一命令。
- [ ] **Step 5: 提交**
  `git commit -m "test(orchestrator): add end-to-end orchestration acceptance"`

---

## 6. 验收映射

| AC | 本模块覆盖 |
|---|---|
| AC-01～08 业务场景 | Task 3 / Task 4 / Task 8 |
| AC-09/10/30 切换/取消/执行中 | Task 3 / Task 8 |
| AC-12 澄清 | Task 5 |
| AC-15 闲聊 | Task 5 |
| AC-16/17 转人工 | Task 5 |
| AC-29 非流式/状态 | Task 6 |

---

## 7. 风险与开放问题

| 风险 | 影响 | 对策 |
|---|---|---|
| 编排器变成"第二套业务逻辑" | 难维护 | 只协调，不实现业务规则 |
| 上下文过大 | 延迟/成本 | 压缩；保留槽位；限制最近轮数 |
| 重放重复写 | 重复退款/工单 | 幂等键 + 执行中排队 + 对账 |
| 轨道结果不一致 | 回复错误 | 统一 `TurnResult`；来源优先级 |
| 轨迹写失败 | 难排障 | 不阻断回复；告警；补偿 |

---

## 8. 提交策略

- 每个任务一次提交；前缀 `feat(orchestrator)` / `test(orchestrator)`。
- 编排变更必须补端到端验收。
- 不提交真实会话/业务数据。
