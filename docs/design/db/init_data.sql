-- =============================================================================
-- 教育智能客服系统（edu-cs）初始化数据
-- 目标数据库：SQLite 3.34+
-- 执行顺序：先执行 script.sql，再执行本文件
--
-- 说明：
--   * 全部数据为演示数据，不含真实用户、密钥或生产内容
--   * 后台演示密码统一为 demo2026，已使用 bcrypt 哈希存储
-- =============================================================================

PRAGMA foreign_keys = ON;
BEGIN TRANSACTION;

-- 后台账号（演示密码 demo2026）
INSERT OR IGNORE INTO cs_admin_user (id, username, password_hash, display_name, role, institution_id, edu_user_id, edu_staff_id, status, failed_login_count, locked_until, last_login_at, last_login_ip, created_at, updated_at) VALUES (1, 'jiangwan', '$2b$12$3koc4uRb85G/Ld8P9RM2NO00Ah4IPcfZZG.XCcxlsYvAkKrySNroO', '姜晚', 'admin', 0, NULL, 8802, 'active', 0, NULL, '2026-12-06 09:12:00', '10.20.4.18', '2026-10-02 09:00:00', '2026-12-06 09:12:00');
INSERT OR IGNORE INTO cs_admin_user (id, username, password_hash, display_name, role, institution_id, edu_user_id, edu_staff_id, status, failed_login_count, locked_until, last_login_at, last_login_ip, created_at, updated_at) VALUES (2, 'suye', '$2b$12$gASahCQf9dbg1KOhexky1OwuJ9f70Yp7ipFgjzHvxg6UTioaWsN/m', '苏叶', 'operator', 0, NULL, 8815, 'active', 0, NULL, '2026-12-06 08:47:00', '10.20.4.31', '2026-10-08 09:00:00', '2026-12-06 08:47:00');
INSERT OR IGNORE INTO cs_admin_user (id, username, password_hash, display_name, role, institution_id, edu_user_id, edu_staff_id, status, failed_login_count, locked_until, last_login_at, last_login_ip, created_at, updated_at) VALUES (3, 'xuchuan', '$2b$12$ySNgX3Yr/FYTcjuIgffG0eCeU1SrbFDSIhtNUP6Kd3ZS3iafiCHwS', '许川', 'operator', 0, NULL, 8821, 'active', 0, NULL, '2026-12-05 18:20:00', '10.20.4.52', '2026-10-12 09:00:00', '2026-12-05 18:20:00');
INSERT OR IGNORE INTO cs_admin_user (id, username, password_hash, display_name, role, institution_id, edu_user_id, edu_staff_id, status, failed_login_count, locked_until, last_login_at, last_login_ip, created_at, updated_at) VALUES (4, 'guqing', '$2b$12$d0xWqtfDUqG7s1bGIbiIneUifE9qaOvq63fCM5vfKLK/XfsSJzEV6', '顾清', 'auditor', 0, NULL, 8830, 'active', 0, NULL, '2026-12-04 11:03:00', '10.20.7.9', '2026-11-01 09:00:00', '2026-12-04 11:03:00');
INSERT OR IGNORE INTO cs_admin_user (id, username, password_hash, display_name, role, institution_id, edu_user_id, edu_staff_id, status, failed_login_count, locked_until, last_login_at, last_login_ip, created_at, updated_at) VALUES (5, 'hanmei', '$2b$12$NRTeUq0HtSfdA.nWhOH5I.vyQymm9RWK20TZz9pnW9JZ8xqDOTpTq', '韩梅', 'operator', 0, NULL, 8833, 'disabled', 0, NULL, '2026-11-26 16:41:00', '10.20.4.60', '2026-11-02 09:00:00', '2026-11-26 16:41:00');

-- 系统配置（阈值、超时、保留期、演示配置）
INSERT OR IGNORE INTO cs_system_config (config_key, config_value_json, description, updated_by, created_at, updated_at) VALUES ('intent.high_threshold', '0.75', '高置信度阈值；达到后直接路由', 1, '2026-11-01 09:00:00', '2026-12-06 20:30:00');
INSERT OR IGNORE INTO cs_system_config (config_key, config_value_json, description, updated_by, created_at, updated_at) VALUES ('intent.mid_threshold', '0.5', '中置信度阈值；低于则澄清或兜底', 1, '2026-11-01 09:00:00', '2026-12-06 20:30:00');
INSERT OR IGNORE INTO cs_system_config (config_key, config_value_json, description, updated_by, created_at, updated_at) VALUES ('intent.margin', '0.15', '前两名候选差距小于该值时澄清', 1, '2026-11-01 09:00:00', '2026-12-06 20:30:00');
INSERT OR IGNORE INTO cs_system_config (config_key, config_value_json, description, updated_by, created_at, updated_at) VALUES ('intent.max_clarify', '2', '连续澄清次数上限，超过后提供转人工', 1, '2026-11-01 09:00:00', '2026-12-06 20:30:00');
INSERT OR IGNORE INTO cs_system_config (config_key, config_value_json, description, updated_by, created_at, updated_at) VALUES ('slot.max_retry', '3', '槽位追问最大次数', 1, '2026-11-01 09:00:00', '2026-12-06 20:30:00');
INSERT OR IGNORE INTO cs_system_config (config_key, config_value_json, description, updated_by, created_at, updated_at) VALUES ('session.idle_expire_days', '30', '会话无活动过期天数', 1, '2026-11-01 09:00:00', '2026-12-06 20:30:00');
INSERT OR IGNORE INTO cs_system_config (config_key, config_value_json, description, updated_by, created_at, updated_at) VALUES ('session.token_ttl_hours', '24', '会话 token 默认有效期', 1, '2026-11-01 09:00:00', '2026-12-06 20:30:00');
INSERT OR IGNORE INTO cs_system_config (config_key, config_value_json, description, updated_by, created_at, updated_at) VALUES ('message.retention_days', '180', '消息保留天数', 1, '2026-11-01 09:00:00', '2026-12-06 20:30:00');
INSERT OR IGNORE INTO cs_system_config (config_key, config_value_json, description, updated_by, created_at, updated_at) VALUES ('intent.retention_days', '30', '意图轨迹保留天数', 1, '2026-11-01 09:00:00', '2026-12-06 20:30:00');
INSERT OR IGNORE INTO cs_system_config (config_key, config_value_json, description, updated_by, created_at, updated_at) VALUES ('task_event.retention_days', '180', '任务事件保留天数', 1, '2026-11-01 09:00:00', '2026-12-06 20:30:00');
INSERT OR IGNORE INTO cs_system_config (config_key, config_value_json, description, updated_by, created_at, updated_at) VALUES ('api_log.retention_days', '30', '外部调用日志保留天数', 1, '2026-11-01 09:00:00', '2026-12-06 20:30:00');
INSERT OR IGNORE INTO cs_system_config (config_key, config_value_json, description, updated_by, created_at, updated_at) VALUES ('audit.retention_days', '365', '后台审计日志保留天数', 1, '2026-11-01 09:00:00', '2026-12-06 20:30:00');
INSERT OR IGNORE INTO cs_system_config (config_key, config_value_json, description, updated_by, created_at, updated_at) VALUES ('idempotency.ttl_hours', '24', '幂等记录保留小时数', 1, '2026-11-01 09:00:00', '2026-12-06 20:30:00');
INSERT OR IGNORE INTO cs_system_config (config_key, config_value_json, description, updated_by, created_at, updated_at) VALUES ('api.timeout_ms.read', '3000', 'edu-data 读接口超时', 1, '2026-11-01 09:00:00', '2026-12-06 20:30:00');
INSERT OR IGNORE INTO cs_system_config (config_key, config_value_json, description, updated_by, created_at, updated_at) VALUES ('api.timeout_ms.write', '5000', 'edu-data 写接口超时', 1, '2026-11-01 09:00:00', '2026-12-06 20:30:00');
INSERT OR IGNORE INTO cs_system_config (config_key, config_value_json, description, updated_by, created_at, updated_at) VALUES ('llm.timeout_ms', '15000', '聊天模型默认超时', 1, '2026-11-01 09:00:00', '2026-12-06 20:30:00');
INSERT OR IGNORE INTO cs_system_config (config_key, config_value_json, description, updated_by, created_at, updated_at) VALUES ('llm.max_context_tokens', '8000', '聊天上下文上限', 1, '2026-11-01 09:00:00', '2026-12-06 20:30:00');
INSERT OR IGNORE INTO cs_system_config (config_key, config_value_json, description, updated_by, created_at, updated_at) VALUES ('retrieval.faq_top_k', '3', 'FAQ 召回数', 1, '2026-11-01 09:00:00', '2026-12-06 20:30:00');
INSERT OR IGNORE INTO cs_system_config (config_key, config_value_json, description, updated_by, created_at, updated_at) VALUES ('retrieval.kb_top_k', '5', '知识库片段召回数', 1, '2026-11-01 09:00:00', '2026-12-06 20:30:00');
INSERT OR IGNORE INTO cs_system_config (config_key, config_value_json, description, updated_by, created_at, updated_at) VALUES ('retrieval.kb_threshold', '0.35', '知识库最低分阈值', 1, '2026-11-01 09:00:00', '2026-12-06 20:30:00');
INSERT OR IGNORE INTO cs_system_config (config_key, config_value_json, description, updated_by, created_at, updated_at) VALUES ('retrieval.course_cache_seconds', '30', '课程列表缓存秒数', 1, '2026-11-01 09:00:00', '2026-12-06 20:30:00');
INSERT OR IGNORE INTO cs_system_config (config_key, config_value_json, description, updated_by, created_at, updated_at) VALUES ('retrieval.hybrid_enabled', 'true', '是否启用关键词 + 向量混合召回', 1, '2026-11-01 09:00:00', '2026-12-06 20:30:00');
INSERT OR IGNORE INTO cs_system_config (config_key, config_value_json, description, updated_by, created_at, updated_at) VALUES ('retrieval.index_refresh_ms', '60000', '发布后索引刷新目标窗口', 1, '2026-11-01 09:00:00', '2026-12-06 20:30:00');
INSERT OR IGNORE INTO cs_system_config (config_key, config_value_json, description, updated_by, created_at, updated_at) VALUES ('chat.max_message_chars', '2000', '单条消息长度上限', 1, '2026-11-01 09:00:00', '2026-12-06 20:30:00');
INSERT OR IGNORE INTO cs_system_config (config_key, config_value_json, description, updated_by, created_at, updated_at) VALUES ('rate_limit.messages_per_minute', '30', '单会话每分钟消息上限', 1, '2026-11-01 09:00:00', '2026-12-06 20:30:00');
INSERT OR IGNORE INTO cs_system_config (config_key, config_value_json, description, updated_by, created_at, updated_at) VALUES ('rate_limit.sessions_per_minute', '5', '单用户每分钟新建会话上限', 1, '2026-11-01 09:00:00', '2026-12-06 20:30:00');
INSERT OR IGNORE INTO cs_system_config (config_key, config_value_json, description, updated_by, created_at, updated_at) VALUES ('admin.login_max_failures', '5', '后台登录失败锁定阈值', 1, '2026-11-01 09:00:00', '2026-12-06 20:30:00');
INSERT OR IGNORE INTO cs_system_config (config_key, config_value_json, description, updated_by, created_at, updated_at) VALUES ('admin.login_lock_minutes', '15', '后台登录锁定时长', 1, '2026-11-01 09:00:00', '2026-12-06 20:30:00');
INSERT OR IGNORE INTO cs_system_config (config_key, config_value_json, description, updated_by, created_at, updated_at) VALUES ('model.degradation.enabled', 'true', '是否启用主模型失败降级', 1, '2026-11-01 09:00:00', '2026-12-06 20:30:00');
INSERT OR IGNORE INTO cs_system_config (config_key, config_value_json, description, updated_by, created_at, updated_at) VALUES ('model.degradation.max_failures', '5', '连续失败触发熔断次数', 1, '2026-11-01 09:00:00', '2026-12-06 20:30:00');
INSERT OR IGNORE INTO cs_system_config (config_key, config_value_json, description, updated_by, created_at, updated_at) VALUES ('model.degradation.cooldown_seconds', '60', '熔断冷却期', 1, '2026-11-01 09:00:00', '2026-12-06 20:30:00');
INSERT OR IGNORE INTO cs_system_config (config_key, config_value_json, description, updated_by, created_at, updated_at) VALUES ('handoff.contact', '"400-820-2026（工作日 9:00–21:00 · 演示占位）"', '无订单转人工时返回的联系方式', 1, '2026-11-01 09:00:00', '2026-12-06 20:30:00');
INSERT OR IGNORE INTO cs_system_config (config_key, config_value_json, description, updated_by, created_at, updated_at) VALUES ('demo.mode', 'true', '演示模式开关，仅影响登录方式', 1, '2026-11-01 09:00:00', '2026-12-06 20:30:00');
INSERT OR IGNORE INTO cs_system_config (config_key, config_value_json, description, updated_by, created_at, updated_at) VALUES ('demo.allowed_user_ids', '[1001,1002,1003]', '演示模式允许创建会话的用户白名单', 1, '2026-11-01 09:00:00', '2026-12-06 20:30:00');
INSERT OR IGNORE INTO cs_system_config (config_key, config_value_json, description, updated_by, created_at, updated_at) VALUES ('demo.access_code_env', '"DEMO_ACCESS_CODE"', '演示访问码所在环境变量名', 1, '2026-11-01 09:00:00', '2026-12-06 20:30:00');

-- 模型配置（密钥为演示密文占位，不含真实凭据）
INSERT OR IGNORE INTO cs_model_config (id, config_key, config_type, provider, base_url, model_name, api_key_cipher, params_json, timeout_ms, status, last_test_status, last_test_latency_ms, last_test_error, last_tested_at, updated_by, created_at, updated_at) VALUES (1, 'llm.chat.default', 'chat', 'Anthropic', 'https://api.anthropic.com', 'claude-sonnet-5-5', 'enc:v1:demo:chat:7f2a', '{"temperature":0.3,"max_tokens":2048,"context_tokens":8000,"fallback_model":"claude-haiku-5-5"}', 15000, 'active', 'connected', 812, NULL, '2026-12-06 20:31:00', 1, '2026-10-02 09:00:00', '2026-12-06 14:32:00');
INSERT OR IGNORE INTO cs_model_config (id, config_key, config_type, provider, base_url, model_name, api_key_cipher, params_json, timeout_ms, status, last_test_status, last_test_latency_ms, last_test_error, last_tested_at, updated_by, created_at, updated_at) VALUES (2, 'llm.embedding.default', 'embedding', '兼容 OpenAI 协议', 'http://embedding.internal:8080/v1', 'bge-m3', 'enc:v1:demo:embedding:c41d', '{"dimension":1024,"batch_size":32}', 5000, 'active', 'connected', 46, NULL, '2026-12-06 20:31:00', 1, '2026-11-27 10:04:00', '2026-11-27 10:04:00');
INSERT OR IGNORE INTO cs_model_config (id, config_key, config_type, provider, base_url, model_name, api_key_cipher, params_json, timeout_ms, status, last_test_status, last_test_latency_ms, last_test_error, last_tested_at, updated_by, created_at, updated_at) VALUES (3, 'llm.rerank.default', 'rerank', '兼容 OpenAI 协议', 'http://rerank.internal:8080/v1', 'bge-reranker-v2-m3', 'enc:v1:demo:rerank:90bf', '{"top_n":5}', 4000, 'active', 'connected', 38, NULL, '2026-12-06 20:31:00', 1, '2026-11-27 10:06:00', '2026-11-27 10:06:00');

-- 任务流程定义
INSERT OR IGNORE INTO cs_flow_definition (id, flow_code, flow_name, status, current_version_id, write_operation, created_by, yn, created_at, updated_at) VALUES (1, 'refund_request', '退款申请', 'published', 1004, 1, 1, 1, '2026-10-10 09:00:00', '2026-12-06 16:10:00');
INSERT OR IGNORE INTO cs_flow_definition (id, flow_code, flow_name, status, current_version_id, write_operation, created_by, yn, created_at, updated_at) VALUES (2, 'order_query', '订单查询', 'published', 2002, 0, 2, 1, '2026-10-12 09:00:00', '2026-12-03 10:28:00');
INSERT OR IGNORE INTO cs_flow_definition (id, flow_code, flow_name, status, current_version_id, write_operation, created_by, yn, created_at, updated_at) VALUES (3, 'learning_progress', '学习进度查询', 'published', 3003, 0, 2, 1, '2026-10-14 09:00:00', '2026-12-02 15:44:00');
INSERT OR IGNORE INTO cs_flow_definition (id, flow_code, flow_name, status, current_version_id, write_operation, created_by, yn, created_at, updated_at) VALUES (4, 'course_consult', '课程咨询', 'published', 4005, 0, 1, 1, '2026-10-16 09:00:00', '2026-11-30 17:12:00');
INSERT OR IGNORE INTO cs_flow_definition (id, flow_code, flow_name, status, current_version_id, write_operation, created_by, yn, created_at, updated_at) VALUES (5, 'ticket_create', '工单提交', 'published', 5002, 1, 1, 1, '2026-10-18 09:00:00', '2026-11-29 11:36:00');
INSERT OR IGNORE INTO cs_flow_definition (id, flow_code, flow_name, status, current_version_id, write_operation, created_by, yn, created_at, updated_at) VALUES (6, 'invoice_request', '发票信息收集', 'draft', NULL, 0, 2, 1, '2026-12-06 18:02:00', '2026-12-06 18:02:00');

