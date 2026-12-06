# 教育智能客服系统 模块计划书索引

| 项目 | 内容 |
|---|---|
| 文档定位 | 模块级实施计划索引，不包含代码 |
| 需求基线 | `docs/prd/PROJECT_PRD.md` v1.0 |
| 编写日期 | 2026-12-06 |
| 状态 | 待评审 |
| 适用范围 | 智能客服服务、运营后台、演示页、edu-data 增量接口 |

---

## 1. 模块拆分

系统按"一个模块一份计划"拆分。每个模块计划都能独立产出可测试的软件增量，并与相邻模块通过明确接口协作。

| 序号 | 模块 | 计划文件 | 主要职责 | 需求映射 |
|---|---|---|---|---|
| 1 | 工程底座 | `foundation-plan.md` | 服务骨架、配置、数据库、迁移、公共响应/错误、鉴权依赖、测试夹具、健康检查 | PRD §6.4、§9、§10.1、§12、§14 |
| 2 | edu-data 集成 | `edudata-integration-plan.md` | 业务 API 客户端、错误映射、超时/重试、幂等、服务鉴权、8.3 增量接口 | PRD §8、§4、§8.5 |
| 3 | 模型接入 | `llm-gateway-plan.md` | 聊天/embedding/rerank 适配、配置、降级、用量记录、提示词安全边界 | FR-3.3、FR-10、§12.3 |
| 4 | 会话与消息 | `session-message-plan.md` | 会话、消息、token、SSE、业务对象消息、历史、状态、恢复、反馈 | FR-1、FR-7、§10.2 |
| 5 | 对话编排 | `conversation-orchestrator-plan.md` | 单回合上下文组装、轨道分发、结果汇总、上下文压缩、轨迹协作 | FR-1～6、§7.1、AC-01～17/29/30 |
| 6 | 意图与路由 | `intent-routing-plan.md` | 意图分类、规则层、澄清、路由、闲聊兜底、意图轨迹 | FR-2、FR-5、§12.4 |
| 7 | 检索 | `retrieval-plan.md` | 业务数据检索、FAQ、知识库、混合召回、引用、优先级、无命中 | FR-3 |
| 8 | 任务流引擎 | `task-flow-engine-plan.md` | 流程定义、槽位、状态机、确认、切换/恢复/取消、配置驱动执行 | FR-4.1、FR-4.7、FR-9 |
| 9 | 业务任务与转人工 | `business-flows-plan.md` | 课程咨询、订单、学习进度、退款、工单、转人工的具体业务规则 | FR-4.2～4.6、FR-6 |
| 10 | 知识库与运营后台 | `kb-admin-plan.md` | KB/FAQ、流程配置、模型配置、后台账号、审计、指标与轨迹查看 | FR-8、FR-9、FR-10、§10.3 |
| 11 | 可观测与安全 | `observability-security-plan.md` | trace、结构化日志、指标、限流、PII、审计、提示词注入防护、安全测试 | FR-12、§12 |
| 12 | 学员演示页与调试面板 | `demo-web-plan.md` | 学员页（对话/流式/业务对象/反馈）+ 调试面板（意图/任务/槽位/事件/原始响应） | FR-11、AC-11/13/28/29/31 |

---

## 2. 依赖关系与建议实施顺序

```text
foundation
  ├─ edudata-integration
  ├─ llm-gateway
  └─ observability-security（公共依赖，随各模块接入）
        │
        ├─ session-message
        │     └─ conversation-orchestrator
        │           ├─ intent-routing
        │           ├─ retrieval
        │           ├─ task-flow-engine
        │           │     └─ business-flows
        │           └─ llm-gateway
        └─ kb-admin（依赖 retrieval、llm-gateway、task-flow 的配置读取接口）
              └─ demo-web（学员页 + 调试面板，依赖 session、orchestrator、intent、retrieval、task-flow）
```

建议顺序：

