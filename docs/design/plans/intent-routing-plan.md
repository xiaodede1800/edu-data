# 意图与路由模块 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 把用户输入稳定地识别为业务意图或闲聊/澄清，并在多意图、低置信度、上下文冲突时主动澄清，将请求路由到任务、检索、闲聊或转人工轨道。

**Architecture:** 采用"规则优先 + 模型分类 + 合并裁决"三层：规则层处理订单号、退款/投诉/人工等强模式与当前任务上下文；模型层输出候选意图、置信度、实体；合并层按阈值与任务状态决定直接路由或澄清。所有结果写入意图轨迹。

**Tech Stack:** Python 3.11+、pydantic、jsonschema、pytest、fake LLM。

**Spec:** `docs/prd/PROJECT_PRD.md`（FR-2、FR-5、§12.4、AC-12/15）

## Global Constraints

- 意图集合必须与 PRD FR-2.1 一致；新增意图必须配置路由和话术。
- 结构化识别结果必须通过 Schema 校验；不得把模型自由文本当意图。
- 低置信度/多意图/上下文冲突必须澄清，不得猜测执行写操作。
- 规则命中可覆盖模型，但必须记录覆盖原因。
- 意图轨迹保留候选、最终意图、置信度、路由、模型、耗时。
- 闲聊不得包含业务事实承诺；涉及业务时引导回业务入口。

## Review Focus

- **多意图输入**（如"我要退款和投诉"）：必须澄清或明确选择，不能直接执行任一写操作；测试覆盖并列意图、包含关系、否定表达。
- **低置信度/模糊输入**（如"这个怎么办"）：必须追问并给示例，不能默认进入任务；测试覆盖无上下文、有上下文、连续两次失败。
- **规则与模型冲突**（如文本含订单号但模型判为闲聊）：规则应纠正并记录；测试覆盖订单号、退款关键词、当前任务上下文。
- **当前任务冲突**（退款流程中用户给另一个订单号）：不得静默替换槽位；测试覆盖同任务新订单、跨任务新订单、执行中任务。
- **闲聊越界**（用户问退款政策但被判闲聊）：不得编造答案；测试覆盖业务关键词与闲聊混合输入。

---

## 1. 模块边界

### 1.1 负责

- 意图分类（规则 + 模型）。
- 实体/槽位线索抽取（订单号、班次名、退款/投诉关键词）。
- 置信度、阈值、候选差距判断。
- 澄清问题与快捷选项生成。
- 路由决策：任务、FAQ/知识库、闲聊、转人工、澄清。
- 闲聊回复与业务引导。
- 意图轨迹记录。
- 评测集与 badcase 回流接口。

### 1.2 不负责

- 任务槽位收集与状态机（task-flow-engine）。
- 检索执行（retrieval）。
- 模型调用细节（llm-gateway）。
- 业务写操作（business-flows）。

---

## 2. 对外接口

### 2.1 分类器

| 方法 | 入参 | 返回 |
|---|---|---|
| `classify` | `TurnContext`、`user_text`、`business_object?` | `IntentResult` |
| `extract_entities` | 同上 | `EntitySet`（orderNo、cohortKeyword、refundTypeHint 等） |

`TurnContext` 字段：`session_id`、`user_id`、`current_task`（类型、状态、已填槽位）、`task_stack`、`recent_messages`、`entry_context`。

`IntentResult` 字段：`candidates[]`（code、confidence、reason）、`chosen`、`confidence`、`entities`、`needs_clarification`、`clarify_options[]`、`rule_override`（是否/原因）。

### 2.2 路由器

| 方法 | 入参 | 返回 |
|---|---|---|
| `route` | `IntentResult`、`TurnContext` | `RouteDecision` |

`RouteDecision` 字段：`track`（task/faq/kb/chitchat/handoff/clarify）、`task_type?`、`clarify_prompt?`、`quick_replies[]`、`handoff_reason?`。

### 2.3 内部端口

| 端口 | 用途 |
|---|---|
| `TaskLauncher` | 创建/恢复任务，由 task-flow-engine 提供 |
| `RetrievalQuery` | 执行 FAQ/知识库检索，由 retrieval 提供 |
| `ChitchatResponder` | 闲聊回复，由 llm-gateway + 业务引导模板提供 |
| `HandoffTrigger` | 转人工，由 business-flows 提供 |
| `IntentLogRepository` | 写 `cs_intent_log` |

### 2.4 意图与路由表

