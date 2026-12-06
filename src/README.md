# edu-cs-service · 教育智能客服后端

面向教育场景的智能客服 MVP：学生会话/消息、FAQ 与知识库检索、五类业务任务流（订单、学习进度、课程咨询、退款、工单）、转人工、后台管理与可观测性。

技术栈：Python 3.13 / FastAPI / Pydantic 2 / SQLAlchemy 2 / SQLite（生产可迁移 MySQL）/ PyJWT / bcrypt / Fernet / pytest。

## 1. 快速启动

```bash
cd src

# 1) 安装依赖（推荐虚拟环境）
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
# source .venv/bin/activate
pip install -e .
pip install pytest            # 运行测试时安装

# 2) 准备配置
copy .env.example .env        # Windows
# cp .env.example .env        # macOS / Linux

# 3) 初始化数据库（建表 + 演示种子数据）
python scripts/init_db.py

# 4) 启动服务
uvicorn app.main:app --reload --port 8000
```

- Swagger：<http://127.0.0.1:8000/docs>
- 健康检查：`GET /health/live`、`GET /health/ready`、`GET /health/version`

`main.py` 的 lifespan 在开发环境下也会自动建库；显式执行 `init_db.py` 更便于排查问题。

## 2. 演示账号与鉴权

### 学生端

演示模式（`CS_DEMO_MODE=true`）只允许白名单用户：

```http
POST /api/v1/cs/sessions
X-Demo-Access-Code: DEMO-2026
Content-Type: application/json

{"userId": 1001, "channel": "web_demo"}
```

返回的 `sessionToken` 用于后续请求：`Authorization: Bearer <sessionToken>`。token 绑定 `user_id + session_id`，不能跨会话或跨用户使用。

可用演示用户：`1001`、`1002`、`1003`（`1004` 为停用账号）。

### 后台

| 用户名 | 密码 | 角色 |
|--------|------|------|
| `jiangwan` | `demo2026` | admin |
| `suye` | `demo2026` | operator |
| `guqing` | `demo2026` | auditor |
| `xuchuan` | `demo2026` | operator |
| `hanmei` | `demo2026` | operator（停用） |

```http
POST /api/v1/cs/admin/auth/login
{"username": "jiangwan", "password": "demo2026"}
```

后台 token 用于 `Authorization: Bearer <token>`。角色权限：

| 能力 | admin | operator | auditor |
|------|-------|----------|---------|
| KB / FAQ 编辑 | ✅ | ✅ | ❌ |
| KB / FAQ 发布、下架 | ✅ | ❌ | ❌ |
| 流程编辑 | ✅ | ✅ | ❌ |
| 流程发布、回滚 | ✅ | ❌ | ❌ |
| 模型配置 | ✅ | ❌ | ❌ |
| 指标 / 会话轨迹 / 转人工 | ✅ | ✅ | ✅ |
| 审计日志 | ✅ | ❌ | ✅ |
| 后台账号管理 | ✅ | ❌ | ❌ |

## 3. 目录结构

