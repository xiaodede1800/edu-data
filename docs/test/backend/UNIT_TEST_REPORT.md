# 教育智能客服系统 · 后端单元测试报告

- 报告生成时间：2026-12-06 23:20:13.631947+08:00
- 测试框架：pytest 9.2.0 / Python 3.13.7
- 数据环境：SQLite（每次用例重建 schema + seed）、fake edu-data、mock LLM
- 执行命令：`python -m pytest`（JUnit XML 由 `--junitxml` 生成）

## 一、结果概览

| 指标 | 数量 |
|------|------|
| 用例总数 | 171 |
| 通过 | 171 |
| 失败 | 0 |
| 错误 | 0 |
| 跳过 | 0 |
| 总耗时 | 19.60s |

**结论：全部用例通过。**

## 二、按模块统计

| 模块 | 用例数 | 通过 | 失败 | 错误 | 跳过 | 耗时 |
|------|--------|------|------|------|------|------|
| 后台管理 API | 20 | 20 | 0 | 0 | 0 | 7.59s |
| 认证与权限 | 20 | 20 | 0 | 0 | 0 | 4.96s |
| 对话编排 | 15 | 15 | 0 | 0 | 0 | 1.62s |
| edu-data 契约 | 17 | 17 | 0 | 0 | 0 | 0.01s |
| 健康检查与配置 | 11 | 11 | 0 | 0 | 0 | 0.36s |
| 意图识别 | 20 | 20 | 0 | 0 | 0 | 0.01s |
| 退款任务流 | 8 | 8 | 0 | 0 | 0 | 0.94s |
| 检索服务 | 11 | 11 | 0 | 0 | 0 | 0.72s |
| 安全与可观测性 | 13 | 13 | 0 | 0 | 0 | 0.06s |
| 会话与消息 API | 20 | 20 | 0 | 0 | 0 | 1.82s |
| SSE 与指标 | 5 | 5 | 0 | 0 | 0 | 0.32s |
| 任务引擎 | 7 | 7 | 0 | 0 | 0 | 0.61s |
| 工单任务流 | 4 | 4 | 0 | 0 | 0 | 0.46s |

## 三、覆盖范围

| 模块 | 覆盖内容 |
|------|----------|
| 后台管理 API | KB/FAQ/流程/模型/指标/会话轨迹/审计/账号 |
| 认证与权限 | 学生会话 token、后台登录锁定、RBAC、越权访问 |
| 对话编排 | 订单、课程、学习进度、FAQ/KB、转人工、任务栈 |
| edu-data 契约 | 用户/订单/退款/工单/进度、幂等与越权约束 |
| 健康检查与配置 | 配置校验、SQLite 建库/种子、健康探针 |
| 意图识别 | 规则分类、实体抽取、追问澄清、任务延续/切换 |
| 退款任务流 | 槽位收集、金额校验、多明细选择、重复拦截、取消 |
| 检索服务 | FAQ/KB FTS、LIKE 兜底、草稿/下线过滤、引用与注入防护 |
| 安全与可观测性 | 脱敏、密钥加解密、工具白名单、trace、审计、限流 |
| 会话与消息 API | 建会话、历史、分页、幂等、业务对象、转人工、关闭 |
| SSE 与指标 | SSE 事件协议、消息落库、外部调用日志、内存指标 |
| 任务引擎 | 流程发布校验、挂起/恢复、栈上限、执行中取消 |
| 工单任务流 | 投诉/售后工单、订单关联、多课程选择、确认与取消 |

## 四、用例明细

### 后台管理 API（tests.test_admin_api）

| # | 用例 | 结果 | 耗时 |
|---|------|------|------|
| 1 | `test_kb_category_crud` | 通过 | 314 ms |
| 2 | `test_kb_category_delete_blocked_when_articles_exist` | 通过 | 274 ms |
| 3 | `test_kb_article_lifecycle` | 通过 | 291 ms |
| 4 | `test_operator_cannot_publish_article` | 通过 | 470 ms |
| 5 | `test_faq_lifecycle_and_export` | 通过 | 298 ms |
| 6 | `test_faq_import_csv` | 通过 | 262 ms |
| 7 | `test_retrieval_test_endpoint` | 通过 | 343 ms |
| 8 | `test_retrieval_test_requires_query` | 通过 | 363 ms |
| 9 | `test_flow_lifecycle` | 通过 | 350 ms |
| 10 | `test_flow_publish_validates_required_prompt` | 通过 | 374 ms |
| 11 | `test_flow_rollback` | 通过 | 366 ms |
| 12 | `test_model_configs_are_masked` | 通过 | 329 ms |
| 13 | `test_model_config_update_and_health` | 通过 | 414 ms |
| 14 | `test_metrics_overview` | 通过 | 351 ms |
| 15 | `test_admin_session_list_and_traces` | 通过 | 368 ms |
| 16 | `test_admin_session_delete_is_soft` | 通过 | 380 ms |
| 17 | `test_handoff_list` | 通过 | 349 ms |
| 18 | `test_audit_logs_capture_admin_actions` | 通过 | 646 ms |
| 19 | `test_admin_users_lifecycle` | 通过 | 697 ms |
| 20 | `test_operator_cannot_manage_users` | 通过 | 348 ms |

