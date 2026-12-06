# 知识库与运营后台模块 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 提供知识库、FAQ、任务流程、模型配置、后台账号、审计与运营指标的运营后台，使运营人员无需改代码即可维护内容、发布流程、查看效果。

**Architecture:** 后台与对话服务同进程部署、独立路由前缀 `/api/v1/cs/admin`；页面使用 FastAPI + Jinja2 + 原生 JS，避免额外前端构建链。权限按 admin/operator/auditor 三角色；所有写操作审计；知识库采用"编辑草稿 + 当前发布版本"分离；流程与模型配置发布生成版本。

**Tech Stack:** Python 3.11+、FastAPI、SQLAlchemy 2.0、MySQL 8、Jinja2、原生 JS、PyJWT、argon2/bcrypt、pytest、httpx。

**Spec:** `docs/prd/PROJECT_PRD.md`（FR-8、FR-9、FR-10、§10.3、AC-20/23/24）

## Global Constraints

- 所有后台接口必须登录 + RBAC；运营只能编辑草稿/提交发布，管理员才能发布/下架/回滚/配置模型。
- 知识库线上检索只读 `current_version_id`；编辑草稿不得影响线上。
- 发布/下架/回滚/导入/删除必须写审计：操作人、时间、对象、变更前后摘要、IP。
- 模型密钥只写不读，响应只返回掩码；日志不得记录明文。
- 首版知识库/FAQ 仅 `platform` 范围；`institution` 字段保留不启用。
- 导入失败必须逐行报告，不允许静默丢弃。

## Review Focus

- **发布态与草稿混淆**：编辑已发布文章不得导致线上下线；测试覆盖编辑、发布、下架、回滚、过期。
- **权限提升**：运营不能发布/下架/改模型/建管理员；测试覆盖每个角色对每个敏感操作的拒绝。
- **导入部分失败**：必须报告失败行且不产生半套数据；测试覆盖重复、非法枚举、时间格式、超长。
- **审计缺失**：失败操作、权限拒绝也必须留痕；测试覆盖成功/失败/越权三类。
- **密钥泄露**：保存/测试/查询模型配置都不得回显明文；测试覆盖响应、日志、错误。

---

## 1. 模块边界

### 1.1 负责

- 后台登录、登出、当前账号、RBAC。
- 知识库分类、文章、版本、发布、下架、回滚、复制。
- FAQ、相似问法、导入/导出、从会话生成草稿。
- 流程定义 CRUD、校验、发布、回滚、测试模式。
- 模型配置 CRUD、连接测试、掩码。
- 后台账号管理、审计日志。
- 指标概览、脱敏会话/轨迹、转人工记录查看。
- 后台页面模板与静态资源。

### 1.2 不负责

- 对话运行时（session/intent/taskflow）。
- 检索算法（retrieval）。
- 模型调用（llm-gateway）。
- 工单跟进/退款审批（edu-data 侧流程）。

---

## 2. 对外接口

### 2.1 鉴权

| 方法 | 路径 | 权限 |
|---|---|---|
| POST | `/api/v1/cs/admin/auth/login` | 公开 |
| POST | `/api/v1/cs/admin/auth/logout` | 登录 |
| GET | `/api/v1/cs/admin/me` | 登录 |

### 2.2 知识库

| 方法 | 路径 | 权限 | 说明 |
|---|---|---|---|
| GET/POST | `/admin/kb/categories` | operator/admin | 分类列表/新建 |
| PUT/DELETE | `/admin/kb/categories/{id}` | operator/admin | 编辑/删除 |
| GET/POST | `/admin/kb/articles` | operator/admin | 文章列表/新建草稿 |
| GET/PUT | `/admin/kb/articles/{id}` | operator/admin | 详情/编辑草稿 |
| POST | `/admin/kb/articles/{id}/submit` | operator/admin | 提交发布 |
| POST | `/admin/kb/articles/{id}/publish` | admin | 发布 |
| POST | `/admin/kb/articles/{id}/offline` | admin | 下架 |
| GET | `/admin/kb/articles/{id}/versions` | operator/admin | 版本列表 |
| POST | `/admin/kb/articles/{id}/rollback` | admin | 回滚 |
| POST | `/admin/kb/articles/{id}/copy` | operator/admin | 复制草稿 |

