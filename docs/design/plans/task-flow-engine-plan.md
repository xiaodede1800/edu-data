# 任务流引擎模块 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 实现配置驱动的任务流引擎，负责槽位收集、校验、确认、执行、状态持久化、流程切换/恢复/取消，以及执行中任务的对账，使新增任务流程无需修改核心代码。

**Architecture:** 引擎只理解"流程定义 + 槽位 + 步骤 + 动作绑定"的通用协议，不包含具体业务话术。流程定义由版本化仓储提供；任务实例与事件持久化；每个用户回合由引擎返回下一步动作（追问/确认/执行/回复/完成），业务动作通过允许清单中的动作适配器执行。

**Tech Stack:** Python 3.11+、pydantic、jsonschema、SQLAlchemy 2.0、MySQL 8、pytest。

**Spec:** `docs/prd/PROJECT_PRD.md`（FR-4.1、FR-4.7、FR-9、§9、AC-09/10/20/30）

## Global Constraints

- 流程定义必须版本化；执行中的任务使用创建时的版本快照。
- 槽位必须有类型、是否必填、追问话术、校验器；无追问话术的必填槽位不得发布。
- 写操作步骤必须配置确认策略；执行中不可并发切换/取消。
- 同一会话最多一个 `collecting/confirming/executing` 任务；`suspended` 任务按 LIFO 栈。
- API 绑定只能从允许清单选择，禁止任意 URL。
- 状态与事件必须持久化；服务重启可恢复。

## Review Focus

- **槽位反复失败**：超过重试次数必须提供转人工/取消，不能无限追问；测试覆盖空输入、非法格式、用户改口。
- **状态丢失/重启**：任务、槽位、栈必须从持久化恢复；执行中任务先对账再决定完成/失败；测试覆盖三种恢复点。
- **并发消息**：同一会话并发两条消息不能创建两个活跃任务；测试覆盖锁/唯一约束。
- **执行中切换/取消**：不得中断写操作；新意图排队，取消只取消未执行任务；测试覆盖退款/工单执行中。
- **栈溢出/顺序错乱**：深度超过 3 必须提示处理；恢复必须 LIFO；测试覆盖多次切换。

---

## 1. 模块边界

### 1.1 负责

- 流程定义 Schema、校验、版本读取。
- 槽位定义、校验器注册、追问。
- 任务状态机、任务事件、任务栈。
- 单回合推进：收集 → 确认 → 执行 → 回复 → 完成。
- 流程切换、恢复、取消、执行中排队/对账。
- 动作绑定允许清单与执行结果处理。
- 测试模式（不调用真实写接口）。

### 1.2 不负责

- 具体业务话术与业务规则（business-flows 提供流程定义与动作适配器）。
- 意图识别（intent-routing）。
- 流程定义的后台 CRUD（kb-admin）。
- 业务 API 传输（edudata-integration）。

---

## 2. 对外接口

### 2.1 引擎方法

| 方法 | 入参 | 返回 |
|---|---|---|
| `start_task` | `session_id`、`user_id`、`flow_code`、`context` | `TaskInstance` + 首个追问/动作 |
| `handle_turn` | `task_id`、`user_message`、`entities`、`context` | `TurnOutcome`（next_action、reply、task_state、slots） |
| `suspend_task` | `task_id` | `TaskInstance`（suspended + stack_position） |
| `resume_task` | `task_id` | `TaskInstance` + 待补槽位 |
| `cancel_task` | `task_id`、`reason` | `TaskInstance`（cancelled） |
| `reconcile_task` | `task_id` | `TaskInstance`（completed/failed） |
| `get_task` | `task_id` | `TaskInstance` |
| `list_stack` | `session_id` | `TaskInstance[]`（LIFO） |

`TurnOutcome` 字段：`next_action`（ask_slot/confirm/execute/reply/complete/cancel/fail）、`reply_text`、`slot_code?`、`task_state`、`slots`、`quick_replies[]`。

### 2.2 流程定义

流程定义字段：

