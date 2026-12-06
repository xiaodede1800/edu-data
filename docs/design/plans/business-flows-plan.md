# 业务任务与转人工模块 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 在通用任务流引擎之上实现五个具体业务任务（课程咨询、订单查询、学习进度、退款申请、工单提交）和转人工承接，保证业务规则、金额/状态校验、确认、幂等与工单关联正确。

**Architecture:** 每个业务任务由"流程定义 + 动作适配器"组成：流程定义描述槽位与话术，动作适配器负责调用检索/edudata 写接口并把结果转成任务结果。退款、工单、转人工三个写路径统一使用确认 + 幂等 + 回查；转人工按"有订单明细则建工单，无订单则记录 no_ticket 并返回联系方式"处理。

**Tech Stack:** Python 3.11+、pydantic、SQLAlchemy 2.0、MySQL 8、pytest。

**Spec:** `docs/prd/PROJECT_PRD.md`（FR-4.2～4.6、FR-6、§8.5、AC-01～08、AC-16/17/32/33/34）

## Global Constraints

- 所有业务数据来自 retrieval / edudata-integration，不复制、不猜测。
- 退款申请与工单创建必须二次确认、幂等键、结果回执、审计。
- 退款金额不得超过服务端返回的 `refundableAmount`；已有处理中申请不得重复提交。
- 工单创建必须携带 `studentId`，且与订单明细的 `student_id` 一致。
- 退款类工单必须关联 `refundRequestId`；非退款工单不得携带该字段。
- 转人工无订单时不创建工单，返回配置的联系方式并记录 `no_ticket`。
- 同号订单/多条明细必须让用户选择，不自动取第一条。

## Review Focus

- **重复退款/超额退款**：同一明细已有处理中申请或金额超过可退余额时必须拒绝；测试覆盖重复点击、并发、部分退款后再申请。
- **退款类工单缺退款申请**：必须先创建退款申请再建工单；测试覆盖直接要求退款工单、退款申请失败、工单创建失败。
- **学员档案不匹配**：`studentId` 与订单明细不一致时必须终止写操作；测试覆盖伪造 studentId、订单明细属于他人。
- **无订单转人工**：不得创建无主工单，也不得让用户以为已受理；测试覆盖联系方式已配置/未配置。
- **多订单/多明细歧义**：同号订单跨机构、订单多明细时必须展示候选并等待选择；测试覆盖 0/1/多条。

---

## 1. 模块边界

### 1.1 负责

- 五个业务流程定义与动作适配器。
- 课程/班次选择、订单候选消歧、班次匹配、退款类型/原因/金额、工单类型/标题/内容、优先级。
- 退款资格与金额校验、确认摘要、幂等提交、结果回执。
- 工单创建、`studentId` 派生、退款申请关联。
- 转人工触发、工单承接、无订单兜底、`cs_handoff_record`。
- 业务结果话术与下一步建议。
- 业务验收。

### 1.2 不负责

- 通用槽位/状态机/栈（task-flow-engine）。
- 业务 API 传输（edudata-integration）。
- 检索实现（retrieval）。
- 意图识别（intent-routing）。
- 工单的后续跟进/关闭（edu-data 侧流程）。

---

## 2. 对外接口

### 2.1 流程目录

| 流程编码 | 意图 | 是否写业务 | 主要动作绑定 |
|---|---|---|---|
| `course_consult` | `course_consult` | 否 | `course.search`、`answer.compose` |
| `order_query` | `order_query` | 否 | `order.lookup` |
| `learning_progress` | `learning_progress` | 否 | `cohort.progress` |
| `refund_request` | `refund_request` | 是 | `refund.eligibility`、`refund.create` |
| `ticket_create` | `ticket_create` | 是 | `ticket.create` |
| `handoff` | `human_handoff` | 视情况 | `handoff.create` |

### 2.2 动作适配器