1. `foundation`：先冻结公共契约、错误码、数据库与测试夹具。
2. `edudata-integration` + `llm-gateway`：两个外部依赖可以并行，先做契约与 fake。
3. `session-message`：打通会话、消息、SSE 骨架。
4. `intent-routing`：接入模型与规则，能路由到"检索"和"任务"。
5. `retrieval`：接通业务数据、FAQ、知识库。
6. `task-flow-engine`：通用任务引擎与配置校验。
7. `business-flows`：五个业务任务与转人工。
8. `conversation-orchestrator`：把意图、检索、任务、闲聊、转人工串成单回合闭环；可先用 fake 轨道起步，business-flows 完成后收口。
9. `kb-admin`：运营后台与发布闭环。
10. `observability-security`：按模块接入 trace/指标/安全测试，最后统一验收。
11. `demo-web`：联调与演示。

`observability-security` 虽然排在最后，但它的 trace 上下文、日志脱敏、限流依赖应在 foundation 阶段就预留接口；各模块实现时按计划接入，不要等到最后补。

---

## 3. 跨模块公共契约

以下契约在每个模块计划中重复出现，实现时以本节和 PRD 为准。

### 3.1 服务边界

- 客服服务是独立服务，只通过 HTTP 调用 edu-data；禁止直连 edu-data 的 MySQL。
- 用户级数据只以当前 `user_id` 为边界；任何模块不得提供"管理员视角查学员数据"的旁路。
- 客服库只保存会话、任务、配置、审计所需的 ID/快照；不复制订单、支付、学习明细作为第二数据源。

### 3.2 响应与错误

- 对外统一响应 `{code, message, data}`；成功 `code = 0`；业务错误 `code` 为字符串。
- 错误码以 PRD §10.4 为基线；新增错误码必须先在 `foundation` 的错误码表中注册。
- 上游错误不直接透传给学员；由 `edudata-integration` 映射为用户话术。

### 3.3 鉴权

- 学员：生产由受信网关注入签名身份；演示只允许白名单账号 + access code；会话 token 绑定 `user_id`。
- 管理端：用户名/密码 + JWT + RBAC；密码强哈希；登录失败锁定。
- 服务间：`X-Service-Key`；可选 `X-Operator-User-Id` 仅用于审计。
- 任何模块都不得信任请求体中的 `userId` 覆盖已认证身份。

### 3.4 数据与格式

- 时间语义 `Asia/Shanghai`；日期时间 `YYYY-MM-DD HH:mm:ss`；日期 `YYYY-MM-DD`；时间 `HH:mm:ss`。
- 金额两位小数；对外 number。
- 分页 `pageNo`/`pageSize`，默认 20，最大 100。
- 逻辑删除统一 `yn`；查询默认 `yn = 1`。
- 业务编号（订单、退款、工单）由 edu-data 生成；客服系统只保存引用。

### 3.5 写操作

- 退款申请、工单创建必须：二次确认 + 幂等键 + 结果回执 + 审计。
- 写操作超时不得直接判定失败；先按幂等键或业务条件回查。
- 同一明细已有处理中退款时，不得再次提交。

### 3.6 配置驱动

- 任务流程、FAQ、知识库、模型参数都通过配置/后台管理；核心代码只实现引擎。
- 流程发布生成版本；执行中的任务使用创建时的版本快照。
- API 绑定只能从允许清单选择，不能配置任意 URL。

### 3.7 测试与提交

- 每个任务先写测试、确认失败、再实现、确认通过、提交。
- 测试使用 fake edu-data / fake LLM，不依赖真实外部服务；集成测试单独标记。
- 提交信息使用 `feat(module): ...` / `fix(module): ...` / `test(module): ...` / `docs(module): ...`。
- 不提交 `.env`、密钥、真实用户数据。

---

## 4. 模块边界与数据归属

