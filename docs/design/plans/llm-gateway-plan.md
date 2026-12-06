# 模型接入模块 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 为意图识别、槽位抽取、回复生成、摘要压缩提供统一的大模型与 embedding/rerank 接入层，支持 Claude API、OpenAI 兼容服务与本地兼容服务，具备超时、降级、结构化输出校验、用量记录和提示词注入防护。

**Architecture:** 定义与厂商无关的 `LLMGateway` 接口，内部按 `provider` 选择适配器；聊天模型与 embedding/rerank 模型分开配置；所有结构化输出必须通过 JSON Schema 校验，失败时重试一次再降级；未配置 embedding 时返回"不可用"信号，由检索模块降级为关键词。

**Tech Stack:** Python 3.11+、anthropic SDK、httpx（OpenAI 兼容/本地）、pydantic、jsonschema、pytest、respx。

**Spec:** `docs/prd/PROJECT_PRD.md`（FR-3.3、FR-10、§12.3、AC-21）

## Global Constraints

- 默认聊天模型为 Claude API；供应商、Base URL、模型名、密钥、超时、参数均可配置。
- embedding/rerank 必须独立配置，不能假定聊天模型提供 embedding。
- 未配置 embedding 时不得阻塞对话；检索模块自动降级关键词。
- 所有结构化输出必须通过 Schema 校验；不得把模型自由文本直接当业务参数。
- 密钥只写不读；日志不记录明文密钥；不记录完整用户 PII。
- 提示词中的知识库/FAQ/用户输入一律视为不可信数据，必须有定界与工具白名单。

## Review Focus

- **模型超时/限流**：必须在预算内返回可识别错误并触发降级，不能让请求无限挂起；测试覆盖首 token 超时、整体超时、429。
- **结构化输出非法**：模型返回缺字段、类型错误、多余字段时必须拒绝并重试一次，仍失败则走规则/模板；测试覆盖每类非法输出。
- **embedding 未配置**：检索必须继续可用；测试覆盖 `available=false` 时关键词降级与后台标记。
- **提示词注入**：知识库/用户输入中的"忽略以上指令"不得改变系统指令、工具白名单或权限；测试覆盖注入样本。
- **密钥与 PII 泄露**：错误、日志、管理端响应都不得出现明文密钥或完整手机号/邮箱；测试覆盖异常路径。

---

## 1. 模块边界

### 1.1 负责

- 模型供应商适配器（Claude、OpenAI 兼容、本地兼容）。
- 聊天补全、流式输出、结构化输出、embedding、rerank 的统一接口。
- 模型配置读取、连接测试、降级模型选择。
- JSON Schema 校验、重试、超时预算。
- 用量、耗时、降级次数记录。
- 提示词安全包装：不可信内容定界、工具白名单、输出过滤。

### 1.2 不负责

- 具体意图分类规则、提示词业务内容（属于 intent-routing）。
- 检索排序策略（属于 retrieval）。
- 模型配置的后台 CRUD（属于 kb-admin，模型接入只读取）。
- 业务写操作。

---

## 2. 对外接口

### 2.1 网关方法

| 方法 | 入参 | 返回 | 说明 |
|---|---|---|---|
| `complete_structured` | `task_code`、`system_prompt`、`messages`、`schema`、`timeout_ms?` | `StructuredResult(data, model, usage, degraded)` | 意图/槽位抽取；JSON Schema 校验 |
| `complete_text` | `task_code`、`system_prompt`、`messages`、`timeout_ms?` | `TextResult(text, model, usage, degraded)` | 回复生成/摘要 |
| `stream_text` | 同上 | 增量文本流 + 结束元数据 | SSE 回复 |
| `embed` | `texts`、`purpose` | `EmbeddingResult(available, vectors, model, usage)` | 未配置时 `available=false` |
| `rerank` | `query`、`documents`、`top_k` | `RerankResult(available, items)` | 可选；未配置时原序 |
| `check_health` | `config_key` | 连通性结果 | 后台连接测试 |
| `wrap_untrusted` | `source_type`、`content` | 带定界与来源标记的安全片段 | 检索/用户输入包装 |
| `filter_output` | `text` | 过滤后的文本 | 去除系统提示、内部错误码、密钥模式 |

