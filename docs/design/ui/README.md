# 问津 · 教育智能客服 UI 原型

面向 `edu-data` 教育智能客服系统的界面原型与联调前端，覆盖学员端、研发调试面板与运营后台三个界面。全部使用原生 HTML + CSS + JavaScript，无构建链、无外部依赖；页面已接入 FastAPI 后端，并保留本地演示数据作为后端不可用时的回退。

需求依据：[PROJECT_PRD.md](../../prd/PROJECT_PRD.md) v1.0、[模块计划索引](../plans/README.md) 及同目录下的 12 份模块计划。

## 前后端联调运行

页面已接入 FastAPI 后端（`src/`），使用真实会话、知识库、FAQ、流程、模型、指标与审计数据。需要同时启动后端和静态站点：

```bash
# 终端 1：启动后端
cd src
python scripts/init_db.py
uvicorn app.main:app --host 127.0.0.1 --port 8000

# 终端 2：启动静态站点（CORS 默认允许 5173）
cd edu-data/docs/design/ui
python -m http.server 5173 --bind 127.0.0.1
```

访问：

- 学员登录：<http://127.0.0.1:5173/student-login.html>（账号 1001/1002/1003，访问码 `DEMO-2026`）
- 后台登录：<http://127.0.0.1:5173/admin-login.html>（`jiangwan / demo2026` 等，见 [src/README.md](../../../../src/README.md)）

API 地址默认是 `http://127.0.0.1:8000`；若后端在其他地址，可在 URL 追加 `?apiBase=http://host:port`，或先执行：

```js
sessionStorage.setItem('cs.apiBase', 'http://127.0.0.1:8000');
```

联调层位于 [`assets/js/api.js`](assets/js/api.js)：

- 统一 `fetch` 封装、Bearer Token、envelope 与错误码处理；
- 学生会话 token / 后台 JWT 使用 `sessionStorage` 保存；
- 后台页面加载时校验登录态，接口异常时重定向登录或展示离线提示；
- 后台数据映射到页面原有 `MOCK` 结构，渲染层保持轻量，不引入构建链。

### 联调覆盖

| 页面 | 真实数据 / 操作 |
|------|-----------------|
| `student-login.html` | 调用 `POST /api/v1/cs/sessions` 创建真实会话 |
| `student.html` | 会话/消息/状态/引用、发送文本与业务对象、转人工、满意度、关闭会话 |
| `admin-login.html` | 真实后台登录，保存 JWT 与角色 |
| `admin-dashboard.html` | 指标概览（7/30 天）、意图分布、任务完成率、转人工趋势 |
| `admin-kb.html` | 分类/文章列表、复制、版本查看、回滚 |
| `admin-kb-edit.html` | 文章加载、保存、提交发布、发布、下架、回滚 |
| `admin-faq.html` | FAQ 增删改查、发布/下架、检索测试、CSV 导入导出 |
| `admin-flows.html` | 流程列表/定义、保存、发布、测试模式、新建草稿 |
| `admin-models.html` | 模型配置加载、保存、密钥更新、连通性测试 |
| `admin-sessions.html` | 脱敏会话、trace 轨迹、合规删除、CSV 导出 |
| `admin-audit.html` | 审计日志与变更 diff、CSV 导出 |
| `admin-users.html` | 后台账号创建/编辑/停用/重置密码 |
| `debug.html` | 演示事件流；需登录后访问，真实会话能力以 `student.html` 为准 |

后端不可用时：后台页面会显示离线提示并回退本地数据；学员登录/会话接口依赖后端，无法创建真实会话。

推荐使用 Chromium / Edge / Chrome 桌面浏览器。字体会优先使用系统已安装的 Noto Serif SC / Noto Sans SC，回退到宋体、微软雅黑或相近字体。

## 页面地图