| 资源 | 归属模块 | 说明 |
|---|---|---|
| `cs_session`、`cs_message`、`cs_feedback`、`cs_idempotency_record` | session-message | 会话、消息、幂等与反馈 |
| `cs_intent_log` | intent-routing | 意图候选、置信度、路由轨迹 |
| `cs_task_instance`、`cs_task_event` | task-flow-engine | 任务状态、槽位、栈、事件 |
| `TurnContext`、`TurnResult` | conversation-orchestrator | 单回合内存对象，不持久化业务明细 |
| `cs_handoff_record` | business-flows | 转人工结果与工单引用 |
| `cs_kb_category`、`cs_kb_article`、`cs_kb_article_version`、`cs_faq`、`cs_faq_variant` | kb-admin | 知识库与 FAQ 内容 |
| `cs_flow_definition`、`cs_flow_version` | kb-admin（存储）/ task-flow-engine（读取） | 流程配置与版本 |
| `cs_model_config`、`cs_system_config` | kb-admin（存储）/ llm-gateway（读取） | 模型与系统配置 |
| `cs_admin_user`、`cs_admin_audit_log` | kb-admin | 后台账号与审计 |
| `cs_api_call_log` | observability-security | 上游调用日志 |
| `cs_metric_daily`（可选） | observability-security | 日聚合指标 |
| 业务 API 客户端与 8.3 增量接口 | edudata-integration | 只做传输与契约，不做业务规则 |
| 具体退款/工单/转人工规则 | business-flows | 组合任务流与业务适配器 |

---

## 5. 验收映射

全部 34 条 AC 的归属如下，详细验证步骤见各模块计划：

| AC | 主要归属模块 |
|---|---|
| AC-01 课程咨询 | business-flows + retrieval |
| AC-02 订单查询 | business-flows + edudata-integration |
| AC-03 订单越权 | edudata-integration + session-message |
| AC-04 学习进度 | business-flows + retrieval |
| AC-05 退款申请 | business-flows + edudata-integration |
| AC-06 退款不可退 | business-flows |
| AC-07 工单提交 | business-flows |
| AC-08 退款类工单 | business-flows |
| AC-09 流程切换 | task-flow-engine |
| AC-10 流程取消 | task-flow-engine |
| AC-11 业务对象消息 | session-message + demo-web |
| AC-12 意图澄清 | intent-routing |
| AC-13 流式响应 | session-message + demo-web |
| AC-14 会话恢复 | session-message |
| AC-15 闲聊兜底 | intent-routing |
| AC-16 转人工（有订单） | business-flows |
| AC-17 转人工（无订单） | business-flows |
| AC-18 FAQ 命中 | retrieval |
| AC-19 知识库无命中 | retrieval |
| AC-20 配置新增流程 | task-flow-engine + kb-admin |
| AC-21 模型降级 | llm-gateway |
| AC-22 业务接口超时 | edudata-integration |
| AC-23 后台权限 | kb-admin |
| AC-24 后台审计 | kb-admin + observability-security |
| AC-25 限流 | observability-security |
| AC-26 提示词注入 | observability-security + retrieval |
| AC-27 可观测 | observability-security |
| AC-28 满意度 | session-message + demo-web |
| AC-29 非流式/历史/状态 | session-message + demo-web |
| AC-30 执行中切换 | task-flow-engine |
| AC-31 演示权限 | session-message + demo-web |
| AC-32 服务鉴权 | edudata-integration |
| AC-33 累计退款 | business-flows + edudata-integration |
| AC-34 同号订单 | business-flows + edudata-integration |

---

## 6. 计划书使用方式

1. 先评审本索引的模块拆分、边界和依赖顺序。
2. 每个模块计划包含：目标、边界、接口、数据、文件结构、任务分解、验收映射、风险。
3. 每个任务都是"测试先行 → 确认失败 → 实现 → 确认通过 → 提交"的闭环。
4. 计划中的接口名、字段名、端点、错误码是跨模块契约，不允许实现时擅自改名；如需调整，先改 PRD 或本索引并通知相邻模块。
5. 计划不包含代码；实现阶段由研发按计划任务落地。

---

## 7. 当前未决事项

以下事项不阻塞模块计划，但会影响联调或验收节奏：

| 编号 | 事项 | 影响模块 | 当前处理 |
|---|---|---|---|
| O-1 | 无订单场景人工联系方式 | business-flows | 使用统一兜底文案 + 配置告警；内容后补 |
| O-2 | FAQ/知识库生产内容 | retrieval / kb-admin | 测试夹具先行；生产内容后补 |
| O-3 | embedding 服务选型 | llm-gateway / retrieval | 默认关键词检索；向量适配器后接 |
| O-4 | 200 条意图评测集 | intent-routing | 功能验收不等评测集；准确率指标后测 |
| O-5 | edu-data 8.3 增量接口排期 | edudata-integration | 计划包含实现任务；联调用真实接口 |

---

**索引结束**
