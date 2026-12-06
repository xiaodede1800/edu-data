# 教育智能客服系统数据库设计说明

| 项目 | 内容 |
|---|---|
| 文档名称 | 教育智能客服系统数据库设计说明 |
| 文档版本 | v1.0 |
| 文档状态 | 待评审 |
| 编写日期 | 2026-12-06 |
| 目标数据库 | MVP：SQLite 3.34+；上线：MySQL 8.0+ |
| 交付脚本 | [`script.sql`](script.sql)、[`init_data.sql`](init_data.sql) |
| 需求依据 | [PROJECT_PRD.md](../../prd/PROJECT_PRD.md) v1.0、[模块计划索引](../plans/README.md) |
| 主要读者 | 后端研发、测试、运维、项目评审人 |

> 本文档描述客服库的逻辑模型、SQLite MVP 实现、索引与约束、初始化数据、运维规则，以及迁移到 MySQL 的映射方案。`script.sql` 是可执行的建表脚本，`init_data.sql` 是可重复执行的演示数据脚本。

---

## 1. 设计结论

### 1.1 一句话方案

在 SQLite 中建立 **22 张业务表 + 3 张 FTS5 虚拟表**，覆盖会话、消息、任务、知识库、FAQ、流程配置、模型配置、幂等、审计与日聚合指标；业务事实仍以 edu-data 为唯一真相源，客服库只保存会话状态、任务上下文、配置、引用和审计所需数据。

### 1.2 分层

| 分组 | 表 | 说明 |
|---|---|---|
| 账号与配置 | `cs_admin_user`、`cs_system_config`、`cs_model_config` | 后台登录、RBAC 角色、阈值/超时/保留期、聊天与 embedding/rerank 配置 |
| 流程定义 | `cs_flow_definition`、`cs_flow_version` | 配置驱动的任务流程；发布生成不可变版本 |
| 知识与 FAQ | `cs_kb_category`、`cs_kb_article`、`cs_kb_article_version`、`cs_kb_chunk`、`cs_faq`、`cs_faq_variant` | 草稿/线上版本分离；文章分块；FTS5 检索 |
| 会话与任务 | `cs_session`、`cs_task_instance`、`cs_task_event`、`cs_message`、`cs_intent_log`、`cs_feedback`、`cs_handoff_record` | 会话、消息、任务状态机、任务栈、意图轨迹、满意度、转人工 |
| 观测与治理 | `cs_api_call_log`、`cs_idempotency_record`、`cs_metric_daily`、`cs_admin_audit_log` | 外部调用、写操作幂等、运营指标、后台审计 |

另有 SQLite FTS5 虚拟表：

- `cs_kb_chunk_fts`
- `cs_faq_fts`
- `cs_faq_variant_fts`

### 1.3 关键取舍

1. **不复制 edu-data 业务库**：只保存 `user_id`、`student_id`、`order_id`、`order_item_id`、`cohort_id`、`refund_request_id`、`ticket_id` 等引用；金额、订单、退款、学习明细不进入客服库作为第二数据源。
2. **草稿与线上版本分离**：`cs_kb_article.content_md` 是编辑草稿，检索读取 `current_version_id` 指向的 `cs_kb_article_version`。
3. **JSON 用在合适处**：槽位、任务结果、引用、候选意图、流程定义、模型参数用 JSON；状态、金额、ID、时间仍用结构化列。
4. **日志追加写**：任务事件、意图轨迹、外部调用日志、审计日志只追加，不修改；审计至少保留 1 年。
5. **幂等本地闭环**：写操作先在 `cs_idempotency_record` 落 `pending`，成功/失败后更新响应；业务任务写入 `cs_task_event`，用于恢复与对账。
6. **SQLite 约束尽量前移**：用 `CHECK`、外键、唯一索引和部分唯一索引把关键规则落到数据库层；指针类字段由应用校验并在文档中标注。

---

## 2. 范围与数据归属

### 2.1 范围内

- 会话创建、消息、SSE 事件、业务对象消息、会话恢复与反馈。
- 意图轨迹、任务实例、任务槽位、任务栈、任务事件。
- 知识库与 FAQ 的草稿、发布版本、分块与检索索引。
- 任务流程定义、版本、发布/回滚。
- 模型配置、embedding/rerank 配置、密钥密文与连通性状态。
- 转人工记录、外部 API/LLM 调用日志、日聚合指标、后台审计。
- 初始化演示数据。

### 2.2 范围外

- edu-data 的课程、订单、支付、退款、履约、学习、工单数据。
- 业务金额/状态的权威存储；客服库不自行计算或保存业务金额台账。
- 人工坐席工作台、退款审批、退款打款。
- 完整 RBAC 配置器（自定义角色、权限树）、SSO、职员同步。
- 向量数据库的部署与运维；MVP 默认使用 FTS5 关键词检索，embedding 仅保留可选字段。

### 2.3 数据归属

| 数据 | 归属 | 本库处理方式 |
|---|---|---|
| 用户、学员档案、订单、退款、工单、学习数据 | edu-data | 只保存外部 ID 与必要快照；不建跨库外键 |
| 会话、消息、任务、槽位、意图、反馈 | 客服系统 | 本库持久化 |
| FAQ、知识库、流程、模型、系统配置 | 客服系统 | 本库持久化 |
| 后台账号、角色、审计 | 客服系统 | 本库持久化 |
| 知识库分块与 FTS 索引 | 客服系统 | `cs_kb_chunk` + FTS5 |
| 运营指标 | 客服系统 | `cs_metric_daily`（日聚合） |

---

## 3. SQLite MVP 与 MySQL 上线策略

### 3.1 为什么 MVP 用 SQLite

- **零运维**：一个数据库文件即可启动，适合演示、联调、单机试点。
- **事务与约束齐全**：支持外键、CHECK、唯一索引、部分索引、触发器。
- **够用的检索**：FTS5 支持 BM25 关键词召回；MVP 未配置 embedding 时可正常工作。
- **迁移成本可控**：表结构采用通用 SQL 风格，保留 MySQL 迁移映射（见第 11 章）。

### 3.2 SQLite 运行参数

`script.sql` 开头已设置：

```sql
PRAGMA foreign_keys = ON;
PRAGMA journal_mode = WAL;
PRAGMA synchronous = NORMAL;
PRAGMA busy_timeout = 5000;
```

说明：

- `foreign_keys` 是**连接级**设置。应用每次建立连接都必须重新执行 `PRAGMA foreign_keys = ON`，否则外键不生效。
- WAL 模式允许多读一写；MVP 的写请求应通过单进程写队列或短事务串行化，避免 `database is locked`。
- `busy_timeout` 让写锁等待 5 秒后失败，应用层需捕获并重试/返回“系统繁忙”。

### 3.3 SQLite 版本与扩展要求

| 能力 | 要求 | 用途 |
|---|---|---|
| SQLite | 3.34+ | FTS5 `trigram` tokenizer |
| FTS5 | 编译启用 | 知识块、FAQ、相似问法的关键词召回 |
| JSON1 | 编译启用 | `json_valid()` 校验；JSON 读写 |
| WAL | 文件数据库 | 多读一写；MVP 并发 |

### 3.4 SQLite 的明确限制

1. **单写者**：不适合高并发写入；目标试点规模 100 并发会话、20 QPS 读多写少。写入必须短事务。
2. **无原生向量类型**：`embedding_json` 只作为可选快照；MVP 默认 FTS5/BM25。需要向量召回时迁移 MySQL 向量列/独立向量库。
3. **中文分词**：FTS5 `trigram` 对 **3 个及以上汉字**的查询有效；1–2 个汉字的查询由应用回退 `LIKE`。这比 MySQL ngram/FULLTEXT 弱，在文档中作为已知限制。
4. **无行级安全**：用户隔离、管理端 RBAC 由应用层保证，数据库只保存用户/角色 ID。
5. **JSON 查询能力有限**：JSON 字段用于快照与配置，不作为高频查询条件；需要过滤的字段应结构化。
6. **部分索引差异**：SQLite 支持部分唯一索引，MySQL 不支持，迁移时用生成列替代（见 11.4）。

### 3.5 上线 MySQL 的触发条件

满足以下任一条件即应迁移 MySQL 8：

- 出现多实例部署或写入并发明显上升。
- 单表消息/日志预估超过 500 万行，或数据库文件超过 5–10 GB。
- 需要双写、读写分离、在线备份/恢复 SLA。
- 需要 MySQL ngram FULLTEXT 或独立向量检索。
- 需要更成熟的连接池、审计、监控与运维工具链。

### 3.6 SQLite → MySQL 类型与特性映射

| SQLite 实现 | MySQL 8 建议 | 说明 |
|---|---|---|
| `INTEGER PRIMARY KEY AUTOINCREMENT` | `BIGINT AUTO_INCREMENT PRIMARY KEY` | 内部主键 |
| `TEXT` 时间 | `DATETIME` | 应用统一按 Asia/Shanghai 写入 |
| `TEXT` 日期 | `DATE` | 生效日期等 |
| `REAL` | `DOUBLE` | 置信度、指标值 |
| `INTEGER` 0/1 | `TINYINT(1)` | 布尔语义 |
| `TEXT` JSON | `JSON` | 槽位、结果、引用、配置 |
| `TEXT + CHECK` 枚举 | `VARCHAR(32) + CHECK` | MySQL 8.0.16+ 支持 CHECK；也可用应用枚举 |
| `COLLATE NOCASE` | `utf8mb4_0900_ai_ci` | 用户名/编码大小写不敏感 |
| 部分唯一索引 | 生成列 + 唯一索引 / 触发器 | MySQL 不支持 `WHERE` 部分索引 |
| FTS5 虚拟表 | `FULLTEXT ... WITH PARSER ngram` | 中文全文检索 |
| FTS5 同步触发器 | 删除 / 改为应用维护 | MySQL FULLTEXT 随基表维护 |
| `datetime('now','+8 hours')` 默认值 | `CURRENT_TIMESTAMP` + 会话时区 | 应用层统一时间 |
| `PRAGMA ...` | 删除 | MySQL 使用连接池/服务端参数 |
| `INSERT OR IGNORE` | `INSERT IGNORE` 或 `ON DUPLICATE KEY UPDATE` | 初始化/幂等场景 |