| 绑定键 | 方法 | 入参 | 返回 |
|---|---|---|---|
| `course.search` | `search_courses` | 关键词/分类/目标/方式 | 课程候选 + 班次摘要 |
| `order.lookup` | `lookup_order` | `user_id`、`order_no` | 0..N 订单候选 + 明细 + 报名状态 |
| `cohort.progress` | `get_progress` | `user_id`、`cohort_id` | 进度聚合 |
| `refund.eligibility` | `check_eligibility` | `user_id`、`order_item_id` | 可退金额、处理中标记、不可退原因 |
| `refund.create` | `create_refund` | `user_id`、`order_item_id`、类型、原因、金额、幂等键、操作人 | 退款摘要 |
| `ticket.create` | `create_ticket` | `user_id`、类型、来源、标题、内容、`studentId`、`orderItemId`、`refundRequestId?`、幂等键 | 工单摘要 |
| `handoff.create` | `create_handoff` | 会话、原因、订单上下文 | 工单摘要或 `no_ticket` 结果 |

### 2.3 关键结果模型

`RefundEligibility`：`orderItemId`、`itemPaidAmount`、`refundedAmount`、`pendingAmount`、`refundableAmount`、`hasPendingRefund`、`allowedRefundTypes`、`ineligibilityReason`。

`TicketDraft`：`ticketType`、`orderItemId`、`studentId`、`title`、`content`、`priority`、`refundRequestId?`。

`HandoffResult`：`status`（created/no_ticket/failed）、`ticketId?`、`ticketNo?`、`contact?`、`reason`。

### 2.4 业务规则

| 规则 | 说明 |
|---|---|
| 订单消歧 | 同一订单号多条时展示机构/时间/课程/班次，用户选择后再继续 |
| 未支付订单 | 说明状态并提示可继续支付，但不代发起支付、不承诺名额 |
| 课程咨询边界 | 不承诺名额、不代下单、不报价未在售班次 |
| 明细选择 | 订单多明细时展示课程/班次/金额，用户选择一条 |
| 班次匹配 | 先按关键词匹配用户报名关系；多条候选让用户选择；0 条说明无报名 |
| 退款资格 | 必须 `paid/completed`、无处理中、`refundableAmount > 0` |
| 退款金额 | 默认全额可退；允许部分退款；`0 < amount <= refundableAmount` |
| 退款类型 | 四类枚举，只能从允许列表选择 |
| 确认摘要 | 订单号、课程/班次、类型、原因、金额、处理说明 |
| 工单标题 | 自动生成，允许用户修改；5–100 字 |
| 工单内容 | 5–1000 字 |
| 工单优先级 | 默认 medium；用户可选 low/medium/high；urgent 仅客服侧 |
| 退款工单 | 必须先有退款申请；工单关联 `refundRequestId` |
| 非退款工单 | 不得携带 `refundRequestId` |
| 转人工 | 有订单明细建工单；无订单记录 no_ticket + 联系方式 |

---

## 3. 数据与状态

| 表/对象 | 说明 |
|---|---|
| `cs_handoff_record` | 会话、原因、工单 ID/编号、状态、摘要、时间 |
| 任务槽位/结果 | task-flow-engine 持久化；本模块提供槽位定义与结果话术 |
| 退款/工单业务数据 | edu-data，不复制 |

### 3.1 转人工触发

- 用户明确要求人工。
- 连续澄清 2 次仍无法确定。
- 槽位重试超过上限。
- 业务接口持续失败。
- 写操作连续失败。
- 用户情绪激烈/投诉。

---

## 4. 文件结构

```text
cs_service/app/modules/business/
  catalog.py          # 流程定义注册
  flows/
    course_consult.py
    order_query.py
    learning_progress.py
    refund_request.py
    ticket_create.py
    handoff.py
  actions/
    course.py
    order.py
    progress.py
    refund.py
    ticket.py
    handoff.py
  models.py           # RefundEligibility/TicketDraft/HandoffResult
  messages.py         # 业务结果话术与确认摘要
```

---

## 5. 任务分解

### Task 1: 流程目录与动作注册

**Files:**
- Create: `cs_service/app/modules/business/catalog.py`
- Create: `cs_service/app/modules/business/models.py`
- Test: `cs_service/tests/unit/business/test_catalog.py`

**Interfaces:**
- Consumes: task-flow `FlowDefinition`、`ActionRegistry`
- Produces: 六个流程定义；动作适配器注册；流程编码与意图映射。