| 字段 | 说明 |
|---|---|
| `flow_code` | 唯一编码 |
| `flow_name` | 名称 |
| `intents` | 关联意图 |
| `slots` | 槽位定义数组 |
| `steps` | 步骤数组：collect/confirm/execute/respond |
| `confirm_policy` | none/always/on_write |
| `handoff_policy` | 失败/重试超限时的转人工策略 |
| `version_no` | 版本号（发布时生成） |

槽位定义字段：`code`、`type`、`required`、`prompt`、`validator`、`sources`、`sensitive`。
步骤字段：`type`、`slot?`、`binding?`、`input_map?`、`template?`、`on_failure?`。

### 2.3 动作绑定

| 绑定键 | 说明 |
|---|---|
| `course.search` | 课程/班次检索 |
| `order.lookup` | 订单查询 |
| `cohort.progress` | 学习进度 |
| `refund.eligibility` | 退款资格 |
| `refund.create` | 创建退款申请 |
| `ticket.create` | 创建工单 |
| `handoff.create` | 转人工/工单承接 |
| `answer.compose` | 回答组装 |

绑定键到具体适配器的注册由 business-flows 完成；引擎只校验键在允许清单内。

### 2.4 任务状态

```text
collecting --槽位齐全--> confirming --确认--> executing --成功--> completed
collecting / confirming --新任务--> suspended --恢复--> collecting/confirming
collecting / confirming / suspended --取消--> cancelled
executing --业务失败--> failed
executing 期间新意图进入 queued_intent，不并发切换
```

---

## 3. 数据与状态

| 表 | 关键字段 | 约束 |
|---|---|---|
| `cs_task_instance` | `session_id`、`task_type`、`flow_version_id`、`status`、`stack_position`、`parent_task_id`、`queued_intent_json`、`slots_json`、`result_json`、`started_at`、`ended_at`、`yn` | 同一会话最多 1 个 `collecting/confirming/executing` |
| `cs_task_event` | `task_id`、`event_type`、`payload_json` | 追加写 |
| `cs_flow_definition` | `flow_code`、`flow_name`、`status`、`current_version_id` | 由 kb-admin 管理 |
| `cs_flow_version` | `flow_id`、`version_no`、`definition_json` | 发布快照 |

### 3.1 事件类型

`created`、`slot_filled`、`slot_invalid`、`confirm_shown`、`confirmed`、`execute_started`、`execute_succeeded`、`execute_failed`、`suspended`、`resumed`、`cancelled`、`reconciled`。

---

## 4. 文件结构

```text
cs_service/app/modules/taskflow/
  models.py           # 流程定义、槽位、任务、结果
  schema.py           # 流程 JSON Schema 与校验
  provider.py         # 已发布流程读取与版本快照
  validators.py       # 槽位校验器注册
  engine.py           # 单回合推进
  state.py            # 状态机与转换规则
  stack.py            # 任务栈、LIFO、深度限制
  actions.py          # 动作绑定允许清单与执行器注册
  repository.py       # cs_task_instance/cs_task_event
  test_mode.py        # 测试模式（mock 写动作）
```

---

## 5. 任务分解

### Task 1: 流程定义模型与 Schema 校验

**Files:**
- Create: `cs_service/app/modules/taskflow/models.py`
- Create: `cs_service/app/modules/taskflow/schema.py`
- Test: `cs_service/tests/unit/taskflow/test_schema.py`

**Interfaces:**
- Produces: `FlowDefinition`、`SlotDefinition`、`StepDefinition`；`validate_flow(definition) -> ValidationResult`。