### 认证与权限（tests.test_auth）

| # | 用例 | 结果 | 耗时 |
|---|------|------|------|
| 1 | `test_create_session_requires_demo_code` | 通过 | 116 ms |
| 2 | `test_create_session_rejects_non_whitelisted_user` | 通过 | 70 ms |
| 3 | `test_session_routes_require_bearer` | 通过 | 80 ms |
| 4 | `test_invalid_bearer_rejected` | 通过 | 49 ms |
| 5 | `test_session_token_is_bound_to_session` | 通过 | 86 ms |
| 6 | `test_cross_user_session_access_is_denied` | 通过 | 109 ms |
| 7 | `test_session_token_refresh` | 通过 | 92 ms |
| 8 | `test_refresh_other_session_token_denied` | 通过 | 81 ms |
| 9 | `test_admin_login_success` | 通过 | 334 ms |
| 10 | `test_admin_login_wrong_password` | 通过 | 349 ms |
| 11 | `test_disabled_admin_cannot_login` | 通过 | 105 ms |
| 12 | `test_admin_account_locks_after_failures` | 通过 | 1452 ms |
| 13 | `test_admin_me` | 通过 | 380 ms |
| 14 | `test_admin_logout` | 通过 | 336 ms |
| 15 | `test_operator_cannot_access_admin_only_routes` | 通过 | 368 ms |
| 16 | `test_auditor_cannot_access_kb_routes` | 通过 | 318 ms |
| 17 | `test_auditor_can_read_audit_logs_and_metrics` | 通过 | 373 ms |
| 18 | `test_malformed_admin_token_rejected` | 通过 | 79 ms |
| 19 | `test_session_token_cannot_access_admin_routes` | 通过 | 75 ms |
| 20 | `test_close_session_then_send_is_rejected` | 通过 | 103 ms |

### 对话编排（tests.test_conversation）

| # | 用例 | 结果 | 耗时 |
|---|------|------|------|
| 1 | `test_order_query_flow` | 通过 | 109 ms |
| 2 | `test_order_query_disambiguation` | 通过 | 112 ms |
| 3 | `test_order_query_retry_then_fail` | 通过 | 123 ms |
| 4 | `test_course_consult_flow` | 通过 | 115 ms |
| 5 | `test_learning_progress_flow` | 通过 | 86 ms |
| 6 | `test_policy_faq_answer_has_citation` | 通过 | 106 ms |
| 7 | `test_kb_answer_falls_back_from_faq` | 通过 | 136 ms |
| 8 | `test_chitchat_reply_offers_entry_points` | 通过 | 93 ms |
| 9 | `test_ambiguous_message_returns_clarify_options` | 通过 | 95 ms |
| 10 | `test_handoff_creates_ticket_with_order_context` | 通过 | 102 ms |
| 11 | `test_business_object_cohort_message` | 通过 | 117 ms |
| 12 | `test_switching_task_suspends_and_resumes` | 通过 | 96 ms |
| 13 | `test_resumed_refund_keeps_awaiting_slot` | 通过 | 125 ms |
| 14 | `test_cancel_active_task_by_message` | 通过 | 98 ms |
| 15 | `test_cancel_task_via_api` | 通过 | 103 ms |

### edu-data 契约（tests.test_edudata_fake）

