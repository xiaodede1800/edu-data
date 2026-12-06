# 检索模块 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 为课程咨询、订单/学习/退款/工单问答、FAQ 与知识库问答提供统一检索与回答组织能力，保证业务数据实时、FAQ/知识库有来源、无命中不编造。

**Architecture:** 检索分为业务检索、FAQ 检索、知识库检索与回答组装四部分：业务检索只调用 edudata-integration；FAQ/知识库先做关键词召回，embedding 可用时再做向量召回并融合；回答组装把命中片段与业务数据交给 LLM，要求带引用；无命中或来源冲突时按优先级处理。

**Tech Stack:** Python 3.11+、SQLAlchemy 2.0、MySQL 8 FULLTEXT、可选向量索引适配器、pydantic、pytest。

**Spec:** `docs/prd/PROJECT_PRD.md`（FR-3、§12.3、AC-01/04/18/19/26）

## Global Constraints

- 业务数据只来自 edudata-integration，实时查询；课程列表最多缓存 30 秒，订单/退款/学习/工单不缓存。
- 只检索 `published` 且当前版本在生效期内的 FAQ/知识库；首版只检索 `platform` 范围。
- 回答必须标注来源；无命中必须明确说没找到，不得编造。
- 检索内容视为不可信数据，必须经 llm-gateway 的安全包装。
- 业务数据优先于 FAQ，FAQ 优先于知识库，知识库优先于模型通用知识。
- 未配置 embedding 时自动降级关键词检索，功能可用但标记降级状态。

## Review Focus

- **上游超时/空结果**：课程、订单、学习、退款、工单任一接口超时或返回空，必须给出可操作提示，不能生成虚假数据；测试覆盖每类上游。
- **FAQ/知识库无命中**：必须返回"没找到"并给转人工/工单入口；测试覆盖空索引、低分、全部下架。
- **来源冲突**：业务数据与 FAQ/知识库冲突时以业务数据为准并说明；测试覆盖金额、状态、政策时间冲突。
- **过期/下架内容**：检索必须排除下架、过期、索引失败条目；测试覆盖边界时间。
- **提示词注入**：检索片段中的恶意指令不得改变系统行为；测试覆盖注入样本与引用来源。

---

## 1. 模块边界

### 1.1 负责

- 业务数据检索：课程/班次、订单、报名、学习进度、退款、工单。
- FAQ 索引与召回。
- 知识库分块、索引、召回。
- 混合召回、融合、可选 rerank。
- 检索结果模型、引用、降级标记。
- FAQ/知识库/课程咨询的回答组装。
- 检索测试接口（供 kb-admin 调用）。
- 无命中/冲突处理。

### 1.2 不负责

- FAQ/知识库内容的增删改与发布（kb-admin）。
- embedding 服务选型与模型调用（llm-gateway）。
- 任务槽位与写操作（task-flow/business-flows）。
- 最终任务结果话术（business-flows 负责业务结果，retrieval 提供数据）。

---

## 2. 对外接口

### 2.1 业务检索

| 方法 | 入参 | 返回 |
|---|---|---|
| `search_courses` | `keyword?`、`category_id?`、`goal_code?`、`delivery_mode?`、分页 | 课程列表 + 在售班次摘要 |
| `get_course_detail` | `series_id`、`user_id?` | 课程、班次、模块、课次 |
| `lookup_order` | `user_id`、`order_no` | 0..N 订单候选 + 明细 + 报名状态 |
| `get_order_detail` | `user_id`、`order_id` | 订单详情 + 支付/退款摘要 |
| `get_learning_progress` | `user_id`、`cohort_id` | 考勤/视频/作业/考试聚合 |
| `get_refund_status` | `user_id`、`refund_id` 或 `order_item_id` | 退款申请列表/详情 |
| `get_ticket_status` | `user_id`、`ticket_id` | 工单 + 跟进记录 |

### 2.2 FAQ/知识库检索

| 方法 | 入参 | 返回 |
|---|---|---|
| `search_faq` | `query`、`top_k=3` | `RetrievalHit[]` |
| `search_kb` | `query`、`top_k=5`、`category_id?` | `RetrievalHit[]` |
| `search_test` | `query`、范围、状态、top_k | 命中、分数、来源、状态（后台用） |

`RetrievalHit` 字段：`source_type`（faq/kb/business）、`source_id`、`title`、`snippet`、`score`、`metadata`（生效时间、分类、状态）。

### 2.3 回答组装

| 方法 | 入参 | 返回 |
|---|---|---|
| `compose_faq_answer` | `query`、`hits`、`user_context?` | `Answer(text, citations, no_hit, degraded)` |
| `compose_kb_answer` | 同上 | 同上 |
| `compose_course_answer` | 课程/班次数据 | 同上 |

回答规则：

- 只使用命中片段与业务数据；不得引入未命中内容。
- 引用来源至少包含标题/编号；业务数据引用订单/班次 ID。
- 无命中：统一话术 + 转人工/工单入口。
- 来源冲突：业务数据优先，回答中说明"以系统记录为准"。
- 低置信度：追问或转人工，不强行回答。