-- 任务流程版本（发布快照，不可变）
INSERT OR IGNORE INTO cs_flow_version (id, flow_id, version_no, definition_json, change_note, published_at, published_by, created_at) VALUES (1001, 1, 1, '{"flowCode":"refund_request","flowName":"退款申请","intents":["refund_request"],"slots":[{"code":"orderNo","type":"string","required":true,"prompt":"请提供需要退款的订单号，例如 ORD202601010001。","validator":"order_no","sources":["text","business_object","context"]},{"code":"orderItemId","type":"integer","required":true,"prompt":"这笔订单包含多门课程，请选择需要退款的课程。","validator":"order_item_owned","sources":["api","choice"]},{"code":"refundType","type":"enum","required":true,"prompt":"请选择退款原因类型。","validator":"refund_type","sources":["text","choice"]},{"code":"refundReason","type":"string","required":true,"prompt":"请简单说明退款原因（2–200 字）。","validator":"text_2_200","sources":["text"]},{"code":"applyAmount","type":"decimal","required":true,"prompt":"本次可退金额为 ¥3,999.00，是否全额退款？","validator":"lte_refundable","sources":["text","default"]}],"steps":[{"type":"collect","label":"收集订单号","slot":"orderNo"},{"type":"api","label":"查询订单与明细","binding":"order.lookup","input":{"orderNo":"${orderNo}"}},{"type":"collect","label":"选择退款明细","slot":"orderItemId"},{"type":"api","label":"核对退款资格","binding":"refund.eligibility","input":{"orderItemId":"${orderItemId}"}},{"type":"collect","label":"收集退款类型","slot":"refundType"},{"type":"collect","label":"收集退款原因","slot":"refundReason"},{"type":"collect","label":"确认退款金额","slot":"applyAmount"},{"type":"confirm","label":"展示确认摘要","summary":"refund_summary"},{"type":"api","label":"创建退款申请","binding":"refund.create","write":true,"input":{"orderItemId":"${orderItemId}","refundType":"${refundType}","refundReason":"${refundReason}","applyAmount":"${applyAmount}"}},{"type":"respond","label":"返回申请结果","template":"refund_success"}],"confirmPolicy":"required","handoffPolicy":{"onFailure":"offer_ticket","maxRetries":3}}', '首次发布退款申请流程。', '2026-11-15 09:36:00', 1, '2026-11-15 09:36:00');
INSERT OR IGNORE INTO cs_flow_version (id, flow_id, version_no, definition_json, change_note, published_at, published_by, created_at) VALUES (1002, 1, 2, '{"flowCode":"refund_request","flowName":"退款申请","intents":["refund_request"],"slots":[{"code":"orderNo","type":"string","required":true,"prompt":"请提供需要退款的订单号，例如 ORD202601010001。","validator":"order_no","sources":["text","business_object","context"]},{"code":"orderItemId","type":"integer","required":true,"prompt":"这笔订单包含多门课程，请选择需要退款的课程。","validator":"order_item_owned","sources":["api","choice"]},{"code":"refundType","type":"enum","required":true,"prompt":"请选择退款原因类型。","validator":"refund_type","sources":["text","choice"]},{"code":"refundReason","type":"string","required":true,"prompt":"请简单说明退款原因（2–200 字）。","validator":"text_2_200","sources":["text"]},{"code":"applyAmount","type":"decimal","required":true,"prompt":"本次可退金额为 ¥3,999.00，是否全额退款？","validator":"lte_refundable","sources":["text","default"]}],"steps":[{"type":"collect","label":"收集订单号","slot":"orderNo"},{"type":"api","label":"查询订单与明细","binding":"order.lookup","input":{"orderNo":"${orderNo}"}},{"type":"collect","label":"选择退款明细","slot":"orderItemId"},{"type":"api","label":"核对退款资格","binding":"refund.eligibility","input":{"orderItemId":"${orderItemId}"}},{"type":"collect","label":"收集退款类型","slot":"refundType"},{"type":"collect","label":"收集退款原因","slot":"refundReason"},{"type":"collect","label":"确认退款金额","slot":"applyAmount"},{"type":"confirm","label":"展示确认摘要","summary":"refund_summary"},{"type":"api","label":"创建退款申请","binding":"refund.create","write":true,"input":{"orderItemId":"${orderItemId}","refundType":"${refundType}","refundReason":"${refundReason}","applyAmount":"${applyAmount}"}},{"type":"respond","label":"返回申请结果","template":"refund_success"}],"confirmPolicy":"required","handoffPolicy":{"onFailure":"offer_ticket","maxRetries":3}}', '调整退款类型枚举与失败话术。', '2026-11-22 15:08:00', 1, '2026-11-22 15:08:00');
INSERT OR IGNORE INTO cs_flow_version (id, flow_id, version_no, definition_json, change_note, published_at, published_by, created_at) VALUES (1003, 1, 3, '{"flowCode":"refund_request","flowName":"退款申请","intents":["refund_request"],"slots":[{"code":"orderNo","type":"string","required":true,"prompt":"请提供需要退款的订单号，例如 ORD202601010001。","validator":"order_no","sources":["text","business_object","context"]},{"code":"orderItemId","type":"integer","required":true,"prompt":"这笔订单包含多门课程，请选择需要退款的课程。","validator":"order_item_owned","sources":["api","choice"]},{"code":"refundType","type":"enum","required":true,"prompt":"请选择退款原因类型。","validator":"refund_type","sources":["text","choice"]},{"code":"refundReason","type":"string","required":true,"prompt":"请简单说明退款原因（2–200 字）。","validator":"text_2_200","sources":["text"]},{"code":"applyAmount","type":"decimal","required":true,"prompt":"本次可退金额为 ¥3,999.00，是否全额退款？","validator":"lte_refundable","sources":["text","default"]}],"steps":[{"type":"collect","label":"收集订单号","slot":"orderNo"},{"type":"api","label":"查询订单与明细","binding":"order.lookup","input":{"orderNo":"${orderNo}"}},{"type":"collect","label":"选择退款明细","slot":"orderItemId"},{"type":"api","label":"核对退款资格","binding":"refund.eligibility","input":{"orderItemId":"${orderItemId}"}},{"type":"collect","label":"收集退款类型","slot":"refundType"},{"type":"collect","label":"收集退款原因","slot":"refundReason"},{"type":"collect","label":"确认退款金额","slot":"applyAmount"},{"type":"confirm","label":"展示确认摘要","summary":"refund_summary"},{"type":"api","label":"创建退款申请","binding":"refund.create","write":true,"input":{"orderItemId":"${orderItemId}","refundType":"${refundType}","refundReason":"${refundReason}","applyAmount":"${applyAmount}"}},{"type":"respond","label":"返回申请结果","template":"refund_success"}],"confirmPolicy":"required","handoffPolicy":{"onFailure":"offer_ticket","maxRetries":3}}', '增加退款资格校验与可退金额说明。', '2026-11-29 10:20:00', 1, '2026-11-29 10:20:00');
INSERT OR IGNORE INTO cs_flow_version (id, flow_id, version_no, definition_json, change_note, published_at, published_by, created_at) VALUES (1004, 1, 4, '{"flowCode":"refund_request","flowName":"退款申请","intents":["refund_request"],"slots":[{"code":"orderNo","type":"string","required":true,"prompt":"请提供需要退款的订单号，例如 ORD202601010001。","validator":"order_no","sources":["text","business_object","context"]},{"code":"orderItemId","type":"integer","required":true,"prompt":"这笔订单包含多门课程，请选择需要退款的课程。","validator":"order_item_owned","sources":["api","choice"]},{"code":"refundType","type":"enum","required":true,"prompt":"请选择退款原因类型。","validator":"refund_type","sources":["text","choice"]},{"code":"refundReason","type":"string","required":true,"prompt":"请简单说明退款原因（2–200 字）。","validator":"text_2_200","sources":["text"]},{"code":"applyAmount","type":"decimal","required":true,"prompt":"本次可退金额为 ¥3,999.00，是否全额退款？","validator":"lte_refundable","sources":["text","default"]}],"steps":[{"type":"collect","label":"收集订单号","slot":"orderNo"},{"type":"api","label":"查询订单与明细","binding":"order.lookup","input":{"orderNo":"${orderNo}"}},{"type":"collect","label":"选择退款明细","slot":"orderItemId"},{"type":"api","label":"核对退款资格","binding":"refund.eligibility","input":{"orderItemId":"${orderItemId}"}},{"type":"collect","label":"收集退款类型","slot":"refundType"},{"type":"collect","label":"收集退款原因","slot":"refundReason"},{"type":"collect","label":"确认退款金额","slot":"applyAmount"},{"type":"confirm","label":"展示确认摘要","summary":"refund_summary"},{"type":"api","label":"创建退款申请","binding":"refund.create","write":true,"input":{"orderItemId":"${orderItemId}","refundType":"${refundType}","refundReason":"${refundReason}","applyAmount":"${applyAmount}"}},{"type":"respond","label":"返回申请结果","template":"refund_success"}],"confirmPolicy":"required","handoffPolicy":{"onFailure":"offer_ticket","maxRetries":3}}', '写操作增加确认摘要与幂等键；补充无订单转人工策略。', '2026-12-06 16:10:00', 1, '2026-12-06 16:10:00');
INSERT OR IGNORE INTO cs_flow_version (id, flow_id, version_no, definition_json, change_note, published_at, published_by, created_at) VALUES (2001, 2, 1, '{"flowCode":"order_query","flowName":"订单查询","intents":["order_query"],"slots":[{"code":"orderNo","type":"string","required":true,"prompt":"请提供订单号，例如 ORD202601010001。","validator":"order_no","sources":["text","business_object","context"]}],"steps":[{"type":"collect","label":"收集订单号","slot":"orderNo"},{"type":"api","label":"查询订单","binding":"order.lookup","input":{"orderNo":"${orderNo}"}},{"type":"respond","label":"返回订单摘要","template":"order_query_result"}],"confirmPolicy":"none","handoffPolicy":{"onFailure":"offer_ticket","maxRetries":3}}', '首次发布订单查询流程。', '2026-11-12 09:00:00', 2, '2026-11-12 09:00:00');
INSERT OR IGNORE INTO cs_flow_version (id, flow_id, version_no, definition_json, change_note, published_at, published_by, created_at) VALUES (2002, 2, 2, '{"flowCode":"order_query","flowName":"订单查询","intents":["order_query"],"slots":[{"code":"orderNo","type":"string","required":true,"prompt":"请提供订单号，例如 ORD202601010001。","validator":"order_no","sources":["text","business_object","context"]}],"steps":[{"type":"collect","label":"收集订单号","slot":"orderNo"},{"type":"api","label":"查询订单","binding":"order.lookup","input":{"orderNo":"${orderNo}"}},{"type":"respond","label":"返回订单摘要","template":"order_query_result"}],"confirmPolicy":"none","handoffPolicy":{"onFailure":"offer_ticket","maxRetries":3}}', '支持订单号精确查询与多渠道候选消歧。', '2026-12-03 10:28:00', 2, '2026-12-03 10:28:00');
INSERT OR IGNORE INTO cs_flow_version (id, flow_id, version_no, definition_json, change_note, published_at, published_by, created_at) VALUES (3001, 3, 1, '{"flowCode":"learning_progress","flowName":"学习进度查询","intents":["learning_progress"],"slots":[{"code":"cohortKeyword","type":"string","required":false,"prompt":"你想查看哪个班次的学习进度？","validator":"text_100","sources":["text"]},{"code":"cohortId","type":"integer","required":true,"prompt":"请选择要查看的班次。","validator":"cohort_owned","sources":["choice","api"]}],"steps":[{"type":"collect","label":"收集班次关键词","slot":"cohortKeyword"},{"type":"api","label":"匹配我的班次","binding":"cohort.resolve","input":{"keyword":"${cohortKeyword}"}},{"type":"collect","label":"选择班次","slot":"cohortId"},{"type":"api","label":"查询学习进度","binding":"cohort.progress","input":{"cohortId":"${cohortId}"}},{"type":"respond","label":"返回进度摘要","template":"learning_progress_result"}],"confirmPolicy":"none","handoffPolicy":{"onFailure":"offer_ticket","maxRetries":3}}', '首次发布学习进度查询流程。', '2026-11-10 09:00:00', 2, '2026-11-10 09:00:00');
INSERT OR IGNORE INTO cs_flow_version (id, flow_id, version_no, definition_json, change_note, published_at, published_by, created_at) VALUES (3002, 3, 2, '{"flowCode":"learning_progress","flowName":"学习进度查询","intents":["learning_progress"],"slots":[{"code":"cohortKeyword","type":"string","required":false,"prompt":"你想查看哪个班次的学习进度？","validator":"text_100","sources":["text"]},{"code":"cohortId","type":"integer","required":true,"prompt":"请选择要查看的班次。","validator":"cohort_owned","sources":["choice","api"]}],"steps":[{"type":"collect","label":"收集班次关键词","slot":"cohortKeyword"},{"type":"api","label":"匹配我的班次","binding":"cohort.resolve","input":{"keyword":"${cohortKeyword}"}},{"type":"collect","label":"选择班次","slot":"cohortId"},{"type":"api","label":"查询学习进度","binding":"cohort.progress","input":{"cohortId":"${cohortId}"}},{"type":"respond","label":"返回进度摘要","template":"learning_progress_result"}],"confirmPolicy":"none","handoffPolicy":{"onFailure":"offer_ticket","maxRetries":3}}', '增加班次关键词匹配。', '2026-11-25 14:00:00', 2, '2026-11-25 14:00:00');
INSERT OR IGNORE INTO cs_flow_version (id, flow_id, version_no, definition_json, change_note, published_at, published_by, created_at) VALUES (3003, 3, 3, '{"flowCode":"learning_progress","flowName":"学习进度查询","intents":["learning_progress"],"slots":[{"code":"cohortKeyword","type":"string","required":false,"prompt":"你想查看哪个班次的学习进度？","validator":"text_100","sources":["text"]},{"code":"cohortId","type":"integer","required":true,"prompt":"请选择要查看的班次。","validator":"cohort_owned","sources":["choice","api"]}],"steps":[{"type":"collect","label":"收集班次关键词","slot":"cohortKeyword"},{"type":"api","label":"匹配我的班次","binding":"cohort.resolve","input":{"keyword":"${cohortKeyword}"}},{"type":"collect","label":"选择班次","slot":"cohortId"},{"type":"api","label":"查询学习进度","binding":"cohort.progress","input":{"cohortId":"${cohortId}"}},{"type":"respond","label":"返回进度摘要","template":"learning_progress_result"}],"confirmPolicy":"none","handoffPolicy":{"onFailure":"offer_ticket","maxRetries":3}}', '补充已取消/退费关系的进度说明。', '2026-12-02 15:44:00', 2, '2026-12-02 15:44:00');
INSERT OR IGNORE INTO cs_flow_version (id, flow_id, version_no, definition_json, change_note, published_at, published_by, created_at) VALUES (4001, 4, 1, '{"flowCode":"course_consult","flowName":"课程咨询","intents":["course_consult"],"slots":[{"code":"keyword","type":"string","required":false,"prompt":"你想了解哪门课程？","validator":"text_100","sources":["text"]},{"code":"categoryId","type":"integer","required":false,"prompt":"想按哪个分类找课程？","validator":"category","sources":["choice"]},{"code":"learningGoalCode","type":"string","required":false,"prompt":"你的学习目标是什么？","validator":"goal","sources":["choice"]},{"code":"deliveryModeCode","type":"string","required":false,"prompt":"偏好哪种授课方式？","validator":"delivery","sources":["choice"]}],"steps":[{"type":"collect","label":"提取课程条件","slot":"keyword"},{"type":"api","label":"检索在售课程","binding":"series.search","input":{"keyword":"${keyword}","categoryId":"${categoryId}"}},{"type":"collect","label":"选择课程","slot":"cohortId"},{"type":"api","label":"查询课程班次","binding":"series.cohorts","input":{"seriesId":"${seriesId}"}},{"type":"api","label":"查询班次详情","binding":"cohort.detail","input":{"cohortId":"${cohortId}"}},{"type":"respond","label":"返回课程介绍","template":"course_consult_result"}],"confirmPolicy":"none","handoffPolicy":{"onFailure":"offer_ticket","maxRetries":3}}', '首次发布课程咨询流程。', '2026-11-08 09:00:00', 1, '2026-11-08 09:00:00');
INSERT OR IGNORE INTO cs_flow_version (id, flow_id, version_no, definition_json, change_note, published_at, published_by, created_at) VALUES (4002, 4, 2, '{"flowCode":"course_consult","flowName":"课程咨询","intents":["course_consult"],"slots":[{"code":"keyword","type":"string","required":false,"prompt":"你想了解哪门课程？","validator":"text_100","sources":["text"]},{"code":"categoryId","type":"integer","required":false,"prompt":"想按哪个分类找课程？","validator":"category","sources":["choice"]},{"code":"learningGoalCode","type":"string","required":false,"prompt":"你的学习目标是什么？","validator":"goal","sources":["choice"]},{"code":"deliveryModeCode","type":"string","required":false,"prompt":"偏好哪种授课方式？","validator":"delivery","sources":["choice"]}],"steps":[{"type":"collect","label":"提取课程条件","slot":"keyword"},{"type":"api","label":"检索在售课程","binding":"series.search","input":{"keyword":"${keyword}","categoryId":"${categoryId}"}},{"type":"collect","label":"选择课程","slot":"cohortId"},{"type":"api","label":"查询课程班次","binding":"series.cohorts","input":{"seriesId":"${seriesId}"}},{"type":"api","label":"查询班次详情","binding":"cohort.detail","input":{"cohortId":"${cohortId}"}},{"type":"respond","label":"返回课程介绍","template":"course_consult_result"}],"confirmPolicy":"none","handoffPolicy":{"onFailure":"offer_ticket","maxRetries":3}}', '增加分类与授课方式筛选。', '2026-11-16 10:00:00', 1, '2026-11-16 10:00:00');
INSERT OR IGNORE INTO cs_flow_version (id, flow_id, version_no, definition_json, change_note, published_at, published_by, created_at) VALUES (4003, 4, 3, '{"flowCode":"course_consult","flowName":"课程咨询","intents":["course_consult"],"slots":[{"code":"keyword","type":"string","required":false,"prompt":"你想了解哪门课程？","validator":"text_100","sources":["text"]},{"code":"categoryId","type":"integer","required":false,"prompt":"想按哪个分类找课程？","validator":"category","sources":["choice"]},{"code":"learningGoalCode","type":"string","required":false,"prompt":"你的学习目标是什么？","validator":"goal","sources":["choice"]},{"code":"deliveryModeCode","type":"string","required":false,"prompt":"偏好哪种授课方式？","validator":"delivery","sources":["choice"]}],"steps":[{"type":"collect","label":"提取课程条件","slot":"keyword"},{"type":"api","label":"检索在售课程","binding":"series.search","input":{"keyword":"${keyword}","categoryId":"${categoryId}"}},{"type":"collect","label":"选择课程","slot":"cohortId"},{"type":"api","label":"查询课程班次","binding":"series.cohorts","input":{"seriesId":"${seriesId}"}},{"type":"api","label":"查询班次详情","binding":"cohort.detail","input":{"cohortId":"${cohortId}"}},{"type":"respond","label":"返回课程介绍","template":"course_consult_result"}],"confirmPolicy":"none","handoffPolicy":{"onFailure":"offer_ticket","maxRetries":3}}', '价格改为选择课程后查询班次返回。', '2026-11-22 11:00:00', 1, '2026-11-22 11:00:00');
INSERT OR IGNORE INTO cs_flow_version (id, flow_id, version_no, definition_json, change_note, published_at, published_by, created_at) VALUES (4004, 4, 4, '{"flowCode":"course_consult","flowName":"课程咨询","intents":["course_consult"],"slots":[{"code":"keyword","type":"string","required":false,"prompt":"你想了解哪门课程？","validator":"text_100","sources":["text"]},{"code":"categoryId","type":"integer","required":false,"prompt":"想按哪个分类找课程？","validator":"category","sources":["choice"]},{"code":"learningGoalCode","type":"string","required":false,"prompt":"你的学习目标是什么？","validator":"goal","sources":["choice"]},{"code":"deliveryModeCode","type":"string","required":false,"prompt":"偏好哪种授课方式？","validator":"delivery","sources":["choice"]}],"steps":[{"type":"collect","label":"提取课程条件","slot":"keyword"},{"type":"api","label":"检索在售课程","binding":"series.search","input":{"keyword":"${keyword}","categoryId":"${categoryId}"}},{"type":"collect","label":"选择课程","slot":"cohortId"},{"type":"api","label":"查询课程班次","binding":"series.cohorts","input":{"seriesId":"${seriesId}"}},{"type":"api","label":"查询班次详情","binding":"cohort.detail","input":{"cohortId":"${cohortId}"}},{"type":"respond","label":"返回课程介绍","template":"course_consult_result"}],"confirmPolicy":"none","handoffPolicy":{"onFailure":"offer_ticket","maxRetries":3}}', '补充剩余名额与开班时间。', '2026-11-26 16:00:00', 1, '2026-11-26 16:00:00');
INSERT OR IGNORE INTO cs_flow_version (id, flow_id, version_no, definition_json, change_note, published_at, published_by, created_at) VALUES (4005, 4, 5, '{"flowCode":"course_consult","flowName":"课程咨询","intents":["course_consult"],"slots":[{"code":"keyword","type":"string","required":false,"prompt":"你想了解哪门课程？","validator":"text_100","sources":["text"]},{"code":"categoryId","type":"integer","required":false,"prompt":"想按哪个分类找课程？","validator":"category","sources":["choice"]},{"code":"learningGoalCode","type":"string","required":false,"prompt":"你的学习目标是什么？","validator":"goal","sources":["choice"]},{"code":"deliveryModeCode","type":"string","required":false,"prompt":"偏好哪种授课方式？","validator":"delivery","sources":["choice"]}],"steps":[{"type":"collect","label":"提取课程条件","slot":"keyword"},{"type":"api","label":"检索在售课程","binding":"series.search","input":{"keyword":"${keyword}","categoryId":"${categoryId}"}},{"type":"collect","label":"选择课程","slot":"cohortId"},{"type":"api","label":"查询课程班次","binding":"series.cohorts","input":{"seriesId":"${seriesId}"}},{"type":"api","label":"查询班次详情","binding":"cohort.detail","input":{"cohortId":"${cohortId}"}},{"type":"respond","label":"返回课程介绍","template":"course_consult_result"}],"confirmPolicy":"none","handoffPolicy":{"onFailure":"offer_ticket","maxRetries":3}}', '课程详情步骤拆分，避免列表页报价。', '2026-11-30 17:12:00', 1, '2026-11-30 17:12:00');
INSERT OR IGNORE INTO cs_flow_version (id, flow_id, version_no, definition_json, change_note, published_at, published_by, created_at) VALUES (5001, 5, 1, '{"flowCode":"ticket_create","flowName":"工单提交","intents":["ticket_create"],"slots":[{"code":"ticketType","type":"enum","required":true,"prompt":"请选择工单类型：售后咨询、投诉反馈或退费申请。","validator":"ticket_type","sources":["text","choice"]},{"code":"orderNo","type":"string","required":true,"prompt":"请提供相关订单号。","validator":"order_no","sources":["text","business_object"]},{"code":"orderItemId","type":"integer","required":true,"prompt":"请选择需要关联的课程。","validator":"order_item_owned","sources":["choice","api"]},{"code":"ticketContent","type":"string","required":true,"prompt":"请描述遇到的问题（5–1000 字）。","validator":"text_5_1000","sources":["text"]},{"code":"priorityLevel","type":"enum","required":false,"prompt":"是否紧急？","validator":"priority","sources":["text","default"]}],"steps":[{"type":"collect","label":"收集工单类型","slot":"ticketType"},{"type":"collect","label":"收集订单号","slot":"orderNo"},{"type":"api","label":"查询订单明细","binding":"order.lookup","input":{"orderNo":"${orderNo}"}},{"type":"collect","label":"选择关联明细","slot":"orderItemId"},{"type":"collect","label":"收集问题描述","slot":"ticketContent"},{"type":"confirm","label":"展示确认摘要","summary":"ticket_summary"},{"type":"api","label":"创建工单","binding":"ticket.create","write":true,"input":{"ticketType":"${ticketType}","orderItemId":"${orderItemId}","ticketContent":"${ticketContent}"}},{"type":"respond","label":"返回工单结果","template":"ticket_success"}],"confirmPolicy":"required","handoffPolicy":{"onFailure":"offer_ticket","maxRetries":3}}', '首次发布工单提交流程。', '2026-11-18 09:00:00', 1, '2026-11-18 09:00:00');
INSERT OR IGNORE INTO cs_flow_version (id, flow_id, version_no, definition_json, change_note, published_at, published_by, created_at) VALUES (5002, 5, 2, '{"flowCode":"ticket_create","flowName":"工单提交","intents":["ticket_create"],"slots":[{"code":"ticketType","type":"enum","required":true,"prompt":"请选择工单类型：售后咨询、投诉反馈或退费申请。","validator":"ticket_type","sources":["text","choice"]},{"code":"orderNo","type":"string","required":true,"prompt":"请提供相关订单号。","validator":"order_no","sources":["text","business_object"]},{"code":"orderItemId","type":"integer","required":true,"prompt":"请选择需要关联的课程。","validator":"order_item_owned","sources":["choice","api"]},{"code":"ticketContent","type":"string","required":true,"prompt":"请描述遇到的问题（5–1000 字）。","validator":"text_5_1000","sources":["text"]},{"code":"priorityLevel","type":"enum","required":false,"prompt":"是否紧急？","validator":"priority","sources":["text","default"]}],"steps":[{"type":"collect","label":"收集工单类型","slot":"ticketType"},{"type":"collect","label":"收集订单号","slot":"orderNo"},{"type":"api","label":"查询订单明细","binding":"order.lookup","input":{"orderNo":"${orderNo}"}},{"type":"collect","label":"选择关联明细","slot":"orderItemId"},{"type":"collect","label":"收集问题描述","slot":"ticketContent"},{"type":"confirm","label":"展示确认摘要","summary":"ticket_summary"},{"type":"api","label":"创建工单","binding":"ticket.create","write":true,"input":{"ticketType":"${ticketType}","orderItemId":"${orderItemId}","ticketContent":"${ticketContent}"}},{"type":"respond","label":"返回工单结果","template":"ticket_success"}],"confirmPolicy":"required","handoffPolicy":{"onFailure":"offer_ticket","maxRetries":3}}', '退款工单强制关联退款申请；补充优先级策略。', '2026-11-29 11:36:00', 1, '2026-11-29 11:36:00');