---

## 4. 命名与通用约定

### 4.1 命名

- 表名：`cs_` 前缀 + 小写下划线，单数语义（`cs_session`、`cs_task_instance`）。
- 字段名：小写下划线；布尔/逻辑删除用 `yn`、`degraded`、`write_operation`。
- 主键：`id`；对外可读编号单独字段（`session_no`、`handoff_no`、`audit_no`）。
- 外键：`<entity>_id`；外部服务引用同样命名，但不建跨库外键。
- 索引：`ix_` 普通索引，`ux_` 唯一索引；部分索引在注释中说明条件。

### 4.2 主键与业务编号

- 所有内部表使用 `INTEGER PRIMARY KEY AUTOINCREMENT`，方便分页、关联与迁移。
- 对外展示的会话号、工单号、退款号等由业务服务生成，本库只保存字符串编号。
- 不使用数据库自增 ID 直接作为对外安全凭据；会话 token 是不透明签名串，数据库不保存明文 token。

### 4.3 时间

- 语义时区：`Asia/Shanghai`。
- 日期时间：`YYYY-MM-DD HH:mm:ss`；日期：`YYYY-MM-DD`。
- 数据库默认值使用 `datetime('now','+8 hours')`，避免服务器 UTC 偏差。
- 应用写入时仍应显式传入时间，数据库默认值只作为兜底；`updated_at` 由应用在更新时维护。
- 追加型日志（任务事件、意图轨迹、调用日志、审计）只要求 `created_at`，这是对“每表 created_at/updated_at”约定的有意例外。

### 4.4 逻辑删除

- 需要逻辑删除的表带 `yn`：`1` 有效，`0` 已删除。
- 查询默认带 `yn = 1`；审计/合规查询可显式包含 `yn = 0`。
- 物理删除只用于保留期清理、测试重建或明确的合规流程；外键 `ON DELETE` 规则见各表说明。

### 4.5 JSON 字段

- 统一用 `TEXT` 保存 JSON，使用 `CHECK (json_valid(...))` 校验（空值允许时加 `IS NULL OR`）。
- JSON 字段只用于**可变结构/快照**，例如任务槽位、引用、候选意图、流程定义、模型参数；不把状态、金额、时间等应结构化字段塞进 JSON。
- 应用读取时仍要做 Schema 校验，数据库的 `json_valid` 只保证语法，不保证业务结构。

### 4.6 枚举

枚举统一用 `TEXT + CHECK`。原因是：

- SQLite 没有真正的 ENUM；
- MySQL 的 ENUM 修改成本高；
- 文本 + CHECK 更容易迁移、审计与前端展示。

完整枚举见附录 A。

### 4.7 范围与机构字段

首版仅启用平台范围。为将来多机构保留：

- `scope`：`platform` / `institution`。
- `institution_id`：`0` 表示平台级（不使用 NULL），避免 SQLite/MySQL 唯一索引对 NULL 的不同处理。
- CHECK 约束保证 `platform ↔ 0`、`institution ↔ >0`。

### 4.8 外部引用与指针

- **跨服务 ID**：`user_id`、`student_id`、`ticket_id` 等不建外键，只保存值；原因是不可能在客服库建 edu-data 表的外键，且业务数据库独立部署。
- **应用维护指针**：
  - `cs_session.current_task_id` → `cs_task_instance.id`
  - `cs_kb_article.current_version_id` → `cs_kb_article_version.id`
  - `cs_flow_definition.current_version_id` → `cs_flow_version.id`
  这三个指针为避免循环外键而**不建数据库外键**，由应用在事务中维护；初始化数据已校验指针有效。
- **内部外键**：会话→消息/任务、任务→事件、文章→版本/分块、FAQ→相似问法等均建外键。

### 4.9 金额

本库不存业务金额。任务槽位中的 `applyAmount` 是用户输入的退款申请金额快照，保存在 `slots_json`；它不是财务台账，最终以 edu-data 的退款记录为准。

---

## 5. 实体关系概览

### 5.1 会话与任务

```mermaid
erDiagram
    cs_session ||--o{ cs_message : contains
    cs_session ||--o{ cs_task_instance : runs
    cs_session ||--o{ cs_feedback : receives
    cs_session ||--o{ cs_handoff_record : hands_off
    cs_task_instance ||--o{ cs_task_event : emits
    cs_task_instance ||--o{ cs_message : anchors
    cs_flow_definition ||--o{ cs_flow_version : versions
    cs_flow_version ||--o{ cs_task_instance : snapshot_of
    cs_message ||--o{ cs_intent_log : explains
    cs_admin_user ||--o{ cs_handoff_record : operates
```

说明：

- 一个会话可有多个消息、多个任务（同一时刻最多一个进行中任务）、多个反馈/转人工记录。
- 任务事件追加写，用于状态回放与恢复。
- 消息与意图轨迹是 1 对 0..1（每个用户消息一条意图轨迹；助手消息通常没有）。
- 流程版本是任务创建时的快照；后续流程发布不影响已创建任务。

### 5.2 内容与配置

```mermaid
erDiagram
    cs_kb_category ||--o{ cs_kb_category : parent_of
    cs_kb_category ||--o{ cs_kb_article : classifies
    cs_kb_article ||--o{ cs_kb_article_version : versions
    cs_kb_article_version ||--o{ cs_kb_chunk : chunks
    cs_kb_category ||--o{ cs_faq : classifies
    cs_faq ||--o{ cs_faq_variant : variants
    cs_flow_definition ||--o{ cs_flow_version : versions
    cs_admin_user ||--o{ cs_model_config : updates
    cs_admin_user ||--o{ cs_admin_audit_log : writes
```

说明：

- `cs_kb_article.content_md` 是草稿；检索读 `current_version_id` 指向的版本。
- `cs_kb_chunk` 按文章版本分块；FTS5 索引同步由触发器维护。
- FAQ 标准问题与相似问法分表，检索分别命中后按 `faq_id` 合并。

---

## 6. 表目录与容量预估

> 容量为 MVP/试点规模估算，生产以实际流量为准。行数不包含 FTS5 内部影子表。

| 表 | 分组 | 预估行数 | 保留策略 | 说明 |
|---|---|---:|---|---|
| `cs_admin_user` | 账号 | < 100 | 长期 | 后台账号与角色 |
| `cs_system_config` | 配置 | < 200 | 长期 | 阈值/超时/保留期 |
| `cs_model_config` | 配置 | < 20 | 长期 | 聊天/embedding/rerank |
| `cs_flow_definition` | 流程 | < 100 | 长期 | 流程元数据 |
| `cs_flow_version` | 流程 | < 1,000 | 长期 | 发布快照 |
| `cs_kb_category` | 内容 | < 500 | 长期 | 分类树 |
| `cs_kb_article` | 内容 | < 10,000 | 长期 | 草稿/状态/当前版本指针 |
| `cs_kb_article_version` | 内容 | < 100,000 | 长期 | 历史版本快照 |
| `cs_kb_chunk` | 内容 | < 1,000,000 | 随版本 | 检索分块；可清理旧版本分块 |
| `cs_faq` | 内容 | < 50,000 | 长期 | FAQ 标准问题 |
| `cs_faq_variant` | 内容 | < 200,000 | 长期 | 相似问法 |
| `cs_session` | 会话 | < 1,000,000 | 30 天无活动 | 会话主表 |
| `cs_task_instance` | 任务 | < 1,000,000 | 随会话/审计 | 任务实例 |
| `cs_task_event` | 任务 | < 10,000,000 | 180 天 | 追加事件 |
| `cs_message` | 会话 | < 50,000,000 | 180 天 | 消息正文 |
| `cs_intent_log` | 会话 | < 10,000,000 | 30 天 | 意图轨迹，含脱敏需求 |
| `cs_feedback` | 会话 | < 1,000,000 | 180 天 | 满意度 |
| `cs_handoff_record` | 会话 | < 500,000 | 1 年 | 转人工记录 |
| `cs_api_call_log` | 观测 | < 50,000,000 | 30 天 | 业务 API + LLM 调用 |
| `cs_idempotency_record` | 观测 | < 1,000,000 | 24 小时 | 写操作幂等 |
| `cs_metric_daily` | 观测 | < 1,000,000 | 长期/按年归档 | 日聚合指标 |
| `cs_admin_audit_log` | 治理 | < 1,000,000 | 1 年 | 后台审计，只追加 |

---

## 7. 表结构详解

> 类型列按 SQLite 写法。MySQL 迁移映射见第 3.6 节；默认值 `datetime('now','+8 hours')` 在 MySQL 中改为应用写入或 `CURRENT_TIMESTAMP` + 时区设置。

### 7.1 `cs_admin_user` 后台账号

**用途**：后台登录、RBAC 角色、登录锁定、绑定 edu-data 职员 ID。

