# 工程底座模块 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 为智能客服服务建立可运行、可测试、可部署的工程底座，冻结公共响应、错误、鉴权、配置与测试契约，供后续模块按统一接口开发。

**Architecture:** 新增独立 FastAPI 服务 `cs_service/`，使用 SQLAlchemy 2.0 + Alembic 管理客服库，PyMySQL 连接 MySQL 8；对外统一 `{code,message,data}`；所有模块通过依赖注入获取配置、数据库会话、当前用户与 trace 上下文。

**Tech Stack:** Python 3.11+、FastAPI、SQLAlchemy 2.0、Alembic、MySQL 8、PyMySQL、httpx、pytest、ruff、pyright、uv。

**Spec:** `docs/prd/PROJECT_PRD.md`（§6.4、§9、§10.1、§12、§14）

## Global Constraints

- 客服服务独立部署，只通过 HTTP 调用 edu-data，禁止直连 edu-data 的 MySQL。
- 对外响应统一 `{code, message, data}`；成功 `code = 0`；业务错误 `code` 为字符串。
- 时间语义 `Asia/Shanghai`；日期时间 `YYYY-MM-DD HH:mm:ss`；金额两位小数。
- 分页参数 `pageNo`/`pageSize`，默认 20、最大 100；逻辑删除统一 `yn`。
- 用户身份不得由请求体覆盖；演示模式只允许白名单账号 + access code。
- 密钥、`.env`、真实用户数据不得提交；配置只从环境变量/密钥管理读取。
- 每个任务测试先行；不写实现代码以外的产物；提交信息按模块前缀。

## Review Focus

- **配置缺失或非法值**：启动应失败并给出明确字段名，而不是带默认值静默运行；测试覆盖空数据库 URL、非法端口、缺失服务密钥。
- **数据库不可用**：健康检查应区分 liveness 与 readiness；业务请求返回可识别错误，不泄露连接串。
- **响应格式漂移**：所有成功/失败路径都必须是 `{code,message,data}`；测试覆盖 404、422、500、业务错误四种路径。
- **测试隔离**：集成测试必须自动回滚或使用独立 schema，不能污染开发库；测试覆盖并发事务。
- **trace 上下文丢失**：每个请求都必须有 `traceId`，并在错误响应/日志中可关联；测试覆盖无请求头、非法请求头、跨中间件。

---

## 1. 模块边界

### 1.1 负责

- 服务骨架、依赖清单、环境变量与配置加载。
- MySQL 连接、会话管理、Alembic 迁移基线。
- 公共响应封装、错误码注册表、异常处理器。
- 请求上下文（`traceId`、客户端信息）与基础日志。
- 学员/管理端/服务间鉴权的公共依赖接口。
- 测试夹具、fake 外部依赖、CI 检查命令。
- 健康检查、启动/停止、部署说明骨架。

### 1.2 不负责

- 具体业务表结构（由各模块迁移定义，foundation 只提供迁移机制与公共字段约定）。
- 具体 API 业务逻辑。
- 运营后台页面。
- 模型/检索/任务流实现。

---

## 2. 对外接口

### 2.1 配置对象

| 配置项 | 环境变量 | 必填 | 说明 |
|---|---|---|---|
| 运行环境 | `CS_ENV` | 是 | `dev/test/staging/prod` |
| 数据库地址 | `CS_DB_HOST` / `CS_DB_PORT` | 是 | 客服库 |
| 数据库名 | `CS_DB_NAME` | 是 | 建议 `edu_cs` |
| 数据库账号 | `CS_DB_USER` / `CS_DB_PASSWORD` | 是 | 不使用 root |
| edu-data 地址 | `EDU_DATA_BASE_URL` | 是 | 末尾不带 `/` |
| 服务密钥 | `EDU_DATA_SERVICE_KEY` | 生产必填 | 调 edu-data 写接口 |
| 会话 token 密钥 | `CS_SESSION_TOKEN_SECRET` | 是 | 签名/加密会话 token |
| 管理端 JWT 密钥 | `CS_ADMIN_JWT_SECRET` | 是 | 管理端登录 |
| 演示模式 | `CS_DEMO_MODE` | 否 | 默认 false |
| 演示白名单 | `CS_DEMO_ALLOWED_USER_IDS` | 演示必填 | 逗号分隔的 `sys_user.id` |
| 演示访问码 | `CS_DEMO_ACCESS_CODE` | 演示必填 | 请求头校验 |
| 日志级别 | `CS_LOG_LEVEL` | 否 | 默认 INFO |
| 外部超时 | `CS_HTTP_TIMEOUT_MS` | 否 | 默认 3000 |
| 模型配置 | `CS_LLM_*` | 否 | 由 llm-gateway 读取 |