- [ ] **Step 1: 写测试**
  覆盖：六个流程都存在；必填槽位/确认策略正确；动作绑定在允许清单；重复注册拒绝。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/unit/business/test_catalog.py -v`
- [ ] **Step 3: 实现目录与注册**
  流程定义只描述槽位/步骤/话术，不含实现代码；动作适配器由各 Task 注入。
- [ ] **Step 4: 运行测试确认通过**
  同一命令。
- [ ] **Step 5: 提交**
  `git commit -m "feat(business): add flow catalog and action registry"`

### Task 2: 课程咨询流程

**Files:**
- Create: `cs_service/app/modules/business/flows/course_consult.py`
- Create: `cs_service/app/modules/business/actions/course.py`
- Test: `cs_service/tests/unit/business/test_course_consult.py`

**Interfaces:**
- Consumes: retrieval `search_courses`、`get_course_detail`、`answer.compose`
- Produces: 课程候选 → 班次 → 模块/课次的对话流程；AC-01。

- [ ] **Step 1: 写测试**
  覆盖：关键词命中多个；无命中；选择课程后展示班次；选择班次后展示模块；不承诺未在售班次。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/unit/business/test_course_consult.py -v`
- [ ] **Step 3: 实现流程与动作**
  只读；列表不报价，选课后取价格；最多展示 5 个候选。
- [ ] **Step 4: 运行测试确认通过**
  同一命令。
- [ ] **Step 5: 提交**
  `git commit -m "feat(business): add course consult flow"`

### Task 3: 订单查询流程

**Files:**
- Create: `cs_service/app/modules/business/flows/order_query.py`
- Create: `cs_service/app/modules/business/actions/order.py`
- Test: `cs_service/tests/unit/business/test_order_query.py`

**Interfaces:**
- Consumes: retrieval `lookup_order`、edu-data `/me/cohorts`
- Produces: 订单状态、金额、支付时间、课程/班次、报名状态；同号消歧；AC-02/03/34。

- [ ] **Step 1: 写测试**
  覆盖：一条订单；0 条；多条同号；他人订单；未支付/已取消/已退款；报名状态匹配。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/unit/business/test_order_query.py -v`
- [ ] **Step 3: 实现流程与动作**
  先按订单号查；多条展示候选；不自动选择；敏感信息脱敏。
- [ ] **Step 4: 运行测试确认通过**
  同一命令。
- [ ] **Step 5: 提交**
  `git commit -m "feat(business): add order query flow"`

### Task 4: 学习进度流程

**Files:**
- Create: `cs_service/app/modules/business/flows/learning_progress.py`
- Create: `cs_service/app/modules/business/actions/progress.py`
- Test: `cs_service/tests/unit/business/test_learning_progress.py`

**Interfaces:**
- Consumes: retrieval 班次匹配、`get_learning_progress`
- Produces: 考勤/视频/作业/考试聚合；已取消/退费说明；AC-04。

- [ ] **Step 1: 写测试**
  覆盖：唯一班次；多候选；0 条；已取消/退费；进度数字与上游一致；课次明细仅有效关系。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/unit/business/test_learning_progress.py -v`
- [ ] **Step 3: 实现流程与动作**
  先列用户班次再匹配；不猜班次；聚合字段按现有 `/progress`。
- [ ] **Step 4: 运行测试确认通过**
  同一命令。
- [ ] **Step 5: 提交**
  `git commit -m "feat(business): add learning progress flow"`

### Task 5: 退款申请流程

**Files:**
- Create: `cs_service/app/modules/business/flows/refund_request.py`
- Create: `cs_service/app/modules/business/actions/refund.py`
- Test: `cs_service/tests/unit/business/test_refund_request.py`

**Interfaces:**
- Consumes: `refund.eligibility`、`refund.create`、`cs_idempotency_record`
- Produces: 退款类型/原因/金额收集、确认摘要、幂等提交、结果回执；AC-05/06/33。

