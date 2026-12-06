-- =============================================================================
-- 教育智能客服系统（edu-cs）数据库建库建表脚本
-- 目标数据库：SQLite 3.34+（MVP 版本）
-- 生产数据库：MySQL 8.0+（迁移说明见 DATABASE_DESIGN.md）
--
-- 使用方式：
--   sqlite3 data/edu_cs.db < script.sql
--   然后执行 init_data.sql 载入演示数据
--
-- 约定：
--   * 时间语义 Asia/Shanghai，使用 TEXT 保存为 'YYYY-MM-DD HH:mm:ss'
--   * 逻辑删除统一 yn = 1 / 0（1 为有效）
--   * 金额、订单、退款、工单等业务事实不复制到客服库；
--     任务槽位/结果中只保存必要的引用与快照
--   * 跨服务 ID（user_id、student_id、ticket_id 等）不做数据库外键
--   * JSON 字段使用 TEXT + json_valid 校验（SQLite JSON1）
--   * FTS5 trigram 用于中文关键词召回；查询少于 3 个字符时由应用回退 LIKE
-- =============================================================================

PRAGMA foreign_keys = ON;
PRAGMA journal_mode = WAL;
PRAGMA synchronous = NORMAL;
PRAGMA busy_timeout = 5000;
PRAGMA encoding = 'UTF-8';

-- =============================================================================
-- 一、后台账号与系统配置
-- =============================================================================

-- 后台账号。角色固定为 admin / operator / auditor，对应 PRD §3 与 §10.1。
CREATE TABLE IF NOT EXISTS cs_admin_user (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    username            TEXT    NOT NULL COLLATE NOCASE,
    password_hash       TEXT    NOT NULL,
    display_name        TEXT    NOT NULL,
    role                TEXT    NOT NULL CHECK (role IN ('admin', 'operator', 'auditor')),
    institution_id      INTEGER NOT NULL DEFAULT 0,
    edu_user_id         INTEGER,
    edu_staff_id        INTEGER,
    status              TEXT    NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'disabled')),
    failed_login_count  INTEGER NOT NULL DEFAULT 0 CHECK (failed_login_count >= 0),
    locked_until        TEXT,
    last_login_at       TEXT,
    last_login_ip       TEXT,
    created_at          TEXT    NOT NULL DEFAULT (datetime('now', '+8 hours')),
    updated_at          TEXT    NOT NULL DEFAULT (datetime('now', '+8 hours')),
    UNIQUE (username)
);
CREATE INDEX IF NOT EXISTS ix_cs_admin_user_role_status
    ON cs_admin_user (role, status);

-- 系统配置：阈值、超时、保留期、演示白名单等。
CREATE TABLE IF NOT EXISTS cs_system_config (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    config_key          TEXT    NOT NULL COLLATE NOCASE,
    config_value_json   TEXT    NOT NULL CHECK (json_valid(config_value_json)),
    description         TEXT,
    updated_by          INTEGER REFERENCES cs_admin_user(id) ON DELETE SET NULL,
    created_at          TEXT    NOT NULL DEFAULT (datetime('now', '+8 hours')),
    updated_at          TEXT    NOT NULL DEFAULT (datetime('now', '+8 hours')),
    UNIQUE (config_key)
);

-- 模型配置：聊天、embedding、rerank 分开配置；密钥仅存密文。
CREATE TABLE IF NOT EXISTS cs_model_config (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    config_key          TEXT    NOT NULL COLLATE NOCASE,
    config_type         TEXT    NOT NULL CHECK (config_type IN ('chat', 'embedding', 'rerank', 'other')),
    provider            TEXT    NOT NULL,
    base_url            TEXT    NOT NULL,
    model_name          TEXT    NOT NULL CHECK (length(trim(model_name)) > 0),
    api_key_cipher      TEXT,
    params_json         TEXT    NOT NULL DEFAULT '{}' CHECK (json_valid(params_json)),
    timeout_ms          INTEGER NOT NULL DEFAULT 15000 CHECK (timeout_ms > 0),
    status              TEXT    NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'disabled')),
    last_test_status    TEXT    NOT NULL DEFAULT 'untested' CHECK (last_test_status IN ('untested', 'connected', 'failed')),
    last_test_latency_ms INTEGER CHECK (last_test_latency_ms IS NULL OR last_test_latency_ms >= 0),
    last_test_error     TEXT,
    last_tested_at      TEXT,
    updated_by          INTEGER REFERENCES cs_admin_user(id) ON DELETE SET NULL,
    created_at          TEXT    NOT NULL DEFAULT (datetime('now', '+8 hours')),
    updated_at          TEXT    NOT NULL DEFAULT (datetime('now', '+8 hours')),
    UNIQUE (config_key)
);
CREATE INDEX IF NOT EXISTS ix_cs_model_config_type
    ON cs_model_config (config_type, status);