| 字段 | 类型 | 空 | 默认 | 约束/说明 |
|---|---|---|---|---|
| `id` | INTEGER | 否 | 自增 | 主键 |
| `username` | TEXT | 否 | — | 唯一，`NOCASE`，登录名 |
| `password_hash` | TEXT | 否 | — | bcrypt/Argon2id 哈希，禁止明文 |
| `display_name` | TEXT | 否 | — | 后台显示名 |
| `role` | TEXT | 否 | — | `admin` / `operator` / `auditor` |
| `institution_id` | INTEGER | 否 | 0 | 0 表示平台级；机构级预留 |
| `edu_user_id` | INTEGER | 是 | NULL | 绑定 edu-data 用户 |
| `edu_staff_id` | INTEGER | 是 | NULL | 绑定 edu-data 职员，用于 X-Operator-User-Id |
| `status` | TEXT | 否 | `active` | `active` / `disabled` |
| `failed_login_count` | INTEGER | 否 | 0 | 连续失败次数 |
| `locked_until` | TEXT | 是 | NULL | 锁定截止时间 |
| `last_login_at` | TEXT | 是 | NULL | 最近登录 |
| `last_login_ip` | TEXT | 是 | NULL | 最近登录 IP |
| `created_at` / `updated_at` | TEXT | 否 | 当前时间+8 | 审计时间 |

索引：`ux` 用户名唯一；`ix_cs_admin_user_role_status(role,status)`。

约束：管理员角色才能发布/下架/回滚/配置模型/管理账号；该规则由应用鉴权实现，数据库只存角色。

---

### 7.2 `cs_system_config` 系统配置

| 字段 | 类型 | 空 | 默认 | 说明 |
|---|---|---|---|---|
| `id` | INTEGER | 否 | 自增 | 主键 |
| `config_key` | TEXT | 否 | — | 唯一，`NOCASE` |
| `config_value_json` | TEXT | 否 | — | JSON 值，`json_valid` 校验 |
| `description` | TEXT | 是 | NULL | 运营可读说明 |
| `updated_by` | INTEGER | 是 | NULL | 外键 `cs_admin_user.id`，`ON DELETE SET NULL` |
| `created_at` / `updated_at` | TEXT | 否 | 当前时间+8 | 时间 |

初始化包含意图阈值、槽位重试、会话/消息/日志保留期、读写超时、检索 TopK、限流、演示白名单等 35 项（见附录 C）。

---

### 7.3 `cs_model_config` 模型配置

| 字段 | 类型 | 空 | 默认 | 说明 |
|---|---|---|---|---|
| `id` | INTEGER | 否 | 自增 | 主键 |
| `config_key` | TEXT | 否 | — | 唯一；如 `llm.chat.default` |
| `config_type` | TEXT | 否 | — | `chat` / `embedding` / `rerank` / `other` |
| `provider` | TEXT | 否 | — | Anthropic / OpenAI 兼容 / 本地兼容 |
| `base_url` | TEXT | 否 | — | 模型服务地址 |
| `model_name` | TEXT | 否 | — | 模型名，非空 |
| `api_key_cipher` | TEXT | 是 | NULL | 加密后的密钥密文；禁止明文 |
| `params_json` | TEXT | 否 | `{}` | 温度、最大 token、上下文、维度、批量大小等 |
| `timeout_ms` | INTEGER | 否 | 15000 | 正数 |
| `status` | TEXT | 否 | `active` | `active` / `disabled` |
| `last_test_status` | TEXT | 否 | `untested` | `untested` / `connected` / `failed` |
| `last_test_latency_ms` | INTEGER | 是 | NULL | 最近连通性耗时 |
| `last_test_error` | TEXT | 是 | NULL | 最近失败原因（脱敏） |
| `last_tested_at` | TEXT | 是 | NULL | 最近测试时间 |
| `updated_by` | INTEGER | 是 | NULL | 外键管理员 |
| `created_at` / `updated_at` | TEXT | 否 | 当前时间+8 | 时间 |

索引：`ix_cs_model_config_type(config_type,status)`。密钥只写不读；接口返回掩码。

---

### 7.4 `cs_flow_definition` 流程定义

| 字段 | 类型 | 空 | 默认 | 说明 |
|---|---|---|---|---|
| `id` | INTEGER | 否 | 自增 | 主键 |
| `flow_code` | TEXT | 否 | — | 唯一，`NOCASE` |
| `flow_name` | TEXT | 否 | — | 流程名 |
| `status` | TEXT | 否 | `draft` | `draft` / `published` / `offline` |
| `current_version_id` | INTEGER | 是 | NULL | 指向 `cs_flow_version.id`，应用校验 |
| `write_operation` | INTEGER | 否 | 0 | 是否包含写操作（0/1） |
| `created_by` | INTEGER | 是 | NULL | 外键管理员 |
| `yn` | INTEGER | 否 | 1 | 逻辑删除 |
| `created_at` / `updated_at` | TEXT | 否 | 当前时间+8 | 时间 |

索引：唯一 `flow_code`；`ix_cs_flow_definition_status(status,yn)`；`ix_cs_flow_definition_current_version(current_version_id)`。

---

### 7.5 `cs_flow_version` 流程版本

| 字段 | 类型 | 空 | 默认 | 说明 |
|---|---|---|---|---|
| `id` | INTEGER | 否 | 自增 | 主键 |
| `flow_id` | INTEGER | 否 | — | 外键 `cs_flow_definition.id`，`ON DELETE CASCADE` |
| `version_no` | INTEGER | 否 | — | >0；与 flow_id 唯一 |
| `definition_json` | TEXT | 否 | — | 流程定义 JSON，`json_valid` |
| `change_note` | TEXT | 是 | NULL | 变更说明 |
| `published_at` | TEXT | 否 | — | 发布时间 |
| `published_by` | INTEGER | 是 | NULL | 外键管理员 |
| `created_at` | TEXT | 否 | 当前时间+8 | 创建时间 |

唯一：`(flow_id, version_no)`。版本发布后不可变；执行中任务使用创建时的 `flow_version_id` 快照。

---

### 7.6 `cs_kb_category` 知识分类

| 字段 | 类型 | 空 | 默认 | 说明 |
|---|---|---|---|---|
| `id` | INTEGER | 否 | 自增 | 主键 |
| `parent_id` | INTEGER | 是 | NULL | 自引用外键，`ON DELETE RESTRICT` |
| `category_code` | TEXT | 否 | — | 分类编码，`NOCASE` |
| `category_name` | TEXT | 否 | — | 非空 |
| `scope` | TEXT | 否 | `platform` | `platform` / `institution` |
| `institution_id` | INTEGER | 否 | 0 | 0=平台级 |
| `sort_no` | INTEGER | 否 | 0 | 排序 |
| `yn` | INTEGER | 否 | 1 | 逻辑删除 |
| `created_at` / `updated_at` | TEXT | 否 | 当前时间+8 | 时间 |

唯一：`(scope, institution_id, category_code)`；索引 `(parent_id, sort_no, yn)`。有子分类或文章时禁止物理/逻辑删除（应用 + RESTRICT）。

---

### 7.7 `cs_kb_article` 知识文章

| 字段 | 类型 | 空 | 默认 | 说明 |
|---|---|---|---|---|
| `id` | INTEGER | 否 | 自增 | 主键 |
| `category_id` | INTEGER | 否 | — | 外键分类，RESTRICT |
| `scope` | TEXT | 否 | `platform` | 范围 |
| `institution_id` | INTEGER | 否 | 0 | 0=平台 |
| `title` | TEXT | 否 | — | 非空 |
| `summary` | TEXT | 是 | NULL | 摘要 |
| `content_md` | TEXT | 否 | `''` | **编辑草稿** Markdown |
| `tags_json` | TEXT | 否 | `[]` | JSON 数组 |
| `edit_status` | TEXT | 否 | `draft` | `draft` / `published` / `offline` |
| `current_version_id` | INTEGER | 是 | NULL | 线上版本指针，应用校验 |
| `effective_from` / `effective_to` | TEXT | 是 | NULL | 生效/失效日期；NULL=不限 |
| `index_status` | TEXT | 否 | `pending` | `pending` / `indexed` / `error` |
| `submitted_at` | TEXT | 是 | NULL | 提交发布审核时间；“待发布”= draft + submitted_at 非空 |
| `submitted_by` | INTEGER | 是 | NULL | 提交人 |
| `last_published_at` | TEXT | 是 | NULL | 最近发布时间 |
| `created_by` / `updated_by` | INTEGER | 是 | NULL | 管理员 |
| `yn` | INTEGER | 否 | 1 | 逻辑删除 |
| `created_at` / `updated_at` | TEXT | 否 | 当前时间+8 | 时间 |

索引：`(category_id, edit_status, updated_at DESC, yn)`、`(index_status, yn)`、`(current_version_id)`、`(scope, institution_id, edit_status, effective_from, effective_to)`。

关键规则：

- 线上检索只读 `current_version_id` 指向的版本内容；`content_md` 是草稿。
- 发布校验标题、正文、分类、生效时间、适用范围；数据库只做基础 CHECK，业务校验在应用层。
- 下架不删除版本，只把 `edit_status` 置 `offline` 并停止检索。

---

### 7.8 `cs_kb_article_version` 文章版本

| 字段 | 类型 | 空 | 默认 | 说明 |
|---|---|---|---|---|
| `id` | INTEGER | 否 | 自增 | 主键 |
| `article_id` | INTEGER | 否 | — | 外键文章，`ON DELETE CASCADE` |
| `version_no` | INTEGER | 否 | — | >0；与文章唯一 |
| `title` / `summary` / `content_md` / `tags_json` | TEXT | 否/是/否/否 | — | 发布时快照 |
| `change_note` | TEXT | 是 | NULL | 变更说明 |
| `created_by` | INTEGER | 是 | NULL | 发布人 |
| `created_at` | TEXT | 否 | 当前时间+8 | 创建时间 |