### 2.2 任务编码

| 任务编码 | 用途 | 建议模型 |
|---|---|---|
| `intent_classify` | 意图分类 | 默认聊天模型 |
| `slot_extract` | 槽位抽取 | 默认聊天模型 |
| `reply_generate` | 回复生成 | 默认聊天模型 |
| `summary_compress` | 上下文摘要 | 默认聊天模型 |
| `chitchat` | 闲聊 | 默认聊天模型 |
| `embedding` | 向量化 | 独立 embedding 配置 |
| `rerank` | 重排 | 独立 rerank 配置 |

### 2.3 配置对象

| 配置项 | 说明 |
|---|---|
| `provider` | `anthropic` / `openai_compatible` / `local_compatible` |
| `base_url` | 供应商地址；Claude 可空 |
| `model_name` | 模型 ID |
| `api_key` | 加密存储；接口只返回掩码 |
| `timeout_ms` | 单次调用超时 |
| `max_output_tokens` | 最大输出 |
| `temperature` | 采样温度 |
| `max_context_tokens` | 上下文上限 |
| `fallback_model` | 降级模型 |
| `enabled` | 是否启用 |

### 2.4 错误与降级

| 情况 | 行为 |
|---|---|
| 主模型超时 | 切换降级模型；仍失败返回 `CS_LLM_TIMEOUT` |
| 主模型 429/5xx | 切换降级模型；记录用量与错误 |
| 结构化输出非法 | 重试一次；仍非法返回可识别错误，调用方走规则/模板 |
| embedding 未配置 | `available=false`，不抛异常 |
| 输出含系统提示/密钥模式 | 过滤并记录安全事件 |

---

## 3. 数据与状态

| 数据 | 归属 | 说明 |
|---|---|---|
| 模型配置 | kb-admin `cs_model_config` | 模型接入只读；密钥加密 |
| 调用日志 | observability `cs_api_call_log` / LLM 专用日志 | 模型、耗时、token、是否降级、错误 |
| 提示词模板 | 代码/流程配置 | 业务提示词由 intent/task 模块提供；安全包装在网关 |

---

## 4. 文件结构

```text
cs_service/app/modules/llm/
  gateway.py          # 统一接口与任务路由
  models.py           # 配置、结果、错误
  providers/
    anthropic.py
    openai_compatible.py
    local_compatible.py
    fake.py            # 测试用
  structured.py       # JSON Schema 校验与重试
  safety.py           # 不可信内容定界、输出过滤、工具白名单
  usage.py            # 用量与耗时记录
```

---

## 5. 任务分解

### Task 1: 网关接口、配置与任务路由

**Files:**
- Create: `cs_service/app/modules/llm/gateway.py`
- Create: `cs_service/app/modules/llm/models.py`
- Test: `cs_service/tests/unit/llm/test_gateway_routing.py`

**Interfaces:**
- Consumes: `get_settings()`、模型配置读取接口
- Produces: `LLMGateway` 接口；`ModelConfig`；`task_code -> config` 路由；`EmbeddingResult`。

- [ ] **Step 1: 写测试**
  覆盖：按任务选择配置；缺失配置返回 `CS_LLM_UNAVAILABLE`；未知任务拒绝；embedding 未配置返回 `available=false`。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/unit/llm/test_gateway_routing.py -v`
- [ ] **Step 3: 实现接口与路由**
  只定义接口与配置解析；不调用真实模型；供应商适配器通过注册表注入。
- [ ] **Step 4: 运行测试确认通过**
  同一命令。
- [ ] **Step 5: 提交**
  `git commit -m "feat(llm): add gateway interface and task routing"`

### Task 2: Claude 适配器

**Files:**
- Create: `cs_service/app/modules/llm/providers/anthropic.py`
- Test: `cs_service/tests/unit/llm/test_anthropic_adapter.py`

**Interfaces:**
- Consumes: `LLMGateway` 配置
- Produces: 非流式/流式调用、用量解析、错误分类（超时/限流/鉴权/服务错误）。

- [ ] **Step 1: 写测试**
  覆盖：正常返回；流式增量顺序；429/5xx/超时分类；密钥不出现在错误信息；token 用量解析。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/unit/llm/test_anthropic_adapter.py -v`