### 2.2 公共依赖

| 名称 | 位置 | 产出 |
|---|---|---|
| `get_settings()` | `app/config.py` | 已校验的配置对象，启动时单例 |
| `get_db()` | `app/db.py` | 请求级数据库会话，自动提交/回滚/关闭 |
| `get_current_user()` | `app/api/deps.py` | `CurrentUser(user_id, student_id, auth_source)` |
| `get_current_admin()` | `app/api/deps.py` | `CurrentAdmin(admin_id, role, institution_id)` |
| `get_request_context()` | `app/observability/context.py` | `RequestContext(trace_id, session_id, client_ip)` |
| `ok(data, message)` | `app/api/envelope.py` | 统一成功响应 |
| `fail(code, message, data)` | `app/api/envelope.py` | 统一失败响应 |
| `AppError` 基类与子类 | `app/api/errors.py` | 业务异常，携带 HTTP 状态与错误码 |

### 2.3 公共端点

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/health/live` | 进程存活；不查数据库 |
| GET | `/health/ready` | 数据库、迁移版本、必要配置就绪 |
| GET | `/health/version` | 服务版本、构建号、启动时间 |

### 2.4 错误码注册表

- 以 PRD §10.4 为基线，新增错误码必须在 `app/api/errors.py` 的注册表中登记：错误码、HTTP 状态、默认用户话术、是否可重试。
- 未登记的错误码不得在业务代码中使用。
- 上游错误码不进入对外错误码表，由 edudata-integration 映射。

---

## 3. 数据与迁移

### 3.1 公共字段约定

所有业务表必须包含：

| 字段 | 类型 | 说明 |
|---|---|---|
| `id` | BIGINT 主键 | 自增或雪花，模块内统一 |
| `created_at` | DATETIME | 创建时间 |
| `updated_at` | DATETIME | 更新时间 |
| `yn` | TINYINT | 逻辑删除，默认 1（仅需要逻辑删除的表） |

### 3.2 foundation 自己创建的表

| 表 | 用途 |
|---|---|
| `cs_system_config` | 系统配置键值（阈值、超时、保留期等） |
| `cs_idempotency_record` | 客服侧幂等记录（key、scope、request_hash、response_json、expires_at） |
| `alembic_version` | 迁移版本 |

其他业务表由所属模块迁移创建，但必须复用本模块的迁移链。

### 3.3 迁移规则

- 迁移文件按模块前缀命名：`0001_foundation_...`、`0100_session_...` 等。
- 迁移必须可重复执行到最新版本；回滚脚本只在开发环境要求。
- 禁止在迁移中写入业务数据；初始配置通过 seed 脚本或后台配置完成。
- 迁移在服务启动时不自动执行；部署流程显式执行。

---

## 4. 文件结构

```text
cs_service/
  pyproject.toml
  .env.example
  README.md
  app/
    main.py
    config.py
    db.py
    api/
      envelope.py
      errors.py
      deps.py
      health.py
    observability/
      context.py
      logging.py
  migrations/
    env.py
    versions/
  tests/
    conftest.py
    unit/
    integration/
    acceptance/
  scripts/
    run_migrations.py
    seed_system_config.py