| # | 用例 | 结果 | 耗时 |
|---|------|------|------|
| 1 | `test_get_me` | 通过 | 1 ms |
| 2 | `test_get_me_disabled_user` | 通过 | 1 ms |
| 3 | `test_list_orders_filters_by_user_and_number` | 通过 | 1 ms |
| 4 | `test_cross_user_order_access_is_denied` | 通过 | 1 ms |
| 5 | `test_order_items_have_student` | 通过 | 0 ms |
| 6 | `test_refund_eligibility` | 通过 | 0 ms |
| 7 | `test_unpaid_item_is_not_refundable` | 通过 | 0 ms |
| 8 | `test_create_refund_is_idempotent` | 通过 | 0 ms |
| 9 | `test_idempotency_key_conflict` | 通过 | 0 ms |
| 10 | `test_duplicate_pending_refund_is_rejected` | 通过 | 1 ms |
| 11 | `test_refund_amount_exceeded` | 通过 | 0 ms |
| 12 | `test_create_and_list_ticket` | 通过 | 0 ms |
| 13 | `test_ticket_requires_service_key` | 通过 | 0 ms |
| 14 | `test_ticket_student_mismatch` | 通过 | 0 ms |
| 15 | `test_learning_progress` | 通过 | 0 ms |
| 16 | `test_validate_business_object` | 通过 | 0 ms |
| 17 | `test_handoff_contact` | 通过 | 0 ms |

### 健康检查与配置（tests.test_health_config）

| # | 用例 | 结果 | 耗时 |
|---|------|------|------|
| 1 | `test_health_live` | 通过 | 95 ms |
| 2 | `test_health_ready_reports_schema` | 通过 | 68 ms |
| 3 | `test_health_version` | 通过 | 52 ms |
| 4 | `test_root_endpoint` | 通过 | 61 ms |
| 5 | `test_settings_rejects_invalid_env` | 通过 | 1 ms |
| 6 | `test_settings_rejects_invalid_edu_mode` | 通过 | 1 ms |
| 7 | `test_settings_rejects_invalid_llm_mode` | 通过 | 1 ms |
| 8 | `test_settings_parses_lists_and_paths` | 通过 | 1 ms |
| 9 | `test_database_bootstrap_creates_seed` | 通过 | 27 ms |
| 10 | `test_database_bootstrap_is_rerunnable` | 通过 | 50 ms |
| 11 | `test_schema_file_exists` | 通过 | 0 ms |

### 意图识别（tests.test_intent_classifier）

| # | 用例 | 结果 | 耗时 |
|---|------|------|------|
| 1 | `test_classify_core_intents[\u6211\u8981\u9000\u6b3e-refund_request]` | 通过 | 0 ms |
| 2 | `test_classify_core_intents[\u5e2e\u6211\u9000\u8d39-refund_request]` | 通过 | 1 ms |
| 3 | `test_classify_core_intents[\u9000\u6b3e\u591a\u4e45\u80fd\u5230\u8d26\uff1f-policy_faq]` | 通过 | 1 ms |
| 4 | `test_classify_core_intents[\u8f6c\u4eba\u5de5-human_handoff]` | 通过 | 1 ms |
| 5 | `test_classify_core_intents[\u5e2e\u6211\u67e5\u4e00\u4e0b\u8ba2\u5355 ORD202601010001-order_query]` | 通过 | 0 ms |
| 6 | `test_classify_core_intents[\u770b\u770b\u6211\u7684\u5b66\u4e60\u8fdb\u5ea6-learning_progress]` | 通过 | 0 ms |
| 7 | `test_classify_core_intents[\u6211\u60f3\u54a8\u8be2\u6625\u5b63\u8bfe\u7a0b-course_consult]` | 通过 | 1 ms |
| 8 | `test_classify_core_intents[\u6211\u60f3\u6295\u8bc9\uff0c\u89c6\u9891\u6253\u4e0d\u5f00-ticket_create]` | 通过 | 1 ms |
| 9 | `test_classify_core_intents[\u4f60\u597d-chitchat]` | 通过 | 1 ms |
| 10 | `test_unknown_text_needs_clarification` | 通过 | 0 ms |
| 11 | `test_refund_policy_is_not_a_refund_task` | 通过 | 0 ms |
| 12 | `test_negated_refund_is_not_refund_task` | 通过 | 0 ms |
| 13 | `test_order_number_entity_is_extracted` | 通过 | 0 ms |
| 14 | `test_refund_entities` | 通过 | 1 ms |
| 15 | `test_ticket_type_entities` | 通过 | 1 ms |
| 16 | `test_active_task_continuation_swallows_slot_text` | 通过 | 0 ms |
| 17 | `test_active_task_allows_explicit_switch` | 通过 | 0 ms |
| 18 | `test_handoff_is_never_swallowed_by_active_task` | 通过 | 1 ms |
| 19 | `test_confirm_and_cancel_helpers` | 通过 | 0 ms |
| 20 | `test_route_mapping` | 通过 | 0 ms |

### 退款任务流（tests.test_refund_flow）