-- 知识库分类（MVP 仅平台范围）
INSERT OR IGNORE INTO cs_kb_category (id, parent_id, category_code, category_name, scope, institution_id, sort_no, yn, created_at, updated_at) VALUES (11, NULL, 'platform_rules', '平台规则', 'platform', 0, 10, 1, '2026-10-01 09:00:00', '2026-10-01 09:00:00');
INSERT OR IGNORE INTO cs_kb_category (id, parent_id, category_code, category_name, scope, institution_id, sort_no, yn, created_at, updated_at) VALUES (12, NULL, 'refund', '退款与售后', 'platform', 0, 20, 1, '2026-10-01 09:00:00', '2026-10-01 09:00:00');
INSERT OR IGNORE INTO cs_kb_category (id, parent_id, category_code, category_name, scope, institution_id, sort_no, yn, created_at, updated_at) VALUES (13, NULL, 'courses', '课程与班次', 'platform', 0, 30, 1, '2026-10-01 09:00:00', '2026-10-01 09:00:00');
INSERT OR IGNORE INTO cs_kb_category (id, parent_id, category_code, category_name, scope, institution_id, sort_no, yn, created_at, updated_at) VALUES (14, NULL, 'platform_use', '学习平台', 'platform', 0, 40, 1, '2026-10-01 09:00:00', '2026-10-01 09:00:00');
INSERT OR IGNORE INTO cs_kb_category (id, parent_id, category_code, category_name, scope, institution_id, sort_no, yn, created_at, updated_at) VALUES (15, NULL, 'account', '账户与支付', 'platform', 0, 50, 1, '2026-10-01 09:00:00', '2026-10-01 09:00:00');
INSERT OR IGNORE INTO cs_kb_category (id, parent_id, category_code, category_name, scope, institution_id, sort_no, yn, created_at, updated_at) VALUES (121, 12, 'refund_flow', '退款流程', 'platform', 0, 1, 1, '2026-10-01 09:00:00', '2026-10-01 09:00:00');
INSERT OR IGNORE INTO cs_kb_category (id, parent_id, category_code, category_name, scope, institution_id, sort_no, yn, created_at, updated_at) VALUES (122, 12, 'tickets', '工单与投诉', 'platform', 0, 2, 1, '2026-10-01 09:00:00', '2026-10-01 09:00:00');
INSERT OR IGNORE INTO cs_kb_category (id, parent_id, category_code, category_name, scope, institution_id, sort_no, yn, created_at, updated_at) VALUES (131, 13, 'enrollment', '报名与换班', 'platform', 0, 1, 1, '2026-10-01 09:00:00', '2026-10-01 09:00:00');
INSERT OR IGNORE INTO cs_kb_category (id, parent_id, category_code, category_name, scope, institution_id, sort_no, yn, created_at, updated_at) VALUES (132, 13, 'delivery', '上课方式', 'platform', 0, 2, 1, '2026-10-01 09:00:00', '2026-10-01 09:00:00');