-- =============================================================================
-- 二、任务流程定义与版本
-- =============================================================================

CREATE TABLE IF NOT EXISTS cs_flow_definition (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    flow_code           TEXT    NOT NULL COLLATE NOCASE,
    flow_name           TEXT    NOT NULL,
    status              TEXT    NOT NULL DEFAULT 'draft' CHECK (status IN ('draft', 'published', 'offline')),
    current_version_id  INTEGER,                 -- 指向 cs_flow_version.id，由应用校验
    write_operation     INTEGER NOT NULL DEFAULT 0 CHECK (write_operation IN (0, 1)),
    created_by          INTEGER REFERENCES cs_admin_user(id) ON DELETE SET NULL,
    yn                  INTEGER NOT NULL DEFAULT 1 CHECK (yn IN (0, 1)),
    created_at          TEXT    NOT NULL DEFAULT (datetime('now', '+8 hours')),
    updated_at          TEXT    NOT NULL DEFAULT (datetime('now', '+8 hours')),
    UNIQUE (flow_code)
);
CREATE INDEX IF NOT EXISTS ix_cs_flow_definition_status
    ON cs_flow_definition (status, yn);
CREATE INDEX IF NOT EXISTS ix_cs_flow_definition_current_version
    ON cs_flow_definition (current_version_id);

CREATE TABLE IF NOT EXISTS cs_flow_version (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    flow_id             INTEGER NOT NULL REFERENCES cs_flow_definition(id) ON DELETE CASCADE,
    version_no          INTEGER NOT NULL CHECK (version_no > 0),
    definition_json     TEXT    NOT NULL CHECK (json_valid(definition_json)),
    change_note         TEXT,
    published_at        TEXT    NOT NULL,
    published_by        INTEGER REFERENCES cs_admin_user(id) ON DELETE SET NULL,
    created_at          TEXT    NOT NULL DEFAULT (datetime('now', '+8 hours')),
    UNIQUE (flow_id, version_no)
);
CREATE INDEX IF NOT EXISTS ix_cs_flow_version_flow
    ON cs_flow_version (flow_id, version_no DESC);

-- =============================================================================
-- 三、知识库与 FAQ
-- =============================================================================

-- 知识分类。institution_id = 0 表示平台级；MVP 仅启用 platform。
CREATE TABLE IF NOT EXISTS cs_kb_category (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    parent_id           INTEGER REFERENCES cs_kb_category(id) ON DELETE RESTRICT,
    category_code       TEXT    NOT NULL COLLATE NOCASE,
    category_name       TEXT    NOT NULL CHECK (length(trim(category_name)) > 0),
    scope               TEXT    NOT NULL DEFAULT 'platform' CHECK (scope IN ('platform', 'institution')),
    institution_id      INTEGER NOT NULL DEFAULT 0,
    sort_no             INTEGER NOT NULL DEFAULT 0,
    yn                  INTEGER NOT NULL DEFAULT 1 CHECK (yn IN (0, 1)),
    created_at          TEXT    NOT NULL DEFAULT (datetime('now', '+8 hours')),
    updated_at          TEXT    NOT NULL DEFAULT (datetime('now', '+8 hours')),
    UNIQUE (scope, institution_id, category_code),
    CHECK ((scope = 'platform' AND institution_id = 0) OR (scope = 'institution' AND institution_id > 0))
);
CREATE INDEX IF NOT EXISTS ix_cs_kb_category_parent
    ON cs_kb_category (parent_id, sort_no, yn);

-- 知识文章主表：content_md 是编辑中的草稿；线上检索读取 current_version_id。
CREATE TABLE IF NOT EXISTS cs_kb_article (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    category_id         INTEGER NOT NULL REFERENCES cs_kb_category(id) ON DELETE RESTRICT,
    scope               TEXT    NOT NULL DEFAULT 'platform' CHECK (scope IN ('platform', 'institution')),
    institution_id      INTEGER NOT NULL DEFAULT 0,
    title               TEXT    NOT NULL CHECK (length(trim(title)) > 0),
    summary             TEXT,
    content_md          TEXT    NOT NULL DEFAULT '',
    tags_json           TEXT    NOT NULL DEFAULT '[]' CHECK (json_valid(tags_json)),
    edit_status         TEXT    NOT NULL DEFAULT 'draft' CHECK (edit_status IN ('draft', 'published', 'offline')),
    current_version_id  INTEGER,                 -- 指向 cs_kb_article_version.id，由应用校验
    effective_from      TEXT,
    effective_to        TEXT,
    index_status        TEXT    NOT NULL DEFAULT 'pending' CHECK (index_status IN ('pending', 'indexed', 'error')),
    submitted_at        TEXT,
    submitted_by        INTEGER REFERENCES cs_admin_user(id) ON DELETE SET NULL,
    last_published_at   TEXT,
    created_by          INTEGER REFERENCES cs_admin_user(id) ON DELETE SET NULL,
    updated_by          INTEGER REFERENCES cs_admin_user(id) ON DELETE SET NULL,
    yn                  INTEGER NOT NULL DEFAULT 1 CHECK (yn IN (0, 1)),
    created_at          TEXT    NOT NULL DEFAULT (datetime('now', '+8 hours')),
    updated_at          TEXT    NOT NULL DEFAULT (datetime('now', '+8 hours')),
    CHECK ((scope = 'platform' AND institution_id = 0) OR (scope = 'institution' AND institution_id > 0)),
    CHECK (effective_to IS NULL OR effective_from IS NULL OR effective_to >= effective_from)
);
CREATE INDEX IF NOT EXISTS ix_cs_kb_article_category_status
    ON cs_kb_article (category_id, edit_status, updated_at DESC, yn);
