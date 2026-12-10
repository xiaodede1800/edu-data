# PROJECT_PRD_V2 自动审核记录

| 项目 | 内容 |
|---|---|
| 审核对象 | `docs/prd/PROJECT_PRD_V2.md` v2.0 |
| 审核日期 | 2026-12-10 |
| 审核方式 | ① 独立 builder check（研发实现视角）；② PRD 内部一致性 / 现有实现核对 |
| 审核输入 | `PROJECT_PRD.md` v1.0、`PROJECT_PRD_V2.md`、`src/app/api/deps.py`、`src/app/api/admin.py`、`docs/design/ui/assets/js/common.js` |
| 审核结论 | 5 个 important、8 个 minor 已在本版处理；无 blocker；剩余决策请用户评审确认 |
| 用户审核 | **通过（2026-12-10）** |

> 本记录只记录自动审核发现与处置；用户已于 2026-12-10 审核通过，V2 与审核记录一并提交。

---

## 1. Builder Check（研发实现视角）

| 编号 | 发现 | 影响 | V2 处置 |
|---|---|---|---|
| B-1 | FAQ 的 `faq.edit` / `faq.delete` / `faq.import` 可以绕过 `faq.publish` / `faq.offline`：operator 可直接修改已发布 FAQ，导入还可携带 `status=published` | 发布权限形同虚设，AC-36/37 无法通过 | 已明确：operator 只能编辑/删除草稿或已下架 FAQ；已发布 FAQ 必须先由 admin 下架，再编辑/发布；CSV 导入只生成草稿；新增 `CS_FAQ_PUBLISHED_LOCKED`；`faq.edit/delete/import` 权限点说明同步收紧 |
| B-2 | KB 仍有权限/接口缺口：FR-8.2 要求文章删除但无 `kb.article.delete` 接口/权限点；分类启停/删除混在 `kb.category.edit`；auditor 的 `retrieval.test` 可读到未发布 KB/FAQ | 权限矩阵无法覆盖全部高风险动作，审计角色越界 | 已新增 `kb.article.delete`、`kb.category.status`、`kb.category.delete`，均仅 admin；补充 `DELETE /kb/articles/{id}`、`POST /kb/categories/{id}/status`、`DELETE /kb/categories/{id}`；分类表新增 `status`；auditor 移除 `retrieval.test`；运营/管理员检索测试仅返回已发布内容 |
| B-3 | 管理员删除被引用但无接口/权限点；`PUT /users/{id}` 仍可能接受 `status`/`password`，绕过 `admin_user.disable` / `admin_user.reset_password` | 一个接口对应多个权限点，矩阵测试通过但权限可被旁路 | 已明确 V2 不提供账号删除接口；最后管理员约束只针对停用/降级；`PUT /users/{id}` 仅显示名/角色，拒绝 `status`/`password`；停用与重置密码使用独立接口和权限点；AC-41 已同步 |
| B-4 | 角色错误码不一致：3.4 原写缺省/非法都返回 `CS_VALIDATION_ERROR`；FR-13.3/AC-35 改为缺失 `CS_VALIDATION_ERROR`、非法 `CS_ROLE_INVALID`；10.4 未列 `CS_VALIDATION_ERROR` | AC-35 无法唯一执行，前端错误处理不确定 | 已统一：缺失 role → `CS_VALIDATION_ERROR`，非法 role → `CS_ROLE_INVALID`；10.4 补充两个错误码及 HTTP 状态；AC-35 同步 |
| B-5 | 重置密码/登出后的旧 JWT 未定义是否失效；重置密码由谁提供新密码、是否解除锁定也不明确 | 安全验收与 JWT 模型不确定；可能出现“已重置密码但旧 token 仍可用” | 已明确：JWT 增加 `tv`（token_version）；重置密码/登出使旧 JWT 立即失效；管理员提交新密码（≥8 位），响应不回显明文；新增 AC-46；数据模型增加 `token_version`、`last_password_changed_at` |