### 2.3 FAQ

| 方法 | 路径 | 权限 | 说明 |
|---|---|---|---|
| GET/POST | `/admin/faqs` | operator/admin | 列表/新建 |
| GET/PUT/DELETE | `/admin/faqs/{id}` | operator/admin | 详情/编辑/删除 |
| POST | `/admin/faqs/{id}/publish` | admin | 发布 |
| POST | `/admin/faqs/{id}/offline` | admin | 下架 |
| POST | `/admin/faqs/import` | operator/admin | CSV 导入 |
| GET | `/admin/faqs/export` | operator/admin | CSV 导出 |
| POST | `/admin/faqs/from-session` | operator/admin | 会话转 FAQ 草稿 |
| POST | `/admin/retrieval/test` | operator/admin | 检索测试（调用 retrieval.search_test） |

### 2.4 流程与模型

| 方法 | 路径 | 权限 | 说明 |
|---|---|---|---|
| GET/POST | `/admin/flows` | operator/admin | 流程列表/新建草稿 |
| GET/PUT | `/admin/flows/{id}` | operator/admin | 详情/编辑 |
| POST | `/admin/flows/{id}/publish` | admin | 发布 |
| POST | `/admin/flows/{id}/rollback` | admin | 回滚 |
| POST | `/admin/flows/{id}/test` | operator/admin | 测试模式 |
| GET/PUT | `/admin/model-configs` | admin | 查询/更新（密钥掩码） |
| POST | `/admin/model-configs/test` | admin | 连接测试 |

### 2.5 账号、审计与运营

| 方法 | 路径 | 权限 | 说明 |
|---|---|---|---|
| GET/POST | `/admin/users` | admin | 账号列表/新建 |
| PUT | `/admin/users/{id}` | admin | 编辑/停用 |
| GET | `/admin/audit-logs` | admin/auditor | 审计查询 |
| GET | `/admin/metrics/overview` | operator/admin/auditor | 指标概览 |
| GET | `/admin/sessions` | operator/admin/auditor | 脱敏会话列表 |
| GET | `/admin/sessions/{id}/traces` | operator/admin/auditor | 脱敏轨迹 |
| GET | `/admin/handoffs` | operator/admin/auditor | 转人工记录 |
| DELETE | `/admin/sessions/{id}` | admin | 合规删除（逻辑） |

### 2.6 数据表

| 表 | 关键字段 |
|---|---|
| `cs_kb_category` | `parent_id`、`category_code`、`name`、`scope`、`sort_no`、`yn` |
| `cs_kb_article` | `category_id`、`scope`、`title`、`content_md`（草稿）、`edit_status`、`current_version_id`、`effective_from/to`、`index_status`、`yn` |
| `cs_kb_article_version` | `article_id`、`version_no`、`content_md`、`change_note`、`created_by` |
| `cs_faq` | `question`、`answer`、`category_id`、`priority`、`status`、`effective_from/to`、`yn` |
| `cs_faq_variant` | `faq_id`、`variant_text`、`normalized_text`、`yn` |
| `cs_flow_definition` | `flow_code`、`flow_name`、`status`、`current_version_id` |
| `cs_flow_version` | `flow_id`、`version_no`、`definition_json`、`published_at/by` |
| `cs_model_config` | `config_key`、`provider`、`base_url`、`model_name`、`api_key_cipher`、`params_json`、`status` |
| `cs_admin_user` | `username`、`password_hash`、`display_name`、`role`、`status` |
| `cs_admin_audit_log` | `admin_user_id`、`action`、`target_type`、`target_id`、`before_json`、`after_json`、`ip` |

---

## 3. 状态与规则

### 3.1 知识库状态

- `edit_status`：`draft` / `published` / `offline`。
- `current_version_id`：线上版本指针；检索只读该版本。
- 编辑已发布文章：新建草稿版本，线上不变；发布时切换指针；下架时 `edit_status=offline`。
- 回滚：切换 `current_version_id` 到历史版本，并生成审计。