```

---

## 5. 任务分解

### Task 1: 服务骨架与配置加载

**Files:**
- Create: `cs_service/pyproject.toml`
- Create: `cs_service/.env.example`
- Create: `cs_service/app/main.py`
- Create: `cs_service/app/config.py`
- Test: `cs_service/tests/unit/test_config.py`

**Interfaces:**
- Consumes: 无
- Produces: `get_settings() -> Settings`；`Settings` 包含 §2.1 全部字段；启动时校验必填项。

- [ ] **Step 1: 写测试**
  覆盖：缺少 `CS_DB_HOST` 启动失败并指出字段；`CS_ENV` 非法枚举失败；演示模式缺少白名单/访问码失败；合法配置返回单例；日志中不出现密码。
- [ ] **Step 2: 运行测试确认失败**
  运行 `pytest cs_service/tests/unit/test_config.py -v`，预期因配置模块不存在失败。
- [ ] **Step 3: 实现配置加载与 FastAPI 应用工厂**
  使用 pydantic-settings；启动时校验；非法配置抛明确异常；`.env.example` 只放占位值。
- [ ] **Step 4: 运行测试确认通过**
  同一命令，预期全部 PASS。
- [ ] **Step 5: 提交**
  `git add ... && git commit -m "feat(foundation): add service skeleton and config"`

### Task 2: 数据库连接、会话与迁移基线

**Files:**
- Create: `cs_service/app/db.py`
- Create: `cs_service/migrations/env.py`
- Create: `cs_service/migrations/versions/0001_foundation_baseline.py`
- Create: `cs_service/scripts/run_migrations.py`
- Test: `cs_service/tests/integration/test_db_session.py`

**Interfaces:**
- Consumes: `get_settings()`
- Produces: `get_db()` 请求级会话；`engine` 单例；`cs_system_config`、`cs_idempotency_record` 表；迁移命令。

- [ ] **Step 1: 写测试**
  覆盖：迁移后两张表存在；请求级会话提交后可见；异常时回滚；连接不可用时返回可识别错误且不泄露连接串。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/integration/test_db_session.py -v`
- [ ] **Step 3: 实现连接、会话与迁移**
  使用 SQLAlchemy 2.0；连接池参数可配置；`get_db()` 使用 yield 依赖；迁移脚本读取同一配置。
- [ ] **Step 4: 运行测试确认通过**
  同一命令；另运行 `python scripts/run_migrations.py --check` 验证迁移链。
- [ ] **Step 5: 提交**
  `git commit -m "feat(foundation): add database session and migration baseline"`

### Task 3: 公共响应、错误码与异常处理

**Files:**
- Create: `cs_service/app/api/envelope.py`
- Create: `cs_service/app/api/errors.py`
- Modify: `cs_service/app/main.py`
- Test: `cs_service/tests/unit/test_envelope.py`
- Test: `cs_service/tests/unit/test_error_registry.py`

**Interfaces:**
- Consumes: `RequestContext`
- Produces: `ok(data, message="ok") -> dict`；`fail(code, message, data=None, http_status=400) -> dict`；`AppError` 及 PRD §10.4 错误码注册表。

- [ ] **Step 1: 写测试**
  覆盖：成功响应结构；业务错误结构；未登记错误码被拒绝；404/422/500 都转换为统一结构；错误响应包含 `traceId`。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/unit/test_envelope.py cs_service/tests/unit/test_error_registry.py -v`
- [ ] **Step 3: 实现响应封装与异常处理器**
  注册 `AppError`、`RequestValidationError`、未捕获异常处理器；错误码注册表从 PRD 复制并加校验。
- [ ] **Step 4: 运行测试确认通过**
  同一命令。
- [ ] **Step 5: 提交**
  `git commit -m "feat(foundation): add response envelope and error registry"`

### Task 4: 鉴权依赖与身份上下文

**Files:**
- Create: `cs_service/app/api/deps.py`
- Create: `cs_service/app/modules/auth/tokens.py`（仅接口与实现）
- Test: `cs_service/tests/unit/test_auth_deps.py`

**Interfaces:**
- Consumes: `get_settings()`、`get_db()`
- Produces: `CurrentUser`、`CurrentAdmin`、`get_current_user()`、`get_current_admin()`、`issue_session_token()`、`verify_session_token()`。

- [ ] **Step 1: 写测试**
  覆盖：缺失 token 返回 `CS_UNAUTHORIZED`；token 绑定用户不可被请求体覆盖；过期 token 返回明确错误；演示模式非白名单拒绝；管理端角色不足返回 `CS_FORBIDDEN`。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/unit/test_auth_deps.py -v`
- [ ] **Step 3: 实现鉴权依赖**
  会话 token 使用签名载荷（user_id、exp、jti）；管理端 JWT 含 admin_id/role；不实现具体登录接口（属于 kb-admin）。
- [ ] **Step 4: 运行测试确认通过**
  同一命令。
- [ ] **Step 5: 提交**
  `git commit -m "feat(foundation): add auth dependencies and identity context"`

### Task 5: 请求上下文、结构化日志与 trace

**Files:**
- Create: `cs_service/app/observability/context.py`
- Create: `cs_service/app/observability/logging.py`
- Modify: `cs_service/app/main.py`
- Test: `cs_service/tests/unit/test_request_context.py`