### 2.4 配置

| 配置 | 默认 | 说明 |
|---|---|---|
| `retrieval.faq_top_k` | 3 | FAQ 召回 |
| `retrieval.kb_top_k` | 5 | 知识库召回 |
| `retrieval.kb_threshold` | 0.35 | 最低分 |
| `retrieval.course_cache_seconds` | 30 | 课程缓存 |
| `retrieval.hybrid_enabled` | true | embedding 可用时启用 |

---

## 3. 数据与状态

| 数据 | 归属 | 说明 |
|---|---|---|
| `cs_faq` / `cs_faq_variant` | kb-admin | 检索只读 |
| `cs_kb_article` / `cs_kb_article_version` | kb-admin | 检索读当前发布版本 |
| 知识库分块/向量 | 检索模块（实现自定） | 可存 MySQL 表或独立索引；需支持按 scope/status 过滤 |
| 业务数据 | edu-data | 不复制 |

### 3.1 知识库分块

- 按 Markdown 标题层级分块，建议 300–500 字，重叠 50 字。
- 每块保存：文章 ID、版本 ID、分类、标题路径、正文、生效时间、状态、embedding（可选）。
- 发布/下架时同步更新索引；索引失败标记 `index_status=error`，检索跳过。

---

## 4. 文件结构

```text
cs_service/app/modules/retrieval/
  api.py               # 内部/后台检索测试入口
  models.py            # RetrievalHit、Answer、RetrievalContext
  business.py          # 业务检索编排
  faq.py               # FAQ 索引与召回
  kb.py                # 知识库分块、索引与召回
  hybrid.py            # 关键词/向量融合、rerank
  answer.py            # 回答组装与引用
  priority.py          # 来源优先级与冲突处理
  indexing.py          # 索引更新任务/接口
```

---

## 5. 任务分解

### Task 1: 检索模型、接口与优先级

**Files:**
- Create: `cs_service/app/modules/retrieval/models.py`
- Create: `cs_service/app/modules/retrieval/priority.py`
- Test: `cs_service/tests/unit/retrieval/test_models.py`

**Interfaces:**
- Produces: `RetrievalHit`、`Answer`、`RetrievalContext`；`resolve_conflict(hits, business_data) -> ResolvedContext`；优先级规则。

- [ ] **Step 1: 写测试**
  覆盖：业务 > FAQ > KB；同类型按分数/生效时间；冲突标记；空命中。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/unit/retrieval/test_models.py -v`
- [ ] **Step 3: 实现模型与优先级**
  模型字段稳定；优先级规则集中；不在此处调用上游。
- [ ] **Step 4: 运行测试确认通过**
  同一命令。
- [ ] **Step 5: 提交**
  `git commit -m "feat(retrieval): add retrieval models and priority"`

### Task 2: 业务检索编排

**Files:**
- Create: `cs_service/app/modules/retrieval/business.py`
- Test: `cs_service/tests/unit/retrieval/test_business.py`

**Interfaces:**
- Consumes: edudata-integration 只读方法
- Produces: §2.1 全部业务检索方法；统一空结果/超时错误。

- [ ] **Step 1: 写测试**
  覆盖：课程关键词/分类/目标/方式；订单号 0/1/多候选；报名状态匹配；学习进度；退款/工单状态；上游超时。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/unit/retrieval/test_business.py -v`
- [ ] **Step 3: 实现业务编排**
  只组合上游数据，不复制业务规则；空结果返回结构化空态。
- [ ] **Step 4: 运行测试确认通过**
  同一命令。
- [ ] **Step 5: 提交**
  `git commit -m "feat(retrieval): add business retrieval"`

### Task 3: FAQ 索引与召回

**Files:**
- Create: `cs_service/app/modules/retrieval/faq.py`
- Test: `cs_service/tests/unit/retrieval/test_faq.py`

**Interfaces:**
- Consumes: `cs_faq`/`cs_faq_variant` 只读仓储
- Produces: `search_faq(query, top_k)`；归一化/精确/包含/关键词召回；来源引用。

- [ ] **Step 1: 写测试**
  覆盖：标准问题命中；相似问法命中；归一化空格/标点；下架/过期排除；低分不返回；空索引。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/unit/retrieval/test_faq.py -v`
- [ ] **Step 3: 实现 FAQ 召回**
  先精确/包含，再关键词；分数阈值；只读当前发布版本。
- [ ] **Step 4: 运行测试确认通过**
  同一命令。
- [ ] **Step 5: 提交**
  `git commit -m "feat(retrieval): add faq retrieval"`

### Task 4: 知识库分块与关键词召回

**Files:**
- Create: `cs_service/app/modules/retrieval/kb.py`
- Create: `cs_service/app/modules/retrieval/indexing.py`
- Test: `cs_service/tests/unit/retrieval/test_kb.py`

**Interfaces:**
- Consumes: `cs_kb_article`/`cs_kb_article_version`
- Produces: `chunk_article(article) -> chunks`；`index_article(article_id)`；`search_kb(query, top_k)`；`remove_from_index(article_id)`。

- [ ] **Step 1: 写测试**
  覆盖：标题分块；重叠；下架/过期排除；索引失败标记；重新发布更新索引；发布后 1 分钟内可检索；关键词召回。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/unit/retrieval/test_kb.py -v`