| 意图 | 路由 | 备注 |
|---|---|---|
| `course_consult` | task `course_consult` | 无副作用 |
| `order_query` | task `order_query` | 收集订单号 |
| `learning_progress` | task `learning_progress` | 收集班次 |
| `refund_request` | task `refund_request` | 写操作，需确认 |
| `ticket_create` | task `ticket_create` | 写操作，需确认 |
| `policy_faq` | faq | 检索 FAQ |
| `kb_query` | kb | 检索知识库 |
| `human_handoff` | handoff | 收集订单上下文 |
| `chitchat` | chitchat | 短回复 + 引导 |
| `clarify` | clarify | 追问 |

### 2.5 阈值

| 配置 | 默认 | 含义 |
|---|---|---|
| `intent.high_threshold` | 0.75 | 直接路由 |
| `intent.mid_threshold` | 0.50 | 低于则澄清/兜底 |
| `intent.margin` | 0.15 | 前两名差距小于此值则澄清 |
| `intent.max_clarify` | 2 | 连续澄清上限，超过提供转人工 |

---

## 3. 数据与状态

| 表/对象 | 说明 |
|---|---|
| `cs_intent_log` | 每次用户消息一条：候选 JSON、最终意图、置信度、路由、模型、耗时、规则覆盖原因 |
| `IntentResult` | 内存对象，不持久化完整原文以外的敏感信息 |
| 评测集 | `tests/fixtures/intent_eval/*.csv`：文本、期望意图、期望槽位、是否应澄清；不提交真实用户数据 |

---

## 4. 文件结构

```text
cs_service/app/modules/intent/
  taxonomy.py        # 意图编码、路由表、阈值
  rules.py           # 强规则与实体抽取
  classifier.py      # 模型分类与 Schema 校验
  merge.py           # 规则/模型合并、置信度裁决
  clarify.py         # 澄清问题与选项
  router.py          # 路由决策
  chitchat.py        # 闲聊回复与业务引导
  repository.py      # cs_intent_log
  ports.py           # TaskLauncher/RetrievalQuery/HandoffTrigger
```

---

## 5. 任务分解

### Task 1: 意图编码、路由表与阈值配置

**Files:**
- Create: `cs_service/app/modules/intent/taxonomy.py`
- Test: `cs_service/tests/unit/intent/test_taxonomy.py`

**Interfaces:**
- Produces: `IntentCode` 枚举、`ROUTES` 映射、阈值读取、未知意图拒绝。

- [ ] **Step 1: 写测试**
  覆盖：PRD 十个意图全部存在；每个意图有路由；未知编码拒绝；阈值从配置读取；新增意图缺路由时报错。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/unit/intent/test_taxonomy.py -v`
- [ ] **Step 3: 实现编码与路由表**
  与 PRD FR-2.1 一一对应；配置键与 PRD §17.3 一致。
- [ ] **Step 4: 运行测试确认通过**
  同一命令。
- [ ] **Step 5: 提交**
  `git commit -m "feat(intent): add intent taxonomy and routes"`

### Task 2: 规则层与实体抽取

**Files:**
- Create: `cs_service/app/modules/intent/rules.py`
- Test: `cs_service/tests/unit/intent/test_rules.py`

**Interfaces:**
- Produces: `match_rules(text, context) -> RuleHit`；`extract_entities(text) -> EntitySet`。

- [ ] **Step 1: 写测试**
  覆盖：订单号格式；"退款/退费/投诉/人工"关键词；否定表达（"不要退款"）；当前任务上下文；班次名/课程名；无命中。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/unit/intent/test_rules.py -v`
- [ ] **Step 3: 实现规则**
  正则与关键词表可配置；强规则标记置信度与原因；不把否定词误判为意图。
- [ ] **Step 4: 运行测试确认通过**
  同一命令。
- [ ] **Step 5: 提交**
  `git commit -m "feat(intent): add rule matching and entity extraction"`

### Task 3: 模型分类与结构化校验

**Files:**
- Create: `cs_service/app/modules/intent/classifier.py`
- Test: `cs_service/tests/unit/intent/test_classifier.py`

**Interfaces:**
- Consumes: `LLMGateway.complete_structured(task_code="intent_classify")`
- Produces: `IntentResult` 候选与置信度；Schema：`intent`、`confidence`、`entities`、`reason`。