**Interfaces:**
- Consumes: 请求头 `X-Request-Id`（可选）、`X-Forwarded-For`
- Produces: `RequestContext(trace_id, session_id, client_ip)`；JSON 日志字段约定；`traceId` 注入响应头与错误体。

- [ ] **Step 1: 写测试**
  覆盖：无请求头生成 traceId；合法请求头复用；非法请求头重新生成；日志包含 traceId 且不含手机号/邮箱明文。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/unit/test_request_context.py -v`
- [ ] **Step 3: 实现上下文与日志**
  使用 contextvars；日志 JSON formatter；PII 掩码函数放在公共位置。
- [ ] **Step 4: 运行测试确认通过**
  同一命令。
- [ ] **Step 5: 提交**
  `git commit -m "feat(foundation): add request context and structured logging"`

### Task 6: 测试夹具与外部依赖 fake

**Files:**
- Create: `cs_service/tests/conftest.py`
- Create: `cs_service/tests/fakes/edu_data.py`
- Create: `cs_service/tests/fakes/llm.py`
- Create: `cs_service/tests/fakes/clock.py`
- Test: 在后续模块测试中验证

**Interfaces:**
- Consumes: `get_db()`、配置
- Produces: `db_session` fixture（事务回滚）、`client` fixture、`fake_edu_data` fixture、`fake_llm` fixture、`fixed_clock` fixture。

- [ ] **Step 1: 写测试**
  在 `tests/integration/test_fixtures.py` 中断言：数据库事务回滚；fake 可配置返回/异常；固定时钟可控制。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/integration/test_fixtures.py -v`
- [ ] **Step 3: 实现夹具与 fake**
  fake 只实现接口，不复制真实业务逻辑；支持按场景返回成功/超时/错误。
- [ ] **Step 4: 运行测试确认通过**
  同一命令。
- [ ] **Step 5: 提交**
  `git commit -m "test(foundation): add test fixtures and fakes"`

### Task 7: 健康检查、启动与部署说明

**Files:**
- Create: `cs_service/app/api/health.py`
- Create: `cs_service/README.md`
- Create: `cs_service/scripts/seed_system_config.py`
- Test: `cs_service/tests/integration/test_health.py`

**Interfaces:**
- Consumes: `get_db()`、迁移版本
- Produces: `/health/live`、`/health/ready`、`/health/version`；部署与启动步骤。

- [ ] **Step 1: 写测试**
  覆盖：liveness 不查库；readiness 在数据库不可用/迁移落后时返回非 200；version 返回版本字段；健康响应不泄露连接串。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/integration/test_health.py -v`
- [ ] **Step 3: 实现健康检查与说明**
  readiness 校验数据库与迁移版本；README 写明安装、迁移、启动、测试、健康检查。
- [ ] **Step 4: 运行测试确认通过**
  同一命令；`ruff check`、`pyright` 通过。
- [ ] **Step 5: 提交**
  `git commit -m "feat(foundation): add health checks and runbook"`

---

## 6. 验收映射

| AC / 约束 | 本模块覆盖 |
|---|---|
| PRD §10.1 鉴权模型 | Task 4 |
| PRD §10.4 错误码 | Task 3 |
| PRD §9 公共字段/迁移 | Task 2 |
| PRD §12.1 可靠性（启动/依赖） | Task 7 |
| PRD §12.4 可观测基础 | Task 5 |
| PRD §6.4 部署形态 | Task 7 |
| 测试隔离/可重复 | Task 6 |

---

## 7. 风险与开放问题

| 风险 | 影响 | 对策 |
|---|---|---|
| 配置默认值掩盖缺失 | 生产启动后才发现不可用 | 必填项启动校验；演示专用配置显式要求 |
| 迁移链被模块并行开发破坏 | 部署失败 | 迁移编号分段；每个模块只追加自己的迁移 |
| 测试依赖真实外部服务 | CI 不稳定 | fake 优先；真实集成测试单独标记 |
| 日志泄露 PII | 合规风险 | 公共掩码函数 + 测试；评审检查 |
| 会话 token 密钥轮换 | 旧 token 失效 | 预留 `kid` 字段与轮换流程（P1） |

---

## 8. 提交策略

- 每个任务一次提交；提交信息使用 `feat(foundation): ...` / `test(foundation): ...`。
- 不提交 `.env`、密钥、真实用户数据。
- 每个任务完成后运行 `ruff check` 与 `pyright`；不通过不进入下一任务。
