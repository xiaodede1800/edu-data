# 可观测与安全模块 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 为客服系统提供端到端 trace、结构化日志、指标、审计、限流、PII 脱敏和提示词注入防护，使每次对话可追踪、每次写操作可审计、每个用户的数据边界可验证。

**Architecture:** 以请求上下文 `traceId` 为主线，通过中间件、依赖和显式埋点串联意图、检索、模型、业务 API、持久化；日志、指标、审计分别走独立接口；安全策略集中在 `security` 模块，业务模块只调用统一函数，不各自实现脱敏/限流/白名单。

**Tech Stack:** Python 3.11+、FastAPI、structlog 或标准 logging、prometheus-client（可选）、MySQL 8、pytest。

**Spec:** `docs/prd/PROJECT_PRD.md`（FR-12、§12、AC-25/26/27）

## Global Constraints

- 每个请求必须有 `traceId`；没有则生成，合法则复用；贯穿日志、错误、指标、审计。
- 日志、管理端响应、错误信息不得出现明文密钥、完整手机号/邮箱、完整支付账号。
- 限流默认单会话 30 条/分钟、单用户 5 会话/分钟；超限返回 `CS_RATE_LIMITED`。
- 审计只追加、不修改；保留至少 1 年；失败/越权操作也要记录。
- 工具白名单、系统提示、权限不因检索内容/用户输入改变。
- 指标口径以 PRD §12.4/§1.4 为准；不以单次手工样本代替压测。

## Review Focus

- **PII 泄露**：日志、错误、管理端列表、trace 详情都可能泄露手机号/邮箱/姓名；测试覆盖每个出口。
- **trace 断裂**：异步任务、SSE、外部调用、后台任务可能丢失 traceId；测试覆盖跨模块与后台。
- **限流误伤/绕过**：多实例、SSE 长连接、登录接口可能绕过或误伤；测试覆盖单会话、单用户、管理端。
- **审计缺失**：权限拒绝、发布失败、写操作超时也必须有记录；测试覆盖成功/失败/越权。
- **提示词注入**：检索片段/用户输入不能改变工具白名单或系统指令；测试覆盖注入样本、工具伪造、输出泄露。

---

## 1. 模块边界

### 1.1 负责

- trace 上下文与跨模块传播。
- 结构化日志与 PII 掩码。
- 指标注册、采集、聚合口径。
- 上游 API 调用日志。
- 审计事件接口与查询基础。
- 限流（会话、用户、管理端登录）。
- 安全策略：工具白名单、输出过滤、注入检测辅助。
- 安全测试与验收。

### 1.2 不负责

- 业务审计内容（由各业务模块调用审计接口）。
- 后台审计页面（kb-admin）。
- 模型安全提示词内容（llm-gateway 实现包装，本模块定义策略与测试）。
- 基础设施监控/告警平台部署。

---

## 2. 对外接口

### 2.1 trace

| 方法 | 入参 | 返回 |
|---|---|---|
| `start_trace` | `request_id?`、`session_id?` | `TraceContext(trace_id, span_id)` |
| `current_trace` | — | 当前上下文 |
| `start_span` | `name`、`attributes?` | `Span`，支持结束与耗时 |
| `inject_trace_headers` | 外部请求头 | 带 `X-Request-Id`/trace 头 |

### 2.2 日志

| 方法 | 入参 | 说明 |
|---|---|---|
| `log_event` | `level`、`event`、`fields` | JSON 结构化；自动注入 trace/session/user（脱敏） |
| `mask_pii` | `text` | 手机号、邮箱、姓名、支付账号掩码 |
| `sanitize_fields` | `dict` | 按字段名/正则脱敏 |

### 2.3 指标

| 指标 | 类型 | 标签 |
|---|---|---|
| `cs_messages_total` | counter | intent、route、channel |
| `cs_sessions_active` | gauge | — |
| `cs_task_started_total` | counter | task_type |
| `cs_task_completed_total` | counter | task_type、status |
| `cs_clarify_total` | counter | reason |
| `cs_handoff_total` | counter | reason、status |
| `cs_llm_latency_ms` | histogram | task_code、degraded |
| `cs_llm_tokens_total` | counter | model、task_code |
| `cs_business_api_latency_ms` | histogram | method、path、status |
| `cs_faq_hit_total` / `cs_kb_hit_total` | counter | hit/no_hit |
| `cs_feedback_score` | histogram | 1–5，CSAT 口径 |
| `cs_containment_total` | counter | contained/handoff/ticket |
| `cs_first_token_latency_ms` | histogram | channel |
| `cs_error_total` | counter | code、module |

### 2.4 审计