唯一：`(article_id, version_no)`。版本不可变；回滚通过切换 `cs_kb_article.current_version_id` 实现。标题/摘要/标签也做快照，避免历史版本受后续标题修改影响。

---

### 7.9 `cs_kb_chunk` 知识分块

| 字段 | 类型 | 空 | 默认 | 说明 |
|---|---|---|---|---|
| `id` | INTEGER | 否 | 自增 | 主键 |
| `article_id` | INTEGER | 否 | — | 外键文章，CASCADE |
| `article_version_id` | INTEGER | 否 | — | 外键版本，CASCADE |
| `chunk_no` | INTEGER | 否 | — | >0；与版本唯一 |
| `heading_path` | TEXT | 否 | `''` | 标题路径，如“退款 > 到账时效” |
| `content` | TEXT | 否 | — | 分块正文，非空 |
| `token_count` | INTEGER | 否 | 0 | 预估 token 数 |
| `scope` / `institution_id` | TEXT/INTEGER | 否 | platform/0 | 检索过滤 |
| `category_id` | INTEGER | 否 | — | 分类外键，RESTRICT |
| `effective_from` / `effective_to` | TEXT | 是 | NULL | 生效区间 |
| `index_status` | TEXT | 否 | `pending` | `pending` / `indexed` / `error` |
| `embedding_json` | TEXT | 是 | NULL | 可选向量快照（JSON 数组） |
| `embedding_model` | TEXT | 是 | NULL | embedding 模型名 |
| `embedding_updated_at` | TEXT | 是 | NULL | 向量更新时间 |
| `yn` | INTEGER | 否 | 1 | 逻辑删除 |
| `created_at` / `updated_at` | TEXT | 否 | 当前时间+8 | 时间 |

唯一：`(article_version_id, chunk_no)`；索引：`(article_version_id, chunk_no)`、`(article_id, yn)`、`(scope, institution_id, index_status, yn, category_id)`。

检索规则：只召回 `index_status='indexed'`、`yn=1`、当前版本、生效期内、状态可用的分块；索引失败条目不进入回答。

---

### 7.10 `cs_faq` FAQ

| 字段 | 类型 | 空 | 默认 | 说明 |
|---|---|---|---|---|
| `id` | INTEGER | 否 | 自增 | 主键 |
| `scope` / `institution_id` | TEXT/INTEGER | 否 | platform/0 | 范围 |
| `category_id` | INTEGER | 否 | — | 分类外键，RESTRICT |
| `question` | TEXT | 否 | — | 标准问题 |
| `normalized_question` | TEXT | 否 | — | 去空格/标点后的归一化问题 |
| `answer` | TEXT | 否 | — | 答案 |
| `priority` | INTEGER | 否 | 0 | 0–100，越大越优先 |
| `status` | TEXT | 否 | `draft` | `draft` / `published` / `offline` |
| `effective_from` / `effective_to` | TEXT | 是 | NULL | 生效区间 |
| `created_by` / `updated_by` | INTEGER | 是 | NULL | 管理员 |
| `yn` | INTEGER | 否 | 1 | 逻辑删除 |
| `created_at` / `updated_at` | TEXT | 否 | 当前时间+8 | 时间 |

索引：`(category_id, status, priority DESC, yn)`、`(normalized_question)`、`(scope, institution_id, status, effective_from, effective_to, yn)`。同一分类下标准问题重复由应用提示，不强制唯一，允许运营确认后保留。

---

### 7.11 `cs_faq_variant` 相似问法

| 字段 | 类型 | 空 | 默认 | 说明 |
|---|---|---|---|---|
| `id` | INTEGER | 否 | 自增 | 主键 |
| `faq_id` | INTEGER | 否 | — | 外键 FAQ，CASCADE |
| `variant_text` | TEXT | 否 | — | 相似问法原文 |
| `normalized_text` | TEXT | 否 | — | 归一化文本 |
| `yn` | INTEGER | 否 | 1 | 逻辑删除 |
| `created_at` / `updated_at` | TEXT | 否 | 当前时间+8 | 时间 |

部分唯一：`(faq_id, normalized_text) WHERE yn=1`；索引 `(normalized_text, yn)`。软删除后的同文本可再次添加。

---

### 7.12 `cs_session` 会话

| 字段 | 类型 | 空 | 默认 | 说明 |
|---|---|---|---|---|
| `id` | INTEGER | 否 | 自增 | 主键 |
| `session_no` | TEXT | 否 | — | 唯一会话号，如 `CS202612060001` |
| `user_id` | INTEGER | 否 | — | edu-data `sys_user.id`，无跨库外键 |
| `student_id` | INTEGER | 是 | NULL | edu-data 学员档案 ID |
| `channel` | TEXT | 否 | `web_demo` | `web_demo` / `web` / `app` / `wechat` / `api` 等 |
| `status` | TEXT | 否 | `active` | `active` / `closed` / `expired` |
| `handoff_status` | TEXT | 否 | `none` | `none` / `pending` / `created` / `failed` / `no_ticket` |
| `current_task_id` | INTEGER | 是 | NULL | 当前任务指针，应用校验 |
| `entry_context_json` | TEXT | 是 | NULL | 入口上下文（来源页面/课程/班次/订单） |
| `context_summary` | TEXT | 是 | NULL | 上下文压缩摘要 |
| `last_message_at` | TEXT | 是 | NULL | 最后消息时间 |
| `closed_at` | TEXT | 是 | NULL | 关闭时间 |
| `expires_at` | TEXT | 是 | NULL | 过期时间（默认 30 天无活动） |
| `yn` | INTEGER | 否 | 1 | 逻辑删除 |
| `created_at` / `updated_at` | TEXT | 否 | 当前时间+8 | 时间 |

索引：`(user_id, status, last_message_at DESC, yn)`、`(status, expires_at, yn)`、`(current_task_id)`。

状态机：

```text
active --用户关闭/超时--> closed
active --长期无活动--> expired
closed / expired 不可写入
```

---

### 7.13 `cs_task_instance` 任务实例

| 字段 | 类型 | 空 | 默认 | 说明 |
|---|---|---|---|---|
| `id` | INTEGER | 否 | 自增 | 主键 |
| `session_id` | INTEGER | 否 | — | 外键会话，CASCADE |
| `task_type` | TEXT | 否 | — | 如 `refund_request` |
| `flow_version_id` | INTEGER | 否 | — | 外键流程版本，RESTRICT；创建时快照 |
| `status` | TEXT | 否 | — | `collecting` / `confirming` / `executing` / `completed` / `failed` / `suspended` / `cancelled` |
| `stack_position` | INTEGER | 是 | NULL | suspended 时 1–3；其他状态必须 NULL |
| `parent_task_id` | INTEGER | 是 | NULL | 自引用外键，SET NULL |
| `queued_intent_json` | TEXT | 是 | NULL | executing 期间排队的新意图 |
| `slots_json` | TEXT | 否 | `{}` | 已填槽位 |
| `missing_slots_json` | TEXT | 否 | `[]` | 缺失槽位快照 |
| `result_json` | TEXT | 是 | NULL | 任务结果/业务编号/错误 |
| `confirm_summary_json` | TEXT | 是 | NULL | 确认摘要快照 |
| `started_at` / `ended_at` / `last_event_at` | TEXT | 是 | NULL | 时间 |
| `yn` | INTEGER | 否 | 1 | 逻辑删除 |
| `created_at` / `updated_at` | TEXT | 否 | 当前时间+8 | 时间 |

关键约束：

- **同一会话最多一个进行中任务**：部分唯一索引 `ux_cs_task_active_session(session_id) WHERE status IN ('collecting','confirming','executing') AND yn=1`。
- **任务栈最多 3 层且位置唯一**：部分唯一索引 `ux_cs_task_stack_position(session_id, stack_position) WHERE status='suspended' AND yn=1`，并用 CHECK 限定 1–3。
- `flow_version_id` 保证任务使用创建时的流程快照；后续发布不影响运行中任务。
- 任务状态切换必须同时写 `cs_task_event`。

状态机：

```text
collecting --槽位齐全--> confirming --用户确认--> executing --成功--> completed
collecting / confirming --新任务--> suspended --恢复--> collecting/confirming
collecting / confirming / suspended --取消--> cancelled
executing --业务失败--> failed
executing 期间新意图 -> queued_intent（不并发切换）
```

---

### 7.14 `cs_task_event` 任务事件

| 字段 | 类型 | 空 | 默认 | 说明 |
|---|---|---|---|---|
| `id` | INTEGER | 否 | 自增 | 主键 |
| `task_id` | INTEGER | 否 | — | 外键任务，CASCADE |
| `event_type` | TEXT | 否 | — | 见下 |
| `payload_json` | TEXT | 否 | `{}` | 事件数据 |
| `trace_id` | TEXT | 否 | — | 关联 trace |
| `created_at` | TEXT | 否 | 当前时间+8 | 创建时间 |

允许事件：`created`、`slot_filled`、`slot_invalid`、`confirm_shown`、`confirmed`、`execute_started`、`execute_succeeded`、`execute_failed`、`suspended`、`resumed`、`cancelled`、`reconciled`。

索引：`(task_id, created_at)`、`(event_type, created_at DESC)`。追加写，不修改。

---

### 7.15 `cs_message` 消息