- [ ] **Step 1: 写测试**
  覆盖：可退；不可退；已有处理中；部分退款；金额超限；确认前不写；重复确认不重复创建；提交超时回查。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/unit/business/test_refund_request.py -v`
- [ ] **Step 3: 实现流程与动作**
  资格校验先于收集原因；默认全额；确认后才调用写；幂等键由会话+任务+明细生成。
- [ ] **Step 4: 运行测试确认通过**
  同一命令。
- [ ] **Step 5: 提交**
  `git commit -m "feat(business): add refund request flow"`

### Task 6: 工单提交流程

**Files:**
- Create: `cs_service/app/modules/business/flows/ticket_create.py`
- Create: `cs_service/app/modules/business/actions/ticket.py`
- Test: `cs_service/tests/unit/business/test_ticket_create.py`

**Interfaces:**
- Consumes: `order.lookup`、`ticket.create`、可选 `refund.create`
- Produces: 工单类型/订单/描述/标题/优先级；`studentId` 派生；退款工单关联退款申请；AC-07/08/32。

- [ ] **Step 1: 写测试**
  覆盖：售后/投诉；退款工单缺少退款申请；`studentId` 派生/不匹配；非退款工单携带退款申请被拒；标题自动生成；确认后创建；重复提交。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/unit/business/test_ticket_create.py -v`
- [ ] **Step 3: 实现流程与动作**
  退款工单先确保退款申请；`studentId` 从明细取并校验；`ticketSource=customer_service`。
- [ ] **Step 4: 运行测试确认通过**
  同一命令。
- [ ] **Step 5: 提交**
  `git commit -m "feat(business): add ticket create flow"`

### Task 7: 转人工与无订单兜底

**Files:**
- Create: `cs_service/app/modules/business/flows/handoff.py`
- Create: `cs_service/app/modules/business/actions/handoff.py`
- Test: `cs_service/tests/unit/business/test_handoff.py`

**Interfaces:**
- Consumes: `ticket.create`、`cs_handoff_record`、`cs_system_config.handoff.contact`
- Produces: `HandoffResult(created/no_ticket/failed)`；AC-16/17。

- [ ] **Step 1: 写测试**
  覆盖：有订单建工单；无订单 no_ticket；联系方式已配置/未配置；工单创建失败；记录原因/摘要。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/unit/business/test_handoff.py -v`
- [ ] **Step 3: 实现转人工**
  有明细→建工单；无明细→no_ticket + 联系方式；失败不伪装成功；写 `cs_handoff_record`。
- [ ] **Step 4: 运行测试确认通过**
  同一命令。
- [ ] **Step 5: 提交**
  `git commit -m "feat(business): add handoff and no-order fallback"`

### Task 8: 业务验收

**Files:**
- Create: `cs_service/tests/acceptance/test_business_acceptance.py`

**Interfaces:**
- Consumes: 全部业务流程、fake edu-data
- Produces: AC-01～08、16/17/32/33/34 的验收用例。

- [ ] **Step 1: 写测试**
  覆盖：五个典型场景 + 越权/重复/超限/无订单。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/acceptance/test_business_acceptance.py -v`
- [ ] **Step 3: 补齐测试夹具**
  使用 fake 业务数据；不调用真实写接口。
- [ ] **Step 4: 运行测试确认通过**
  同一命令。
- [ ] **Step 5: 提交**
  `git commit -m "test(business): add business acceptance tests"`

---

## 6. 验收映射

| AC | 本模块覆盖 |
|---|---|
| AC-01 课程咨询 | Task 2 |
| AC-02 订单查询 | Task 3 |
| AC-03 订单越权 | Task 3 |
| AC-04 学习进度 | Task 4 |
| AC-05 退款申请 | Task 5 |
| AC-06 退款不可退 | Task 5 |
| AC-07 工单提交 | Task 6 |
| AC-08 退款类工单 | Task 6 |
| AC-16/17 转人工 | Task 7 |
| AC-32 服务鉴权 | Task 6 / Task 7 |
| AC-33 累计退款 | Task 5 |
| AC-34 同号订单 | Task 3 |

---

## 7. 风险与开放问题

| 风险 | 影响 | 对策 |
|---|---|---|
| 退款资格与写入不一致 | 超额/重复退款 | 服务端累计校验 + 写前回查 + 幂等 |
| 工单必填字段遗漏 | 422 | `studentId` 从明细派生并校验 |
| 退款工单链路复杂 | 失败点多 | 分步确认；退款申请失败不建工单 |
| 无订单联系方式缺失 | 转人工体验差 | 兜底文案 + 告警；运营后补 |
| 同号/多明细 | 选错对象 | 展示候选，不自动选择 |

---

## 8. 提交策略

- 每个任务一次提交；前缀 `feat(business)` / `test(business)`。
- 写操作测试必须覆盖重复提交与超时回查。
- 不提交真实订单/退款/工单数据。