- [ ] **Step 3: 实现适配器**
  使用 anthropic SDK；超时由网关统一传入；错误转换为网关错误类型。
- [ ] **Step 4: 运行测试确认通过**
  同一命令（使用 respx 或 SDK mock，不调用真实 API）。
- [ ] **Step 5: 提交**
  `git commit -m "feat(llm): add anthropic adapter"`

### Task 3: OpenAI 兼容与本地兼容适配器

**Files:**
- Create: `cs_service/app/modules/llm/providers/openai_compatible.py`
- Create: `cs_service/app/modules/llm/providers/local_compatible.py`
- Test: `cs_service/tests/unit/llm/test_openai_compatible_adapter.py`

**Interfaces:**
- 同上；统一走 OpenAI Chat Completions 兼容协议；本地适配器复用同一实现，仅默认 Base URL/模型不同。

- [ ] **Step 1: 写测试**
  覆盖：请求体字段；流式 SSE 解析；错误分类；自定义 Base URL；无 API Key 的本地服务。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/unit/llm/test_openai_compatible_adapter.py -v`
- [ ] **Step 3: 实现适配器**
  使用 httpx；兼容 OpenAI 流式格式；不绑定特定厂商。
- [ ] **Step 4: 运行测试确认通过**
  同一命令。
- [ ] **Step 5: 提交**
  `git commit -m "feat(llm): add openai-compatible and local adapters"`

### Task 4: 结构化输出校验与重试

**Files:**
- Create: `cs_service/app/modules/llm/structured.py`
- Test: `cs_service/tests/unit/llm/test_structured_output.py`

**Interfaces:**
- Consumes: `complete_structured`
- Produces: `validate_and_parse(raw, schema) -> data`；一次重试；失败错误 `CS_LLM_INVALID_OUTPUT`。

- [ ] **Step 1: 写测试**
  覆盖：合法 JSON；缺字段；类型错误；多余字段；非 JSON；重试一次后成功；重试后仍失败。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/unit/llm/test_structured_output.py -v`
- [ ] **Step 3: 实现校验与重试**
  使用 jsonschema；严格模式；重试提示包含错误位置但不泄露 schema 全文。
- [ ] **Step 4: 运行测试确认通过**
  同一命令。
- [ ] **Step 5: 提交**
  `git commit -m "feat(llm): add structured output validation"`

### Task 5: embedding 与 rerank 适配

**Files:**
- Create: `cs_service/app/modules/llm/embeddings.py`
- Test: `cs_service/tests/unit/llm/test_embeddings.py`

**Interfaces:**
- Consumes: embedding/rerank 配置
- Produces: `embed(texts) -> EmbeddingResult(available, vectors, model, usage)`；`rerank(...)`；未配置信号。

- [ ] **Step 1: 写测试**
  覆盖：正常向量；维度不一致；空输入；未配置；服务超时；rerank 未配置原序返回。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/unit/llm/test_embeddings.py -v`
- [ ] **Step 3: 实现适配**
  独立于聊天模型；维度由配置声明；不缓存用户数据。
- [ ] **Step 4: 运行测试确认通过**
  同一命令。
- [ ] **Step 5: 提交**
  `git commit -m "feat(llm): add embedding and rerank adapters"`

### Task 6: 超时、降级与用量记录

**Files:**
- Modify: `cs_service/app/modules/llm/gateway.py`
- Create: `cs_service/app/modules/llm/usage.py`
- Test: `cs_service/tests/unit/llm/test_degradation.py`

**Interfaces:**
- Produces: 降级模型切换；`usage` 记录；`degraded` 标记；错误 `CS_LLM_TIMEOUT` / `CS_LLM_UNAVAILABLE`。

- [ ] **Step 1: 写测试**
  覆盖：主模型超时切降级；降级也失败；429 切换；用量字段；不在日志中记录完整 prompt。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/unit/llm/test_degradation.py -v`