| 字段 | 类型 | 空 | 默认 | 说明 |
|---|---|---|---|---|
| `id` | INTEGER | 否 | 自增 | 主键 |
| `session_id` | INTEGER | 否 | — | 外键会话，CASCADE |
| `role` | TEXT | 否 | — | `user` / `assistant` / `system` / `tool` |
| `message_type` | TEXT | 否 | `text` | `text` / `business_object` / `event` |
| `content` | TEXT | 是 | NULL | 文本内容或展示文本 |
| `content_json` | TEXT | 是 | NULL | 业务对象 payload 等 |
| `intent_code` | TEXT | 是 | NULL | 该消息关联意图 |
| `confidence` | REAL | 是 | NULL | 0–1 |
| `task_id` | INTEGER | 是 | NULL | 外键任务，SET NULL |
| `trace_id` | TEXT | 否 | — | 关联 trace |
| `client_message_id` | TEXT | 是 | NULL | 用户消息幂等键 |
| `references_json` | TEXT | 否 | `[]` | 引用来源 |
| `suggestions_json` | TEXT | 否 | `[]` | 快捷回复/动作建议 |
| `yn` | INTEGER | 否 | 1 | 逻辑删除 |
| `created_at` / `updated_at` | TEXT | 否 | 当前时间+8 | 时间 |

约束：`content` 与 `content_json` 至少一个非空；`(session_id, client_message_id)` 部分唯一（仅 `client_message_id IS NOT NULL`）；`role`、`message_type` CHECK。

索引：`(session_id, created_at, yn)`、`(trace_id)`、`(task_id, created_at)`、`(intent_code, created_at DESC)`。

---

### 7.16 `cs_intent_log` 意图轨迹

| 字段 | 类型 | 空 | 默认 | 说明 |
|---|---|---|---|---|
| `id` | INTEGER | 否 | 自增 | 主键 |
| `session_id` | INTEGER | 否 | — | 外键会话，CASCADE |
| `message_id` | INTEGER | 是 | NULL | 外键消息，SET NULL |
| `raw_text` | TEXT | 否 | — | 用户原始输入（展示需脱敏） |
| `candidates_json` | TEXT | 否 | `[]` | 候选意图与置信度 |
| `chosen_intent` | TEXT | 是 | NULL | 最终意图 |
| `confidence` | REAL | 是 | NULL | 0–1 |
| `route` | TEXT | 是 | NULL | `task` / `faq` / `kb` / `chitchat` / `handoff` / `clarify` |
| `model` | TEXT | 是 | NULL | 模型名 |
| `latency_ms` | INTEGER | 是 | NULL | 意图耗时 |
| `rule_override_reason` | TEXT | 是 | NULL | 规则覆盖原因 |
| `created_at` | TEXT | 否 | 当前时间+8 | 时间 |

索引：`(session_id, created_at)`、`(chosen_intent, created_at DESC)`、`(message_id)`。保留 30 天；`raw_text` 在管理端必须脱敏。

---

### 7.17 `cs_feedback` 满意度

| 字段 | 类型 | 空 | 默认 | 说明 |
|---|---|---|---|---|
| `id` | INTEGER | 否 | 自增 | 主键 |
| `session_id` | INTEGER | 否 | — | 外键会话，CASCADE |
| `message_id` | INTEGER | 是 | NULL | 外键消息，SET NULL |
| `score` | INTEGER | 否 | — | 1–5 |
| `comment` | TEXT | 是 | NULL | 可选评价 |
| `yn` | INTEGER | 否 | 1 | 逻辑删除 |
| `created_at` | TEXT | 否 | 当前时间+8 | 时间 |

索引：`(session_id, created_at DESC)`、`(score, created_at DESC)`。同一会话可多次提交，以最后一次有效记录为准。

---

### 7.18 `cs_handoff_record` 转人工记录

| 字段 | 类型 | 空 | 默认 | 说明 |
|---|---|---|---|---|
| `id` | INTEGER | 否 | 自增 | 主键 |
| `handoff_no` | TEXT | 否 | — | 唯一记录号，如 `HO-...` |
| `session_id` | INTEGER | 否 | — | 外键会话，CASCADE |
| `task_id` | INTEGER | 是 | NULL | 外键任务，SET NULL |
| `reason` | TEXT | 否 | — | 触发原因 |
| `ticket_id` / `ticket_no` | INTEGER/TEXT | 是 | NULL | edu-data 工单引用，无跨库外键 |
| `ticket_type` | TEXT | 是 | NULL | `after_sales` / `complaint` / `refund` |
| `status` | TEXT | 否 | — | `created` / `no_ticket` / `failed` |
| `summary` | TEXT | 是 | NULL | 对话摘要 |
| `trace_id` | TEXT | 否 | — | 关联 trace |
| `created_at` | TEXT | 否 | 当前时间+8 | 时间 |

索引：`(session_id, created_at DESC)`、`(status, created_at DESC)`、`(ticket_no)`。

---

### 7.19 `cs_api_call_log` 外部调用日志

| 字段 | 类型 | 空 | 默认 | 说明 |
|---|---|---|---|---|
| `id` | INTEGER | 否 | 自增 | 主键 |
| `session_id` / `task_id` | INTEGER | 是 | NULL | 外键会话/任务，SET NULL |
| `trace_id` | TEXT | 否 | — | 关联 trace |
| `call_type` | TEXT | 否 | — | `business_api` / `llm` / `embedding` / `rerank` |
| `method` / `path` | TEXT | 否 | — | 请求方法与路径 |
| `status_code` | INTEGER | 是 | NULL | HTTP 状态/上游状态 |
| `error_code` | TEXT | 是 | NULL | 业务错误码 |
| `latency_ms` | INTEGER | 否 | — | >=0 |
| `idempotency_key` | TEXT | 是 | NULL | 写操作幂等键 |
| `provider` / `model_name` | TEXT | 是 | NULL | LLM/embedding 信息 |
| `prompt_tokens` / `completion_tokens` | INTEGER | 是 | NULL | token 用量 |
| `degraded` | INTEGER | 否 | 0 | 是否降级（0/1） |
| `created_at` | TEXT | 否 | 当前时间+8 | 时间 |

索引：`(session_id, created_at DESC)`、`(trace_id)`、`(call_type, created_at DESC)`、`(created_at DESC)`。默认保留 30 天；生产量极大时按月分区/归档。

> 本表在 PRD 的“业务 API 调用日志”基础上扩展了 `call_type` 与 LLM 字段，用于统一承载模型调用与 token 指标；如团队希望拆分，可迁移为 `cs_llm_call_log`，但 MVP 不增加表。

---

### 7.20 `cs_idempotency_record` 幂等记录

| 字段 | 类型 | 空 | 默认 | 说明 |
|---|---|---|---|---|
| `idempotency_key` | TEXT | 否 | — | 主键，客户端/服务生成的唯一键 |
| `scope` | TEXT | 否 | — | 如 `refund.create` / `ticket.create` |
| `request_hash` | TEXT | 否 | — | 请求体哈希 |
| `response_json` | TEXT | 是 | NULL | 首次成功/失败响应 |
| `status` | TEXT | 否 | `pending` | `pending` / `succeeded` / `failed` |
| `expires_at` | TEXT | 否 | — | 24 小时过期 |
| `created_at` / `updated_at` | TEXT | 否 | 当前时间+8 | 时间 |

索引：`(expires_at)`。写操作在同一个 SQLite 事务中先写 `pending`，提交业务结果后更新；重复键请求返回首次结果，请求体不一致返回冲突。

---

### 7.21 `cs_metric_daily` 日聚合指标

| 字段 | 类型 | 空 | 默认 | 说明 |
|---|---|---|---|---|
| `metric_date` | TEXT | 否 | — | `YYYY-MM-DD` |
| `metric_key` | TEXT | 否 | — | 指标键，如 `containment_rate` |
| `dimension_name` | TEXT | 否 | `all` | 维度名，如 `intent` / `task_type` |
| `dimension_value` | TEXT | 否 | `all` | 维度值 |
| `metric_value` | REAL | 否 | — | >=0 |
| `sample_count` | INTEGER | 否 | 0 | 样本量/分母 |
| `created_at` / `updated_at` | TEXT | 否 | 当前时间+8 | 时间 |

主键：`(metric_date, metric_key, dimension_name, dimension_value)`；索引 `(metric_key, metric_date DESC)`。

指标键示例：`sessions_total`、`messages_total`、`active_users`、`containment_rate`、`task_completion_rate`、`handoff_rate`、`first_token_p95_ms`、`e2e_p95_ms`、`faq_hit_rate`、`csat_avg`、`llm_error_rate`、`degradation_total`、`token_usage_total`、`intent_sessions_total`、`handoff_reasons_total`。

---

### 7.22 `cs_admin_audit_log` 后台审计

| 字段 | 类型 | 空 | 默认 | 说明 |
|---|---|---|---|---|
| `id` | INTEGER | 否 | 自增 | 主键 |
| `audit_no` | TEXT | 否 | — | 唯一审计编号，如 `A-...` |
| `admin_user_id` | INTEGER | 是 | NULL | 外键管理员，SET NULL |
| `action` | TEXT | 否 | — | 动作 |
| `target_type` | TEXT | 否 | — | 对象类型 |
| `target_id` | TEXT | 是 | NULL | 对象 ID（跨类型，文本） |
| `before_json` / `after_json` | TEXT | 是 | NULL | 变更前后摘要 |
| `result` | TEXT | 否 | `success` | `success` / `denied` / `partial` |
| `error_message` | TEXT | 是 | NULL | 失败原因 |
| `ip` | TEXT | 是 | NULL | 操作 IP |
| `user_agent` | TEXT | 是 | NULL | 客户端信息 |
| `created_at` | TEXT | 否 | 当前时间+8 | 时间 |