CREATE INDEX IF NOT EXISTS ix_cs_kb_article_index_status
    ON cs_kb_article (index_status, yn);
CREATE INDEX IF NOT EXISTS ix_cs_kb_article_current_version
    ON cs_kb_article (current_version_id);
CREATE INDEX IF NOT EXISTS ix_cs_kb_article_scope_effective
    ON cs_kb_article (scope, institution_id, edit_status, effective_from, effective_to);

-- 文章版本快照。发布后不可变；title/summary/tags 也做快照，避免标题变更影响历史版本。
CREATE TABLE IF NOT EXISTS cs_kb_article_version (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    article_id          INTEGER NOT NULL REFERENCES cs_kb_article(id) ON DELETE CASCADE,
    version_no          INTEGER NOT NULL CHECK (version_no > 0),
    title               TEXT    NOT NULL CHECK (length(trim(title)) > 0),
    summary             TEXT,
    content_md          TEXT    NOT NULL CHECK (length(content_md) > 0),
    tags_json           TEXT    NOT NULL DEFAULT '[]' CHECK (json_valid(tags_json)),
    change_note         TEXT,
    created_by          INTEGER REFERENCES cs_admin_user(id) ON DELETE SET NULL,
    created_at          TEXT    NOT NULL DEFAULT (datetime('now', '+8 hours')),
    UNIQUE (article_id, version_no)
);
CREATE INDEX IF NOT EXISTS ix_cs_kb_article_version_article
    ON cs_kb_article_version (article_id, version_no DESC);

-- 知识库分块：检索模块维护；embedding_json 可选，未配置 embedding 时使用 FTS5/BM25。
CREATE TABLE IF NOT EXISTS cs_kb_chunk (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    article_id          INTEGER NOT NULL REFERENCES cs_kb_article(id) ON DELETE CASCADE,
    article_version_id  INTEGER NOT NULL REFERENCES cs_kb_article_version(id) ON DELETE CASCADE,
    chunk_no            INTEGER NOT NULL CHECK (chunk_no > 0),
    heading_path        TEXT    NOT NULL DEFAULT '',
    content             TEXT    NOT NULL CHECK (length(trim(content)) > 0),
    token_count         INTEGER NOT NULL DEFAULT 0 CHECK (token_count >= 0),
    scope               TEXT    NOT NULL DEFAULT 'platform' CHECK (scope IN ('platform', 'institution')),
    institution_id      INTEGER NOT NULL DEFAULT 0,
    category_id         INTEGER NOT NULL REFERENCES cs_kb_category(id) ON DELETE RESTRICT,
    effective_from      TEXT,
    effective_to        TEXT,
    index_status        TEXT    NOT NULL DEFAULT 'pending' CHECK (index_status IN ('pending', 'indexed', 'error')),
    embedding_json      TEXT    CHECK (embedding_json IS NULL OR json_valid(embedding_json)),
    embedding_model     TEXT,
    embedding_updated_at TEXT,
    yn                  INTEGER NOT NULL DEFAULT 1 CHECK (yn IN (0, 1)),
    created_at          TEXT    NOT NULL DEFAULT (datetime('now', '+8 hours')),
    updated_at          TEXT    NOT NULL DEFAULT (datetime('now', '+8 hours')),
    CHECK ((scope = 'platform' AND institution_id = 0) OR (scope = 'institution' AND institution_id > 0)),
    CHECK (effective_to IS NULL OR effective_from IS NULL OR effective_to >= effective_from),
    UNIQUE (article_version_id, chunk_no)
);
CREATE INDEX IF NOT EXISTS ix_cs_kb_chunk_version
    ON cs_kb_chunk (article_version_id, chunk_no);
CREATE INDEX IF NOT EXISTS ix_cs_kb_chunk_article
    ON cs_kb_chunk (article_id, yn);
CREATE INDEX IF NOT EXISTS ix_cs_kb_chunk_retrieval
    ON cs_kb_chunk (scope, institution_id, index_status, yn, category_id);