| 方法 | 入参 |
|---|---|
| `audit` | `actor_type`、`actor_id`、`action`、`target_type`、`target_id`、`before`、`after`、`result`、`ip` |
| `query_audit` | 过滤条件（后台用） |

### 2.5 限流

| 方法 | 入参 | 返回 |
|---|---|---|
| `check_rate_limit` | `key_type`、`key`、`limit`、`window_seconds` | `allowed`、`remaining`、`retry_after` |

实现：进程内令牌桶/滑动窗口；配置 Redis 时可共享计数；未配置时按单实例并在文档标注。

### 2.6 安全策略

| 方法/常量 | 说明 |
|---|---|
| `ALLOWED_TOOLS` | 动作绑定白名单（与 task-flow 共用） |
| `assert_tool_allowed` | 非白名单直接拒绝并审计 |
| `filter_model_output` | 去除系统提示、密钥模式、内部错误码 |
| `detect_injection` | 标记可疑指令（辅助，不单独作为拦截依据） |

---

## 3. 数据与状态

| 表/存储 | 说明 |
|---|---|
| `cs_api_call_log` | `session_id`、`task_id`、`method`、`path`、`status_code`、`error_code`、`latency_ms`、`idempotency_key`、`created_at` |
| `cs_metric_daily`（可选） | 日期、指标键、维度、值；由聚合任务写入 |
| 日志文件/采集 | 结构化 JSON，默认保留 30 天 |
| 审计日志 | `cs_admin_audit_log` + 业务审计事件，保留 1 年 |

---

## 4. 文件结构

```text
cs_service/app/observability/
  context.py        # trace 上下文（foundation 已建，本模块扩展 span）
  logging.py        # 结构化日志与脱敏
  metrics.py        # 指标注册与采集
  api_log.py        # 上游调用日志
  audit.py          # 审计接口
  rate_limit.py     # 限流
  security.py       # 工具白名单、输出过滤、注入检测
  middleware.py     # trace/限流/异常中间件
```

---

## 5. 任务分解

### Task 1: trace 与 span 传播

**Files:**
- Modify: `cs_service/app/observability/context.py`
- Create: `cs_service/app/observability/middleware.py`
- Test: `cs_service/tests/unit/observability/test_trace.py`

**Interfaces:**
- Produces: `TraceContext`、`start_span`、`inject_trace_headers`；跨模块/异步任务传播。

- [ ] **Step 1: 写测试**
  覆盖：无头生成；合法头复用；跨异步任务保持；SSE 保持；外部调用带 trace 头；后台任务生成新 trace 并关联来源。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/unit/observability/test_trace.py -v`
- [ ] **Step 3: 实现 trace**
  contextvars；中间件注入；span 记录耗时与属性；不记录敏感字段。
- [ ] **Step 4: 运行测试确认通过**
  同一命令。
- [ ] **Step 5: 提交**
  `git commit -m "feat(observability): add trace and span propagation"`

### Task 2: 结构化日志与 PII 脱敏

**Files:**
- Modify: `cs_service/app/observability/logging.py`
- Test: `cs_service/tests/unit/observability/test_logging.py`

**Interfaces:**
- Produces: `log_event`、`mask_pii`、`sanitize_fields`；JSON 日志字段约定。

- [ ] **Step 1: 写测试**
  覆盖：手机号/邮箱/姓名/支付账号掩码；嵌套字段；密钥字段；日志包含 traceId；异常堆栈不泄露请求体。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/unit/observability/test_logging.py -v`
- [ ] **Step 3: 实现日志**
  统一 formatter；字段白名单/黑名单；异常信息脱敏。
- [ ] **Step 4: 运行测试确认通过**
  同一命令。
- [ ] **Step 5: 提交**
  `git commit -m "feat(observability): add structured logging and pii masking"`

### Task 3: 指标注册与采集

**Files:**
- Create: `cs_service/app/observability/metrics.py`
- Test: `cs_service/tests/unit/observability/test_metrics.py`

**Interfaces:**
- Produces: 指标常量与 `record_metric`；按 PRD §12.4 口径；可选 Prometheus 暴露。

- [ ] **Step 1: 写测试**
  覆盖：计数器/直方图/仪表；标签基数限制；错误计数；延迟分桶；未初始化时不崩溃。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/unit/observability/test_metrics.py -v`
- [ ] **Step 3: 实现指标**
  统一注册；标签白名单；不在标签中放用户 ID/订单号。
- [ ] **Step 4: 运行测试确认通过**
  同一命令。
- [ ] **Step 5: 提交**
  `git commit -m "feat(observability): add metrics"`

### Task 4: 上游调用日志与审计接口

**Files:**
- Create: `cs_service/app/observability/api_log.py`
- Create: `cs_service/app/observability/audit.py`
- Test: `cs_service/tests/unit/observability/test_api_log_audit.py`

**Interfaces:**
- Produces: `record_api_call`、`audit`、`query_audit`；追加写；失败也记录。

- [ ] **Step 1: 写测试**
  覆盖：成功/失败调用；耗时；错误码；审计成功/失败/越权；不可修改；查询过滤。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/unit/observability/test_api_log_audit.py -v`