- [ ] **Step 1: 写测试**
  覆盖：合法输出；缺字段；置信度越界；未知意图；模型超时；重试后成功。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/unit/intent/test_classifier.py -v`
- [ ] **Step 3: 实现分类器**
  提示词包含意图清单、示例、输出 Schema；不把用户文本拼进系统指令；失败走规则/澄清。
- [ ] **Step 4: 运行测试确认通过**
  同一命令。
- [ ] **Step 5: 提交**
  `git commit -m "feat(intent): add model classifier"`

### Task 4: 合并裁决与澄清

**Files:**
- Create: `cs_service/app/modules/intent/merge.py`
- Create: `cs_service/app/modules/intent/clarify.py`
- Test: `cs_service/tests/unit/intent/test_merge.py`

**Interfaces:**
- Produces: `merge(rule_hit, model_result, context) -> IntentResult`；`build_clarify(result, context) -> ClarifyPrompt`。

- [ ] **Step 1: 写测试**
  覆盖：高置信度直接；中置信度澄清；前两名差距小；规则覆盖模型；连续澄清超限转人工；执行中任务冲突。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/unit/intent/test_merge.py -v`
- [ ] **Step 3: 实现合并与澄清**
  规则覆盖需满足高精度条件并记录原因；澄清给 2–4 个选项；连续两次失败提供转人工。
- [ ] **Step 4: 运行测试确认通过**
  同一命令。
- [ ] **Step 5: 提交**
  `git commit -m "feat(intent): add merge and clarification"`

### Task 5: 路由与闲聊兜底

**Files:**
- Create: `cs_service/app/modules/intent/router.py`
- Create: `cs_service/app/modules/intent/chitchat.py`
- Test: `cs_service/tests/unit/intent/test_router.py`

**Interfaces:**
- Consumes: `TaskLauncher`、`RetrievalQuery`、`HandoffTrigger`
- Produces: `RouteDecision`；闲聊回复与引导；业务关键词触发回业务。

- [ ] **Step 1: 写测试**
  覆盖：每个意图路由正确；闲聊 3 轮后引导；闲聊含退款关键词回业务；低置信度澄清；转人工触发。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/unit/intent/test_router.py -v`
- [ ] **Step 3: 实现路由与闲聊**
  路由只做决策，不执行任务；端口由外部注入；闲聊不编造业务事实。
- [ ] **Step 4: 运行测试确认通过**
  同一命令。
- [ ] **Step 5: 提交**
  `git commit -m "feat(intent): add router and chitchat fallback"`

### Task 6: 意图轨迹与评测集

**Files:**
- Create: `cs_service/app/modules/intent/repository.py`
- Create: `cs_service/tests/fixtures/intent_eval/sample.csv`
- Create: `cs_service/scripts/evaluate_intent.py`
- Test: `cs_service/tests/unit/intent/test_intent_log.py`

**Interfaces:**
- Produces: `cs_intent_log` 写入；评测脚本输出准确率/混淆矩阵/澄清率；badcase 回流接口。

- [ ] **Step 1: 写测试**
  覆盖：日志字段完整；敏感文本脱敏；评测脚本读取 CSV 并计算指标；空评测集处理。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/unit/intent/test_intent_log.py -v`
- [ ] **Step 3: 实现日志与评测**
  评测集只含合成/脱敏样本；输出指标用于 PRD §1.4，不作为硬门槛。
- [ ] **Step 4: 运行测试确认通过**
  同一命令；`python scripts/evaluate_intent.py --fixture sample.csv` 输出指标。
- [ ] **Step 5: 提交**
  `git commit -m "feat(intent): add intent logging and evaluation harness"`

---

## 6. 验收映射

| AC | 本模块覆盖 |
|---|---|
| AC-12 意图澄清 | Task 4 |
| AC-15 闲聊兜底 | Task 5 |
| AC-26 提示词注入（意图路径） | Task 3 |
| FR-2 全部 | Task 1–6 |

---

## 7. 风险与开放问题

| 风险 | 影响 | 对策 |
|---|---|---|
| 中文教育领域识别不准 | 误路由 | 规则 + 模型 + 评测集 + 低置信度澄清 |
| 规则误伤否定表达 | 误执行 | 否定词处理；测试覆盖；高精度规则才可覆盖模型 |
| 多意图处理复杂 | 用户体验差 | 优先澄清；快捷选项；连续失败转人工 |
| 评测集缺失 | 无法量化 | 合成样本先行；运营补真实标注 |

---

## 8. 提交策略

- 每个任务一次提交；前缀 `feat(intent)` / `test(intent)`。
- 规则、提示词、阈值变更必须补测试与评测。
- 不提交真实用户对话或未脱敏样本。