-- FAQ。normalized_question 用于归一化匹配与重复提示。
CREATE TABLE IF NOT EXISTS cs_faq (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    scope               TEXT    NOT NULL DEFAULT 'platform' CHECK (scope IN ('platform', 'institution')),
    institution_id      INTEGER NOT NULL DEFAULT 0,
    category_id         INTEGER NOT NULL REFERENCES cs_kb_category(id) ON DELETE RESTRICT,
    question            TEXT    NOT NULL CHECK (length(trim(question)) > 0),
    normalized_question TEXT    NOT NULL CHECK (length(trim(normalized_question)) > 0),
    answer              TEXT    NOT NULL CHECK (length(trim(answer)) > 0),
    priority            INTEGER NOT NULL DEFAULT 0 CHECK (priority BETWEEN 0 AND 100),
    status              TEXT    NOT NULL DEFAULT 'draft' CHECK (status IN ('draft', 'published', 'offline')),
    effective_from      TEXT,
    effective_to        TEXT,
    created_by          INTEGER REFERENCES cs_admin_user(id) ON DELETE SET NULL,
    updated_by          INTEGER REFERENCES cs_admin_user(id) ON DELETE SET NULL,
    yn                  INTEGER NOT NULL DEFAULT 1 CHECK (yn IN (0, 1)),
    created_at          TEXT    NOT NULL DEFAULT (datetime('now', '+8 hours')),
    updated_at          TEXT    NOT NULL DEFAULT (datetime('now', '+8 hours')),
    CHECK ((scope = 'platform' AND institution_id = 0) OR (scope = 'institution' AND institution_id > 0)),
    CHECK (effective_to IS NULL OR effective_from IS NULL OR effective_to >= effective_from)
);
CREATE INDEX IF NOT EXISTS ix_cs_faq_category_status
    ON cs_faq (category_id, status, priority DESC, yn);
CREATE INDEX IF NOT EXISTS ix_cs_faq_normalized
    ON cs_faq (normalized_question);
CREATE INDEX IF NOT EXISTS ix_cs_faq_retrieval
    ON cs_faq (scope, institution_id, status, effective_from, effective_to, yn);

CREATE TABLE IF NOT EXISTS cs_faq_variant (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    faq_id              INTEGER NOT NULL REFERENCES cs_faq(id) ON DELETE CASCADE,
    variant_text        TEXT    NOT NULL CHECK (length(trim(variant_text)) > 0),
    normalized_text     TEXT    NOT NULL CHECK (length(trim(normalized_text)) > 0),
    yn                  INTEGER NOT NULL DEFAULT 1 CHECK (yn IN (0, 1)),
    created_at          TEXT    NOT NULL DEFAULT (datetime('now', '+8 hours')),
    updated_at          TEXT    NOT NULL DEFAULT (datetime('now', '+8 hours'))
);
CREATE UNIQUE INDEX IF NOT EXISTS ux_cs_faq_variant_normalized
    ON cs_faq_variant (faq_id, normalized_text)
    WHERE yn = 1;
CREATE INDEX IF NOT EXISTS ix_cs_faq_variant_text
    ON cs_faq_variant (normalized_text, yn);

-- =============================================================================
-- 四、会话、任务与消息
-- =============================================================================

CREATE TABLE IF NOT EXISTS cs_session (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    session_no          TEXT    NOT NULL UNIQUE,
    user_id             INTEGER NOT NULL,        -- edu-data sys_user.id
    student_id          INTEGER,                 -- edu-data student_profile.id
    channel             TEXT    NOT NULL DEFAULT 'web_demo',
    status              TEXT    NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'closed', 'expired')),
    handoff_status      TEXT    NOT NULL DEFAULT 'none' CHECK (handoff_status IN ('none', 'pending', 'created', 'failed', 'no_ticket')),
    current_task_id     INTEGER,                 -- 指向 cs_task_instance.id，由应用维护
    entry_context_json  TEXT    CHECK (entry_context_json IS NULL OR json_valid(entry_context_json)),
    context_summary     TEXT,
    last_message_at     TEXT,
    closed_at           TEXT,
    expires_at          TEXT,
    yn                  INTEGER NOT NULL DEFAULT 1 CHECK (yn IN (0, 1)),
    created_at          TEXT    NOT NULL DEFAULT (datetime('now', '+8 hours')),
    updated_at          TEXT    NOT NULL DEFAULT (datetime('now', '+8 hours'))
);
CREATE INDEX IF NOT EXISTS ix_cs_session_user_status
    ON cs_session (user_id, status, last_message_at DESC, yn);
CREATE INDEX IF NOT EXISTS ix_cs_session_expire
    ON cs_session (status, expires_at, yn);
CREATE INDEX IF NOT EXISTS ix_cs_session_current_task
    ON cs_session (current_task_id);