- [ ] **Step 3: 实现日志与审计**
  统一入口；业务模块只调用接口；不记录完整请求体。
- [ ] **Step 4: 运行测试确认通过**
  同一命令。
- [ ] **Step 5: 提交**
  `git commit -m "feat(observability): add api call log and audit"`

### Task 5: 限流

**Files:**
- Create: `cs_service/app/observability/rate_limit.py`
- Test: `cs_service/tests/unit/observability/test_rate_limit.py`

**Interfaces:**
- Produces: `check_rate_limit(key_type, key, limit, window)`；单会话/单用户/登录限流；`CS_RATE_LIMITED`。

- [ ] **Step 1: 写测试**
  覆盖：会话 30/分钟；用户 5 会话/分钟；登录 5 次/15 分钟；窗口滑动；多实例共享（配置 Redis 时）；不误伤正常请求。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/unit/observability/test_rate_limit.py -v`
- [ ] **Step 3: 实现限流**
  进程内滑动窗口；Redis 可选；返回 `retry_after`；日志记录被限流键（脱敏）。
- [ ] **Step 4: 运行测试确认通过**
  同一命令。
- [ ] **Step 5: 提交**
  `git commit -m "feat(observability): add rate limiting"`

### Task 6: 工具白名单、输出过滤与注入检测

**Files:**
- Create: `cs_service/app/observability/security.py`
- Test: `cs_service/tests/unit/observability/test_security.py`

**Interfaces:**
- Produces: `ALLOWED_TOOLS`、`assert_tool_allowed`、`filter_model_output`、`detect_injection`。

- [ ] **Step 1: 写测试**
  覆盖：非白名单工具拒绝；系统提示/密钥模式过滤；注入样本标记；正常内容不误报；输出不含内部错误码。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/unit/observability/test_security.py -v`
- [ ] **Step 3: 实现安全策略**
  白名单与 task-flow 共用；过滤使用保守规则；注入检测只做标记，最终拦截由路由/工具层执行。
- [ ] **Step 4: 运行测试确认通过**
  同一命令。
- [ ] **Step 5: 提交**
  `git commit -m "feat(observability): add tool allowlist and output filtering"`

### Task 7: 安全与可观测验收

**Files:**
- Create: `cs_service/tests/acceptance/test_security_acceptance.py`
- Create: `cs_service/tests/acceptance/test_observability_acceptance.py`

**Interfaces:**
- Produces: AC-25/26/27 验收；跨用户、限流、注入、trace 完整。

- [ ] **Step 1: 写测试**
  覆盖：跨用户读取被拒；限流；注入不改变工具；trace 可查到意图/检索/模型/业务 API/耗时；日志无 PII。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/acceptance/test_security_acceptance.py ... -v`
- [ ] **Step 3: 补齐测试夹具**
  使用 fake 外部依赖；不调用真实用户数据。
- [ ] **Step 4: 运行测试确认通过**
  同一命令。
- [ ] **Step 5: 提交**
  `git commit -m "test(observability): add security and observability acceptance"`

---

## 6. 验收映射

| AC | 本模块覆盖 |
|---|---|
| AC-25 限流 | Task 5 |
| AC-26 提示词注入 | Task 6 / Task 7 |
| AC-27 可观测 | Task 1 / Task 3 / Task 4 / Task 7 |
| FR-12 全部 | Task 1–7 |
| §12.3 安全 | Task 2 / Task 5 / Task 6 |

---

## 7. 风险与开放问题

| 风险 | 影响 | 对策 |
|---|---|---|
| 日志 PII 泄露 | 合规风险 | 统一脱敏 + 测试 + 评审 |
| trace 跨异步丢失 | 排障困难 | contextvars + 显式传播 + 测试 |
| 多实例限流不准 | 绕过 | Redis 共享计数；未配置时标注单实例 |
| 注入检测误报 | 体验差 | 只标记不直接拦截；工具/路由层硬限制 |
| 审计量大 | 存储成本 | 分区/归档；保留期策略 |

---

## 8. 提交策略

- 每个任务一次提交；前缀 `feat(observability)` / `test(observability)`。
- 安全相关变更必须补测试与评审。
- 不提交真实日志、PII、密钥。