### 3.2 FAQ 状态

- `draft` / `published` / `offline`。
- 已发布 FAQ 编辑直接生效并审计；如需预发布，先下架为 draft。
- 相似问法去重；标准问题同分类重复提示。

### 3.3 流程状态

- `draft` / `published` / `offline`。
- 发布前必须通过 Schema 校验；发布生成版本；执行中任务使用旧版本。
- 测试模式不调用真实写接口。

### 3.4 权限

| 操作 | operator | admin | auditor |
|---|---|---|---|
| 编辑 KB/FAQ 草稿 | ✅ | ✅ | — |
| 发布/下架/回滚 | — | ✅ | — |
| 编辑流程草稿/测试 | ✅ | ✅ | — |
| 发布流程 | — | ✅ | — |
| 模型配置 | — | ✅ | — |
| 账号管理 | — | ✅ | — |
| 审计查看 | — | ✅ | ✅ |
| 指标/脱敏会话 | ✅ | ✅ | ✅ |

---

## 4. 文件结构

```text
cs_service/app/modules/admin/
  api/
    auth.py
    kb.py
    faq.py
    flows.py
    models.py
    users.py
    audit.py
    metrics.py
    sessions.py
  repository/
    kb_repository.py
    faq_repository.py
    flow_repository.py
    model_repository.py
    admin_repository.py
  services/
    kb_service.py
    faq_service.py
    flow_service.py
    model_service.py
    audit_service.py
    metrics_service.py
  templates/
    login.html
    kb_list.html
    kb_edit.html
    faq_list.html
    flow_edit.html
    model_config.html
    metrics.html
    audit.html
  static/
    admin.js
    admin.css
```

---

## 5. 任务分解

### Task 1: 后台登录、RBAC 与账号管理

**Files:**
- Create: `cs_service/app/modules/admin/api/auth.py`
- Create: `cs_service/app/modules/admin/api/users.py`
- Create: `cs_service/app/modules/admin/repository/admin_repository.py`
- Create: `cs_service/app/modules/admin/services/audit_service.py`
- Test: `cs_service/tests/unit/admin/test_auth.py`

**Interfaces:**
- Produces: 登录/登出/me；`CurrentAdmin`；角色校验依赖；账号 CRUD；登录失败锁定。

- [ ] **Step 1: 写测试**
  覆盖：正确/错误密码；停用账号；登录失败 5 次锁定；JWT 过期；角色拒绝；创建管理员仅 admin；密码哈希不可逆。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/unit/admin/test_auth.py -v`
- [ ] **Step 3: 实现鉴权与账号**
  argon2/bcrypt 哈希；JWT 含 admin_id/role；锁定计数；所有失败写审计。
- [ ] **Step 4: 运行测试确认通过**
  同一命令。
- [ ] **Step 5: 提交**
  `git commit -m "feat(admin): add auth rbac and user management"`

### Task 2: 知识库分类与文章草稿

**Files:**
- Create: `cs_service/app/modules/admin/api/kb.py`
- Create: `cs_service/app/modules/admin/repository/kb_repository.py`
- Create: `cs_service/app/modules/admin/services/kb_service.py`
- Test: `cs_service/tests/unit/admin/test_kb_crud.py`

**Interfaces:**
- Produces: 分类 CRUD；文章草稿 CRUD；复制；版本列表；`edit_status/current_version_id` 规则。

- [ ] **Step 1: 写测试**
  覆盖：分类树；有子分类/文章禁止删除；文章草稿创建；编辑不影响线上；复制；版本列表。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/unit/admin/test_kb_crud.py -v`
- [ ] **Step 3: 实现 CRUD 与版本分离**
  草稿写 `content_md`；发布写版本表；不在本 Task 实现发布（下一 Task）。
- [ ] **Step 4: 运行测试确认通过**
  同一命令。
- [ ] **Step 5: 提交**
  `git commit -m "feat(admin): add kb categories and article drafts"`

### Task 3: 知识库发布、下架、回滚与索引联动