CREATE TABLE IF NOT EXISTS cs_task_instance (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id          INTEGER NOT NULL REFERENCES cs_session(id) ON DELETE CASCADE,
    task_type           TEXT    NOT NULL CHECK (length(trim(task_type)) > 0),
    flow_version_id     INTEGER NOT NULL REFERENCES cs_flow_version(id) ON DELETE RESTRICT,
    status              TEXT    NOT NULL CHECK (status IN ('collecting', 'confirming', 'executing', 'completed', 'failed', 'suspended', 'cancelled')),
    stack_position      INTEGER,
    parent_task_id      INTEGER REFERENCES cs_task_instance(id) ON DELETE SET NULL,
    queued_intent_json  TEXT    CHECK (queued_intent_json IS NULL OR json_valid(queued_intent_json)),
    slots_json          TEXT    NOT NULL DEFAULT '{}' CHECK (json_valid(slots_json)),
    missing_slots_json  TEXT    NOT NULL DEFAULT '[]' CHECK (json_valid(missing_slots_json)),
    result_json         TEXT    CHECK (result_json IS NULL OR json_valid(result_json)),
    confirm_summary_json TEXT   CHECK (confirm_summary_json IS NULL OR json_valid(confirm_summary_json)),
    started_at          TEXT,
    ended_at            TEXT,
    last_event_at       TEXT,
    yn                  INTEGER NOT NULL DEFAULT 1 CHECK (yn IN (0, 1)),
    created_at          TEXT    NOT NULL DEFAULT (datetime('now', '+8 hours')),
    updated_at          TEXT    NOT NULL DEFAULT (datetime('now', '+8 hours')),
    CHECK ((status = 'suspended' AND stack_position BETWEEN 1 AND 3)
        OR (status <> 'suspended' AND stack_position IS NULL))
);
-- 同一会话同一时刻最多一个进行中的任务（PRD §9.1 / FR-4.7）。
CREATE UNIQUE INDEX IF NOT EXISTS ux_cs_task_active_session
    ON cs_task_instance (session_id)
    WHERE status IN ('collecting', 'confirming', 'executing') AND yn = 1;
-- suspended 任务按 stack_position 组成 LIFO 栈，最多 3 层。
CREATE UNIQUE INDEX IF NOT EXISTS ux_cs_task_stack_position
    ON cs_task_instance (session_id, stack_position)
    WHERE status = 'suspended' AND yn = 1;
CREATE INDEX IF NOT EXISTS ix_cs_task_session_status
    ON cs_task_instance (session_id, status, created_at DESC);
CREATE INDEX IF NOT EXISTS ix_cs_task_type_created
    ON cs_task_instance (task_type, created_at DESC);
CREATE INDEX IF NOT EXISTS ix_cs_task_flow_version
    ON cs_task_instance (flow_version_id);

-- 任务事件：追加写，不可修改。
CREATE TABLE IF NOT EXISTS cs_task_event (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    task_id             INTEGER NOT NULL REFERENCES cs_task_instance(id) ON DELETE CASCADE,
    event_type          TEXT    NOT NULL CHECK (event_type IN (
                            'created', 'slot_filled', 'slot_invalid', 'confirm_shown',
                            'confirmed', 'execute_started', 'execute_succeeded', 'execute_failed',
                            'suspended', 'resumed', 'cancelled', 'reconciled'
                        )),
    payload_json        TEXT    NOT NULL DEFAULT '{}' CHECK (json_valid(payload_json)),
    trace_id            TEXT    NOT NULL,
    created_at          TEXT    NOT NULL DEFAULT (datetime('now', '+8 hours'))
);
CREATE INDEX IF NOT EXISTS ix_cs_task_event_task
    ON cs_task_event (task_id, created_at);
CREATE INDEX IF NOT EXISTS ix_cs_task_event_type
    ON cs_task_event (event_type, created_at DESC);

CREATE TABLE IF NOT EXISTS cs_message (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id          INTEGER NOT NULL REFERENCES cs_session(id) ON DELETE CASCADE,
    role                TEXT    NOT NULL CHECK (role IN ('user', 'assistant', 'system', 'tool')),
    message_type        TEXT    NOT NULL DEFAULT 'text' CHECK (message_type IN ('text', 'business_object', 'event')),
    content             TEXT,
    content_json        TEXT    CHECK (content_json IS NULL OR json_valid(content_json)),
    intent_code         TEXT,
    confidence          REAL    CHECK (confidence IS NULL OR (confidence >= 0 AND confidence <= 1)),
    task_id             INTEGER REFERENCES cs_task_instance(id) ON DELETE SET NULL,
    trace_id            TEXT    NOT NULL,
    client_message_id   TEXT,
    references_json     TEXT    NOT NULL DEFAULT '[]' CHECK (json_valid(references_json)),
    suggestions_json    TEXT    NOT NULL DEFAULT '[]' CHECK (json_valid(suggestions_json)),
    yn                  INTEGER NOT NULL DEFAULT 1 CHECK (yn IN (0, 1)),
    created_at          TEXT    NOT NULL DEFAULT (datetime('now', '+8 hours')),
    updated_at          TEXT    NOT NULL DEFAULT (datetime('now', '+8 hours')),
    CHECK (content IS NOT NULL OR content_json IS NOT NULL)
);
CREATE UNIQUE INDEX IF NOT EXISTS ux_cs_message_client_id
    ON cs_message (session_id, client_message_id)
    WHERE client_message_id IS NOT NULL;