---

## 2. 一致性与覆盖性修补

| 编号 | 发现 | 处置 |
|---|---|---|
| C-1 | `dashboard.view` 没有对应接口，且与 `metrics.view` 语义重叠 | 删除 `dashboard.view`，运营概览统一使用 `metrics.view`；权限分组改为 `metrics.` |
| C-2 | `session.export` / `audit.export` 在 API 表中标“可选”，却进入 P0 矩阵 | 改为必选：新增 `GET /admin/sessions/export`、`GET /admin/audit-logs/export`，权限点分别为 `session.export` / `audit.export` |
| C-3 | `cs_system_config` 的 `rbac.permission_version` 没有管理接口/权限点 | 明确权限版本是版本化发布元数据，不提供后台写接口；通过 `GET /admin/rbac/matrix` 读取；矩阵本身只读 |
| C-4 | AC-38 写“写接口全部 403”，与 auditor 允许 `POST /retrieval/test` 字面冲突 | auditor 已移除 `retrieval.test`；AC-38 只保留指标、会话、转人工、审计、权限矩阵只读 |
| C-5 | FAQ 已发布内容保护与 V1 FR-8.3“已发布 FAQ 编辑直接生效”冲突 | V2 明确修订：已发布 FAQ 必须 admin 下架后编辑、再发布；该变更是为防止发布权限被旁路 |
| C-6 | 分类启停缺少数据字段 | `cs_kb_category` 增加 `status ∈ active/disabled`；disabled 分类及文章不参与新检索 |
| C-7 | 附录引用编号错误 | `FR-13.1` 的权限点基线改为“3.3 与附录 17.5” |
| C-8 | 最后管理员并发降级可能同时通过 | 增加事务/行锁要求，防止两个并发请求降级最后两个管理员 |

---

## 3. 需要用户确认的产品决策

以下不是文档缺陷，而是 V2 明确选择、但会影响运营流程或安全策略的决策：

1. **固定三角色 + 只读矩阵**：V2 不支持自定义角色、多角色、ABAC、多机构数据范围。若后续需要“客服主管”等细分角色，需要升级为可配置 RBAC。
2. **审计角色范围**：auditor 只读指标、会话/轨迹、转人工、审计日志、权限矩阵；不授予 KB/FAQ/流程/模型查看，也不授予检索测试，避免借检索读取未发布内容。若审计需要查看内容配置，需要新增只读权限点并升级矩阵版本。
3. **FAQ 发布流程收紧**：operator 不能直接编辑/删除已发布 FAQ，必须先由 admin 下架。该规则会改变现有运营习惯，但能保证 `faq.publish` / `faq.offline` 不被旁路。
4. **初始密码与重置**：新建账号必须由管理员提供初始密码（≥8 位），不再使用全平台共享默认密码；首次登录强制改密为 P1；重置密码由管理员提交新密码，旧 JWT 立即失效。需要确认这是否符合交付/运维流程。
5. **登出即吊销**：登出会使该账号已有 JWT 全部失效（token_version 自增），而不是仅当前客户端丢弃 token。需要确认是否接受“登出会踢掉其他设备/标签页”。
6. **不提供账号删除**：V2 只用停用/启用来停用账号，不提供物理或逻辑删除账号接口；最后管理员保护只针对停用/降级。

---

## 4. 审核结论

- V2 不是简单重复 V1：新增了权限点注册表、45 个权限点、三角色矩阵、新建账号显式角色、服务端权限校验、前端权限映射、拒绝审计、FAQ/KB 高风险补口、JWT 吊销与 AC-35～AC-46。
- 自动审核发现的 5 个 important 与 8 个 minor 已全部在 V2 中处理或明确记录。
- 未发现阻断性矛盾；剩余 6 项属于用户/运营/安全需要确认的产品决策（见第 3 节）。
- 建议进入用户评审；用户确认后再提交本地 git 并推送远端。

---

> 本记录与 V2 PRD 已按用户审核结论一并提交。