| # | 用例 | 结果 | 耗时 |
|---|------|------|------|
| 1 | `test_refund_full_flow` | 通过 | 126 ms |
| 2 | `test_refund_partial_amount` | 通过 | 116 ms |
| 3 | `test_refund_amount_over_limit_is_rejected` | 通过 | 119 ms |
| 4 | `test_refund_multi_item_order_requires_item_choice` | 通过 | 108 ms |
| 5 | `test_refund_unpaid_item_is_rejected` | 通过 | 116 ms |
| 6 | `test_refund_unknown_order_fails` | 通过 | 99 ms |
| 7 | `test_refund_duplicate_after_submit_is_blocked` | 通过 | 131 ms |
| 8 | `test_refund_cancel_before_confirm_writes_nothing` | 通过 | 122 ms |

### 检索服务（tests.test_retrieval）

| # | 用例 | 结果 | 耗时 |
|---|------|------|------|
| 1 | `test_search_faq_exact_question` | 通过 | 82 ms |
| 2 | `test_search_faq_short_query_uses_like` | 通过 | 60 ms |
| 3 | `test_search_faq_ignores_draft` | 通过 | 67 ms |
| 4 | `test_search_faq_ignores_offline` | 通过 | 70 ms |
| 5 | `test_search_kb_returns_published_chunks` | 通过 | 61 ms |
| 6 | `test_search_kb_excludes_non_indexed_chunk` | 通过 | 62 ms |
| 7 | `test_search_combines_faq_and_kb` | 通过 | 55 ms |
| 8 | `test_no_hit_answer_is_explicit` | 通过 | 83 ms |
| 9 | `test_compose_faq_answer_includes_citation` | 通过 | 66 ms |
| 10 | `test_compose_kb_answer_marks_degraded_pipeline` | 通过 | 58 ms |
| 11 | `test_injection_text_in_faq_is_flagged` | 通过 | 60 ms |

### 安全与可观测性（tests.test_security_observability）

| # | 用例 | 结果 | 耗时 |
|---|------|------|------|
| 1 | `test_mask_phone` | 通过 | 0 ms |
| 2 | `test_mask_email` | 通过 | 1 ms |
| 3 | `test_mask_pii_covers_secrets_and_pii` | 通过 | 1 ms |
| 4 | `test_sanitize_fields_redacts_sensitive_keys` | 通过 | 1 ms |
| 5 | `test_tool_allowlist` | 通过 | 1 ms |
| 6 | `test_wrap_untrusted_removes_delimiter_collision` | 通过 | 1 ms |
| 7 | `test_detect_injection` | 通过 | 0 ms |
| 8 | `test_filter_model_output_redacts_secrets_and_internal_codes` | 通过 | 0 ms |
| 9 | `test_secret_encryption_roundtrip` | 通过 | 0 ms |
| 10 | `test_trace_context_and_span` | 通过 | 0 ms |
| 11 | `test_invalid_request_id_generates_trace` | 通过 | 0 ms |
| 12 | `test_rate_limiter_sliding_window` | 通过 | 0 ms |
| 13 | `test_audit_written_and_queryable` | 通过 | 58 ms |

### 会话与消息 API（tests.test_session_api）

| # | 用例 | 结果 | 耗时 |
|---|------|------|------|
| 1 | `test_create_session_returns_welcome_and_token` | 通过 | 68 ms |
| 2 | `test_list_sessions` | 通过 | 78 ms |
| 3 | `test_get_session_detail` | 通过 | 88 ms |
| 4 | `test_welcome_message_is_persisted` | 通过 | 73 ms |
| 5 | `test_send_message_persists_user_and_assistant_turns` | 通过 | 108 ms |
| 6 | `test_message_pagination` | 通过 | 95 ms |
| 7 | `test_empty_message_rejected` | 通过 | 74 ms |
| 8 | `test_too_long_message_rejected` | 通过 | 78 ms |
| 9 | `test_unsupported_message_type_rejected` | 通过 | 105 ms |
| 10 | `test_message_idempotency_returns_cached_turn` | 通过 | 100 ms |
| 11 | `test_duplicate_client_message_id_with_new_content_conflicts` | 通过 | 95 ms |
| 12 | `test_business_object_message_queries_order` | 通过 | 91 ms |
| 13 | `test_business_object_missing_id_is_rejected` | 通过 | 78 ms |
| 14 | `test_business_object_of_another_user_is_rejected` | 通过 | 116 ms |
| 15 | `test_session_state_reports_last_intent` | 通过 | 97 ms |
| 16 | `test_feedback_valid_score` | 通过 | 77 ms |
| 17 | `test_feedback_score_out_of_range` | 通过 | 83 ms |
| 18 | `test_handoff_without_order_records_request` | 通过 | 99 ms |
| 19 | `test_close_session_cancels_active_task` | 通过 | 113 ms |
| 20 | `test_rate_limit_sessions` | 通过 | 107 ms |