- [ ] **Step 1: 写测试**
  覆盖：合法流程；缺 flow_code；必填槽位无 prompt；步骤引用未定义槽位；API 绑定不在允许清单；意图不存在；版本号缺失。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/unit/taskflow/test_schema.py -v`
- [ ] **Step 3: 实现模型与校验**
  使用 pydantic + jsonschema；错误信息定位到字段；不执行流程。
- [ ] **Step 4: 运行测试确认通过**
  同一命令。
- [ ] **Step 5: 提交**
  `git commit -m "feat(taskflow): add flow schema and validation"`

### Task 2: 已发布流程读取与版本快照

**Files:**
- Create: `cs_service/app/modules/taskflow/provider.py`
- Test: `cs_service/tests/unit/taskflow/test_provider.py`

**Interfaces:**
- Consumes: `cs_flow_definition`/`cs_flow_version`
- Produces: `get_published(flow_code)`、`get_version(version_id)`；缓存与失效；执行中任务使用版本快照。

- [ ] **Step 1: 写测试**
  覆盖：只读已发布版本；未发布返回错误；版本切换后新任务用新版本；执行中任务保持旧版本。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/unit/taskflow/test_provider.py -v`
- [ ] **Step 3: 实现 provider**
  读取时复制 JSON；缓存按版本号；发布事件使缓存失效。
- [ ] **Step 4: 运行测试确认通过**
  同一命令。
- [ ] **Step 5: 提交**
  `git commit -m "feat(taskflow): add flow provider and version snapshots"`

### Task 3: 槽位校验器与收集

**Files:**
- Create: `cs_service/app/modules/taskflow/validators.py`
- Test: `cs_service/tests/unit/taskflow/test_validators.py`

**Interfaces:**
- Produces: `validate_slot(code, value, context) -> SlotValidation`；校验器注册表（订单号、枚举、金额、文本、班次等）。

- [ ] **Step 1: 写测试**
  覆盖：订单号格式；退款类型枚举；金额范围；文本长度；班次存在性（端口 fake）；非法值返回可读错误。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/unit/taskflow/test_validators.py -v`
- [ ] **Step 3: 实现校验器**
  校验器只做格式/范围/存在性；业务资格由动作适配器判断；错误信息面向用户。
- [ ] **Step 4: 运行测试确认通过**
  同一命令。
- [ ] **Step 5: 提交**
  `git commit -m "feat(taskflow): add slot validators"`

### Task 4: 任务状态机与持久化

**Files:**
- Create: `cs_service/app/modules/taskflow/state.py`
- Create: `cs_service/app/modules/taskflow/repository.py`
- Test: `cs_service/tests/unit/taskflow/test_state_machine.py`

**Interfaces:**
- Produces: `transition(task, event) -> TaskInstance`；`TaskRepository.create/get/update/add_event`；非法转换拒绝。

- [ ] **Step 1: 写测试**
  覆盖：合法转换；非法转换（completed → collecting）；同一会话两个活跃任务被拒绝；事件追加；并发创建冲突。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/unit/taskflow/test_state_machine.py -v`
- [ ] **Step 3: 实现状态机与仓储**
  状态转换集中；数据库唯一约束/行锁防并发；事件不可修改。
- [ ] **Step 4: 运行测试确认通过**
  同一命令。
- [ ] **Step 5: 提交**
  `git commit -m "feat(taskflow): add task state machine and repository"`

### Task 5: 单回合推进（收集/确认/执行/回复/完成）

**Files:**
- Create: `cs_service/app/modules/taskflow/engine.py`
- Create: `cs_service/app/modules/taskflow/actions.py`
- Test: `cs_service/tests/unit/taskflow/test_engine.py`

**Interfaces:**
- Consumes: `FlowDefinition`、`SlotValidator`、`ActionRegistry`
- Produces: `start_task`、`handle_turn`；`TurnOutcome`；动作执行结果处理。

- [ ] **Step 1: 写测试**
  覆盖：缺槽位追问；一次填多个槽位；校验失败重问；确认摘要；执行成功；执行失败；重试超限转人工。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/unit/taskflow/test_engine.py -v`
- [ ] **Step 3: 实现引擎**
  只按流程定义推进；动作通过注册表；回复模板由流程定义提供；执行前检查确认策略。
- [ ] **Step 4: 运行测试确认通过**
  同一命令。
- [ ] **Step 5: 提交**
  `git commit -m "feat(taskflow): add turn engine"`

### Task 6: 切换、恢复、取消与执行中排队

**Files:**
- Create: `cs_service/app/modules/taskflow/stack.py`
- Modify: `cs_service/app/modules/taskflow/engine.py`
- Test: `cs_service/tests/unit/taskflow/test_switching.py`

**Interfaces:**
- Produces: `suspend_task`、`resume_task`、`cancel_task`、`queue_intent`；栈深度 3；LIFO。

- [ ] **Step 1: 写测试**
  覆盖：切换暂存/恢复；新任务完成自动恢复；执行中不切换、排队；取消清理槽位；取消已执行任务只结束对话；栈深度超限提示。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/unit/taskflow/test_switching.py -v`