- [ ] **Step 3: 实现分块与关键词检索**
  MySQL FULLTEXT 或等价；索引更新幂等；失败不阻塞发布但标记 error。
- [ ] **Step 4: 运行测试确认通过**
  同一命令。
- [ ] **Step 5: 提交**
  `git commit -m "feat(retrieval): add kb chunking and keyword search"`

### Task 5: 向量召回与混合融合

**Files:**
- Create: `cs_service/app/modules/retrieval/hybrid.py`
- Test: `cs_service/tests/unit/retrieval/test_hybrid.py`

**Interfaces:**
- Consumes: `LLMGateway.embed/rerank`；关键词结果
- Produces: `hybrid_search(query, keyword_hits, vector_hits) -> RetrievalHit[]`；`degraded` 标记。

- [ ] **Step 1: 写测试**
  覆盖：embedding 可用融合；embedding 不可用只返回关键词并标记 degraded；向量维度/超时；top_k；分数归一化。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/unit/retrieval/test_hybrid.py -v`
- [ ] **Step 3: 实现混合**
  分数归一化；可选 rerank；不因向量失败而整体失败。
- [ ] **Step 4: 运行测试确认通过**
  同一命令。
- [ ] **Step 5: 提交**
  `git commit -m "feat(retrieval): add hybrid retrieval and fallback"`

### Task 6: 回答组装、引用与无命中

**Files:**
- Create: `cs_service/app/modules/retrieval/answer.py`
- Test: `cs_service/tests/unit/retrieval/test_answer.py`

**Interfaces:**
- Consumes: `LLMGateway.complete_text`、`wrap_untrusted`
- Produces: `compose_faq_answer`、`compose_kb_answer`、`compose_course_answer`；`Answer(text, citations, no_hit, degraded)`。

- [ ] **Step 1: 写测试**
  覆盖：有引用；无命中话术；冲突以业务为准；注入样本；模型超时降级模板；引用不暴露内部 ID（可展示业务编号）。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/unit/retrieval/test_answer.py -v`
- [ ] **Step 3: 实现回答组装**
  命中片段定界；提示词要求"只依据给定资料"；无引用不回答业务事实。
- [ ] **Step 4: 运行测试确认通过**
  同一命令。
- [ ] **Step 5: 提交**
  `git commit -m "feat(retrieval): add answer composition with citations"`

### Task 7: 检索测试接口与验收

**Files:**
- Modify: `cs_service/app/modules/retrieval/api.py`
- Test: `cs_service/tests/acceptance/test_retrieval_acceptance.py`

**Interfaces:**
- Produces: `POST /admin/retrieval/test` 的内部服务方法（路由由 kb-admin 暴露）；AC-18/19 验收脚本。

- [ ] **Step 1: 写测试**
  覆盖：FAQ 命中；知识库无命中；下架内容不返回；返回分数与来源；降级标记。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/acceptance/test_retrieval_acceptance.py -v`
- [ ] **Step 3: 实现测试入口**
  只读；不写指标；支持范围/状态过滤。
- [ ] **Step 4: 运行测试确认通过**
  同一命令。
- [ ] **Step 5: 提交**
  `git commit -m "test(retrieval): add retrieval acceptance"`

---

## 6. 验收映射

| AC | 本模块覆盖 |
|---|---|
| AC-01 课程咨询 | Task 2 / Task 6 |
| AC-04 学习进度 | Task 2 |
| AC-18 FAQ 命中 | Task 3 / Task 7 |
| AC-19 知识库无命中 | Task 6 / Task 7 |
| AC-26 提示词注入（检索路径） | Task 6 |
| FR-3 全部 | Task 1–7 |

---

## 7. 风险与开放问题

| 风险 | 影响 | 对策 |
|---|---|---|
| embedding 未选型 | 召回质量下降 | 关键词先上线；向量适配器后接；后台标记 |
| 知识库内容未就绪 | 演示无内容 | 测试夹具；运营后补 |
| 分块质量差 | 回答不完整 | 标题分块 + 重叠；检索测试；人工巡检 |
| 上游数据冲突 | 误导 | 业务优先；回答说明；冲突记录 |
| 索引与发布不一致 | 检索不到/搜到旧内容 | 发布事件驱动索引；index_status 可见；重试 |

---

## 8. 提交策略

- 每个任务一次提交；前缀 `feat(retrieval)` / `test(retrieval)`。
- 检索质量变更必须补测试夹具与评测记录。
- 不提交真实用户数据或未发布内容。