CREATE INDEX IF NOT EXISTS ix_cs_message_session
    ON cs_message (session_id, created_at, yn);
CREATE INDEX IF NOT EXISTS ix_cs_message_trace
    ON cs_message (trace_id);
CREATE INDEX IF NOT EXISTS ix_cs_message_task
    ON cs_message (task_id, created_at);
CREATE INDEX IF NOT EXISTS ix_cs_message_intent
    ON cs_message (intent_code, created_at DESC);

-- 意图轨迹：每次用户消息一条；raw_text 可能含 PII，查询/展示需脱敏。
CREATE TABLE IF NOT EXISTS cs_intent_log (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id          INTEGER NOT NULL REFERENCES cs_session(id) ON DELETE CASCADE,
    message_id          INTEGER REFERENCES cs_message(id) ON DELETE SET NULL,
    raw_text            TEXT    NOT NULL,
    candidates_json     TEXT    NOT NULL DEFAULT '[]' CHECK (json_valid(candidates_json)),
    chosen_intent       TEXT,
    confidence          REAL    CHECK (confidence IS NULL OR (confidence >= 0 AND confidence <= 1)),
    route               TEXT    CHECK (route IS NULL OR route IN ('task', 'faq', 'kb', 'chitchat', 'handoff', 'clarify')),
    model               TEXT,
    latency_ms          INTEGER CHECK (latency_ms IS NULL OR latency_ms >= 0),
    rule_override_reason TEXT,
    created_at          TEXT    NOT NULL DEFAULT (datetime('now', '+8 hours'))
);
CREATE INDEX IF NOT EXISTS ix_cs_intent_session
    ON cs_intent_log (session_id, created_at);
CREATE INDEX IF NOT EXISTS ix_cs_intent_chosen
    ON cs_intent_log (chosen_intent, created_at DESC);
CREATE INDEX IF NOT EXISTS ix_cs_intent_message
    ON cs_intent_log (message_id);

-- 满意度：同一会话可多次提交，以最后一次为准。
CREATE TABLE IF NOT EXISTS cs_feedback (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id          INTEGER NOT NULL REFERENCES cs_session(id) ON DELETE CASCADE,
    message_id          INTEGER REFERENCES cs_message(id) ON DELETE SET NULL,
    score               INTEGER NOT NULL CHECK (score BETWEEN 1 AND 5),
    comment             TEXT,
    yn                  INTEGER NOT NULL DEFAULT 1 CHECK (yn IN (0, 1)),
    created_at          TEXT    NOT NULL DEFAULT (datetime('now', '+8 hours'))
);
CREATE INDEX IF NOT EXISTS ix_cs_feedback_session
    ON cs_feedback (session_id, created_at DESC);
CREATE INDEX IF NOT EXISTS ix_cs_feedback_score
    ON cs_feedback (score, created_at DESC);

-- 转人工记录：业务工单 ID/编号来自 edu-data，不做外键。
CREATE TABLE IF NOT EXISTS cs_handoff_record (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    handoff_no          TEXT    NOT NULL UNIQUE,
    session_id          INTEGER NOT NULL REFERENCES cs_session(id) ON DELETE CASCADE,
    task_id             INTEGER REFERENCES cs_task_instance(id) ON DELETE SET NULL,
    reason              TEXT    NOT NULL CHECK (length(trim(reason)) > 0),
    ticket_id           INTEGER,
    ticket_no           TEXT,
    ticket_type         TEXT    CHECK (ticket_type IS NULL OR ticket_type IN ('after_sales', 'complaint', 'refund')),
    status              TEXT    NOT NULL CHECK (status IN ('created', 'no_ticket', 'failed')),
    summary             TEXT,
    trace_id            TEXT    NOT NULL,
    created_at          TEXT    NOT NULL DEFAULT (datetime('now', '+8 hours'))
);
CREATE INDEX IF NOT EXISTS ix_cs_handoff_session
    ON cs_handoff_record (session_id, created_at DESC);
CREATE INDEX IF NOT EXISTS ix_cs_handoff_status
    ON cs_handoff_record (status, created_at DESC);
CREATE INDEX IF NOT EXISTS ix_cs_handoff_ticket
    ON cs_handoff_record (ticket_no);