### SSE 与指标（tests.test_sse_and_observability）

| # | 用例 | 结果 | 耗时 |
|---|------|------|------|
| 1 | `test_sse_stream_emits_protocol_events` | 通过 | 88 ms |
| 2 | `test_sse_stream_includes_task_state` | 通过 | 84 ms |
| 3 | `test_sse_persists_messages` | 通过 | 82 ms |
| 4 | `test_api_call_log_writer` | 通过 | 67 ms |
| 5 | `test_metrics_registry` | 通过 | 0 ms |

### 任务引擎（tests.test_taskflow_engine）

| # | 用例 | 结果 | 耗时 |
|---|------|------|------|
| 1 | `test_start_task_requires_published_flow` | 通过 | 98 ms |
| 2 | `test_start_task_creates_event_and_session_link` | 通过 | 88 ms |
| 3 | `test_suspend_and_resume_keeps_awaiting_slot` | 通过 | 93 ms |
| 4 | `test_stack_limit_three` | 通过 | 83 ms |
| 5 | `test_cancel_executing_task_is_rejected` | 通过 | 72 ms |
| 6 | `test_cancel_task_clears_session_current_task` | 通过 | 101 ms |
| 7 | `test_initial_entities_prefill_refund_type` | 通过 | 75 ms |

### 工单任务流（tests.test_ticket_flow）

| # | 用例 | 结果 | 耗时 |
|---|------|------|------|
| 1 | `test_complaint_ticket_full_flow` | 通过 | 150 ms |
| 2 | `test_ticket_asks_for_type_first` | 通过 | 107 ms |
| 3 | `test_ticket_multi_item_order_requires_course_choice` | 通过 | 102 ms |
| 4 | `test_ticket_cancel_before_confirm` | 通过 | 99 ms |

## 五、测试环境说明

- 每个用例启动独立的 FastAPI `TestClient` 生命周期，并在同一 SQLite 文件上重建全部表与种子数据，避免用例间污染。
- 学生侧通过演示白名单用户 `1001/1002/1003` 与访问码 `DEMO-2026` 获取会话 token。
- 后台账号使用种子数据：`jiangwan`（admin）、`suye`（operator）、`guqing`（auditor），密码均为 `demo2026`。
- 业务数据由 `FakeEduData` 提供，覆盖用户、课程、班次、订单、退款、工单、学习进度及幂等约束。
- Windows 下 SQLite 文件句柄在 `engine.dispose()` 后仍可能被占用，测试夹具采用“删表重建”而非删除文件的方式重置数据库。

## 六、已知限制与未覆盖项

1. 未连接真实 MySQL 实例；MySQL 兼容性依据设计文档中的迁移映射，未在本轮自动化测试中验证。
2. `EDU_DATA_MODE=http` 的真实 edu-data 联调未纳入本轮测试，HTTP 客户端仅通过代码审查与 fake 契约覆盖。
3. LLM 仅测试 `mock` 模式；Anthropic / OpenAI 兼容适配器、超时与降级路径未做真实网络调用。
4. 未做并发、压测、长连接 SSE 断线重连与多实例限流测试（当前限流为单进程内存实现）。
5. 未覆盖真实短信/邮件、对象存储、监控上报等外部基础设施。
6. pytest 运行存在 1 条 Starlette 关于 `httpx` TestClient 的弃用告警，不影响用例结果。

## 七、本轮测试发现并修复的问题

| 问题 | 修复 |
|------|------|
| 退款任务在追问后丢失刚收集的槽位，导致反复追问订单号 | `_advance_*` 统一回写 `task["slots"]`，并补齐单明细订单的 `orderItemId/studentId` |
| 同一订单号命中多笔订单时，选择后仍重新按订单号查询，无法完成 | 选择分支改为按订单 ID 直接查询详情并结束任务 |
| 任务挂起后恢复时丢失 `__awaiting`，且默认追问订单号 | 恢复时保留等待槽位并按槽位话术追问 |
| 业务对象消息（如班次卡片）被意图澄清拦截 | 业务对象覆盖意图时同步清除 `needs_clarification` |
| 活动任务会吞掉“转人工”请求 | 分类器对 `human_handoff` 禁止任务延续 |
| 无订单上下文的转人工提示“工单无法落单”，体验不佳 | 改为记录转人工请求并给出人工联系方式 |
| 订单查询未采纳追问轮次中的新订单号 | 等待 `orderNo` 时用新实体覆盖旧值 |

> 原始 JUnit 结果：`junit-results.xml`（与本报告同目录）。