**Files:**
- Modify: `cs_service/app/modules/admin/services/kb_service.py`
- Modify: `cs_service/app/modules/admin/api/kb.py`
- Test: `cs_service/tests/unit/admin/test_kb_publish.py`

**Interfaces:**
- Consumes: retrieval `index_article/remove_from_index`
- Produces: 提交/发布/下架/回滚；索引失败标记；审计。

- [ ] **Step 1: 写测试**
  覆盖：发布前校验；发布切换 current_version；下架排除；回滚；索引失败不阻塞但标记 error；运营不能发布。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/unit/admin/test_kb_publish.py -v`
- [ ] **Step 3: 实现发布闭环**
  发布/下架/回滚写审计；索引更新异步/同步均可，但状态可见。
- [ ] **Step 4: 运行测试确认通过**
  同一命令。
- [ ] **Step 5: 提交**
  `git commit -m "feat(admin): add kb publish offline and rollback"`

### Task 4: FAQ CRUD、导入导出与会话转草稿

**Files:**
- Create: `cs_service/app/modules/admin/api/faq.py`
- Create: `cs_service/app/modules/admin/repository/faq_repository.py`
- Create: `cs_service/app/modules/admin/services/faq_service.py`
- Test: `cs_service/tests/unit/admin/test_faq.py`

**Interfaces:**
- Produces: FAQ CRUD；相似问法；CSV 导入/导出；从会话生成草稿；检索测试入口（代理 retrieval.search_test）。

- [ ] **Step 1: 写测试**
  覆盖：重复问题；相似问法去重；发布/下架权限；导入成功/部分失败/全失败；导出；会话草稿脱敏；检索测试返回分数与来源。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/unit/admin/test_faq.py -v`
- [ ] **Step 3: 实现 FAQ 后台**
  导入逐行校验并报告；不产生半套数据；发布后触发索引。
- [ ] **Step 4: 运行测试确认通过**
  同一命令。
- [ ] **Step 5: 提交**
  `git commit -m "feat(admin): add faq management and import export"`

### Task 5: 流程配置 CRUD、校验、发布与测试

**Files:**
- Create: `cs_service/app/modules/admin/api/flows.py`
- Create: `cs_service/app/modules/admin/repository/flow_repository.py`
- Create: `cs_service/app/modules/admin/services/flow_service.py`
- Test: `cs_service/tests/unit/admin/test_flows.py`

**Interfaces:**
- Consumes: task-flow `validate_flow`、`test_mode`
- Produces: 流程列表/新建/编辑/发布/回滚/测试；发布快照。

- [ ] **Step 1: 写测试**
  覆盖：校验失败不可发布；运营不能发布；发布生成版本；回滚；测试模式不写业务；发布后新任务生效。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/unit/admin/test_flows.py -v`
- [ ] **Step 3: 实现流程后台**
  与 task-flow 共用 Schema；发布/回滚写审计。
- [ ] **Step 4: 运行测试确认通过**
  同一命令。
- [ ] **Step 5: 提交**
  `git commit -m "feat(admin): add flow configuration management"`

### Task 6: 模型配置与密钥掩码

**Files:**
- Create: `cs_service/app/modules/admin/api/models.py`
- Create: `cs_service/app/modules/admin/repository/model_repository.py`
- Create: `cs_service/app/modules/admin/services/model_service.py`
- Test: `cs_service/tests/unit/admin/test_model_config.py`

**Interfaces:**
- Consumes: llm-gateway `check_health`
- Produces: 配置查询/更新；密钥加密；掩码；连接测试；审计。

- [ ] **Step 1: 写测试**
  覆盖：保存密钥；查询只返回掩码；更新不覆盖未提供密钥；连接测试成功/失败；非 admin 拒绝；日志无明文。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/unit/admin/test_model_config.py -v`
- [ ] **Step 3: 实现配置**
  密钥加密存储；响应脱敏；测试连接不返回原始输出。
- [ ] **Step 4: 运行测试确认通过**
  同一命令。
- [ ] **Step 5: 提交**
  `git commit -m "feat(admin): add model configuration and masking"`