索引：`(admin_user_id, created_at DESC)`、`(target_type, target_id, created_at DESC)`、`(created_at DESC)`。只追加，不修改；保留至少 1 年。权限拒绝、部分失败也写入。

---

## 8. 关键约束、索引与检索

### 8.1 部分唯一索引（SQLite）

| 索引 | 表 | 条件 | 作用 |
|---|---|---|---|
| `ux_cs_task_active_session` | `cs_task_instance` | `status IN ('collecting','confirming','executing') AND yn=1` | 同一会话最多一个进行中任务 |
| `ux_cs_task_stack_position` | `cs_task_instance` | `status='suspended' AND yn=1` | 任务栈位置唯一，配合 CHECK 1–3 |
| `ux_cs_message_client_id` | `cs_message` | `client_message_id IS NOT NULL` | 会话内客户端消息幂等 |
| `ux_cs_faq_variant_normalized` | `cs_faq_variant` | `yn=1` | 同一 FAQ 的相似问法去重 |

MySQL 不支持部分索引，迁移方案见 11.4。

### 8.2 索引清单（按查询模式）

| 查询模式 | 索引 |
|---|---|
| 我的会话列表：`user_id + status + last_message_at` | `ix_cs_session_user_status` |
| 过期清理：`status + expires_at` | `ix_cs_session_expire` |
| 会话消息分页：`session_id + created_at` | `ix_cs_message_session` |
| 按 trace 定位 | `ix_cs_message_trace` / `ix_cs_api_call_trace` |
| 任务栈与状态 | `ix_cs_task_session_status`、`ux_cs_task_active_session`、`ux_cs_task_stack_position` |
| 任务事件回放 | `ix_cs_task_event_task` |
| 知识库列表：分类 + 状态 + 更新时间 | `ix_cs_kb_article_category_status` |
| 索引异常巡检 | `ix_cs_kb_article_index_status` |
| 分块召回：版本/状态/范围 | `ix_cs_kb_chunk_version`、`ix_cs_kb_chunk_retrieval` |
| FAQ 列表：分类 + 状态 + 优先级 | `ix_cs_faq_category_status` |
| FAQ 归一化匹配 | `ix_cs_faq_normalized` |
| 审计：操作人/对象/时间 | `ix_cs_admin_audit_admin`、`ix_cs_admin_audit_target` |
| 幂等清理：过期时间 | `ix_cs_idempotency_expires` |
| 指标看板：日期 + 指标 | `ix_cs_metric_key_date` |

### 8.3 外键与删除规则

| 外键 | 规则 | 原因 |
|---|---|---|
| `cs_message.session_id` → `cs_session.id` | CASCADE | 物理清理会话时删除消息 |
| `cs_task_instance.session_id` → `cs_session.id` | CASCADE | 同上 |
| `cs_task_event.task_id` → `cs_task_instance.id` | CASCADE | 任务物理删除时事件一并清理 |
| `cs_task_instance.parent_task_id` → `cs_task_instance.id` | SET NULL | 保留子任务，断开父引用 |
| `cs_message.task_id` → `cs_task_instance.id` | SET NULL | 消息保留，任务删除后置空 |
| `cs_intent_log.message_id` → `cs_message.id` | SET NULL | 轨迹保留，消息删除后置空 |
| `cs_kb_article.category_id` → `cs_kb_category.id` | RESTRICT | 分类有关联文章不可删除 |
| `cs_kb_chunk.article_version_id` → `cs_kb_article_version.id` | CASCADE | 版本删除时清理分块 |
| `cs_faq_variant.faq_id` → `cs_faq.id` | CASCADE | 删除 FAQ 清理相似问法 |
| 所有 `*_by` → `cs_admin_user.id` | SET NULL | 保留内容与审计，账号删除后置空 |
| 外部 `user_id` / `student_id` / `ticket_id` | 无外键 | 跨服务/跨库，不能建外键 |

### 8.4 FTS5 检索设计

**虚拟表**

| FTS 表 | 基表 | 索引列 | Tokenizer | 用途 |
|---|---|---|---|---|
| `cs_kb_chunk_fts` | `cs_kb_chunk` | `heading_path, content` | `trigram` | 知识块关键词召回 |
| `cs_faq_fts` | `cs_faq` | `question, answer` | `trigram` | FAQ 标准问题/答案召回 |
| `cs_faq_variant_fts` | `cs_faq_variant` | `variant_text` | `trigram` | 相似问法召回 |

**同步**

- 每张 FTS 表都是 `external content`，`content='基表'`、`content_rowid='id'`。
- `AFTER INSERT`、`AFTER UPDATE`、`AFTER DELETE` 触发器负责同步；更新时先写 `'delete'` 再插入新行。
- `init_data.sql` 末尾执行 `INSERT INTO ..._fts(..._fts) VALUES('rebuild')`，保证初始化后的索引完整。
- 逻辑删除只改 `yn`，FTS 仍会命中；检索 SQL 必须 join 基表并过滤 `yn=1`、状态、生效时间、索引状态。

**查询长度**

- `trigram` 对 **≥3 个汉字**的查询有效（如“退款申请”“到账时效”）。
- 1–2 个汉字（如“退款”“发票”）会返回空；应用必须回退 `LIKE '%关键词%'`，或对查询做扩展（例如拼接同义词）。
- 文档中的查询示例同时给出 FTS 与 LIKE 回退。

**限制**

- SQLite FTS5 的 trigram 不是专业中文分词；同义词、停用词、词序处理能力有限。
- 生产建议 MySQL `FULLTEXT ... WITH PARSER ngram` 或独立检索引擎；向量召回另行配置。

---

## 9. 关键查询示例

### 9.1 加载会话、当前任务与任务栈

```sql
-- 会话
SELECT * FROM cs_session
WHERE id = ? AND yn = 1;

-- 当前进行中的任务（部分唯一索引保证最多一条）
SELECT * FROM cs_task_instance
WHERE session_id = ?
  AND status IN ('collecting', 'confirming', 'executing')
  AND yn = 1;

-- 任务栈（LIFO）
SELECT * FROM cs_task_instance
WHERE session_id = ?
  AND status = 'suspended'
  AND yn = 1
ORDER BY stack_position DESC;
```

### 9.2 消息历史分页

```sql
SELECT id, role, message_type, content, content_json, intent_code,
       confidence, task_id, trace_id, references_json, suggestions_json, created_at
FROM cs_message
WHERE session_id = ? AND yn = 1
ORDER BY created_at ASC, id ASC
LIMIT ? OFFSET ?;
```

### 9.3 FAQ 检索（FTS + LIKE 回退）

```sql
-- 查询 >= 3 个汉字：FTS5 + BM25
SELECT f.*, bm25(cs_faq_fts) AS rank
FROM cs_faq_fts
JOIN cs_faq f ON f.id = cs_faq_fts.rowid
WHERE cs_faq_fts MATCH ?
  AND f.yn = 1
  AND f.status = 'published'
  AND (f.effective_from IS NULL OR f.effective_from <= ?)
  AND (f.effective_to IS NULL OR f.effective_to >= ?)
ORDER BY rank
LIMIT 3;

-- 查询 1–2 个汉字：应用回退
SELECT *
FROM cs_faq
WHERE yn = 1 AND status = 'published'
  AND (question LIKE '%' || ? || '%' OR answer LIKE '%' || ? || '%')
ORDER BY priority DESC
LIMIT 3;
```

相似问法命中后按 `faq_id` 合并，标准问题优先；同一 FAQ 只保留最高分。

### 9.4 知识库分块检索

```sql
SELECT c.*, a.title, bm25(cs_kb_chunk_fts) AS rank
FROM cs_kb_chunk_fts
JOIN cs_kb_chunk c ON c.id = cs_kb_chunk_fts.rowid
JOIN cs_kb_article a ON a.id = c.article_id
WHERE cs_kb_chunk_fts MATCH ?
  AND c.yn = 1
  AND c.index_status = 'indexed'
  AND a.yn = 1
  AND a.edit_status = 'published'
  AND a.current_version_id = c.article_version_id
  AND (c.effective_from IS NULL OR c.effective_from <= ?)
  AND (c.effective_to IS NULL OR c.effective_to >= ?)
ORDER BY rank
LIMIT 5;
```

### 9.5 写操作幂等

```sql
-- 查已有记录（应用在写前执行）
SELECT * FROM cs_idempotency_record
WHERE idempotency_key = ? AND expires_at > ?;

-- 新请求（与业务写在同一事务中）
INSERT INTO cs_idempotency_record
  (idempotency_key, scope, request_hash, status, expires_at)
VALUES (?, ?, ?, 'pending', ?);

-- 业务完成后
UPDATE cs_idempotency_record
SET status = 'succeeded', response_json = ?, updated_at = ?
WHERE idempotency_key = ?;
```

### 9.6 运营看板

```sql
SELECT metric_key, dimension_name, dimension_value, metric_value, sample_count
FROM cs_metric_daily
WHERE metric_date BETWEEN ? AND ?
  AND metric_key IN ('sessions_total', 'containment_rate', 'task_completion_rate', 'handoff_rate')
ORDER BY metric_date, metric_key;
```

### 9.7 审计与轨迹

```sql
SELECT *
FROM cs_admin_audit_log
WHERE created_at >= ? AND created_at < ?
  AND (? IS NULL OR admin_user_id = ?)
  AND (? IS NULL OR result = ?)
ORDER BY created_at DESC
LIMIT ? OFFSET ?;

SELECT *
FROM cs_intent_log
WHERE session_id = ?
ORDER BY created_at ASC;
```

---

## 10. 初始化数据

### 10.1 运行方式