```text
src/
├── app/
│   ├── main.py                 # FastAPI 工厂、中间件、异常处理
│   ├── config.py               # 类型化配置（启动时校验）
│   ├── db.py                   # SQLite 初始化、SQLAlchemy engine/session、SQL helpers
│   ├── api/
│   │   ├── student.py          # 学生会话/消息/SSE/反馈/转人工
│   │   ├── admin.py            # 后台登录、KB/FAQ、流程、模型、指标、审计、账号
│   │   ├── deps.py             # 学生会话 token / 后台 JWT / RBAC
│   │   ├── errors.py           # PRD 错误码注册表
│   │   ├── envelope.py         # 统一响应 envelope
│   │   └── health.py           # 健康探针
│   ├── modules/
│   │   ├── edudata/            # edu-data 客户端（fake / HTTP）+ 业务对象校验
│   │   ├── intent/             # 规则意图分类与实体抽取
│   │   ├── retrieval/          # FAQ/KB 检索、引用、无命中话术
│   │   ├── taskflow/           # 任务引擎、槽位、栈、流程持久化
│   │   ├── orchestrator/       # 单轮编排：意图 → 任务/检索/转人工
│   │   ├── business/           # 转人工服务
│   │   ├── session/            # 会话/后台 JWT
│   │   └── llm/                # 厂商无关 LLM 网关（MVP 为 mock）
│   ├── observability/          # trace、日志脱敏、限流、审计、API 日志、指标、内容安全
│   ├── core/crypto.py          # 模型密钥 Fernet 加解密/掩码
│   └── sql/                    # schema.sql / seed.sql（与 docs/design/db 同步）
├── scripts/
│   ├── init_db.py              # 建库/种子数据
│   ├── generate_api_doc.py     # OpenAPI + 业务元数据 → Markdown API 文档
│   └── report_tests.py         # JUnit XML → Markdown 测试报告
├── tests/                      # pytest 测试（171 个用例）
├── data/                       # SQLite 数据文件（不入库）
├── pyproject.toml
└── .env.example
```

## 4. 主要 API

完整接口参考：[edu-cs-service-api.md](../docs/api/edu-cs-service-api.md)（含每个接口的鉴权、参数、请求/响应示例与错误码）。

重新生成：

```bash
python scripts/generate_api_doc.py
```

### 学生端 `/api/v1/cs`

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/sessions` | 创建会话（演示码 / 受信网关注入用户身份） |
| GET | `/sessions` | 我的会话列表 |
| GET | `/sessions/{id}` | 会话详情 |
| POST | `/sessions/{id}/token/refresh` | 刷新会话 token |
| GET | `/sessions/{id}/messages` | 消息历史（分页） |
| POST | `/sessions/{id}/messages` | 发送消息（普通响应） |
| POST | `/sessions/{id}/messages/stream` | 发送消息（SSE：meta/state/reference/delta/action/done） |
| GET | `/sessions/{id}/state` | 当前任务 / 任务栈 / 最近意图 |
| POST | `/sessions/{id}/tasks/{taskId}/cancel` | 取消任务 |
| POST | `/sessions/{id}/handoff` | 转人工（有订单上下文时创建工单） |
| POST | `/sessions/{id}/feedback` | 1–5 分满意度 |
| POST | `/sessions/{id}/close` | 关闭会话 |

消息幂等：`clientMessageId` 相同且内容一致时返回缓存回复；内容不一致返回 `CS_DUPLICATE_MESSAGE`。`messageType=business_object` 支持 `series/cohort/order/refund_request/ticket` 卡片入口。

### 后台 `/api/v1/cs/admin`

- `POST /auth/login`、`POST /auth/logout`、`GET /me`
- KB：分类 CRUD；文章 CRUD、提交、发布、下架、版本、回滚、复制
- FAQ：CRUD、发布/下架、CSV 导入/导出
- `POST /retrieval/test`：检索测试（返回引用与 `degraded` 标记）
- 流程：CRUD、发布、回滚、测试（测试模式不写业务）
- 模型配置：列表（密钥掩码）、更新（Fernet 加密）、连通性测试
- 指标：`GET /metrics/overview`
- 会话：列表、轨迹、软删除
- `GET /handoffs`、`GET /audit-logs`
- 后台账号：列表、创建、编辑

## 5. 关键设计

- **SQL-first 数据访问**：SQLAlchemy 负责 engine/session 与参数化 SQL，不依赖 ORM 关系；同一套 SQL 便于后续迁移 MySQL。
- **模块化单体**：按业务能力拆分 `modules/`，API 层只做协议与鉴权，编排/任务/检索各自独立。
- **edu-data 是业务事实源**：客服库只保存会话、任务、意图、工单/退款引用和指标，不复制订单/支付/学习明细。
- **规则优先的意图层**：MVP 用确定性规则分类 + 实体抽取；活动任务下默认延续，显式新任务可切换，转人工永远可打断。
- **任务栈**：最多暂存 3 个任务；任务完成后自动恢复栈顶任务及等待槽位。
- **写操作确认**：退款/工单先收集槽位并展示确认摘要，确认后才调用 edu-data 写接口；写接口带幂等键。
- **安全边界**：学生会话 token 绑定会话、后台 RBAC、密钥加密与掩码、日志脱敏、检索内容注入过滤、单进程滑动窗口限流。
- **统一错误**：`{code, message, data, traceId}`；业务错误码来自 PRD 注册表。

## 6. 测试

```bash
cd src