### Task 7: 审计日志、指标与脱敏轨迹

**Files:**
- Create: `cs_service/app/modules/admin/api/audit.py`
- Create: `cs_service/app/modules/admin/api/metrics.py`
- Create: `cs_service/app/modules/admin/api/sessions.py`
- Create: `cs_service/app/modules/admin/services/metrics_service.py`
- Test: `cs_service/tests/unit/admin/test_audit_metrics.py`

**Interfaces:**
- Consumes: observability 指标、会话/任务/意图数据
- Produces: 审计查询；指标概览；脱敏会话列表/轨迹；转人工记录；合规删除。

- [ ] **Step 1: 写测试**
  覆盖：成功/失败/越权审计；指标口径；PII 脱敏；合规删除逻辑删除；auditor 只读。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/unit/admin/test_audit_metrics.py -v`
- [ ] **Step 3: 实现查询与脱敏**
  指标从日志/聚合表读取；会话查看需脱敏；删除保留审计。
- [ ] **Step 4: 运行测试确认通过**
  同一命令。
- [ ] **Step 5: 提交**
  `git commit -m "feat(admin): add audit metrics and session traces"`

### Task 8: 后台页面

**Files:**
- Create: `cs_service/app/modules/admin/templates/*.html`
- Create: `cs_service/app/modules/admin/static/admin.js`
- Create: `cs_service/app/modules/admin/static/admin.css`
- Test: `cs_service/tests/acceptance/test_admin_pages.py`

**Interfaces:**
- Consumes: 后台 API
- Produces: 登录、KB 列表/编辑、FAQ 列表、流程编辑、模型配置、指标、审计页面。

- [ ] **Step 1: 写测试**
  覆盖：未登录跳转；角色可见菜单；表单校验；发布确认；错误提示；空态。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/acceptance/test_admin_pages.py -v`
- [ ] **Step 3: 实现页面**
  Jinja2 + 原生 JS；不引入构建链；所有写操作有确认与错误展示。
- [ ] **Step 4: 运行测试确认通过**
  同一命令；手工走查主要页面。
- [ ] **Step 5: 提交**
  `git commit -m "feat(admin): add admin pages"`

### Task 9: 后台验收

**Files:**
- Create: `cs_service/tests/acceptance/test_admin_acceptance.py`

**Interfaces:**
- Produces: AC-20/23/24 验收；配置新增流程；权限拒绝；审计完整。

- [ ] **Step 1: 写测试**
  覆盖：运营发布被拒；管理员发布成功；审计记录；新增流程无需改代码；模型密钥不回显。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/acceptance/test_admin_acceptance.py -v`
- [ ] **Step 3: 补齐夹具**
  使用测试账号与测试内容；不写生产配置。
- [ ] **Step 4: 运行测试确认通过**
  同一命令。
- [ ] **Step 5: 提交**
  `git commit -m "test(admin): add admin acceptance tests"`

---

## 6. 验收映射

| AC | 本模块覆盖 |
|---|---|
| AC-20 配置新增流程 | Task 5 / Task 9 |
| AC-23 后台权限 | Task 1 / Task 9 |
| AC-24 后台审计 | Task 7 / Task 9 |
| FR-8 知识库/FAQ 后台 | Task 2–4 |
| FR-9 流程配置后台 | Task 5 |
| FR-10 模型配置后台 | Task 6 |

---

## 7. 风险与开放问题

| 风险 | 影响 | 对策 |
|---|---|---|
| 草稿/线上混淆 | 内容误下线 | 版本指针；测试覆盖 |
| 权限提升 | 内容/配置被篡改 | RBAC + 审计 + 测试 |
| 导入半成功 | 数据不一致 | 逐行校验、事务、失败报告 |
| 密钥泄露 | 安全事件 | 加密、掩码、日志过滤 |
| 审计遗漏 | 无法追责 | 统一审计服务；失败也记录 |

---

## 8. 提交策略

- 每个任务一次提交；前缀 `feat(admin)` / `test(admin)`。
- 涉及发布/权限/密钥的变更必须补安全测试。
- 不提交真实密钥、生产内容或用户数据。