| 页面 | 文件 | 说明 | 截图 |
|---|---|---|---|
| 原型索引 | `index.html` | 设计封面、三端入口、页面地图、设计基调 | `screenshots/01-index.png` |
| 学员演示登录 | `student-login.html` | 白名单账号 + 演示访问码 | `screenshots/02-student-login.png` |
| 学员对话 | `student.html` | 默认退款确认态；流式回复、业务卡片、确认与取消 | `screenshots/03-student-chat.png` |
| 欢迎空态 | `student.html?state=welcome` | 欢迎语与四类快捷入口 | `screenshots/04-student-welcome.png` |
| 已转人工 | `student.html?state=handoff` | 工单创建、人工跟进、暂存退款摘要 | `screenshots/05-student-handoff.png` |
| 满意度 | `student.html?state=feedback` | 评分弹窗与会话结束 | `screenshots/06-student-feedback.png` |
| 调试面板 | `debug.html` | SSE 事件流、意图/槽位/任务栈、原始响应 | `screenshots/07-debug.png` |
| 后台登录 | `admin-login.html` | 管理员 / 运营 / 审计三种演示身份 | `screenshots/08-admin-login.png` |
| 运营概览 | `admin-dashboard.html` | KPI、会话趋势、意图分布、延迟、转人工 | `screenshots/09-admin-dashboard.png` |
| 知识库 | `admin-kb.html` | 分类树、文章列表、状态与索引 | `screenshots/10-admin-kb.png` |
| 文章编辑 | `admin-kb-edit.html` | 草稿与线上版本分离、实时预览、发布 | `screenshots/11-admin-kb-edit.png` |
| FAQ 管理 | `admin-faq.html` | FAQ 列表、检索测试、导入与从会话生成 | `screenshots/12-admin-faq.png` |
| 任务流程 | `admin-flows.html` | 槽位、步骤、确认策略、JSON、测试模式 | `screenshots/13-admin-flows.png` |
| 模型配置 | `admin-models.html` | 聊天 / embedding / rerank、密钥掩码与降级 | `screenshots/14-admin-models.png` |
| 会话与轨迹 | `admin-sessions.html` | 脱敏会话、trace 时间线、转人工记录 | `screenshots/15-admin-sessions.png` |
| 审计日志 | `admin-audit.html` | 操作留痕、权限拒绝、变更前后 diff | `screenshots/16-admin-audit.png` |
| 后台账号 | `admin-users.html` | 账号管理、角色说明、权限矩阵 | `screenshots/17-admin-users.png` |

交互细节截图：

- `screenshots/18-session-trace.png`：会话 trace 抽屉
- `screenshots/19-audit-diff.png`：审计变更前后对比
- `screenshots/20-faq-drawer.png`：FAQ 编辑抽屉
- `screenshots/21-flow-test.png`：流程测试模式（不写业务）
- `screenshots/22-kb-publish.png`：知识文章发布确认
- `screenshots/23-command-palette.png`：后台全局搜索
- `screenshots/24-student-mobile.png` / `25-index-mobile.png`：移动端基础适配

## 设计方向

**「问津」— 灯下问答。** 教育客服发生在夜里、在课业与焦虑之间。界面用深墨蓝作桌面，月白作纸，灯光金作唯一的方向光；只用一条细金线和少量光晕表达“有人在”的感觉，而不是用大面积渐变和高亮边框。

- **色彩**：墨 `#0A1522`、夜蓝 `#0F1F31`、月白 `#EBE5D8`、灯金 `#E8B45F`、青玉 `#6FBCA5`、朱砂 `#E08078`。状态色只表达状态，不充当图表系列色。
- **字体**：Noto Serif SC 用于品牌、页面标题与欢迎语；Noto Sans SC 用于界面与正文；等宽字体只用于 ID、事件名与 JSON。
- **版式**：学员端采用三栏“会话 / 对话 / 档案”，对话区不使用常见气泡流，而以左对齐的助手段落 + 右对齐的短消息构成阅读节奏；运营后台用细线、表格和档案式分栏组织信息，避免把每个区块都做成同一种圆角卡片。
- **动效**：印章落款、页面载入的一次上浮、流式光标、等待三点；全部遵循 `prefers-reduced-motion`。
- **图表**：以单系列为主，细线、10% 面积、实线网格、端点直标，并提供可展开数据表；不使用双轴与多色分类彩虹。

## 可交互内容

**学员端**

- 流式回复、快捷入口、业务对象卡片（课程 / 班次 / 订单）。
- 退款申请：核对可退金额 → 确认摘要 → 修改 / 取消 / 提交 → 申请编号与状态；重复提交不重复创建。
- 转人工：有订单时创建工单，无订单时记录无工单并返回人工联系方式（切换为「周予安」可演示）。
- 身份切换：白名单账号 + `DEMO-2026` 访问码校验；非白名单拒绝。
- 满意度评分、会话结束、历史会话摘要、新建会话。