- [ ] **Step 3: 实现切换与栈**
  状态与 stack_position 持久化；恢复提示缺失槽位；执行中写操作不可中断。
- [ ] **Step 4: 运行测试确认通过**
  同一命令。
- [ ] **Step 5: 提交**
  `git commit -m "feat(taskflow): add suspend resume cancel and queueing"`

### Task 7: 执行中对账与测试模式

**Files:**
- Modify: `cs_service/app/modules/taskflow/engine.py`
- Create: `cs_service/app/modules/taskflow/test_mode.py`
- Test: `cs_service/tests/unit/taskflow/test_reconcile.py`
- Test: `cs_service/tests/unit/taskflow/test_test_mode.py`

**Interfaces:**
- Produces: `reconcile_task(task_id)`；测试模式 `execute` 使用 mock 结果，不调用真实写接口。

- [ ] **Step 1: 写测试**
  覆盖：执行中任务重启后按幂等键/业务编号查回；已完成不重复提交；失败可重试；测试模式不调用真实写接口。
- [ ] **Step 2: 运行测试确认失败**
  `pytest ... -v`
- [ ] **Step 3: 实现对账与测试模式**
  对账调用动作适配器的 `lookup_result`；测试模式通过配置开关启用。
- [ ] **Step 4: 运行测试确认通过**
  同一命令。
- [ ] **Step 5: 提交**
  `git commit -m "feat(taskflow): add reconciliation and test mode"`

### Task 8: 配置新增流程验收

**Files:**
- Create: `cs_service/tests/acceptance/test_config_driven_flow.py`

**Interfaces:**
- Consumes: 流程定义、引擎
- Produces: 不修改核心代码新增一个测试流程并跑通的验收脚本。

- [ ] **Step 1: 写测试**
  覆盖：新增测试流程定义 → 发布 → 路由命中 → 收集槽位 → 完成；核心代码无改动。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/acceptance/test_config_driven_flow.py -v`
- [ ] **Step 3: 准备测试流程定义**
  在测试夹具中定义，不写入生产配置。
- [ ] **Step 4: 运行测试确认通过**
  同一命令。
- [ ] **Step 5: 提交**
  `git commit -m "test(taskflow): add config-driven flow acceptance"`

---

## 6. 验收映射

| AC | 本模块覆盖 |
|---|---|
| AC-09 流程切换 | Task 6 |
| AC-10 流程取消 | Task 6 |
| AC-20 配置新增流程 | Task 1 / Task 8 |
| AC-30 执行中切换 | Task 6 / Task 7 |
| FR-4.1 通用引擎 | Task 1–5 |
| FR-9 配置驱动 | Task 1–2 / Task 8 |

---

## 7. 风险与开放问题

| 风险 | 影响 | 对策 |
|---|---|---|
| 流程定义过于自由 | 校验困难/越权 | 固定 Schema + 动作白名单 |
| 执行中状态丢失 | 重复提交 | 幂等键 + 对账 + 事件表 |
| 并发消息 | 双任务 | 数据库唯一约束/行锁 |
| 槽位反复失败 | 用户流失 | 重试上限 + 转人工 |
| 版本切换 | 行为不一致 | 任务使用版本快照 |

---

## 8. 提交策略

- 每个任务一次提交；前缀 `feat(taskflow)` / `test(taskflow)`。
- 流程 Schema 或状态机变更必须补测试与迁移说明。
- 不提交真实业务配置；测试流程只存在测试夹具。