-- 知识库文章（content_md 为编辑草稿；线上检索读取 current_version_id）
INSERT OR IGNORE INTO cs_kb_article (id, category_id, scope, institution_id, title, summary, content_md, tags_json, edit_status, current_version_id, effective_from, effective_to, index_status, submitted_at, submitted_by, last_published_at, created_by, updated_by, yn, created_at, updated_at) VALUES (301, 121, 'platform', 0, '退款申请的受理范围与到账时效', '已支付未开课可全额退；已开课按课时核算；审批后 1–3 个工作日反馈。', '# 退款申请的受理范围与到账时效

> 原型示例内容。正式政策条款由运营提供并经平台审批后发布。

## 受理范围

- 已支付、尚未开课的订单，可申请全额退款。
- 已开课订单按已消耗课时比例核算可退金额。
- 同一订单明细存在处理中的退款申请时，不能重复提交。
- 组合订单按订单明细逐一核算，不按整单金额简单拆分。

## 退款类型

| 类型 | 说明 | 需补充材料 |
| --- | --- | --- |
| 时间冲突 | 开班时间与学员安排冲突 | 无需材料 |
| 课程不符合预期 | 课程内容与页面描述不一致 | 问题描述 |
| 个人原因 | 学习计划调整 | 无需材料 |
| 重复购买 | 同一课程重复下单 | 订单号 |

## 到账时效

退款申请提交后，机构在 1–3 个工作日内完成审批。审批通过后，款项按原支付渠道退回：

- 微信 / 支付宝：1–3 个工作日到账；
- 银行卡：3–7 个工作日到账，具体以银行处理时间为准；
- 平台余额：即时到账。

## 如何申请

1. 在对话中说明要退款的订单号；
2. 选择需要退款的课程或班次；
3. 确认退款类型、原因与申请金额；
4. 提交后可在「我的订单」或「退款进度」中查看状态。

> 客服助手只负责提交申请与查询状态，不参与审批，也不承诺最终退款结果。', '["退款","到账","政策"]', 'published', 1303, '2026-12-01', NULL, 'indexed', '2026-12-06 17:22:00', 2, '2026-12-06 17:24:00', 1, 1, 1, '2026-11-15 09:36:00', '2026-12-06 17:24:00');
INSERT OR IGNORE INTO cs_kb_article (id, category_id, scope, institution_id, title, summary, content_md, tags_json, edit_status, current_version_id, effective_from, effective_to, index_status, submitted_at, submitted_by, last_published_at, created_by, updated_by, yn, created_at, updated_at) VALUES (302, 131, 'platform', 0, '开课前如何调整班次', '开课前 7 天可申请换到同课程其他在售班次，需确认名额与差价。', '# 开课前如何调整班次

> 示例内容，正式规则以运营发布版本为准。

## 可调整时间

开课前 7 天可申请调整到同课程的其他在售班次；开课前 3 天内需联系人工客服处理。

## 操作步骤

1. 在对话中提供原订单号；
2. 选择目标班次；
3. 确认差价与名额；
4. 提交换班申请，等待机构确认。

## 注意事项

- 目标班次必须有剩余名额；
- 价格差异按目标班次结算；
- 已开课班次不支持直接换班，需按退款后重新报名处理。', '["换班","开班"]', 'published', 1305, '2026-11-20', NULL, 'indexed', NULL, NULL, '2026-12-05 11:08:00', 2, 2, 1, '2026-11-20 10:00:00', '2026-12-05 11:08:00');
INSERT OR IGNORE INTO cs_kb_article (id, category_id, scope, institution_id, title, summary, content_md, tags_json, edit_status, current_version_id, effective_from, effective_to, index_status, submitted_at, submitted_by, last_published_at, created_by, updated_by, yn, created_at, updated_at) VALUES (303, 14, 'platform', 0, '直播回放的观看方式与有效期', '回放课后 2 小时生成，可在线观看；有效期与课程一致，结束后保留 180 天。', '# 直播回放的观看方式与有效期

直播课在课后 2 小时内生成回放，可在「学习中心 — 我的班次」中观看。

## 有效期

回放有效期与课程有效期一致；班次结束后仍可观看 180 天。

## 观看建议

- 使用最新版 Chrome 或 Edge 浏览器；
- 网络不稳定时会自动降低清晰度；
- 回放目前支持在线观看，暂不提供下载。', '["回放","直播"]', 'published', 1306, '2026-11-01', NULL, 'indexed', NULL, NULL, '2026-12-04 16:42:00', 3, 3, 1, '2026-11-01 10:00:00', '2026-12-04 16:42:00');
INSERT OR IGNORE INTO cs_kb_article (id, category_id, scope, institution_id, title, summary, content_md, tags_json, edit_status, current_version_id, effective_from, effective_to, index_status, submitted_at, submitted_by, last_published_at, created_by, updated_by, yn, created_at, updated_at) VALUES (304, 15, 'platform', 0, '发票申请与抬头变更', '支付完成可申请电子普票；开出前可修改抬头与税号，专票需人工提交资料。', '# 发票申请与抬头变更

## 申请方式

订单支付完成后，可在「我的订单 — 订单详情」中申请电子普通发票。

## 抬头变更

发票开出前可以修改抬头和税号；已开出的发票需要联系人工客服处理。

## 专票

增值税专用发票需要提供完整开票资料，请联系人工客服提交。', '["发票","支付"]', 'published', 1308, '2026-11-15', NULL, 'indexed', NULL, NULL, '2026-12-04 10:12:00', 2, 2, 1, '2026-11-15 10:00:00', '2026-12-04 10:12:00');
INSERT OR IGNORE INTO cs_kb_article (id, category_id, scope, institution_id, title, summary, content_md, tags_json, edit_status, current_version_id, effective_from, effective_to, index_status, submitted_at, submitted_by, last_published_at, created_by, updated_by, yn, created_at, updated_at) VALUES (305, 11, 'platform', 0, '未成年人报名与监护人确认', '未成年人报名需要监护人确认报名须知；退款由监护人发起。', '# 未成年人报名与监护人确认

未成年人报名需要监护人阅读并确认《未成年人报名须知》。

## 报名流程

1. 选择课程与班次；
2. 填写学员信息；
3. 监护人确认报名须知；
4. 完成支付。

## 退款

涉及未成年人退款时，由监护人发起申请。', '["未成年人","报名"]', 'draft', NULL, NULL, NULL, 'pending', NULL, NULL, NULL, 2, 2, 1, '2026-12-06 14:00:00', '2026-12-06 15:47:00');
INSERT OR IGNORE INTO cs_kb_article (id, category_id, scope, institution_id, title, summary, content_md, tags_json, edit_status, current_version_id, effective_from, effective_to, index_status, submitted_at, submitted_by, last_published_at, created_by, updated_by, yn, created_at, updated_at) VALUES (306, 15, 'platform', 0, '账号合并与手机号变更', '账号合并与手机号变更需要身份验证；本文已下架。', '# 账号合并与手机号变更

账号合并需要验证原账号与新账号的归属关系。手机号变更需要通过原手机号或人工客服验证身份。

> 本文已下架，保留历史版本用于审计。', '["账号"]', 'offline', 1309, '2026-10-01', '2026-12-31', 'indexed', NULL, NULL, '2026-11-26 09:20:00', 3, 3, 1, '2026-10-01 09:00:00', '2026-11-26 09:20:00');
INSERT OR IGNORE INTO cs_kb_article (id, category_id, scope, institution_id, title, summary, content_md, tags_json, edit_status, current_version_id, effective_from, effective_to, index_status, submitted_at, submitted_by, last_published_at, created_by, updated_by, yn, created_at, updated_at) VALUES (307, 131, 'platform', 0, '课程转让规则（草稿）', '课程转让需三方确认，规则仍在评审中。', '# 课程转让规则（草稿）

课程转让需要原学员、受让学员与机构三方确认。当前规则仍在评审中，请勿对外发布。

## 待确认事项

- 是否允许跨班次转让；
- 转让后剩余课时如何计算；
- 机构是否收取手续费。', '["转让"]', 'draft', NULL, NULL, NULL, 'pending', '2026-12-06 16:03:00', 2, NULL, 2, 2, 1, '2026-12-06 15:30:00', '2026-12-06 16:03:00');
INSERT OR IGNORE INTO cs_kb_article (id, category_id, scope, institution_id, title, summary, content_md, tags_json, edit_status, current_version_id, effective_from, effective_to, index_status, submitted_at, submitted_by, last_published_at, created_by, updated_by, yn, created_at, updated_at) VALUES (308, 122, 'platform', 0, '服务工单的处理时效与进度查询', '工单 1 个工作日内首次响应；退款类工单需关联退款申请。', '# 服务工单的处理时效与进度查询

工单创建后，客服团队将在 1 个工作日内首次响应。

## 工单类型

- 售后咨询：课程、回放、设备等问题；
- 投诉反馈：服务态度、课程质量等问题；
- 退费申请：需要关联退款申请。

## 进度查询

可在「我的工单」中查看状态和跟进记录。工单关闭后可提交满意度评价。', '["工单","售后"]', 'published', 1310, '2026-12-01', NULL, 'error', NULL, NULL, '2026-12-06 14:31:00', 1, 1, 1, '2026-12-01 09:00:00', '2026-12-06 14:31:00');
INSERT OR IGNORE INTO cs_kb_article (id, category_id, scope, institution_id, title, summary, content_md, tags_json, edit_status, current_version_id, effective_from, effective_to, index_status, submitted_at, submitted_by, last_published_at, created_by, updated_by, yn, created_at, updated_at) VALUES (309, 14, 'platform', 0, '直播间设备与网络要求', '推荐最新版浏览器与 5 Mbps 以上网络；无法进入时先刷新并检查网络。', '# 直播间设备与网络要求

## 推荐配置

- 浏览器：最新版 Chrome、Edge 或 Safari；
- 网络：下行 5 Mbps 以上；
- 设备：耳机、麦克风（互动课需要）。

## 常见问题

如无法进入直播间，请先刷新页面并检查网络，再联系售后工单。', '["直播","设备"]', 'published', 1311, '2026-11-01', NULL, 'indexed', NULL, NULL, '2026-11-29 18:55:00', 3, 3, 1, '2026-11-01 10:00:00', '2026-11-29 18:55:00');
INSERT OR IGNORE INTO cs_kb_article (id, category_id, scope, institution_id, title, summary, content_md, tags_json, edit_status, current_version_id, effective_from, effective_to, index_status, submitted_at, submitted_by, last_published_at, created_by, updated_by, yn, created_at, updated_at) VALUES (310, 15, 'platform', 0, '优惠券使用与退单返还规则', '优惠券有门槛与有效期；全额退款且券未过期时退回，部分退款按活动规则处理。', '# 优惠券使用与退单返还规则

优惠券在有效期内可用于符合条件的课程订单。退款时，优惠券是否返还需根据券类型和退款规则判断。

## 使用限制

- 每张券有使用门槛与有效期；
- 部分课程不参与优惠；
- 一单通常只能使用一张券。

## 退单返还

全额退款且券仍在有效期内的，券退回账户；部分退款或券已过期的，按活动规则处理。', '["优惠券","退款"]', 'published', 1314, '2026-11-28', NULL, 'indexed', NULL, NULL, '2026-11-28 13:10:00', 1, 1, 1, '2026-11-28 09:00:00', '2026-11-28 13:10:00');

-- 知识库文章版本快照
INSERT OR IGNORE INTO cs_kb_article_version (id, article_id, version_no, title, summary, content_md, tags_json, change_note, created_by, created_at) VALUES (1301, 301, 1, '退款申请的受理范围与到账时效', '退款受理范围与到账时效。', '# 退款申请的受理范围与到账时效

> 原型示例内容。正式政策条款由运营提供并经平台审批后发布。

## 受理范围

- 已支付、尚未开课的订单，可申请全额退款。
- 已开课订单按已消耗课时比例核算可退金额。
- 同一订单明细存在处理中的退款申请时，不能重复提交。
- 组合订单按订单明细逐一核算，不按整单金额简单拆分。

## 退款类型

| 类型 | 说明 | 需补充材料 |
| --- | --- | --- |
| 时间冲突 | 开班时间与学员安排冲突 | 无需材料 |
| 课程不符合预期 | 课程内容与页面描述不一致 | 问题描述 |
| 个人原因 | 学习计划调整 | 无需材料 |
| 重复购买 | 同一课程重复下单 | 订单号 |

## 到账时效

退款申请提交后，机构在 1–3 个工作日内完成审批。审批通过后，款项按原支付渠道退回：

- 微信 / 支付宝：1–3 个工作日到账；
- 银行卡：3–7 个工作日到账，具体以银行处理时间为准；
- 平台余额：即时到账。

## 如何申请

1. 在对话中说明要退款的订单号；
2. 选择需要退款的课程或班次；
3. 确认退款类型、原因与申请金额；
4. 提交后可在「我的订单」或「退款进度」中查看状态。

> 客服助手只负责提交申请与查询状态，不参与审批，也不承诺最终退款结果。', '["退款","政策"]', '首次发布。', 1, '2026-11-15 09:36:00');
INSERT OR IGNORE INTO cs_kb_article_version (id, article_id, version_no, title, summary, content_md, tags_json, change_note, created_by, created_at) VALUES (1302, 301, 2, '退款申请的受理范围与到账时效', '补充退款类型与到账时效。', '# 退款申请的受理范围与到账时效

> 原型示例内容。正式政策条款由运营提供并经平台审批后发布。

## 受理范围

- 已支付、尚未开课的订单，可申请全额退款。
- 已开课订单按已消耗课时比例核算可退金额。
- 同一订单明细存在处理中的退款申请时，不能重复提交。
- 组合订单按订单明细逐一核算，不按整单金额简单拆分。

## 退款类型

| 类型 | 说明 | 需补充材料 |
| --- | --- | --- |
| 时间冲突 | 开班时间与学员安排冲突 | 无需材料 |
| 课程不符合预期 | 课程内容与页面描述不一致 | 问题描述 |
| 个人原因 | 学习计划调整 | 无需材料 |
| 重复购买 | 同一课程重复下单 | 订单号 |

## 到账时效

退款申请提交后，机构在 1–3 个工作日内完成审批。审批通过后，款项按原支付渠道退回：

- 微信 / 支付宝：1–3 个工作日到账；
- 银行卡：3–7 个工作日到账，具体以银行处理时间为准；
- 平台余额：即时到账。

## 如何申请

1. 在对话中说明要退款的订单号；
2. 选择需要退款的课程或班次；
3. 确认退款类型、原因与申请金额；
4. 提交后可在「我的订单」或「退款进度」中查看状态。

> 客服助手只负责提交申请与查询状态，不参与审批，也不承诺最终退款结果。', '["退款","政策"]', '新增退款类型表格；调整受理范围措辞。', 2, '2026-11-22 15:08:00');
INSERT OR IGNORE INTO cs_kb_article_version (id, article_id, version_no, title, summary, content_md, tags_json, change_note, created_by, created_at) VALUES (1303, 301, 3, '退款申请的受理范围与到账时效', '补充组合订单按明细核算与到账时效。', '# 退款申请的受理范围与到账时效

> 原型示例内容。正式政策条款由运营提供并经平台审批后发布。

## 受理范围

- 已支付、尚未开课的订单，可申请全额退款。
- 已开课订单按已消耗课时比例核算可退金额。
- 同一订单明细存在处理中的退款申请时，不能重复提交。
- 组合订单按订单明细逐一核算，不按整单金额简单拆分。

## 退款类型

| 类型 | 说明 | 需补充材料 |
| --- | --- | --- |
| 时间冲突 | 开班时间与学员安排冲突 | 无需材料 |
| 课程不符合预期 | 课程内容与页面描述不一致 | 问题描述 |
| 个人原因 | 学习计划调整 | 无需材料 |
| 重复购买 | 同一课程重复下单 | 订单号 |

## 到账时效

退款申请提交后，机构在 1–3 个工作日内完成审批。审批通过后，款项按原支付渠道退回：

- 微信 / 支付宝：1–3 个工作日到账；
- 银行卡：3–7 个工作日到账，具体以银行处理时间为准；
- 平台余额：即时到账。

## 如何申请

1. 在对话中说明要退款的订单号；
2. 选择需要退款的课程或班次；
3. 确认退款类型、原因与申请金额；
4. 提交后可在「我的订单」或「退款进度」中查看状态。

> 客服助手只负责提交申请与查询状态，不参与审批，也不承诺最终退款结果。', '["退款","到账","政策"]', '补充组合订单按明细核算的说明；更新到账时效表述。', 1, '2026-12-06 17:24:00');
INSERT OR IGNORE INTO cs_kb_article_version (id, article_id, version_no, title, summary, content_md, tags_json, change_note, created_by, created_at) VALUES (1304, 302, 1, '开课前如何调整班次', '开课前换班说明。', '# 开课前如何调整班次

> 示例内容，正式规则以运营发布版本为准。

## 可调整时间

开课前 7 天可申请调整到同课程的其他在售班次；开课前 3 天内需联系人工客服处理。

## 操作步骤

1. 在对话中提供原订单号；
2. 选择目标班次；
3. 确认差价与名额；
4. 提交换班申请，等待机构确认。

## 注意事项

- 目标班次必须有剩余名额；
- 价格差异按目标班次结算；
- 已开课班次不支持直接换班，需按退款后重新报名处理。', '["换班"]', '首次发布。', 2, '2026-11-20 10:00:00');
INSERT OR IGNORE INTO cs_kb_article_version (id, article_id, version_no, title, summary, content_md, tags_json, change_note, created_by, created_at) VALUES (1305, 302, 2, '开课前如何调整班次', '补充目标班次名额与差价说明。', '# 开课前如何调整班次

> 示例内容，正式规则以运营发布版本为准。

## 可调整时间

开课前 7 天可申请调整到同课程的其他在售班次；开课前 3 天内需联系人工客服处理。

## 操作步骤

1. 在对话中提供原订单号；
2. 选择目标班次；
3. 确认差价与名额；
4. 提交换班申请，等待机构确认。

## 注意事项

- 目标班次必须有剩余名额；
- 价格差异按目标班次结算；
- 已开课班次不支持直接换班，需按退款后重新报名处理。', '["换班","开班"]', '补充名额与差价说明。', 2, '2026-12-05 11:08:00');
INSERT OR IGNORE INTO cs_kb_article_version (id, article_id, version_no, title, summary, content_md, tags_json, change_note, created_by, created_at) VALUES (1306, 303, 1, '直播回放的观看方式与有效期', '回放观看方式与有效期。', '# 直播回放的观看方式与有效期

直播课在课后 2 小时内生成回放，可在「学习中心 — 我的班次」中观看。

## 有效期

回放有效期与课程有效期一致；班次结束后仍可观看 180 天。

## 观看建议

- 使用最新版 Chrome 或 Edge 浏览器；
- 网络不稳定时会自动降低清晰度；
- 回放目前支持在线观看，暂不提供下载。', '["回放","直播"]', '首次发布。', 3, '2026-12-04 16:42:00');
INSERT OR IGNORE INTO cs_kb_article_version (id, article_id, version_no, title, summary, content_md, tags_json, change_note, created_by, created_at) VALUES (1307, 304, 1, '发票申请与抬头变更', '发票申请说明。', '# 发票申请与抬头变更

## 申请方式

订单支付完成后，可在「我的订单 — 订单详情」中申请电子普通发票。

## 抬头变更

发票开出前可以修改抬头和税号；已开出的发票需要联系人工客服处理。

## 专票

增值税专用发票需要提供完整开票资料，请联系人工客服提交。', '["发票"]', '首次发布。', 2, '2026-11-15 10:00:00');
INSERT OR IGNORE INTO cs_kb_article_version (id, article_id, version_no, title, summary, content_md, tags_json, change_note, created_by, created_at) VALUES (1308, 304, 2, '发票申请与抬头变更', '补充专票资料说明。', '# 发票申请与抬头变更

## 申请方式

订单支付完成后，可在「我的订单 — 订单详情」中申请电子普通发票。

## 抬头变更

发票开出前可以修改抬头和税号；已开出的发票需要联系人工客服处理。

## 专票

增值税专用发票需要提供完整开票资料，请联系人工客服提交。', '["发票","支付"]', '补充专票与抬头变更说明。', 2, '2026-12-04 10:12:00');
INSERT OR IGNORE INTO cs_kb_article_version (id, article_id, version_no, title, summary, content_md, tags_json, change_note, created_by, created_at) VALUES (1309, 306, 1, '账号合并与手机号变更', '账号合并与手机号变更。', '# 账号合并与手机号变更

账号合并需要验证原账号与新账号的归属关系。手机号变更需要通过原手机号或人工客服验证身份。

> 本文已下架，保留历史版本用于审计。', '["账号"]', '首次发布。', 3, '2026-11-26 09:20:00');
INSERT OR IGNORE INTO cs_kb_article_version (id, article_id, version_no, title, summary, content_md, tags_json, change_note, created_by, created_at) VALUES (1310, 308, 1, '服务工单的处理时效与进度查询', '工单处理时效与进度查询。', '# 服务工单的处理时效与进度查询

工单创建后，客服团队将在 1 个工作日内首次响应。

## 工单类型

- 售后咨询：课程、回放、设备等问题；
- 投诉反馈：服务态度、课程质量等问题；
- 退费申请：需要关联退款申请。

## 进度查询

可在「我的工单」中查看状态和跟进记录。工单关闭后可提交满意度评价。', '["工单","售后"]', '首次发布。', 1, '2026-12-06 14:31:00');
INSERT OR IGNORE INTO cs_kb_article_version (id, article_id, version_no, title, summary, content_md, tags_json, change_note, created_by, created_at) VALUES (1311, 309, 1, '直播间设备与网络要求', '直播间设备与网络要求。', '# 直播间设备与网络要求

## 推荐配置

- 浏览器：最新版 Chrome、Edge 或 Safari；
- 网络：下行 5 Mbps 以上；
- 设备：耳机、麦克风（互动课需要）。

## 常见问题

如无法进入直播间，请先刷新页面并检查网络，再联系售后工单。', '["直播","设备"]', '首次发布。', 3, '2026-11-29 18:55:00');
INSERT OR IGNORE INTO cs_kb_article_version (id, article_id, version_no, title, summary, content_md, tags_json, change_note, created_by, created_at) VALUES (1312, 310, 1, '优惠券使用与退单返还规则', '优惠券使用规则。', '# 优惠券使用与退单返还规则

优惠券在有效期内可用于符合条件的课程订单。退款时，优惠券是否返还需根据券类型和退款规则判断。

## 使用限制

- 每张券有使用门槛与有效期；
- 部分课程不参与优惠；
- 一单通常只能使用一张券。

## 退单返还

全额退款且券仍在有效期内的，券退回账户；部分退款或券已过期的，按活动规则处理。', '["优惠券"]', '首次发布。', 1, '2026-11-28 13:10:00');
INSERT OR IGNORE INTO cs_kb_article_version (id, article_id, version_no, title, summary, content_md, tags_json, change_note, created_by, created_at) VALUES (1313, 310, 2, '优惠券使用与退单返还规则', '补充退单返还规则。', '# 优惠券使用与退单返还规则

优惠券在有效期内可用于符合条件的课程订单。退款时，优惠券是否返还需根据券类型和退款规则判断。

## 使用限制

- 每张券有使用门槛与有效期；
- 部分课程不参与优惠；
- 一单通常只能使用一张券。

## 退单返还

全额退款且券仍在有效期内的，券退回账户；部分退款或券已过期的，按活动规则处理。', '["优惠券","退款"]', '补充退单返还规则。', 1, '2026-11-28 13:10:00');
INSERT OR IGNORE INTO cs_kb_article_version (id, article_id, version_no, title, summary, content_md, tags_json, change_note, created_by, created_at) VALUES (1314, 310, 3, '优惠券使用与退单返还规则', '补充部分退款与过期券处理。', '# 优惠券使用与退单返还规则

优惠券在有效期内可用于符合条件的课程订单。退款时，优惠券是否返还需根据券类型和退款规则判断。

## 使用限制

- 每张券有使用门槛与有效期；
- 部分课程不参与优惠；
- 一单通常只能使用一张券。

## 退单返还

全额退款且券仍在有效期内的，券退回账户；部分退款或券已过期的，按活动规则处理。', '["优惠券","退款"]', '补充部分退款与过期券处理。', 1, '2026-11-28 13:10:00');

-- 知识库检索分块（当前发布版本的示例分块；embedding 暂未启用）
INSERT OR IGNORE INTO cs_kb_chunk (id, article_id, article_version_id, chunk_no, heading_path, content, token_count, scope, institution_id, category_id, effective_from, effective_to, index_status, embedding_json, embedding_model, embedding_updated_at, yn, created_at, updated_at) VALUES (2001, 301, 1303, 1, '退款申请的受理范围与到账时效 > 受理范围', '已支付、尚未开课的订单，可申请全额退款。已开课订单按已消耗课时比例核算可退金额。同一订单明细存在处理中的退款申请时，不能重复提交。组合订单按订单明细逐一核算，不按整单金额简单拆分。', 96, 'platform', 0, 121, '2026-12-01', NULL, 'indexed', NULL, NULL, NULL, 1, '2026-12-06 17:24:00', '2026-12-06 17:24:00');
INSERT OR IGNORE INTO cs_kb_chunk (id, article_id, article_version_id, chunk_no, heading_path, content, token_count, scope, institution_id, category_id, effective_from, effective_to, index_status, embedding_json, embedding_model, embedding_updated_at, yn, created_at, updated_at) VALUES (2002, 301, 1303, 2, '退款申请的受理范围与到账时效 > 退款类型', '退款类型包括时间冲突、课程不符合预期、个人原因、重复购买。时间冲突与个人原因无需补充材料；课程不符合预期需要问题描述；重复购买需要订单号。', 72, 'platform', 0, 121, '2026-12-01', NULL, 'indexed', NULL, NULL, NULL, 1, '2026-12-06 17:24:00', '2026-12-06 17:24:00');
INSERT OR IGNORE INTO cs_kb_chunk (id, article_id, article_version_id, chunk_no, heading_path, content, token_count, scope, institution_id, category_id, effective_from, effective_to, index_status, embedding_json, embedding_model, embedding_updated_at, yn, created_at, updated_at) VALUES (2003, 301, 1303, 3, '退款申请的受理范围与到账时效 > 到账时效', '退款申请提交后，机构在 1–3 个工作日内完成审批。审批通过后，微信或支付宝一般 1–3 个工作日到账，银行卡 3–7 个工作日，平台余额即时到账。', 80, 'platform', 0, 121, '2026-12-01', NULL, 'indexed', NULL, NULL, NULL, 1, '2026-12-06 17:24:00', '2026-12-06 17:24:00');
INSERT OR IGNORE INTO cs_kb_chunk (id, article_id, article_version_id, chunk_no, heading_path, content, token_count, scope, institution_id, category_id, effective_from, effective_to, index_status, embedding_json, embedding_model, embedding_updated_at, yn, created_at, updated_at) VALUES (2004, 302, 1305, 1, '开课前如何调整班次 > 可调整时间', '开课前 7 天可申请调整到同课程的其他在售班次；开课前 3 天内需联系人工客服处理。目标班次必须有剩余名额，价格差异按目标班次结算。', 68, 'platform', 0, 131, '2026-11-20', NULL, 'indexed', NULL, NULL, NULL, 1, '2026-12-05 11:08:00', '2026-12-05 11:08:00');
INSERT OR IGNORE INTO cs_kb_chunk (id, article_id, article_version_id, chunk_no, heading_path, content, token_count, scope, institution_id, category_id, effective_from, effective_to, index_status, embedding_json, embedding_model, embedding_updated_at, yn, created_at, updated_at) VALUES (2005, 302, 1305, 2, '开课前如何调整班次 > 注意事项', '已开课班次不支持直接换班，需按退款后重新报名处理。换班申请需要原订单号、目标班次与差价确认。', 54, 'platform', 0, 131, '2026-11-20', NULL, 'indexed', NULL, NULL, NULL, 1, '2026-12-05 11:08:00', '2026-12-05 11:08:00');
INSERT OR IGNORE INTO cs_kb_chunk (id, article_id, article_version_id, chunk_no, heading_path, content, token_count, scope, institution_id, category_id, effective_from, effective_to, index_status, embedding_json, embedding_model, embedding_updated_at, yn, created_at, updated_at) VALUES (2006, 303, 1306, 1, '直播回放的观看方式与有效期 > 有效期', '直播课在课后 2 小时内生成回放，可在学习中心我的班次中观看。回放有效期与课程有效期一致，班次结束后仍可观看 180 天。', 64, 'platform', 0, 14, '2026-11-01', NULL, 'indexed', NULL, NULL, NULL, 1, '2026-12-04 16:42:00', '2026-12-04 16:42:00');
INSERT OR IGNORE INTO cs_kb_chunk (id, article_id, article_version_id, chunk_no, heading_path, content, token_count, scope, institution_id, category_id, effective_from, effective_to, index_status, embedding_json, embedding_model, embedding_updated_at, yn, created_at, updated_at) VALUES (2007, 303, 1306, 2, '直播回放的观看方式与有效期 > 观看建议', '回放目前支持在线观看，暂不提供下载。网络不稳定时会自动降低清晰度，建议使用最新版 Chrome 或 Edge 浏览器。', 56, 'platform', 0, 14, '2026-11-01', NULL, 'indexed', NULL, NULL, NULL, 1, '2026-12-04 16:42:00', '2026-12-04 16:42:00');
INSERT OR IGNORE INTO cs_kb_chunk (id, article_id, article_version_id, chunk_no, heading_path, content, token_count, scope, institution_id, category_id, effective_from, effective_to, index_status, embedding_json, embedding_model, embedding_updated_at, yn, created_at, updated_at) VALUES (2008, 304, 1308, 1, '发票申请与抬头变更 > 申请方式', '订单支付完成后，可在我的订单订单详情中申请电子普通发票。发票开出前可以修改抬头和税号；增值税专用发票需要联系人工客服提交完整资料。', 72, 'platform', 0, 15, '2026-11-15', NULL, 'indexed', NULL, NULL, NULL, 1, '2026-12-04 10:12:00', '2026-12-04 10:12:00');
INSERT OR IGNORE INTO cs_kb_chunk (id, article_id, article_version_id, chunk_no, heading_path, content, token_count, scope, institution_id, category_id, effective_from, effective_to, index_status, embedding_json, embedding_model, embedding_updated_at, yn, created_at, updated_at) VALUES (2009, 308, 1310, 1, '服务工单的处理时效与进度查询 > 处理时效', '工单创建后客服团队将在 1 个工作日内首次响应。工单类型包括售后咨询、投诉反馈与退费申请，退费申请需要关联退款申请。', 60, 'platform', 0, 122, '2026-12-01', NULL, 'error', NULL, NULL, NULL, 1, '2026-12-06 14:31:00', '2026-12-06 14:31:00');
INSERT OR IGNORE INTO cs_kb_chunk (id, article_id, article_version_id, chunk_no, heading_path, content, token_count, scope, institution_id, category_id, effective_from, effective_to, index_status, embedding_json, embedding_model, embedding_updated_at, yn, created_at, updated_at) VALUES (2010, 309, 1311, 1, '直播间设备与网络要求 > 推荐配置', '推荐使用最新版 Chrome、Edge 或 Safari 浏览器，网络下行 5 Mbps 以上；互动课需要耳机和麦克风。无法进入直播间时先刷新页面并检查网络。', 58, 'platform', 0, 14, '2026-11-01', NULL, 'indexed', NULL, NULL, NULL, 1, '2026-11-29 18:55:00', '2026-11-29 18:55:00');
INSERT OR IGNORE INTO cs_kb_chunk (id, article_id, article_version_id, chunk_no, heading_path, content, token_count, scope, institution_id, category_id, effective_from, effective_to, index_status, embedding_json, embedding_model, embedding_updated_at, yn, created_at, updated_at) VALUES (2011, 310, 1314, 1, '优惠券使用与退单返还规则 > 使用与返还', '优惠券在有效期内可用于符合条件的课程订单。全额退款且券仍在有效期内的，券退回账户；部分退款或券已过期的，按活动规则处理。', 58, 'platform', 0, 15, '2026-11-28', NULL, 'indexed', NULL, NULL, NULL, 1, '2026-11-28 13:10:00', '2026-11-28 13:10:00');

-- FAQ 标准问题与答案
INSERT OR IGNORE INTO cs_faq (id, scope, institution_id, category_id, question, normalized_question, answer, priority, status, effective_from, effective_to, created_by, updated_by, yn, created_at, updated_at) VALUES (801, 'platform', 0, 121, '课程可以退款吗？', '课程可以退款吗', '已支付且未开课的订单可以申请全额退款；已开课订单按已消耗课时比例核算可退金额。你可以在对话中提供订单号，我会帮你核对可退金额并提交申请。', 10, 'published', '2026-11-01', NULL, 1, 1, 1, '2026-11-15 09:00:00', '2026-12-06 17:24:00');
INSERT OR IGNORE INTO cs_faq (id, scope, institution_id, category_id, question, normalized_question, answer, priority, status, effective_from, effective_to, created_by, updated_by, yn, created_at, updated_at) VALUES (802, 'platform', 0, 121, '退款多久能到账？', '退款多久能到账', '机构通常在 1–3 个工作日内完成审批。审批通过后，微信或支付宝一般 1–3 个工作日到账，银行卡 3–7 个工作日，平台余额即时到账。', 9, 'published', '2026-11-01', NULL, 1, 1, 1, '2026-11-15 09:00:00', '2026-12-05 10:20:00');
INSERT OR IGNORE INTO cs_faq (id, scope, institution_id, category_id, question, normalized_question, answer, priority, status, effective_from, effective_to, created_by, updated_by, yn, created_at, updated_at) VALUES (803, 'platform', 0, 131, '课程可以更换班次吗？', '课程可以更换班次吗', '开课前可以申请调整到同课程的其他在售班次。请在对话中提供原订单号和目标班次，我会先查询目标班次名额，再引导你提交换班申请。', 8, 'published', '2026-11-01', NULL, 2, 2, 1, '2026-11-16 09:00:00', '2026-12-05 11:08:00');
INSERT OR IGNORE INTO cs_faq (id, scope, institution_id, category_id, question, normalized_question, answer, priority, status, effective_from, effective_to, created_by, updated_by, yn, created_at, updated_at) VALUES (804, 'platform', 0, 14, '直播课有回放吗？', '直播课有回放吗', '直播课在课后 2 小时内生成回放，可在学习中心我的班次中观看。回放有效期与课程有效期一致，班次结束后仍可观看 180 天。', 7, 'published', '2026-11-01', NULL, 3, 3, 1, '2026-11-01 09:00:00', '2026-12-04 16:42:00');
INSERT OR IGNORE INTO cs_faq (id, scope, institution_id, category_id, question, normalized_question, answer, priority, status, effective_from, effective_to, created_by, updated_by, yn, created_at, updated_at) VALUES (805, 'platform', 0, 15, '如何申请发票？', '如何申请发票', '订单支付完成后，可在我的订单订单详情中申请电子普通发票。发票抬头和税号在开出前可以修改；纸质专票需联系人工客服提交资料。', 6, 'published', '2026-11-01', NULL, 2, 2, 1, '2026-11-15 09:00:00', '2026-12-04 10:12:00');
INSERT OR IGNORE INTO cs_faq (id, scope, institution_id, category_id, question, normalized_question, answer, priority, status, effective_from, effective_to, created_by, updated_by, yn, created_at, updated_at) VALUES (806, 'platform', 0, 131, '开课前会提醒吗？', '开课前会提醒吗', '开班前 3 天、1 天和开课当天，系统会通过站内消息和短信提醒。请确认账号绑定手机号可用，并在通知设置中开启课程提醒。', 4, 'published', '2026-11-01', NULL, 3, 3, 1, '2026-11-20 09:00:00', '2026-11-30 14:05:00');
INSERT OR IGNORE INTO cs_faq (id, scope, institution_id, category_id, question, normalized_question, answer, priority, status, effective_from, effective_to, created_by, updated_by, yn, created_at, updated_at) VALUES (807, 'platform', 0, 11, '孩子还没满 18 岁可以报名吗？', '孩子还没满 18 岁可以报名吗', '未满 18 周岁的学员可以报名，但需要监护人阅读并确认未成年人报名须知。涉及退款时，由监护人发起申请。', 5, 'draft', NULL, NULL, 2, 2, 1, '2026-12-06 14:00:00', '2026-12-06 15:47:00');
INSERT OR IGNORE INTO cs_faq (id, scope, institution_id, category_id, question, normalized_question, answer, priority, status, effective_from, effective_to, created_by, updated_by, yn, created_at, updated_at) VALUES (808, 'platform', 0, 15, '订单支付失败怎么办？', '订单支付失败怎么办', '请先在我的订单确认订单状态。如果显示待支付，可重新发起支付；如果已扣款但状态未更新，请保留支付凭证并转人工，我们会在 24 小时内核对。', 5, 'published', '2026-11-01', NULL, 2, 2, 1, '2026-11-20 09:00:00', '2026-12-02 09:36:00');
INSERT OR IGNORE INTO cs_faq (id, scope, institution_id, category_id, question, normalized_question, answer, priority, status, effective_from, effective_to, created_by, updated_by, yn, created_at, updated_at) VALUES (809, 'platform', 0, 14, '课程视频打不开怎么办？', '课程视频打不开怎么办', '请先切换网络并刷新页面；建议使用最新版 Chrome 或 Edge 浏览器，关闭可能拦截脚本的插件。如果仍然无法播放，请提供班次和课次，我会为你创建售后工单。', 6, 'published', '2026-11-01', NULL, 3, 3, 1, '2026-11-20 09:00:00', '2026-12-01 18:20:00');
INSERT OR IGNORE INTO cs_faq (id, scope, institution_id, category_id, question, normalized_question, answer, priority, status, effective_from, effective_to, created_by, updated_by, yn, created_at, updated_at) VALUES (810, 'platform', 0, 121, '退款申请可以撤销吗？', '退款申请可以撤销吗', '退款申请处于审核中时，可联系人工客服申请撤销。审批通过或已打款后无法撤销，请在提交前确认退款金额。', 3, 'offline', '2026-10-01', '2026-12-06', 2, 2, 1, '2026-10-01 09:00:00', '2026-11-25 10:14:00');

-- FAQ 相似问法
INSERT OR IGNORE INTO cs_faq_variant (id, faq_id, variant_text, normalized_text, yn, created_at, updated_at) VALUES (9001, 801, '不想学了能退吗', '不想学了能退吗', 1, '2026-11-15 09:00:00', '2026-12-06 17:24:00');
INSERT OR IGNORE INTO cs_faq_variant (id, faq_id, variant_text, normalized_text, yn, created_at, updated_at) VALUES (9002, 801, '买错了可以退款吗', '买错了可以退款吗', 1, '2026-11-15 09:00:00', '2026-12-06 17:24:00');
INSERT OR IGNORE INTO cs_faq_variant (id, faq_id, variant_text, normalized_text, yn, created_at, updated_at) VALUES (9003, 801, '退款政策是什么', '退款政策是什么', 1, '2026-11-15 09:00:00', '2026-12-06 17:24:00');
INSERT OR IGNORE INTO cs_faq_variant (id, faq_id, variant_text, normalized_text, yn, created_at, updated_at) VALUES (9004, 802, '退款什么时候到账', '退款什么时候到账', 1, '2026-11-15 09:00:00', '2026-12-06 17:24:00');
INSERT OR IGNORE INTO cs_faq_variant (id, faq_id, variant_text, normalized_text, yn, created_at, updated_at) VALUES (9005, 802, '退款多久到银行卡', '退款多久到银行卡', 1, '2026-11-15 09:00:00', '2026-12-06 17:24:00');
INSERT OR IGNORE INTO cs_faq_variant (id, faq_id, variant_text, normalized_text, yn, created_at, updated_at) VALUES (9006, 803, '可以换班吗', '可以换班吗', 1, '2026-11-15 09:00:00', '2026-12-06 17:24:00');
INSERT OR IGNORE INTO cs_faq_variant (id, faq_id, variant_text, normalized_text, yn, created_at, updated_at) VALUES (9007, 803, '想调到别的班', '想调到别的班', 1, '2026-11-15 09:00:00', '2026-12-06 17:24:00');
INSERT OR IGNORE INTO cs_faq_variant (id, faq_id, variant_text, normalized_text, yn, created_at, updated_at) VALUES (9008, 804, '错过直播怎么办', '错过直播怎么办', 1, '2026-11-15 09:00:00', '2026-12-06 17:24:00');
INSERT OR IGNORE INTO cs_faq_variant (id, faq_id, variant_text, normalized_text, yn, created_at, updated_at) VALUES (9009, 804, '回放可以看多久', '回放可以看多久', 1, '2026-11-15 09:00:00', '2026-12-06 17:24:00');
INSERT OR IGNORE INTO cs_faq_variant (id, faq_id, variant_text, normalized_text, yn, created_at, updated_at) VALUES (9010, 805, '可以开发票吗', '可以开发票吗', 1, '2026-11-15 09:00:00', '2026-12-06 17:24:00');
INSERT OR IGNORE INTO cs_faq_variant (id, faq_id, variant_text, normalized_text, yn, created_at, updated_at) VALUES (9011, 805, '发票抬头写错了', '发票抬头写错了', 1, '2026-11-15 09:00:00', '2026-12-06 17:24:00');
INSERT OR IGNORE INTO cs_faq_variant (id, faq_id, variant_text, normalized_text, yn, created_at, updated_at) VALUES (9012, 806, '开班通知在哪里看', '开班通知在哪里看', 1, '2026-11-15 09:00:00', '2026-12-06 17:24:00');
INSERT OR IGNORE INTO cs_faq_variant (id, faq_id, variant_text, normalized_text, yn, created_at, updated_at) VALUES (9013, 806, '上课时间提醒', '上课时间提醒', 1, '2026-11-15 09:00:00', '2026-12-06 17:24:00');
INSERT OR IGNORE INTO cs_faq_variant (id, faq_id, variant_text, normalized_text, yn, created_at, updated_at) VALUES (9014, 807, '未成年人可以买课吗', '未成年人可以买课吗', 1, '2026-11-15 09:00:00', '2026-12-06 17:24:00');
INSERT OR IGNORE INTO cs_faq_variant (id, faq_id, variant_text, normalized_text, yn, created_at, updated_at) VALUES (9015, 807, '需要监护人吗', '需要监护人吗', 1, '2026-11-15 09:00:00', '2026-12-06 17:24:00');
INSERT OR IGNORE INTO cs_faq_variant (id, faq_id, variant_text, normalized_text, yn, created_at, updated_at) VALUES (9016, 808, '付款没成功', '付款没成功', 1, '2026-11-15 09:00:00', '2026-12-06 17:24:00');
INSERT OR IGNORE INTO cs_faq_variant (id, faq_id, variant_text, normalized_text, yn, created_at, updated_at) VALUES (9017, 808, '扣款了但订单没支付', '扣款了但订单没支付', 1, '2026-11-15 09:00:00', '2026-12-06 17:24:00');
INSERT OR IGNORE INTO cs_faq_variant (id, faq_id, variant_text, normalized_text, yn, created_at, updated_at) VALUES (9018, 809, '视频一直在加载', '视频一直在加载', 1, '2026-11-15 09:00:00', '2026-12-06 17:24:00');
INSERT OR IGNORE INTO cs_faq_variant (id, faq_id, variant_text, normalized_text, yn, created_at, updated_at) VALUES (9019, 809, '直播进不去', '直播进不去', 1, '2026-11-15 09:00:00', '2026-12-06 17:24:00');
INSERT OR IGNORE INTO cs_faq_variant (id, faq_id, variant_text, normalized_text, yn, created_at, updated_at) VALUES (9020, 810, '不想退了', '不想退了', 1, '2026-11-15 09:00:00', '2026-12-06 17:24:00');
INSERT OR IGNORE INTO cs_faq_variant (id, faq_id, variant_text, normalized_text, yn, created_at, updated_at) VALUES (9021, 810, '撤销退款', '撤销退款', 1, '2026-11-15 09:00:00', '2026-12-06 17:24:00');

-- 学员会话（current_task_id 为应用维护的指针，不做数据库外键）
INSERT OR IGNORE INTO cs_session (id, session_no, user_id, student_id, channel, status, handoff_status, current_task_id, entry_context_json, context_summary, last_message_at, closed_at, expires_at, yn, created_at, updated_at) VALUES (100001, 'CS202612060001', 1001, 21003, 'web_demo', 'active', 'none', 600214, '{"page":"series_detail","seriesId":9001,"cohortId":30001}', '用户咨询高考数学冲刺班并申请退款，退款申请待确认。', '2026-12-06 20:46:12', NULL, '2027-01-05 20:46:12', 1, '2026-12-06 20:28:11', '2026-12-06 20:46:12');
INSERT OR IGNORE INTO cs_session (id, session_no, user_id, student_id, channel, status, handoff_status, current_task_id, entry_context_json, context_summary, last_message_at, closed_at, expires_at, yn, created_at, updated_at) VALUES (100002, 'CS202612060002', 1002, 21004, 'web_demo', 'closed', 'none', 600190, NULL, '用户查询学习进度，会话已结束。', '2026-12-06 20:26:17', '2026-12-06 20:26:17', '2027-01-05 20:26:17', 1, '2026-12-06 20:19:35', '2026-12-06 20:26:17');
INSERT OR IGNORE INTO cs_session (id, session_no, user_id, student_id, channel, status, handoff_status, current_task_id, entry_context_json, context_summary, last_message_at, closed_at, expires_at, yn, created_at, updated_at) VALUES (100003, 'CS202612060003', 1003, 21005, 'web_demo', 'closed', 'created', NULL, NULL, '用户明确要求人工，已创建投诉工单。', '2026-12-06 20:07:20', '2026-12-06 20:07:20', '2027-01-05 20:07:20', 1, '2026-12-06 20:03:02', '2026-12-06 20:07:20');
INSERT OR IGNORE INTO cs_session (id, session_no, user_id, student_id, channel, status, handoff_status, current_task_id, entry_context_json, context_summary, last_message_at, closed_at, expires_at, yn, created_at, updated_at) VALUES (100004, 'CS202612060004', 1004, 21006, 'web_demo', 'closed', 'no_ticket', NULL, NULL, '用户咨询专票，无订单明细，返回人工联系方式。', '2026-12-06 19:59:35', '2026-12-06 19:59:35', '2027-01-05 19:59:35', 1, '2026-12-06 19:58:44', '2026-12-06 19:59:35');
INSERT OR IGNORE INTO cs_session (id, session_no, user_id, student_id, channel, status, handoff_status, current_task_id, entry_context_json, context_summary, last_message_at, closed_at, expires_at, yn, created_at, updated_at) VALUES (100005, 'CS202612060005', 1005, 21007, 'web_demo', 'closed', 'created', 600188, NULL, '退款申请业务接口超时，已转人工。', '2026-12-06 19:26:46', '2026-12-06 19:26:46', '2027-01-05 19:26:46', 1, '2026-12-06 19:15:20', '2026-12-06 19:26:46');
INSERT OR IGNORE INTO cs_session (id, session_no, user_id, student_id, channel, status, handoff_status, current_task_id, entry_context_json, context_summary, last_message_at, closed_at, expires_at, yn, created_at, updated_at) VALUES (100006, 'CS202612060006', 1006, 21008, 'web_demo', 'closed', 'none', 600191, NULL, '用户查询订单状态，已完成。', '2026-12-06 18:55:16', '2026-12-06 18:55:16', '2027-01-05 18:55:16', 1, '2026-12-06 18:52:09', '2026-12-06 18:55:16');
INSERT OR IGNORE INTO cs_session (id, session_no, user_id, student_id, channel, status, handoff_status, current_task_id, entry_context_json, context_summary, last_message_at, closed_at, expires_at, yn, created_at, updated_at) VALUES (100007, 'CS202612060007', 1007, 21009, 'web_demo', 'closed', 'none', 600192, NULL, '用户咨询 Python 全栈课程，已完成。', '2026-12-06 18:39:24', '2026-12-06 18:39:24', '2027-01-05 18:39:24', 1, '2026-12-06 18:30:51', '2026-12-06 18:39:24');
INSERT OR IGNORE INTO cs_session (id, session_no, user_id, student_id, channel, status, handoff_status, current_task_id, entry_context_json, context_summary, last_message_at, closed_at, expires_at, yn, created_at, updated_at) VALUES (100008, 'CS202612060008', 1008, 21010, 'web_demo', 'expired', 'none', 600193, NULL, '用户退款任务已取消，会话过期。', '2026-12-06 18:05:39', '2026-12-06 18:05:39', '2026-12-06 18:05:39', 1, '2026-12-06 17:44:27', '2026-12-06 18:05:39');

-- 任务实例（同一会话最多一个进行中任务）
INSERT OR IGNORE INTO cs_task_instance (id, session_id, task_type, flow_version_id, status, stack_position, parent_task_id, queued_intent_json, slots_json, missing_slots_json, result_json, confirm_summary_json, started_at, ended_at, last_event_at, yn, created_at, updated_at) VALUES (600188, 100005, 'refund_request', 1004, 'failed', NULL, NULL, NULL, '{"orderNo":"ORD202511200033"}', '[]', '{"error":"CS_BUSINESS_API_TIMEOUT","retryable":true}', NULL, '2026-12-06 19:15:20', '2026-12-06 19:15:34', '2026-12-06 19:15:23', 1, '2026-12-06 19:15:20', '2026-12-06 19:15:34');
INSERT OR IGNORE INTO cs_task_instance (id, session_id, task_type, flow_version_id, status, stack_position, parent_task_id, queued_intent_json, slots_json, missing_slots_json, result_json, confirm_summary_json, started_at, ended_at, last_event_at, yn, created_at, updated_at) VALUES (600190, 100002, 'learning_progress', 3003, 'completed', NULL, NULL, NULL, '{"cohortId":30001}', '[]', '{"cohortId":30001,"attendance":"12/16","video":"68%","homework":"5/6","exam":"1/2"}', NULL, '2026-12-06 20:19:35', '2026-12-06 20:23:10', '2026-12-06 20:23:10', 1, '2026-12-06 20:19:35', '2026-12-06 20:23:10');
INSERT OR IGNORE INTO cs_task_instance (id, session_id, task_type, flow_version_id, status, stack_position, parent_task_id, queued_intent_json, slots_json, missing_slots_json, result_json, confirm_summary_json, started_at, ended_at, last_event_at, yn, created_at, updated_at) VALUES (600191, 100006, 'order_query', 2002, 'completed', NULL, NULL, NULL, '{"orderNo":"ORD202512150007"}', '[]', '{"orderNo":"ORD202512150007","status":"completed"}', NULL, '2026-12-06 18:52:09', '2026-12-06 18:53:01', '2026-12-06 18:53:01', 1, '2026-12-06 18:52:09', '2026-12-06 18:53:01');
INSERT OR IGNORE INTO cs_task_instance (id, session_id, task_type, flow_version_id, status, stack_position, parent_task_id, queued_intent_json, slots_json, missing_slots_json, result_json, confirm_summary_json, started_at, ended_at, last_event_at, yn, created_at, updated_at) VALUES (600192, 100007, 'course_consult', 4005, 'completed', NULL, NULL, NULL, '{"keyword":"Python 全栈"}', '[]', '{"seriesId":9002,"seriesName":"Python 全栈工程师"}', NULL, '2026-12-06 18:30:51', '2026-12-06 18:36:20', '2026-12-06 18:36:20', 1, '2026-12-06 18:30:51', '2026-12-06 18:36:20');
INSERT OR IGNORE INTO cs_task_instance (id, session_id, task_type, flow_version_id, status, stack_position, parent_task_id, queued_intent_json, slots_json, missing_slots_json, result_json, confirm_summary_json, started_at, ended_at, last_event_at, yn, created_at, updated_at) VALUES (600193, 100008, 'refund_request', 1004, 'cancelled', NULL, NULL, NULL, '{"orderNo":"ORD202511200033"}', '["refundType","refundReason","applyAmount"]', NULL, NULL, '2026-12-06 17:44:27', '2026-12-06 18:05:39', '2026-12-06 18:05:39', 1, '2026-12-06 17:44:27', '2026-12-06 18:05:39');
INSERT OR IGNORE INTO cs_task_instance (id, session_id, task_type, flow_version_id, status, stack_position, parent_task_id, queued_intent_json, slots_json, missing_slots_json, result_json, confirm_summary_json, started_at, ended_at, last_event_at, yn, created_at, updated_at) VALUES (600202, 100001, 'order_query', 2002, 'completed', NULL, NULL, NULL, '{"orderNo":"ORD202601010001"}', '[]', '{"orderId":70001,"status":"paid","paidAmount":3999.0}', NULL, '2026-12-06 20:33:00', '2026-12-06 20:33:05', '2026-12-06 20:33:05', 1, '2026-12-06 20:33:00', '2026-12-06 20:33:05');
INSERT OR IGNORE INTO cs_task_instance (id, session_id, task_type, flow_version_id, status, stack_position, parent_task_id, queued_intent_json, slots_json, missing_slots_json, result_json, confirm_summary_json, started_at, ended_at, last_event_at, yn, created_at, updated_at) VALUES (600214, 100001, 'refund_request', 1004, 'confirming', NULL, NULL, NULL, '{"orderNo":"ORD202601010001","orderItemId":71001,"refundType":"schedule_conflict","refundReason":"春季课程与校内安排冲突","applyAmount":3999.0}', '[]', NULL, '{"orderNo":"ORD202601010001","course":"高考数学冲刺班","cohort":"2026 春季直播 1 班","refundType":"schedule_conflict","refundReason":"春季课程与校内安排冲突","applyAmount":3999.0,"note":"提交后由机构审批，预计 1–3 个工作日反馈"}', '2026-12-06 20:42:51', NULL, '2026-12-06 20:44:02', 1, '2026-12-06 20:42:51', '2026-12-06 20:44:02');

-- 任务事件（追加写）
INSERT OR IGNORE INTO cs_task_event (id, task_id, event_type, payload_json, trace_id, created_at) VALUES (1, 600214, 'created', '{"taskType":"refund_request","flowVersionId":1004}', 'tr_8f3a91c2e7', '2026-12-06 20:42:51');
INSERT OR IGNORE INTO cs_task_event (id, task_id, event_type, payload_json, trace_id, created_at) VALUES (2, 600214, 'slot_filled', '{"slot":"orderNo","value":"ORD202601010001"}', 'tr_8f3a91c2e7', '2026-12-06 20:42:52');
INSERT OR IGNORE INTO cs_task_event (id, task_id, event_type, payload_json, trace_id, created_at) VALUES (3, 600214, 'slot_filled', '{"slot":"orderItemId","value":71001}', 'tr_8f3a91c2e7', '2026-12-06 20:43:01');
INSERT OR IGNORE INTO cs_task_event (id, task_id, event_type, payload_json, trace_id, created_at) VALUES (4, 600214, 'slot_filled', '{"slot":"refundType","value":"schedule_conflict"}', 'tr_8f3a91c2e7', '2026-12-06 20:44:02');
INSERT OR IGNORE INTO cs_task_event (id, task_id, event_type, payload_json, trace_id, created_at) VALUES (5, 600214, 'slot_filled', '{"slot":"refundReason","value":"春季课程与校内安排冲突"}', 'tr_8f3a91c2e7', '2026-12-06 20:44:02');
INSERT OR IGNORE INTO cs_task_event (id, task_id, event_type, payload_json, trace_id, created_at) VALUES (6, 600214, 'slot_filled', '{"slot":"applyAmount","value":3999.0}', 'tr_8f3a91c2e7', '2026-12-06 20:44:02');
INSERT OR IGNORE INTO cs_task_event (id, task_id, event_type, payload_json, trace_id, created_at) VALUES (7, 600214, 'confirm_shown', '{"summary":"refund_summary"}', 'tr_8f3a91c2e7', '2026-12-06 20:44:02');
INSERT OR IGNORE INTO cs_task_event (id, task_id, event_type, payload_json, trace_id, created_at) VALUES (8, 600202, 'created', '{"taskType":"order_query"}', 'tr_8f3a91c2e7', '2026-12-06 20:33:00');
INSERT OR IGNORE INTO cs_task_event (id, task_id, event_type, payload_json, trace_id, created_at) VALUES (9, 600202, 'execute_succeeded', '{"orderId":70001}', 'tr_8f3a91c2e7', '2026-12-06 20:33:05');
INSERT OR IGNORE INTO cs_task_event (id, task_id, event_type, payload_json, trace_id, created_at) VALUES (10, 600188, 'created', '{"taskType":"refund_request"}', 'tr_71bd3f8820', '2026-12-06 19:15:20');
INSERT OR IGNORE INTO cs_task_event (id, task_id, event_type, payload_json, trace_id, created_at) VALUES (11, 600188, 'execute_failed', '{"code":"CS_BUSINESS_API_TIMEOUT"}', 'tr_71bd3f8820', '2026-12-06 19:15:23');
INSERT OR IGNORE INTO cs_task_event (id, task_id, event_type, payload_json, trace_id, created_at) VALUES (12, 600190, 'execute_succeeded', '{"cohortId":30001}', 'tr_2b7c40aa91', '2026-12-06 20:23:10');
INSERT OR IGNORE INTO cs_task_event (id, task_id, event_type, payload_json, trace_id, created_at) VALUES (13, 600191, 'execute_succeeded', '{"orderId":70008}', 'tr_4e8f2c6a11', '2026-12-06 18:53:01');
INSERT OR IGNORE INTO cs_task_event (id, task_id, event_type, payload_json, trace_id, created_at) VALUES (14, 600192, 'execute_succeeded', '{"seriesId":9002}', 'tr_a0c49e7b52', '2026-12-06 18:36:20');
INSERT OR IGNORE INTO cs_task_event (id, task_id, event_type, payload_json, trace_id, created_at) VALUES (15, 600193, 'cancelled', '{"reason":"user_cancelled"}', 'tr_d93b62f1aa', '2026-12-06 18:05:39');

-- 会话消息（业务对象消息的 payload 存 content_json）
INSERT OR IGNORE INTO cs_message (id, session_id, role, message_type, content, content_json, intent_code, confidence, task_id, trace_id, client_message_id, references_json, suggestions_json, yn, created_at, updated_at) VALUES (500127, 100001, 'user', 'text', '孩子春季时间冲突了，这门课想申请退款。', NULL, 'refund_request', 0.94, 600214, 'tr_8f3a91c2e7', 'c-20261206-0047', '[]', '[]', 1, '2026-12-06 20:42:51', '2026-12-06 20:42:51');
INSERT OR IGNORE INTO cs_message (id, session_id, role, message_type, content, content_json, intent_code, confidence, task_id, trace_id, client_message_id, references_json, suggestions_json, yn, created_at, updated_at) VALUES (500128, 100001, 'assistant', 'text', '可以。我先核对了订单与可退金额：订单 ORD202601010001 已支付 ¥3,999.00，当前可退全额。请确认退款摘要，确认后我再提交。', NULL, 'refund_request', 0.94, 600214, 'tr_8f3a91c2e7', NULL, '[{"sourceType":"business","sourceId":"70001","title":"订单 ORD202601010001"},{"sourceType":"kb","sourceId":"301","title":"退款申请的受理范围与到账时效"}]', '["确认提交","修改","取消"]', 1, '2026-12-06 20:42:54', '2026-12-06 20:42:54');
INSERT OR IGNORE INTO cs_message (id, session_id, role, message_type, content, content_json, intent_code, confidence, task_id, trace_id, client_message_id, references_json, suggestions_json, yn, created_at, updated_at) VALUES (500129, 100001, 'user', 'text', '原因选时间冲突，全额退。', NULL, 'refund_request', 0.96, 600214, 'tr_8f3a91c2e7', 'c-20261206-0048', '[]', '[]', 1, '2026-12-06 20:44:02', '2026-12-06 20:44:02');
INSERT OR IGNORE INTO cs_message (id, session_id, role, message_type, content, content_json, intent_code, confidence, task_id, trace_id, client_message_id, references_json, suggestions_json, yn, created_at, updated_at) VALUES (500130, 100001, 'assistant', 'text', '请确认退款申请摘要，确认后提交。写操作会使用幂等键，重复确认不会重复创建申请。', NULL, 'refund_request', 0.96, 600214, 'tr_8f3a91c2e7', NULL, '[{"sourceType":"faq","sourceId":"802","title":"退款多久能到账？"}]', '["确认提交","取消"]', 1, '2026-12-06 20:44:04', '2026-12-06 20:44:04');
INSERT OR IGNORE INTO cs_message (id, session_id, role, message_type, content, content_json, intent_code, confidence, task_id, trace_id, client_message_id, references_json, suggestions_json, yn, created_at, updated_at) VALUES (500131, 100002, 'user', 'text', '我在 2026 春季直播 1 班的学习进度怎么样？', NULL, 'learning_progress', 0.91, 600190, 'tr_2b7c40aa91', 'c-20261206-0041', '[]', '[]', 1, '2026-12-06 20:19:50', '2026-12-06 20:19:50');
INSERT OR IGNORE INTO cs_message (id, session_id, role, message_type, content, content_json, intent_code, confidence, task_id, trace_id, client_message_id, references_json, suggestions_json, yn, created_at, updated_at) VALUES (500132, 100002, 'assistant', 'text', '你在 2026 春季直播 1 班的进度：考勤 12/16 课次，视频 68%，作业 5/6 次，考试 1/2 场。', NULL, 'learning_progress', 0.91, 600190, 'tr_2b7c40aa91', NULL, '[{"sourceType":"business","sourceId":"30001","title":"班次 2026 春季直播 1 班"}]', '["查看课次明细","本周任务"]', 1, '2026-12-06 20:20:03', '2026-12-06 20:20:03');
INSERT OR IGNORE INTO cs_message (id, session_id, role, message_type, content, content_json, intent_code, confidence, task_id, trace_id, client_message_id, references_json, suggestions_json, yn, created_at, updated_at) VALUES (500133, 100005, 'user', 'text', '我要退款，订单 ORD202511200033。', NULL, 'refund_request', 0.81, 600188, 'tr_71bd3f8820', 'c-20261206-0056', '[]', '[]', 1, '2026-12-06 19:15:20', '2026-12-06 19:15:20');
INSERT OR IGNORE INTO cs_message (id, session_id, role, message_type, content, content_json, intent_code, confidence, task_id, trace_id, client_message_id, references_json, suggestions_json, yn, created_at, updated_at) VALUES (500134, 100005, 'assistant', 'text', '系统繁忙，暂时无法确认结果，请稍后再试。', NULL, 'refund_request', 0.81, 600188, 'tr_71bd3f8820', NULL, '[]', '["稍后重试","转人工"]', 1, '2026-12-06 19:15:34', '2026-12-06 19:15:34');
INSERT OR IGNORE INTO cs_message (id, session_id, role, message_type, content, content_json, intent_code, confidence, task_id, trace_id, client_message_id, references_json, suggestions_json, yn, created_at, updated_at) VALUES (500135, 100006, 'user', 'text', '帮我查一下订单 ORD202512150007。', NULL, 'order_query', 0.95, 600191, 'tr_4e8f2c6a11', 'c-20261206-0035', '[]', '[]', 1, '2026-12-06 18:52:20', '2026-12-06 18:52:20');
INSERT OR IGNORE INTO cs_message (id, session_id, role, message_type, content, content_json, intent_code, confidence, task_id, trace_id, client_message_id, references_json, suggestions_json, yn, created_at, updated_at) VALUES (500136, 100006, 'assistant', 'text', '查到了，订单 ORD202512150007 已完成，报名课程为 Python 全栈工程师。', NULL, 'order_query', 0.95, 600191, 'tr_4e8f2c6a11', NULL, '[{"sourceType":"business","sourceId":"70008","title":"订单 ORD202512150007"}]', '["查看订单详情","申请售后"]', 1, '2026-12-06 18:52:28', '2026-12-06 18:52:28');
INSERT OR IGNORE INTO cs_message (id, session_id, role, message_type, content, content_json, intent_code, confidence, task_id, trace_id, client_message_id, references_json, suggestions_json, yn, created_at, updated_at) VALUES (500137, 100007, 'user', 'text', 'Python 全栈课程是什么情况？', NULL, 'course_consult', 0.89, 600192, 'tr_a0c49e7b52', 'c-20261206-0029', '[]', '[]', 1, '2026-12-06 18:31:05', '2026-12-06 18:31:05');
INSERT OR IGNORE INTO cs_message (id, session_id, role, message_type, content, content_json, intent_code, confidence, task_id, trace_id, client_message_id, references_json, suggestions_json, yn, created_at, updated_at) VALUES (500138, 100007, 'assistant', 'text', 'Python 全栈工程师是 16 周项目制课程，覆盖 Python、FastAPI、MySQL 与部署，春季周末班正在招生。', NULL, 'course_consult', 0.89, 600192, 'tr_a0c49e7b52', NULL, '[{"sourceType":"business","sourceId":"9002","title":"课程 Python 全栈工程师"}]', '["查看班次","咨询报名"]', 1, '2026-12-06 18:31:12', '2026-12-06 18:31:12');
INSERT OR IGNORE INTO cs_message (id, session_id, role, message_type, content, content_json, intent_code, confidence, task_id, trace_id, client_message_id, references_json, suggestions_json, yn, created_at, updated_at) VALUES (500139, 100003, 'user', 'text', '我要转人工。', NULL, 'human_handoff', 0.93, NULL, 'tr_5d81e0ff34', 'c-20261206-0021', '[]', '[]', 1, '2026-12-06 20:04:10', '2026-12-06 20:04:10');
INSERT OR IGNORE INTO cs_message (id, session_id, role, message_type, content, content_json, intent_code, confidence, task_id, trace_id, client_message_id, references_json, suggestions_json, yn, created_at, updated_at) VALUES (500140, 100003, 'assistant', 'text', '已为你创建售后工单，客服会结合对话摘要跟进。', NULL, 'human_handoff', 0.93, NULL, 'tr_5d81e0ff34', NULL, '[]', '["查看工单状态","结束会话"]', 1, '2026-12-06 20:04:20', '2026-12-06 20:04:20');
INSERT OR IGNORE INTO cs_message (id, session_id, role, message_type, content, content_json, intent_code, confidence, task_id, trace_id, client_message_id, references_json, suggestions_json, yn, created_at, updated_at) VALUES (500141, 100004, 'user', 'text', '可以开具增值税专用发票吗？', NULL, 'policy_faq', 0.72, NULL, 'tr_9c02a7b18d', 'c-20261206-0018', '[]', '[]', 1, '2026-12-06 19:58:44', '2026-12-06 19:58:44');
INSERT OR IGNORE INTO cs_message (id, session_id, role, message_type, content, content_json, intent_code, confidence, task_id, trace_id, client_message_id, references_json, suggestions_json, yn, created_at, updated_at) VALUES (500142, 100004, 'assistant', 'text', '当前没有可关联的订单明细，工单无法落单。请通过官方人工渠道联系客服。', NULL, 'policy_faq', 0.72, NULL, 'tr_9c02a7b18d', NULL, '[]', '["联系人工"]', 1, '2026-12-06 19:58:51', '2026-12-06 19:58:51');

-- 意图轨迹（raw_text 含用户输入，管理端展示需脱敏）
INSERT OR IGNORE INTO cs_intent_log (id, session_id, message_id, raw_text, candidates_json, chosen_intent, confidence, route, model, latency_ms, rule_override_reason, created_at) VALUES (1, 100001, 500127, '孩子春季时间冲突了，这门课想申请退款。', '[{"intent":"refund_request","confidence":0.94},{"intent":"policy_faq","confidence":0.41}]', 'refund_request', 0.94, 'task', 'claude-sonnet-5-5', 324, NULL, '2026-12-06 20:42:51');
INSERT OR IGNORE INTO cs_intent_log (id, session_id, message_id, raw_text, candidates_json, chosen_intent, confidence, route, model, latency_ms, rule_override_reason, created_at) VALUES (2, 100001, 500129, '原因选时间冲突，全额退。', '[{"intent":"refund_request","confidence":0.96}]', 'refund_request', 0.96, 'task', 'claude-sonnet-5-5', 198, '规则命中订单号与退款关键词', '2026-12-06 20:44:02');
INSERT OR IGNORE INTO cs_intent_log (id, session_id, message_id, raw_text, candidates_json, chosen_intent, confidence, route, model, latency_ms, rule_override_reason, created_at) VALUES (3, 100002, 500131, '我在 2026 春季直播 1 班的学习进度怎么样？', '[{"intent":"learning_progress","confidence":0.91},{"intent":"course_consult","confidence":0.33}]', 'learning_progress', 0.91, 'task', 'claude-sonnet-5-5', 286, NULL, '2026-12-06 20:19:50');
INSERT OR IGNORE INTO cs_intent_log (id, session_id, message_id, raw_text, candidates_json, chosen_intent, confidence, route, model, latency_ms, rule_override_reason, created_at) VALUES (4, 100005, 500133, '我要退款，订单 ORD202511200033。', '[{"intent":"refund_request","confidence":0.81},{"intent":"order_query","confidence":0.18}]', 'refund_request', 0.81, 'task', 'claude-haiku-5-5', 412, '降级模型处理', '2026-12-06 19:15:20');
INSERT OR IGNORE INTO cs_intent_log (id, session_id, message_id, raw_text, candidates_json, chosen_intent, confidence, route, model, latency_ms, rule_override_reason, created_at) VALUES (5, 100006, 500135, '帮我查一下订单 ORD202512150007。', '[{"intent":"order_query","confidence":0.95}]', 'order_query', 0.95, 'task', 'claude-sonnet-5-5', 221, NULL, '2026-12-06 18:52:20');
INSERT OR IGNORE INTO cs_intent_log (id, session_id, message_id, raw_text, candidates_json, chosen_intent, confidence, route, model, latency_ms, rule_override_reason, created_at) VALUES (6, 100007, 500137, 'Python 全栈课程是什么情况？', '[{"intent":"course_consult","confidence":0.89},{"intent":"policy_faq","confidence":0.22}]', 'course_consult', 0.89, 'task', 'claude-sonnet-5-5', 260, NULL, '2026-12-06 18:31:05');
INSERT OR IGNORE INTO cs_intent_log (id, session_id, message_id, raw_text, candidates_json, chosen_intent, confidence, route, model, latency_ms, rule_override_reason, created_at) VALUES (7, 100003, 500139, '我要转人工。', '[{"intent":"human_handoff","confidence":0.93}]', 'human_handoff', 0.93, 'handoff', 'claude-sonnet-5-5', 96, '强关键词命中', '2026-12-06 20:04:10');
INSERT OR IGNORE INTO cs_intent_log (id, session_id, message_id, raw_text, candidates_json, chosen_intent, confidence, route, model, latency_ms, rule_override_reason, created_at) VALUES (8, 100004, 500141, '可以开具增值税专用发票吗？', '[{"intent":"policy_faq","confidence":0.72},{"intent":"kb_query","confidence":0.48}]', 'policy_faq', 0.72, 'faq', 'claude-sonnet-5-5', 342, NULL, '2026-12-06 19:58:44');

-- 满意度反馈
INSERT OR IGNORE INTO cs_feedback (id, session_id, message_id, score, comment, yn, created_at) VALUES (1, 100002, 500132, 5, '回答很清楚，学习进度一眼就能看到。', 1, '2026-12-06 20:26:17');
INSERT OR IGNORE INTO cs_feedback (id, session_id, message_id, score, comment, yn, created_at) VALUES (2, 100003, 500140, 4, '转人工很快，希望工单进度能再及时一点。', 1, '2026-12-06 20:07:20');
INSERT OR IGNORE INTO cs_feedback (id, session_id, message_id, score, comment, yn, created_at) VALUES (3, 100006, 500136, 5, '订单信息准确。', 1, '2026-12-06 18:55:16');

-- 转人工记录（ticket_id/ticket_no 来自 edu-data）
INSERT OR IGNORE INTO cs_handoff_record (id, handoff_no, session_id, task_id, reason, ticket_id, ticket_no, ticket_type, status, summary, trace_id, created_at) VALUES (1, 'HO-20261206-0084', 100003, NULL, '用户明确要求人工客服', 88001, 'TK202612060084', 'complaint', 'created', '用户对课程提醒频率不满，希望由人工回访。', 'tr_5d81e0ff34', '2026-12-06 20:04:20');
INSERT OR IGNORE INTO cs_handoff_record (id, handoff_no, session_id, task_id, reason, ticket_id, ticket_no, ticket_type, status, summary, trace_id, created_at) VALUES (2, 'HO-20261206-0086', 100004, NULL, '发票抬头问题，无订单明细可关联', NULL, NULL, NULL, 'no_ticket', '用户咨询能否开具增值税专用发票；系统返回人工联系方式。', 'tr_9c02a7b18d', '2026-12-06 19:58:51');
INSERT OR IGNORE INTO cs_handoff_record (id, handoff_no, session_id, task_id, reason, ticket_id, ticket_no, ticket_type, status, summary, trace_id, created_at) VALUES (3, 'HO-20261206-0081', 100005, 600188, '退款金额与用户预期不一致', 88002, 'TK202612060081', 'refund', 'created', '订单部分课次已消耗，用户对可退金额存在疑问。', 'tr_71bd3f8820', '2026-12-06 19:26:46');

-- 外部调用日志（业务 API、LLM、embedding）
INSERT OR IGNORE INTO cs_api_call_log (id, session_id, task_id, trace_id, call_type, method, path, status_code, error_code, latency_ms, idempotency_key, provider, model_name, prompt_tokens, completion_tokens, degraded, created_at) VALUES (1, 100001, 600214, 'tr_8f3a91c2e7', 'business_api', 'GET', '/api/v1/orders?orderNo=ORD202601010001', 200, NULL, 241, NULL, NULL, NULL, NULL, NULL, 0, '2026-12-06 20:42:54');
INSERT OR IGNORE INTO cs_api_call_log (id, session_id, task_id, trace_id, call_type, method, path, status_code, error_code, latency_ms, idempotency_key, provider, model_name, prompt_tokens, completion_tokens, degraded, created_at) VALUES (2, 100001, 600214, 'tr_8f3a91c2e7', 'business_api', 'GET', '/api/v1/order-items/71001/refund-eligibility', 200, NULL, 188, NULL, NULL, NULL, NULL, NULL, 0, '2026-12-06 20:42:57');
INSERT OR IGNORE INTO cs_api_call_log (id, session_id, task_id, trace_id, call_type, method, path, status_code, error_code, latency_ms, idempotency_key, provider, model_name, prompt_tokens, completion_tokens, degraded, created_at) VALUES (3, 100001, 600214, 'tr_8f3a91c2e7', 'llm', 'POST', '/v1/messages', 200, NULL, 1284, NULL, 'Anthropic', 'claude-sonnet-5-5', 1086, 198, 0, '2026-12-06 20:42:59');
INSERT OR IGNORE INTO cs_api_call_log (id, session_id, task_id, trace_id, call_type, method, path, status_code, error_code, latency_ms, idempotency_key, provider, model_name, prompt_tokens, completion_tokens, degraded, created_at) VALUES (4, 100001, 600214, 'tr_8f3a91c2e7', 'business_api', 'GET', '/api/v1/me/cohorts', 200, NULL, 176, NULL, NULL, NULL, NULL, NULL, 0, '2026-12-06 20:42:55');
INSERT OR IGNORE INTO cs_api_call_log (id, session_id, task_id, trace_id, call_type, method, path, status_code, error_code, latency_ms, idempotency_key, provider, model_name, prompt_tokens, completion_tokens, degraded, created_at) VALUES (5, 100005, 600188, 'tr_71bd3f8820', 'business_api', 'GET', '/api/v1/orders?orderNo=ORD202511200033', 504, 'CS_BUSINESS_API_TIMEOUT', 3001, NULL, NULL, NULL, NULL, NULL, 0, '2026-12-06 19:15:23');
INSERT OR IGNORE INTO cs_api_call_log (id, session_id, task_id, trace_id, call_type, method, path, status_code, error_code, latency_ms, idempotency_key, provider, model_name, prompt_tokens, completion_tokens, degraded, created_at) VALUES (6, 100002, 600190, 'tr_2b7c40aa91', 'business_api', 'GET', '/api/v1/me/cohorts/30001/progress', 200, NULL, 210, NULL, NULL, NULL, NULL, NULL, 0, '2026-12-06 20:19:52');
INSERT OR IGNORE INTO cs_api_call_log (id, session_id, task_id, trace_id, call_type, method, path, status_code, error_code, latency_ms, idempotency_key, provider, model_name, prompt_tokens, completion_tokens, degraded, created_at) VALUES (7, 100001, 600214, 'tr_8f3a91c2e7', 'embedding', 'POST', '/v1/embeddings', 200, NULL, 46, NULL, '兼容 OpenAI', 'bge-m3', 128, NULL, 0, '2026-12-06 20:42:53');

-- 幂等记录示例（已过期，供清理任务演示）
INSERT OR IGNORE INTO cs_idempotency_record (idempotency_key, scope, request_hash, response_json, status, expires_at, created_at, updated_at) VALUES ('refund:71018:20261205:001', 'refund.create', 'sha256:demo:71018:20261205', '{"refundNo":"RF202612050004","status":"pending"}', 'succeeded', '2026-12-06 10:22:00', '2026-12-05 10:22:00', '2026-12-05 10:22:00');

-- 日聚合指标（看板演示数据）
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-11-30', 'sessions_total', 'all', 'all', 1480.0, 1480, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-11-30', 'messages_total', 'all', 'all', 8880.0, 8880, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-11-30', 'active_users', 'all', 'all', 520.0, 520, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-11-30', 'containment_rate', 'all', 'all', 71.8, 1480, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-11-30', 'task_completion_rate', 'all', 'all', 84.8, 1480, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-11-30', 'handoff_rate', 'all', 'all', 13.2, 1480, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-11-30', 'first_token_p95_ms', 'all', 'all', 1620.0, 1480, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-11-30', 'e2e_p95_ms', 'all', 'all', 5200.0, 1480, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-11-30', 'faq_hit_rate', 'all', 'all', 79.8, 1480, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-11-30', 'csat_avg', 'all', 'all', 4.3, 1480, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-11-30', 'llm_error_rate', 'all', 'all', 1.2, 1480, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-11-30', 'degradation_total', 'all', 'all', 28.0, 1480, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-11-30', 'token_usage_total', 'all', 'all', 1180000.0, 1480, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-01', 'sessions_total', 'all', 'all', 1620.0, 1620, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-01', 'messages_total', 'all', 'all', 9720.0, 9720, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-01', 'active_users', 'all', 'all', 570.0, 570, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-01', 'containment_rate', 'all', 'all', 72.4, 1620, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-01', 'task_completion_rate', 'all', 'all', 85.2, 1620, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-01', 'handoff_rate', 'all', 'all', 13.0, 1620, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-01', 'first_token_p95_ms', 'all', 'all', 1550.0, 1620, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-01', 'e2e_p95_ms', 'all', 'all', 5100.0, 1620, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-01', 'faq_hit_rate', 'all', 'all', 80.2, 1620, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-01', 'csat_avg', 'all', 'all', 4.3, 1620, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-01', 'llm_error_rate', 'all', 'all', 1.1, 1620, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-01', 'degradation_total', 'all', 'all', 25.0, 1620, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-01', 'token_usage_total', 'all', 'all', 1220000.0, 1620, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-02', 'sessions_total', 'all', 'all', 1715.0, 1715, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-02', 'messages_total', 'all', 'all', 10290.0, 10290, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-02', 'active_users', 'all', 'all', 590.0, 590, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-02', 'containment_rate', 'all', 'all', 72.9, 1715, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-02', 'task_completion_rate', 'all', 'all', 85.6, 1715, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-02', 'handoff_rate', 'all', 'all', 12.8, 1715, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-02', 'first_token_p95_ms', 'all', 'all', 1480.0, 1715, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-02', 'e2e_p95_ms', 'all', 'all', 5000.0, 1715, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-02', 'faq_hit_rate', 'all', 'all', 80.9, 1715, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-02', 'csat_avg', 'all', 'all', 4.35, 1715, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-02', 'llm_error_rate', 'all', 'all', 0.9, 1715, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-02', 'degradation_total', 'all', 'all', 24.0, 1715, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-02', 'token_usage_total', 'all', 'all', 1260000.0, 1715, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-03', 'sessions_total', 'all', 'all', 1688.0, 1688, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-03', 'messages_total', 'all', 'all', 10128.0, 10128, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-03', 'active_users', 'all', 'all', 580.0, 580, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-03', 'containment_rate', 'all', 'all', 73.1, 1688, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-03', 'task_completion_rate', 'all', 'all', 85.4, 1688, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-03', 'handoff_rate', 'all', 'all', 13.1, 1688, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-03', 'first_token_p95_ms', 'all', 'all', 1420.0, 1688, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-03', 'e2e_p95_ms', 'all', 'all', 4900.0, 1688, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-03', 'faq_hit_rate', 'all', 'all', 81.1, 1688, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-03', 'csat_avg', 'all', 'all', 4.3, 1688, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-03', 'llm_error_rate', 'all', 'all', 1.0, 1688, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-03', 'degradation_total', 'all', 'all', 26.0, 1688, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-03', 'token_usage_total', 'all', 'all', 1240000.0, 1688, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-04', 'sessions_total', 'all', 'all', 1860.0, 1860, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-04', 'messages_total', 'all', 'all', 11160.0, 11160, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-04', 'active_users', 'all', 'all', 640.0, 640, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-04', 'containment_rate', 'all', 'all', 73.8, 1860, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-04', 'task_completion_rate', 'all', 'all', 86.0, 1860, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-04', 'handoff_rate', 'all', 'all', 12.7, 1860, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-04', 'first_token_p95_ms', 'all', 'all', 1450.0, 1860, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-04', 'e2e_p95_ms', 'all', 'all', 4950.0, 1860, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-04', 'faq_hit_rate', 'all', 'all', 81.6, 1860, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-04', 'csat_avg', 'all', 'all', 4.4, 1860, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-04', 'llm_error_rate', 'all', 'all', 0.8, 1860, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-04', 'degradation_total', 'all', 'all', 22.0, 1860, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-04', 'token_usage_total', 'all', 'all', 1320000.0, 1860, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-05', 'sessions_total', 'all', 'all', 1925.0, 1925, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-05', 'messages_total', 'all', 'all', 11550.0, 11550, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-05', 'active_users', 'all', 'all', 660.0, 660, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-05', 'containment_rate', 'all', 'all', 74.2, 1925, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-05', 'task_completion_rate', 'all', 'all', 86.1, 1925, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-05', 'handoff_rate', 'all', 'all', 12.6, 1925, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-05', 'first_token_p95_ms', 'all', 'all', 1380.0, 1925, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-05', 'e2e_p95_ms', 'all', 'all', 4850.0, 1925, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-05', 'faq_hit_rate', 'all', 'all', 82.0, 1925, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-05', 'csat_avg', 'all', 'all', 4.4, 1925, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-05', 'llm_error_rate', 'all', 'all', 0.7, 1925, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-05', 'degradation_total', 'all', 'all', 21.0, 1925, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-05', 'token_usage_total', 'all', 'all', 1360000.0, 1925, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-06', 'sessions_total', 'all', 'all', 2192.0, 2192, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-06', 'messages_total', 'all', 'all', 13152.0, 13152, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-06', 'active_users', 'all', 'all', 751.0, 751, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-06', 'containment_rate', 'all', 'all', 74.6, 2192, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-06', 'task_completion_rate', 'all', 'all', 86.2, 2192, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-06', 'handoff_rate', 'all', 'all', 12.4, 2192, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-06', 'first_token_p95_ms', 'all', 'all', 1340.0, 2192, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-06', 'e2e_p95_ms', 'all', 'all', 4800.0, 2192, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-06', 'faq_hit_rate', 'all', 'all', 82.3, 2192, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-06', 'csat_avg', 'all', 'all', 4.4, 2192, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-06', 'llm_error_rate', 'all', 'all', 0.6, 2192, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-06', 'degradation_total', 'all', 'all', 23.0, 2192, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-06', 'token_usage_total', 'all', 'all', 1480000.0, 2192, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-06', 'intent_sessions_total', 'intent', 'course_consult', 4045.0, 4045, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-06', 'intent_sessions_total', 'intent', 'order_query', 3095.0, 3095, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-06', 'intent_sessions_total', 'intent', 'learning_progress', 2022.0, 2022, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-06', 'intent_sessions_total', 'intent', 'policy_faq', 1448.0, 1448, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-06', 'intent_sessions_total', 'intent', 'refund_request', 973.0, 973, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-06', 'intent_sessions_total', 'intent', 'chitchat', 374.0, 374, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-06', 'intent_sessions_total', 'intent', 'human_handoff', 524.0, 524, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-06', 'task_completion_rate', 'task_type', 'order_query', 94.2, 3095, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-06', 'task_completion_rate', 'task_type', 'learning_progress', 91.5, 2022, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-06', 'task_completion_rate', 'task_type', 'course_consult', 88.7, 4045, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-06', 'task_completion_rate', 'task_type', 'ticket_create', 82.1, 486, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-06', 'task_completion_rate', 'task_type', 'refund_request', 76.4, 973, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-06', 'handoff_reasons_total', 'reason', 'user_request', 204.0, 204, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-06', 'handoff_reasons_total', 'reason', 'business_api_failure', 113.0, 113, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-06', 'handoff_reasons_total', 'reason', 'clarify_exhausted', 91.0, 91, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-06', 'handoff_reasons_total', 'reason', 'write_failure', 64.0, 64, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-06', 'handoff_reasons_total', 'reason', 'complaint', 43.0, 43, '2026-12-06 21:00:00', '2026-12-06 21:00:00');
INSERT OR IGNORE INTO cs_metric_daily (metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count, created_at, updated_at) VALUES ('2026-12-06', 'handoff_reasons_total', 'reason', 'other', 21.0, 21, '2026-12-06 21:00:00', '2026-12-06 21:00:00');

-- 后台审计日志（只追加，不修改）
INSERT OR IGNORE INTO cs_admin_audit_log (id, audit_no, admin_user_id, action, target_type, target_id, before_json, after_json, result, error_message, ip, user_agent, created_at) VALUES (1, 'A-20261206-0642', 1, '发布知识库文章', 'kb_article', '301', '{"edit_status":"submitted","current_version_id":"v2","index_status":"indexed"}', '{"edit_status":"published","current_version_id":"v3","index_status":"pending"}', 'success', NULL, '10.20.4.18', 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)', '2026-12-06 17:24:02');
INSERT OR IGNORE INTO cs_admin_audit_log (id, audit_no, admin_user_id, action, target_type, target_id, before_json, after_json, result, error_message, ip, user_agent, created_at) VALUES (2, 'A-20261206-0641', 2, '提交发布', 'kb_article', '301', '{"edit_status":"draft"}', '{"edit_status":"submitted"}', 'success', NULL, '10.20.4.31', 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)', '2026-12-06 17:22:10');
INSERT OR IGNORE INTO cs_admin_audit_log (id, audit_no, admin_user_id, action, target_type, target_id, before_json, after_json, result, error_message, ip, user_agent, created_at) VALUES (3, 'A-20261206-0638', 1, '发布任务流程', 'flow', 'refund_request', '{"version":"v3"}', '{"version":"v4","confirmPolicy":"required"}', 'success', NULL, '10.20.4.18', 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)', '2026-12-06 16:10:44');
INSERT OR IGNORE INTO cs_admin_audit_log (id, audit_no, admin_user_id, action, target_type, target_id, before_json, after_json, result, error_message, ip, user_agent, created_at) VALUES (4, 'A-20261206-0634', 2, '发布 FAQ', 'faq', '802', '{"status":"draft"}', NULL, 'denied', 'PERMISSION_DENIED：运营人员无发布权限', '10.20.4.31', 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)', '2026-12-06 15:48:19');
INSERT OR IGNORE INTO cs_admin_audit_log (id, audit_no, admin_user_id, action, target_type, target_id, before_json, after_json, result, error_message, ip, user_agent, created_at) VALUES (5, 'A-20261206-0629', 1, '更新模型配置', 'model_config', 'llm.chat.default', '{"model":"claude-sonnet-5-5","api_key":"已更新"}', '{"model":"claude-sonnet-5-5","api_key":"已更新","temperature":0.3}', 'success', NULL, '10.20.4.18', 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)', '2026-12-06 14:32:05');
INSERT OR IGNORE INTO cs_admin_audit_log (id, audit_no, admin_user_id, action, target_type, target_id, before_json, after_json, result, error_message, ip, user_agent, created_at) VALUES (6, 'A-20261206-0617', 3, '导入 FAQ（CSV）', 'faq_import', 'faq-import-20261206.csv', NULL, '{"total":10,"success":8,"failed":2}', 'partial', '2 行校验失败，未写入', '10.20.4.52', 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)', '2026-12-06 12:05:37');
INSERT OR IGNORE INTO cs_admin_audit_log (id, audit_no, admin_user_id, action, target_type, target_id, before_json, after_json, result, error_message, ip, user_agent, created_at) VALUES (7, 'A-20261206-0609', 4, '查看脱敏会话', 'session', 'CS202612060001', NULL, NULL, 'success', NULL, '10.20.7.9', 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)', '2026-12-06 11:20:18');
INSERT OR IGNORE INTO cs_admin_audit_log (id, audit_no, admin_user_id, action, target_type, target_id, before_json, after_json, result, error_message, ip, user_agent, created_at) VALUES (8, 'A-20261206-0588', 1, '创建后台账号', 'admin_user', 'hanmei', NULL, '{"username":"hanmei","role":"operator","status":"active"}', 'success', NULL, '10.20.4.18', 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)', '2026-12-06 10:02:55');
INSERT OR IGNORE INTO cs_admin_audit_log (id, audit_no, admin_user_id, action, target_type, target_id, before_json, after_json, result, error_message, ip, user_agent, created_at) VALUES (9, 'A-20261206-0571', 2, '编辑草稿', 'kb_article', '305', '{"edit_status":"draft","words":612}', '{"edit_status":"draft","words":704}', 'success', NULL, '10.20.4.31', 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)', '2026-12-06 09:47:12');

-- 重建 FTS5 external content 索引，确保 seed 数据可检索
INSERT INTO cs_kb_chunk_fts(cs_kb_chunk_fts) VALUES('rebuild');
INSERT INTO cs_faq_fts(cs_faq_fts) VALUES('rebuild');
INSERT INTO cs_faq_variant_fts(cs_faq_variant_fts) VALUES('rebuild');

COMMIT;

-- 初始化数据结束