```bash
# 1）建库建表（SQLite 文件不存在时会自动创建）
sqlite3 data/edu_cs.db < script.sql

# 2）载入演示数据
sqlite3 data/edu_cs.db < init_data.sql

# 3）可选：检查
sqlite3 data/edu_cs.db "PRAGMA foreign_key_check;"
sqlite3 data/edu_cs.db "SELECT COUNT(*) FROM cs_message;"
```

如果本机没有 `sqlite3` CLI（Windows 常见），可以用 Python 的 `sqlite3` 模块执行同样的脚本：

```bash
python - <<'PY'
import sqlite3, pathlib
con = sqlite3.connect("data/edu_cs.db")
con.executescript(pathlib.Path("script.sql").read_text(encoding="utf-8"))
con.executescript(pathlib.Path("init_data.sql").read_text(encoding="utf-8"))
con.commit()
con.close()
PY
```

说明：

- SQLite 的“建库”就是创建数据库文件；脚本中没有 `CREATE DATABASE`，因为 SQLite 不支持该语法。
- `script.sql` 和 `init_data.sql` 都使用 `IF NOT EXISTS` / `INSERT OR IGNORE`，可重复执行；要彻底重置，删除 `edu_cs.db` 后重新执行。
- 应用连接必须设置 `PRAGMA foreign_keys = ON;`。
- `init_data.sql` 末尾会重建三张 FTS5 索引。

### 10.2 数据规模（已验证）

| 表 | 行数 |
|---|---:|
| `cs_admin_user` | 5 |
| `cs_system_config` | 35 |
| `cs_model_config` | 3 |
| `cs_flow_definition` | 6 |
| `cs_flow_version` | 16 |
| `cs_kb_category` | 9 |
| `cs_kb_article` | 10 |
| `cs_kb_article_version` | 14 |
| `cs_kb_chunk` | 11 |
| `cs_faq` | 10 |
| `cs_faq_variant` | 21 |
| `cs_session` | 8 |
| `cs_task_instance` | 7 |
| `cs_task_event` | 15 |
| `cs_message` | 16 |
| `cs_intent_log` | 8 |
| `cs_feedback` | 3 |
| `cs_handoff_record` | 3 |
| `cs_api_call_log` | 7 |
| `cs_idempotency_record` | 1 |
| `cs_metric_daily` | 109 |
| `cs_admin_audit_log` | 9 |

### 10.3 演示账号

| 用户名 | 显示名 | 角色 | 密码 | 状态 |
|---|---|---|---|---|
| `jiangwan` | 姜晚 | 平台管理员 | `demo2026` | 正常 |
| `suye` | 苏叶 | 运营人员 | `demo2026` | 正常 |
| `xuchuan` | 许川 | 运营人员 | `demo2026` | 正常 |
| `guqing` | 顾清 | 审计 / 只读 | `demo2026` | 正常 |
| `hanmei` | 韩梅 | 运营人员 | `demo2026` | 停用 |

- 密码使用 bcrypt（cost 12）哈希，明文仅用于演示。
- 生产必须替换演示账号、密码和密钥；不得把 `demo2026` 用于任何真实环境。
- `api_key_cipher` 是 `enc:v1:demo:...` 形式的占位密文，不是可用密钥。

### 10.4 内容数据

- 知识库：5 个一级分类 + 4 个子分类；10 篇文章（含发布、草稿、待发布、下架、索引异常）；14 个版本；11 个检索分块。
- FAQ：10 条标准问题、21 条相似问法；覆盖发布、草稿、下架。
- 流程：6 个定义、16 个发布版本；退款/订单/学习/课程/工单为已发布，发票为草稿。
- 会话：8 个学员会话；7 个任务；16 条消息；3 条转人工记录；3 条满意度。
- 指标：7 天日聚合 + 12-06 的意图/任务/转人工维度。
- 审计：9 条，包含成功、权限拒绝、部分成功。

> 所有内容为演示/虚构数据。正式政策、FAQ 与知识库内容由运营提供并审批；研发不得编造政策。

---

## 11. MySQL 8 迁移方案

> 迁移前先在测试环境完成 DDL、数据导入、索引与检索回归；不要直接在唯一生产库上改类型。

### 11.1 迁移步骤

1. **建库与参数**
   ```sql
   CREATE DATABASE edu_cs
     CHARACTER SET utf8mb4
     COLLATE utf8mb4_0900_ai_ci;
   -- 会话时区设置为 +08:00；应用也显式写入 Asia/Shanghai 时间
   ```
2. **按依赖顺序迁表**：账号/配置 → 流程定义/版本 → 知识分类/文章/版本/分块/FAQ → 会话 → 任务 → 消息/意图/反馈/转人工 → 日志/幂等/指标/审计。
3. **类型与默认值转换**：按 3.6 节映射；时间字段改为 `DATETIME`，JSON 字段改为 `JSON`。
4. **重建索引**：普通索引和唯一索引保留；部分唯一索引改为生成列（见 11.4）。
5. **替换检索**：删除 FTS5 虚拟表/触发器，建立 `FULLTEXT ... WITH PARSER ngram`，或接入独立检索服务。
6. **数据校验**：逐表 `COUNT(*)`、主键/唯一键冲突检查、外键检查、抽样内容比对、FTS/关键词召回对比。
7. **切换**：先停写或双写，导入增量，验证后切读；保留 SQLite 只读备份。

### 11.2 表 DDL 示例：`cs_session`

```sql
CREATE TABLE cs_session (
  id BIGINT NOT NULL AUTO_INCREMENT,
  session_no VARCHAR(64) NOT NULL,
  user_id BIGINT NOT NULL,
  student_id BIGINT NULL,
  channel VARCHAR(32) NOT NULL DEFAULT 'web_demo',
  status VARCHAR(16) NOT NULL DEFAULT 'active',
  handoff_status VARCHAR(16) NOT NULL DEFAULT 'none',
  current_task_id BIGINT NULL,
  entry_context_json JSON NULL,
  context_summary TEXT NULL,
  last_message_at DATETIME NULL,
  closed_at DATETIME NULL,
  expires_at DATETIME NULL,
  yn TINYINT NOT NULL DEFAULT 1,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY ux_cs_session_no (session_no),
  KEY ix_cs_session_user_status (user_id, status, last_message_at),
  KEY ix_cs_session_expire (status, expires_at, yn),
  KEY ix_cs_session_current_task (current_task_id),
  CONSTRAINT ck_cs_session_status CHECK (status IN ('active','closed','expired')),
  CONSTRAINT ck_cs_session_handoff CHECK (handoff_status IN ('none','pending','created','failed','no_ticket')),
  CONSTRAINT ck_cs_session_yn CHECK (yn IN (0,1))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
```

### 11.3 JSON 与 CHECK

- `TEXT + json_valid` → `JSON` 类型；MySQL 会校验合法性。
- 枚举 CHECK 保留；MySQL 8.0.16+ 强制执行 CHECK。
- 时间默认值改为 `CURRENT_TIMESTAMP` / `ON UPDATE CURRENT_TIMESTAMP`，但业务时间仍建议应用显式写入，避免数据库服务器时区配置错误。

### 11.4 部分唯一索引迁移

MySQL 不支持 `CREATE UNIQUE INDEX ... WHERE ...`。推荐生成列：

```sql
-- 同一会话最多一个进行中任务
ALTER TABLE cs_task_instance
  ADD COLUMN active_session_key BIGINT
    GENERATED ALWAYS AS (
      CASE WHEN status IN ('collecting','confirming','executing') AND yn = 1
           THEN session_id ELSE NULL END
    ) STORED,
  ADD UNIQUE KEY ux_cs_task_active_session (active_session_key);

-- suspended 任务栈位置唯一
ALTER TABLE cs_task_instance
  ADD COLUMN suspended_stack_key VARCHAR(64)
    GENERATED ALWAYS AS (
      CASE WHEN status = 'suspended' AND yn = 1
           THEN CONCAT(session_id, ':', stack_position) ELSE NULL END
    ) STORED,
  ADD UNIQUE KEY ux_cs_task_stack_position (suspended_stack_key);

-- FAQ 相似问法有效行唯一
ALTER TABLE cs_faq_variant
  ADD COLUMN active_norm_key VARCHAR(512)
    GENERATED ALWAYS AS (
      CASE WHEN yn = 1 THEN CONCAT(faq_id, ':', normalized_text) ELSE NULL END
    ) STORED,
  ADD UNIQUE KEY ux_cs_faq_variant_normalized (active_norm_key);
```

`cs_message` 的 `(session_id, client_message_id)` 唯一索引在 MySQL 中可直接保留：MySQL 唯一索引允许多个 NULL，助手消息 `client_message_id = NULL` 不冲突。

### 11.5 全文检索迁移

```sql
-- MySQL 8：中文 ngram 全文索引
ALTER TABLE cs_faq
  ADD FULLTEXT KEY ft_cs_faq (question, answer) WITH PARSER ngram;
ALTER TABLE cs_faq_variant
  ADD FULLTEXT KEY ft_cs_faq_variant (variant_text) WITH PARSER ngram;
ALTER TABLE cs_kb_chunk
  ADD FULLTEXT KEY ft_cs_kb_chunk (heading_path, content) WITH PARSER ngram;
```

迁移后：

- 删除 `cs_kb_chunk_fts`、`cs_faq_fts`、`cs_faq_variant_fts` 及对应触发器。
- 检索 SQL 从 `MATCH ... bm25()` 改为 `MATCH ... AGAINST (... IN NATURAL LANGUAGE MODE)`，并按 `score` 排序。
- 保留 `LIKE` 回退作为短查询兜底。
- 如果启用向量检索，新增独立向量表/索引，不把向量塞回 `cs_kb_chunk` 主表。