-- =============================================================================
-- 五、可观测、幂等与运营数据
-- =============================================================================

-- 外部调用日志：业务 API 与 LLM/embedding/rerank 共用；追加写。
CREATE TABLE IF NOT EXISTS cs_api_call_log (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id          INTEGER REFERENCES cs_session(id) ON DELETE SET NULL,
    task_id             INTEGER REFERENCES cs_task_instance(id) ON DELETE SET NULL,
    trace_id            TEXT    NOT NULL,
    call_type           TEXT    NOT NULL CHECK (call_type IN ('business_api', 'llm', 'embedding', 'rerank')),
    method              TEXT    NOT NULL,
    path                TEXT    NOT NULL,
    status_code         INTEGER CHECK (status_code IS NULL OR status_code >= 0),
    error_code          TEXT,
    latency_ms          INTEGER NOT NULL CHECK (latency_ms >= 0),
    idempotency_key     TEXT,
    provider            TEXT,
    model_name          TEXT,
    prompt_tokens       INTEGER CHECK (prompt_tokens IS NULL OR prompt_tokens >= 0),
    completion_tokens   INTEGER CHECK (completion_tokens IS NULL OR completion_tokens >= 0),
    degraded            INTEGER NOT NULL DEFAULT 0 CHECK (degraded IN (0, 1)),
    created_at          TEXT    NOT NULL DEFAULT (datetime('now', '+8 hours'))
);
CREATE INDEX IF NOT EXISTS ix_cs_api_call_session
    ON cs_api_call_log (session_id, created_at DESC);
CREATE INDEX IF NOT EXISTS ix_cs_api_call_trace
    ON cs_api_call_log (trace_id);
CREATE INDEX IF NOT EXISTS ix_cs_api_call_type
    ON cs_api_call_log (call_type, created_at DESC);
CREATE INDEX IF NOT EXISTS ix_cs_api_call_created
    ON cs_api_call_log (created_at DESC);

-- 客服侧幂等记录：写操作前先在本地事务中落一条 pending，成功后写响应。
CREATE TABLE IF NOT EXISTS cs_idempotency_record (
    idempotency_key     TEXT    PRIMARY KEY,
    scope               TEXT    NOT NULL,
    request_hash        TEXT    NOT NULL,
    response_json       TEXT    CHECK (response_json IS NULL OR json_valid(response_json)),
    status              TEXT    NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'succeeded', 'failed')),
    expires_at          TEXT    NOT NULL,
    created_at          TEXT    NOT NULL DEFAULT (datetime('now', '+8 hours')),
    updated_at          TEXT    NOT NULL DEFAULT (datetime('now', '+8 hours'))
);
CREATE INDEX IF NOT EXISTS ix_cs_idempotency_expires
    ON cs_idempotency_record (expires_at);