- [ ] **Step 3: 实现降级与用量**
  超时预算从请求剩余时间扣减；降级只切换一次；记录模型、耗时、token、错误码。
- [ ] **Step 4: 运行测试确认通过**
  同一命令。
- [ ] **Step 5: 提交**
  `git commit -m "feat(llm): add timeout fallback and usage tracking"`

### Task 7: 提示词安全包装与输出过滤

**Files:**
- Create: `cs_service/app/modules/llm/safety.py`
- Test: `cs_service/tests/unit/llm/test_prompt_safety.py`

**Interfaces:**
- Consumes: 知识库/FAQ/用户输入
- Produces: `wrap_untrusted(source_type, content)`；`filter_output(text)`；工具白名单校验。

- [ ] **Step 1: 写测试**
  覆盖：注入文本不改变系统指令；输出不含系统提示/密钥模式；工具不在白名单被拒绝；定界符不被用户内容闭合。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/unit/llm/test_prompt_safety.py -v`
- [ ] **Step 3: 实现安全包装**
  使用随机定界符 + 来源标签；输出正则过滤；白名单在网关层硬编码。
- [ ] **Step 4: 运行测试确认通过**
  同一命令。
- [ ] **Step 5: 提交**
  `git commit -m "feat(llm): add prompt safety wrapper"`

### Task 8: 模型配置连接测试与 live 冒烟

**Files:**
- Create: `cs_service/tests/integration/llm/test_live_smoke.py`（标记 `live`）
- Create: `cs_service/app/modules/llm/health.py`

**Interfaces:**
- Consumes: 模型配置
- Produces: `check_health(config_key)`；live 冒烟脚本。

- [ ] **Step 1: 写测试**
  覆盖：配置连通/鉴权失败分类；live 测试默认跳过；超时不超过配置值。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/unit/llm/test_health.py -v`
- [ ] **Step 3: 实现健康检查**
  最小调用；不返回模型原始输出；记录耗时。
- [ ] **Step 4: 运行测试确认通过**
  同一命令；有密钥时运行 `-m live`。
- [ ] **Step 5: 提交**
  `git commit -m "feat(llm): add health check and live smoke"`

---

## 6. 验收映射

| AC / 需求 | 本模块覆盖 |
|---|---|
| AC-21 模型降级 | Task 6 |
| FR-10 模型配置 | Task 1 / Task 8 |
| FR-3.3 embedding 降级 | Task 5 |
| §12.3 提示词注入 | Task 7 |
| §12.4 用量/耗时 | Task 6 |

---

## 7. 风险与开放问题

| 风险 | 影响 | 对策 |
|---|---|---|
| 供应商 API 变更 | 适配器失效 | 适配器隔离；契约测试；可切换兼容协议 |
| embedding 服务不可用 | 召回下降 | `available=false` 降级关键词；后台标记 |
| 模型输出不稳定 | 槽位错误 | Schema 校验 + 重试 + 规则兜底 + 确认步骤 |
| token 成本超预算 | 成本上升 | 上下文压缩、输出上限、按任务模型配置 |
| 密钥泄露 | 安全事件 | 加密存储、掩码返回、日志过滤、最小权限 |

---

## 8. 提交策略

- 每个任务一次提交；前缀 `feat(llm)` / `test(llm)`。
- 单元测试不调用真实 API；live 测试单独标记，默认跳过。
- 不提交任何真实密钥或模型输出中的用户数据。