---

## 12. 数据生命周期、并发与一致性

### 12.1 保留策略

| 数据 | 默认保留 | 清理方式 |
|---|---|---|
| 会话 | 30 天无活动过期 | `status='expired'`；物理清理由归档任务决定 |
| 消息 | 180 天 | 按 `created_at` 批量删除/归档 |
| 任务事件 | 180 天 | 按 `task_id`/时间归档 |
| 意图轨迹 | 30 天 | 按 `created_at` 删除；`raw_text` 需脱敏 |
| 调用日志 | 30 天 | 按 `created_at` 删除；生产建议按月分区 |
| 幂等记录 | 24 小时 | 按 `expires_at` 删除 |
| 审计日志 | ≥1 年 | 只读归档，不修改 |
| 满意度 | 180 天 | 随会话归档 |
| 指标 | 长期/按年 | 保留日聚合，清理原始日志 |

清理任务必须批量、可重入、可观测；不要在一个事务中删除大量数据。

### 12.2 软删除与物理清理

- 会话、消息、任务、知识库/FAQ 使用 `yn` 逻辑删除；删除后默认查询不可见。
- 审计日志不支持删除；合规删除会话时，会话/消息逻辑删除，审计保留。
- 物理清理只针对过期且无审计要求的数据；执行前导出摘要/编号，保留审计所需引用。

### 12.3 写操作事务与幂等

推荐流程：

1. 校验用户、确认摘要、生成 `Idempotency-Key`。
2. 在客服库事务中写 `cs_idempotency_record(status='pending')`。
3. 调用 edu-data 写接口（退款/工单），不自动重试。
4. 成功后：更新幂等记录为 `succeeded`、写 `cs_task_event(execute_succeeded)`、更新任务为 `completed`、写 `cs_message`。
5. 超时/网络异常：不直接判失败；先按幂等键/业务条件回查；写 `reconciled` 事件，确定结果后再更新。
6. 失败：幂等记录 `failed`，任务 `failed`，写事件与用户提示。

注意：SQLite 不支持跨服务事务，客服库与 edu-data 不能原子提交；通过幂等记录、回查和任务事件补偿。

### 12.4 并发

- SQLite：WAL + 短事务 + 单写队列；`busy_timeout` 5 秒；避免长事务和全表扫描写。
- MySQL：InnoDB 行锁 + 索引；退款/工单写操作以业务键和幂等键做唯一约束；需要时用 `SELECT ... FOR UPDATE`。
- 任务状态并发：依赖 `ux_cs_task_active_session` 与 `version`/状态条件更新，避免两个请求同时把不同任务置为 active。
- 指标聚合/索引更新异步执行；失败不阻塞主链路，但必须可观测、可重试。

---

## 13. 安全与合规

1. **密码**：bcrypt/Argon2id 哈希；本初始化数据用 bcrypt cost 12；禁止明文。
2. **密钥**：`cs_model_config.api_key_cipher` 存加密密文；接口只返回掩码；日志不记录明文。
3. **PII**：`cs_intent_log.raw_text`、`cs_message.content` 可能含手机号/姓名/订单号；管理端展示与导出必须脱敏；日志与审计不记录完整 PII。
4. **用户隔离**：所有用户级查询必须带 `user_id`，数据库层不提供“管理员视角查学员数据”的旁路；管理端只能看脱敏会话。
5. **审计**：后台审计只追加；权限拒绝、部分失败也记录；保留 ≥1 年。
6. **最小权限**：应用账号只授予所需表权限；生产不使用 root；备份文件加密并限制访问。
7. **输入**：消息长度、枚举、JSON Schema 在应用层校验；数据库 CHECK 只是第二道防线。
8. **备份**：SQLite 使用 `.backup` 或文件快照 + WAL checkpoint；不要把数据库放在 Web 可访问目录。

---

## 14. 风险与开放问题

| 风险/问题 | 影响 | 处理 |
|---|---|---|
| SQLite 单写者 | 高并发写入排队/锁冲突 | 短事务 + 写队列；达到阈值迁 MySQL |
| FTS5 中文分词弱 | 1–2 字查询召回差 | 应用 LIKE 回退；生产 ngram/独立检索 |
| 无原生向量 | 语义召回能力有限 | MVP 关键词优先；后续接向量库/MySQL 向量列 |
| 指针字段无数据库外键 | 可能产生悬空指针 | 应用事务维护；巡检脚本；迁移时补约束/触发器 |
| 版本/分块膨胀 | 存储增长 | 旧版本按保留策略归档；只索引当前版本 |
| `raw_text` 含 PII | 合规风险 | 30 天保留；管理端脱敏；导出审计 |
| 日志量大 | SQLite 文件膨胀/变慢 | 保留期清理；未来 MySQL 分区 |
| 部分索引在 MySQL 不可用 | 迁移后约束丢失 | 生成列 + 唯一索引；回归测试 |
| 演示数据被误用 | 内容/账号风险 | 明确标注演示；上线前替换账号、密钥与内容 |
| `handoff.contact` 未定 | 无订单兜底 | 当前为演示占位；由运营提供正式联系方式 |

---

## 附录 A：枚举字典

| 枚举 | 取值 |
|---|---|
| 后台角色 | `admin` / `operator` / `auditor` |
| 后台账号状态 | `active` / `disabled` |
| 会话状态 | `active` / `closed` / `expired` |
| 转人工状态 | `none` / `pending` / `created` / `failed` / `no_ticket` |
| 任务状态 | `collecting` / `confirming` / `executing` / `completed` / `failed` / `suspended` / `cancelled` |
| 任务事件 | `created` / `slot_filled` / `slot_invalid` / `confirm_shown` / `confirmed` / `execute_started` / `execute_succeeded` / `execute_failed` / `suspended` / `resumed` / `cancelled` / `reconciled` |
| 消息角色 | `user` / `assistant` / `system` / `tool` |
| 消息类型 | `text` / `business_object` / `event` |
| 意图路由 | `task` / `faq` / `kb` / `chitchat` / `handoff` / `clarify` |
| 知识文章编辑态 | `draft` / `published` / `offline` |
| 知识索引状态 | `pending` / `indexed` / `error` |
| FAQ 状态 | `draft` / `published` / `offline` |
| 流程状态 | `draft` / `published` / `offline` |
| 模型类型 | `chat` / `embedding` / `rerank` / `other` |
| 模型测试状态 | `untested` / `connected` / `failed` |
| 工单类型 | `after_sales` / `complaint` / `refund` |
| 转人工记录结果 | `created` / `no_ticket` / `failed` |
| 调用类型 | `business_api` / `llm` / `embedding` / `rerank` |
| 审计结果 | `success` / `denied` / `partial` |
| 适用范围 | `platform` / `institution` |

## 附录 B：关键系统配置（初始化）

| 配置键 | 默认值 | 说明 |
|---|---|---|
| `intent.high_threshold` | 0.75 | 高置信度阈值 |
| `intent.mid_threshold` | 0.50 | 中置信度阈值 |
| `intent.margin` | 0.15 | 前两名差距阈值 |
| `intent.max_clarify` | 2 | 连续澄清上限 |
| `slot.max_retry` | 3 | 槽位追问上限 |
| `session.idle_expire_days` | 30 | 会话无活动过期 |
| `message.retention_days` | 180 | 消息保留 |
| `intent.retention_days` | 30 | 意图轨迹保留 |
| `api_log.retention_days` | 30 | 调用日志保留 |
| `audit.retention_days` | 365 | 审计保留 |
| `api.timeout_ms.read` | 3000 | 读接口超时 |
| `api.timeout_ms.write` | 5000 | 写接口超时 |
| `llm.timeout_ms` | 15000 | 模型超时 |
| `retrieval.faq_top_k` | 3 | FAQ Top K |
| `retrieval.kb_top_k` | 5 | 知识库 Top K |
| `retrieval.kb_threshold` | 0.35 | 知识库阈值 |
| `rate_limit.messages_per_minute` | 30 | 单会话限流 |
| `handoff.contact` | 演示占位 | 无订单人工联系方式 |
| `demo.mode` | true | 演示模式开关 |
| `demo.allowed_user_ids` | [1001,1002,1003] | 演示白名单 |
| `demo.access_code_env` | `DEMO_ACCESS_CODE` | 访问码环境变量名 |

完整 35 项见 `init_data.sql`。

## 附录 C：表与索引核对

- 建表脚本执行后共 22 张业务表、3 张 FTS5 虚拟表、若干 FTS 影子表。
- 外键检查命令：`PRAGMA foreign_key_check;` 应为空。
- 活跃任务检查：

```sql
SELECT session_id, COUNT(*)
FROM cs_task_instance
WHERE status IN ('collecting','confirming','executing') AND yn = 1
GROUP BY session_id
HAVING COUNT(*) > 1;  -- 应为空
```

- 指针有效性检查示例：

```sql
SELECT s.id FROM cs_session s
LEFT JOIN cs_task_instance t ON t.id = s.current_task_id
WHERE s.current_task_id IS NOT NULL AND t.id IS NULL; -- 应为空

SELECT a.id FROM cs_kb_article a
LEFT JOIN cs_kb_article_version v ON v.id = a.current_version_id
WHERE a.current_version_id IS NOT NULL AND v.id IS NULL; -- 应为空
```

## 附录 D：变更记录

| 版本 | 日期 | 修改人 | 内容 |
|---|---|---|---|
| v1.0 | 2026-12-06 | 全栈开发 | 初版：SQLite MVP 22 张业务表、FTS5 检索、初始化数据、MySQL 迁移说明 |

---

**文档结束**