-- 日聚合指标：看板读取；由聚合任务/离线脚本写入。
CREATE TABLE IF NOT EXISTS cs_metric_daily (
    metric_date         TEXT    NOT NULL CHECK (metric_date GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    metric_key          TEXT    NOT NULL CHECK (length(trim(metric_key)) > 0),
    dimension_name      TEXT    NOT NULL DEFAULT 'all',
    dimension_value     TEXT    NOT NULL DEFAULT 'all',
    metric_value        REAL    NOT NULL CHECK (metric_value >= 0),
    sample_count        INTEGER NOT NULL DEFAULT 0 CHECK (sample_count >= 0),
    created_at          TEXT    NOT NULL DEFAULT (datetime('now', '+8 hours')),
    updated_at          TEXT    NOT NULL DEFAULT (datetime('now', '+8 hours')),
    PRIMARY KEY (metric_date, metric_key, dimension_name, dimension_value)
);
CREATE INDEX IF NOT EXISTS ix_cs_metric_key_date
    ON cs_metric_daily (metric_key, metric_date DESC);

-- 后台审计：只追加，不修改；保留至少 1 年。
CREATE TABLE IF NOT EXISTS cs_admin_audit_log (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    audit_no            TEXT    NOT NULL UNIQUE,
    admin_user_id       INTEGER REFERENCES cs_admin_user(id) ON DELETE SET NULL,
    action              TEXT    NOT NULL,
    target_type         TEXT    NOT NULL,
    target_id           TEXT,
    before_json         TEXT    CHECK (before_json IS NULL OR json_valid(before_json)),
    after_json          TEXT    CHECK (after_json IS NULL OR json_valid(after_json)),
    result              TEXT    NOT NULL DEFAULT 'success' CHECK (result IN ('success', 'denied', 'partial')),
    error_message       TEXT,
    ip                  TEXT,
    user_agent          TEXT,
    created_at          TEXT    NOT NULL DEFAULT (datetime('now', '+8 hours'))
);
CREATE INDEX IF NOT EXISTS ix_cs_admin_audit_admin
    ON cs_admin_audit_log (admin_user_id, created_at DESC);
CREATE INDEX IF NOT EXISTS ix_cs_admin_audit_target
    ON cs_admin_audit_log (target_type, target_id, created_at DESC);
CREATE INDEX IF NOT EXISTS ix_cs_admin_audit_created
    ON cs_admin_audit_log (created_at DESC);

-- =============================================================================
-- 六、检索索引（SQLite FTS5，trigram）
--
-- 说明：
--   * 中文关键词使用 trigram；查询少于 3 个字符时应用走 LIKE 回退。
--   * FTS 表为 external content，触发器负责与基表同步。
--   * MySQL 迁移时改用 FULLTEXT + ngram parser 或独立检索索引，
--     并删除本节 virtual table / trigger。
-- =============================================================================

CREATE VIRTUAL TABLE IF NOT EXISTS cs_kb_chunk_fts USING fts5(
    heading_path,
    content,
    content='cs_kb_chunk',
    content_rowid='id',
    tokenize='trigram'
);

CREATE TRIGGER IF NOT EXISTS trg_cs_kb_chunk_fts_ai
AFTER INSERT ON cs_kb_chunk
BEGIN
    INSERT INTO cs_kb_chunk_fts (rowid, heading_path, content)
    VALUES (new.id, new.heading_path, new.content);
END;

CREATE TRIGGER IF NOT EXISTS trg_cs_kb_chunk_fts_ad
AFTER DELETE ON cs_kb_chunk
BEGIN
    INSERT INTO cs_kb_chunk_fts (cs_kb_chunk_fts, rowid, heading_path, content)
    VALUES ('delete', old.id, old.heading_path, old.content);
END;

CREATE TRIGGER IF NOT EXISTS trg_cs_kb_chunk_fts_au
AFTER UPDATE ON cs_kb_chunk
BEGIN
    INSERT INTO cs_kb_chunk_fts (cs_kb_chunk_fts, rowid, heading_path, content)
    VALUES ('delete', old.id, old.heading_path, old.content);
    INSERT INTO cs_kb_chunk_fts (rowid, heading_path, content)
    VALUES (new.id, new.heading_path, new.content);
END;

CREATE VIRTUAL TABLE IF NOT EXISTS cs_faq_fts USING fts5(
    question,
    answer,
    content='cs_faq',
    content_rowid='id',
    tokenize='trigram'
);

CREATE TRIGGER IF NOT EXISTS trg_cs_faq_fts_ai
AFTER INSERT ON cs_faq
BEGIN
    INSERT INTO cs_faq_fts (rowid, question, answer)
    VALUES (new.id, new.question, new.answer);
END;

CREATE TRIGGER IF NOT EXISTS trg_cs_faq_fts_ad
AFTER DELETE ON cs_faq
BEGIN
    INSERT INTO cs_faq_fts (cs_faq_fts, rowid, question, answer)
    VALUES ('delete', old.id, old.question, old.answer);
END;

CREATE TRIGGER IF NOT EXISTS trg_cs_faq_fts_au
AFTER UPDATE ON cs_faq
BEGIN
    INSERT INTO cs_faq_fts (cs_faq_fts, rowid, question, answer)
    VALUES ('delete', old.id, old.question, old.answer);
    INSERT INTO cs_faq_fts (rowid, question, answer)
    VALUES (new.id, new.question, new.answer);
END;

CREATE VIRTUAL TABLE IF NOT EXISTS cs_faq_variant_fts USING fts5(
    variant_text,
    content='cs_faq_variant',
    content_rowid='id',
    tokenize='trigram'
);

CREATE TRIGGER IF NOT EXISTS trg_cs_faq_variant_fts_ai
AFTER INSERT ON cs_faq_variant
BEGIN
    INSERT INTO cs_faq_variant_fts (rowid, variant_text)
    VALUES (new.id, new.variant_text);
END;

CREATE TRIGGER IF NOT EXISTS trg_cs_faq_variant_fts_ad
AFTER DELETE ON cs_faq_variant
BEGIN
    INSERT INTO cs_faq_variant_fts (cs_faq_variant_fts, rowid, variant_text)
    VALUES ('delete', old.id, old.variant_text);
END;

CREATE TRIGGER IF NOT EXISTS trg_cs_faq_variant_fts_au
AFTER UPDATE ON cs_faq_variant
BEGIN
    INSERT INTO cs_faq_variant_fts (cs_faq_variant_fts, rowid, variant_text)
    VALUES ('delete', old.id, old.variant_text);
    INSERT INTO cs_faq_variant_fts (rowid, variant_text)
    VALUES (new.id, new.variant_text);
END;

-- =============================================================================
-- 建表脚本结束。初始数据见 init_data.sql。
-- =============================================================================