**调试面板**

- 附着 / 切换会话，查看正常回合与上游超时回合。
- 事件筛选、暂停 / 继续、清空、展开 payload、复制 traceId 与原始 JSON。
- 测试发送与重放（新 `clientMessageId`），实时追加事件并更新右侧状态；不绕过用户确认。

**运营后台**

- 全局搜索（`/`）与新建文章快捷键（`N`）、通知抽屉、角色切换。
- 概览：近 7 / 30 天切换、图表数据表、意图全部列表、FAQ 草稿入口。
- 知识库：分类筛选、状态筛选、搜索、复制草稿、版本记录 / 回滚。
- 文章编辑：Markdown 编辑、实时预览、保存草稿、提交发布、发布（含变更说明与索引更新）、下架。
- FAQ：搜索筛选、检索测试、编辑抽屉、发布 / 下架 / 删除、CSV 导入校验报告、从会话生成草稿。
- 流程：切换流程、槽位 / 步骤 / 确认策略 / JSON 四个页签、添加槽位、测试模式、发布新版本、版本回滚。
- 模型：连接测试、保存、更新密钥（只写不读、只显示掩码）、降级策略。
- 会话：筛选、trace 抽屉、消息 / 引用页签、合规删除、转人工记录。
- 审计：筛选、结果标识、变更前后 JSON diff。
- 账号：新建 / 编辑 / 停用 / 启用，角色与权限矩阵。

**RBAC 演示**：后台顶栏「身份」可切换平台管理员、运营人员、审计 / 只读。运营看不到模型、审计与账号菜单，发布类按钮会被权限闸门拦截；审计只保留概览、会话与审计。

## 文件结构

```text
ui/
  index.html
  student-login.html
  student.html
  debug.html
  admin-login.html
  admin-dashboard.html
  admin-kb.html
  admin-kb-edit.html
  admin-faq.html
  admin-flows.html
  admin-models.html
  admin-sessions.html
  admin-audit.html
  admin-users.html
  assets/
    favicon.svg
    css/
      theme.css        # 设计令牌、基础组件、弹窗 / Toast、Markdown
      index.css        # 原型封面
      student.css      # 学员端与演示登录
      debug.css        # 调试面板
      admin.css        # 运营后台壳层与页面
    js/
      mock-data.js     # 全部虚构演示数据
      common.js        # 图标、弹窗、Toast、权限、格式化、Markdown
      shell.js         # 后台侧栏 / 顶栏 / 角色 / 搜索 / 通知
      charts.js        # 轻量 SVG 图表
      student.js / student-login.js
      debug.js
      admin-dashboard.js / admin-kb.js / admin-kb-edit.js / admin-faq.js
      admin-flows.js / admin-models.js / admin-sessions.js / admin-audit.js / admin-users.js
  screenshots/         # 25 张页面与交互截图
```

## 演示数据与边界

- 所有用户、订单、课程、退款、工单、指标、会话与审计记录均为虚构示例，不包含真实个人信息或真实密钥。
- 原型不发起任何网络请求，不连接 edu-data、不调用真实模型；写操作（退款、工单、发布、上下架等）均为前端模拟。
- 演示访问码：`DEMO-2026`；后台演示账号预填为 `jiangwan / demo2026`，不校验真实密码。
- 移动端做了基础适配，但首版目标仍为桌面浏览器；微信 / APP / 小程序渠道不在本原型范围。
- 知识库与 FAQ 正文为示例内容；正式政策条款应由运营提供并审批，研发不编造政策。

## 与 PRD / 计划的对应

- 学员端覆盖 FR-1、FR-2、FR-3、FR-4、FR-5、FR-6、FR-7、FR-11 的主要可见流程。
- 调试面板覆盖 FR-1.3、FR-11、AC-11/13/29 的研发视图。
- 运营后台覆盖 FR-8、FR-9、FR-10、FR-12 与 AC-18～24 的页面与权限形态。
- 视觉与交互不替代服务端实现；接口契约、错误码、幂等、鉴权与数据一致性以 PRD 与模块计划为准。