# 全量测试
python -m pytest

# 生成 JUnit XML
python -m pytest --junitxml="../docs/test/backend/junit-results.xml"

# 转成 Markdown 报告
python scripts/report_tests.py \
  "../docs/test/backend/junit-results.xml" \
  "../docs/test/backend/UNIT_TEST_REPORT.md"
```

当前结果：**171 passed，0 failed**。报告见 `../docs/test/backend/UNIT_TEST_REPORT.md`。

测试覆盖：配置/建库、健康探针、学生会话与消息、幂等、业务对象、意图分类、任务栈、退款/工单/订单/课程/学习进度、FAQ/KB 检索、后台 RBAC、KB/FAQ/流程/模型/指标/审计/账号、SSE、脱敏与安全工具、edu-data 契约。

## 7. 已知限制

1. **MySQL 未联调**：当前只验证 SQLite；生产迁移需按数据库设计文档执行 DDL/方言调整并回归。
2. **单进程限流**：`observability/rate_limit.py` 为内存滑动窗口，多实例部署需换 Redis。
3. **LLM 为 mock**：未接入真实模型；`LLMGateway` 已留出适配接口与超时/降级错误码。
4. **检索为关键词/FTS**：未启用向量检索，`retrieval/test` 返回 `degraded=true`；中文 FTS5 使用 trigram，短语需 ≥3 字，短词走 LIKE。
5. **SSE 不支持断线续传**：事件流一次性生成，未实现 `Last-Event-ID` 重放。
6. **SQLite 文件句柄（Windows）**：测试通过删表重建隔离数据，不删除数据库文件。
7. **演示数据**：密码、访问码、模型密文均为演示占位，不可用于生产。

## 8. 配置项

见 [`.env.example`](.env.example)。生产至少需要替换：

- `CS_ENV=prod`
- `CS_SESSION_TOKEN_SECRET` / `CS_ADMIN_JWT_SECRET`（≥32 字节随机值）
- `CS_DEMO_MODE=false`，由受信网关注入 `X-User-Id`
- `EDU_DATA_MODE=http` + `EDU_DATA_BASE_URL` + `EDU_DATA_SERVICE_KEY`
- `CS_LLM_MODE` / 模型配置
- `CS_CORS_ORIGINS` 指定明确前端域名

## 9. 前端联调

`../docs/design/ui` 下的静态原型已接入本服务，使用真实会话、后台 JWT、KB/FAQ、流程、模型、指标与审计数据。联调层位于 `../docs/design/ui/assets/js/api.js`。

在仓库根目录分别打开两个终端：

```bash
# 终端 1：后端
cd src
python scripts/init_db.py
uvicorn app.main:app --host 127.0.0.1 --port 8000

# 终端 2：静态站点（后端 CORS 默认允许 5173）
cd docs/design/ui
python -m http.server 5173 --bind 127.0.0.1
```

访问 `http://127.0.0.1:5173/student-login.html` 或 `http://127.0.0.1:5173/admin-login.html`。API 地址默认 `http://127.0.0.1:8000`，可通过 `?apiBase=http://host:port` 覆盖。详细说明见 `../docs/design/ui/README.md`。
