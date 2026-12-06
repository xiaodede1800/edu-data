# 学员演示页与调试面板 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 提供两个职责分离的前端页面：面向学员的干净对话页 `student.html`，以及面向研发/测试的只读调试面板 `debug.html`；两页共享同一会话与 token，但展示内容和权限边界不同。

**Architecture:** 由 FastAPI 直接托管两个 Jinja2 页面，共享一个原生 JS API 客户端与会话存储。学员页只展示对话、业务对象、快捷回复、转人工结果和满意度；调试面板附着到选定会话，展示意图/置信度、任务/槽位/任务栈、SSE 事件流、引用、traceId/messageId 和脱敏原始响应，并提供测试发送与重放。调试面板不绕过用户鉴权，不展示他人数据。

**Tech Stack:** FastAPI、Jinja2、原生 HTML/CSS/JS、fetch（SSE 读取）、Playwright（验收，可选）。

**Spec:** `docs/prd/PROJECT_PRD.md`（FR-11、AC-11/13/28/29/31）

## Global Constraints

- 两个页面都只调用 `/api/v1/cs/*`，不直接访问 edu-data。
- 演示模式只允许白名单账号 + access code；学员页与调试面板都不得接受任意 `userId`。
- 学员页只展示学员可见信息：不得出现意图编码、置信度、槽位、任务栈、traceId、原始 JSON、内部错误码。
- 调试面板只能查看当前登录用户自己的会话；切换 `sessionId` 必须校验 token 绑定，不能读他人会话。
- 调试面板不提供管理员旁路；如需查看服务端 trace/API 调用日志，走 kb-admin 的脱敏轨迹接口并单独登录。
- 不展示系统提示词、密钥、完整手机号/邮箱、其他用户数据。
- 移动端适配不是首版目标，桌面浏览器可用即可。

## Review Focus

- **学员页泄露内部信息**：学员页不得出现意图/置信度/槽位/trace/原始错误；测试检查页面 DOM 与网络响应。
- **调试面板跨用户**：用他人 sessionId 或改动 token 打开调试面板必须失败；测试覆盖直接改 URL、改 sessionStorage、复制链接。
- **两页会话/token 同步**：学员页登录后打开调试面板应能附着同一会话；token 过期时两页都要引导重新进入；测试覆盖新开标签页、刷新、过期。
- **流式中断**：网络断开/刷新后要明确标记未完成，不能把半截回复当完整；测试覆盖中断、重连、重复发送。
- **任务状态不同步**：调试面板展示的任务/槽位/栈必须与 `/state` 一致；测试覆盖切换、取消、恢复后刷新。

---

## 1. 模块边界

### 1.1 负责

- 两个页面路由：`/demo/student`、`/demo/debug`。
- 演示登录（白名单 + access code）、会话列表、创建、切换、恢复。
- 共享 API 客户端、token/session 存储、错误处理。
- 学员页：文本消息、非流式/流式回复、业务对象卡片、快捷回复、满意度、转人工结果。
- 调试面板：意图/任务/槽位/栈、SSE 事件流、引用、traceId/messageId、脱敏原始响应、测试发送/重放、错误视图。
- 两页的空态、加载态、断线提示、权限提示。

### 1.2 不负责

- 后台管理页面（kb-admin）。
- 服务端 trace/API 调用日志的采集（observability）。
- 业务逻辑与校验（服务端负责）。
- 真实 App/微信/小程序接入。
- 人工坐席聊天工作台。

---

## 2. 页面与接口

### 2.1 页面路由

| 路由 | 页面 | 说明 |
|---|---|---|
| GET | `/demo/student` | 学员对话页；未登录时显示演示登录 |
| GET | `/demo/debug` | 调试面板；未登录或无会话时引导回学员页 |

### 2.2 调用的服务端接口

| 方法 | 路径 | 学员页 | 调试面板 |
|---|---|---|---|
| POST | `/api/v1/cs/sessions` | ✅ 创建 | — |
| GET | `/api/v1/cs/sessions` | ✅ 列表 | ✅ 列表/切换 |
| POST | `/api/v1/cs/sessions/{id}/token/refresh` | ✅ | ✅ |
| GET | `/api/v1/cs/sessions/{id}/messages` | ✅ 历史 | ✅ 历史/原始消息 |
| POST | `/api/v1/cs/sessions/{id}/messages` | ✅ 发送 | ✅ 测试发送 |
| POST | `/api/v1/cs/sessions/{id}/messages/stream` | ✅ 流式 | ✅ 事件捕获 |
| GET | `/api/v1/cs/sessions/{id}/state` | — | ✅ 任务/槽位/栈 |
| POST | `/api/v1/cs/sessions/{id}/feedback` | ✅ 满意度 | — |
| POST | `/api/v1/cs/sessions/{id}/close` | ✅ 关闭 | — |

> 服务端 trace/API 调用日志不在学员 API 暴露；调试面板首版只展示客户端可观测数据。若需要服务端 trace，另接 kb-admin 的 `/admin/sessions/{id}/traces`（需管理员登录），作为 P1。

### 2.3 共享状态

| 键 | 存储 | 说明 |
|---|---|---|
| `demo.accessCode` | sessionStorage | 演示访问码，不写入 URL |
| `demo.userId` | sessionStorage | 白名单用户选择 |
| `demo.sessionId` | sessionStorage | 当前会话 |
| `demo.sessionToken` | sessionStorage | 会话 token；不放 localStorage |
| `demo.lastEventId` | sessionStorage | 调试面板重连用 |

两页同源，共享 sessionStorage；调试面板打开时优先读取当前会话，没有则展示会话列表。

### 2.4 学员页布局

```text
┌────────────────────┬──────────────────────────────┐
│ 会话列表 / 新建     │ 对话区（消息气泡 + 流式回复）   │
│ 当前用户            │ 业务对象卡片 / 快捷回复        │
│ 满意度 / 关闭       │ 输入框 + 发送                  │
└────────────────────┴──────────────────────────────┘
```

学员页只显示学员可见信息；转人工时显示工单号或联系方式。

### 2.5 调试面板布局

```text
┌──────────────┬──────────────────────┬─────────────────┐
│ 会话/消息选择 │ 事件流（SSE 时间线）   │ 意图/置信度      │
│ 测试发送/重放 │ 原始请求/响应（脱敏）  │ 任务/槽位/栈     │
│              │ 错误/异常             │ 引用/traceId     │
└──────────────┴──────────────────────┴─────────────────┘
```

调试面板分区：

1. **会话区**：当前用户、当前会话、消息列表、测试发送、重放上一条、清空事件。
2. **事件区**：按时间展示 `meta/state/reference/delta/action/done/error/ping`，显示事件类型、时间、messageId、taskId。
3. **状态区**：当前意图/置信度/路由、任务类型/状态、已填/缺失槽位、任务栈、最近回复引用。
4. **原始区**：脱敏后的请求/响应 JSON、traceId、messageId；不显示 token、系统提示词、完整 PII。
5. **错误区**：网络错误、HTTP 错误码、业务错误码、SSE 中断；区分可重试与不可重试。

---

## 3. 页面状态

### 3.1 学员页

| 状态 | 内容 |
|---|---|
| `auth` | access code、白名单用户、token |
| `session` | 当前 sessionId、状态、历史消息 |
| `stream` | 是否流式中、当前 messageId、已接收文本 |
| `ui` | 加载、空态、错误、转人工结果、反馈 |

### 3.2 调试面板

| 状态 | 内容 |
|---|---|
| `attach` | 当前会话、token 是否有效 |
| `events` | SSE 事件数组（上限 200 条，避免内存膨胀） |
| `intent` | 最近意图、候选、置信度、路由 |
| `task` | 当前任务、槽位、缺失槽位、栈 |
| `raw` | 最近请求/响应脱敏 JSON |
| `error` | 最近错误、是否可重试 |

### 3.3 同步规则

- 两页都以服务端 `/state` 为任务状态权威；调试面板的事件流只做增量展示。
- 学员页刷新后重新拉取历史；调试面板刷新后重新拉取历史与状态，事件流清空并从新事件开始。
- 学员页发送消息后，调试面板若同标签页/同会话，轮询或通过 BroadcastChannel 收到"新消息"通知；首版允许手动刷新调试面板。
- token 过期时两页都跳回登录/刷新流程，不静默失败。

---

## 4. 文件结构

```text
cs_service/app/modules/demo/
  api.py                # 页面路由与静态资源
  templates/
    student.html        # 学员页
    debug.html          # 调试面板
  static/
    demo-common.js      # API 客户端、token/session 存储、错误处理
    demo-student.js     # 学员页逻辑
    demo-debug.js       # 调试面板逻辑
    demo.css            # 两页共享样式
tests/
  acceptance/
    test_demo_student.py
    test_demo_debug.py
```

---

## 5. 任务分解

### Task 1: 两页路由、页面骨架与演示登录

**Files:**
- Create: `cs_service/app/modules/demo/api.py`
- Create: `cs_service/app/modules/demo/templates/student.html`
- Create: `cs_service/app/modules/demo/templates/debug.html`
- Create: `cs_service/app/modules/demo/static/demo.css`
- Test: `cs_service/tests/acceptance/test_demo_student.py`

**Interfaces:**
- Consumes: `POST /sessions`、白名单配置
- Produces: `/demo/student`、`/demo/debug`；演示登录区；两页导航。

- [ ] **Step 1: 写测试**
  覆盖：两页可访问；无 access code 不能创建；白名单外用户不可选；调试面板未登录时引导回学员页；两页导航可见。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/acceptance/test_demo_student.py -v`
- [ ] **Step 3: 实现路由与骨架**
  不提供任意 userId 手填；调试面板不提供独立登录旁路。
- [ ] **Step 4: 运行测试确认通过**
  同一命令。
- [ ] **Step 5: 提交**
  `git commit -m "feat(demo): add student and debug page shells"`

### Task 2: 共享 API 客户端、会话列表与恢复

**Files:**
- Create: `cs_service/app/modules/demo/static/demo-common.js`
- Create: `cs_service/app/modules/demo/static/demo-student.js`
- Modify: `cs_service/app/modules/demo/templates/student.html`
- Test: `cs_service/tests/acceptance/test_demo_sessions.py`

**Interfaces:**
- Consumes: `GET/POST /sessions`、`token/refresh`
- Produces: 共享 API 客户端；会话列表、创建、切换、恢复；两页共享 sessionStorage。

- [ ] **Step 1: 写测试**
  覆盖：创建新会话；列表展示；切换会话；token 过期刷新；刷新页面恢复；两页读取同一会话。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/acceptance/test_demo_sessions.py -v`
- [ ] **Step 3: 实现共享客户端**
  统一错误处理；token 存 sessionStorage；401 引导刷新/重进。
- [ ] **Step 4: 运行测试确认通过**
  同一命令。
- [ ] **Step 5: 提交**
  `git commit -m "feat(demo): add shared api client and session resume"`

### Task 3: 学员页非流式对话与历史

**Files:**
- Modify: `cs_service/app/modules/demo/static/demo-student.js`
- Modify: `cs_service/app/modules/demo/templates/student.html`
- Test: `cs_service/tests/acceptance/test_demo_student_chat.py`

**Interfaces:**
- Consumes: `POST /messages`、`GET /messages`
- Produces: 消息气泡、发送、历史回填、加载/失败提示。

- [ ] **Step 1: 写测试**
  覆盖：发送文本；显示回复；历史加载；发送失败提示；重复点击不重复发送；学员页不显示意图/槽位。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/acceptance/test_demo_student_chat.py -v`
- [ ] **Step 3: 实现学员页对话**
  发送时禁用按钮；失败恢复；消息按时间排序；不渲染未转义 HTML。
- [ ] **Step 4: 运行测试确认通过**
  同一命令。
- [ ] **Step 5: 提交**
  `git commit -m "feat(demo): add student non-stream chat"`

### Task 4: 学员页 SSE 流式展示与中断

**Files:**
- Modify: `cs_service/app/modules/demo/static/demo-student.js`
- Test: `cs_service/tests/acceptance/test_demo_student_stream.py`

**Interfaces:**
- Consumes: `POST /messages/stream`
- Produces: 增量文本、快捷回复、中断提示、错误展示。

- [ ] **Step 1: 写测试**
  覆盖：流式增量；`done`；中断提示；重连；`error` 事件；不重复渲染。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/acceptance/test_demo_student_stream.py -v`
- [ ] **Step 3: 实现 SSE**
  fetch + ReadableStream；按事件更新 DOM；中断标记未完成。
- [ ] **Step 4: 运行测试确认通过**
  同一命令。
- [ ] **Step 5: 提交**
  `git commit -m "feat(demo): add student streaming"`

### Task 5: 学员页业务对象、快捷回复与转人工展示

**Files:**
- Modify: `cs_service/app/modules/demo/static/demo-student.js`
- Modify: `cs_service/app/modules/demo/templates/student.html`
- Test: `cs_service/tests/acceptance/test_demo_business_objects.py`

**Interfaces:**
- Consumes: 回复中的候选对象/快捷回复/转人工结果
- Produces: 课程/班次/订单卡片；快捷选项；工单号/联系方式展示。

- [ ] **Step 1: 写测试**
  覆盖：课程卡片；班次卡片；订单卡片；篡改 ID 被拒绝；快捷回复；转人工工单号/联系方式。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/acceptance/test_demo_business_objects.py -v`
- [ ] **Step 3: 实现业务对象与快捷回复**
  只从服务端返回值构造 payload；不手填 ID；不展示内部对象 ID。
- [ ] **Step 4: 运行测试确认通过**
  同一命令。
- [ ] **Step 5: 提交**
  `git commit -m "feat(demo): add student business objects and handoff"`

### Task 6: 学员页满意度、关闭与状态处理

**Files:**
- Modify: `cs_service/app/modules/demo/static/demo-student.js`
- Modify: `cs_service/app/modules/demo/templates/student.html`
- Test: `cs_service/tests/acceptance/test_demo_student_states.py`

**Interfaces:**
- Consumes: `/feedback`、`/close`
- Produces: 满意度、关闭会话、空态、加载态、限流/网络错误。

- [ ] **Step 1: 写测试**
  覆盖：提交 1–5 分；关闭会话；空态；加载；网络错误；限流错误；不显示内部错误码。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/acceptance/test_demo_student_states.py -v`
- [ ] **Step 3: 实现状态处理**
  错误文案面向用户；关键操作有确认；空态有引导。
- [ ] **Step 4: 运行测试确认通过**
  同一命令。
- [ ] **Step 5: 提交**
  `git commit -m "feat(demo): add student feedback and states"`

### Task 7: 调试面板：会话附着、意图与任务状态

**Files:**
- Create: `cs_service/app/modules/demo/static/demo-debug.js`
- Modify: `cs_service/app/modules/demo/templates/debug.html`
- Test: `cs_service/tests/acceptance/test_demo_debug_state.py`

**Interfaces:**
- Consumes: `GET /sessions`、`GET /state`
- Produces: 会话选择、意图/置信度/路由、任务类型/状态、槽位、缺失槽位、任务栈。

- [ ] **Step 1: 写测试**
  覆盖：附着当前会话；切换会话；他人 sessionId 被拒；意图/任务/槽位/栈展示；空态。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/acceptance/test_demo_debug_state.py -v`
- [ ] **Step 3: 实现调试状态区**
  只读 `/state`；不提供跨用户查询；不展示 token。
- [ ] **Step 4: 运行测试确认通过**
  同一命令。
- [ ] **Step 5: 提交**
  `git commit -m "feat(demo): add debug session and task state"`

### Task 8: 调试面板：事件流、引用与原始响应

**Files:**
- Modify: `cs_service/app/modules/demo/static/demo-debug.js`
- Modify: `cs_service/app/modules/demo/templates/debug.html`
- Test: `cs_service/tests/acceptance/test_demo_debug_events.py`

**Interfaces:**
- Consumes: SSE 事件、`GET /messages`
- Produces: 事件时间线、`meta/state/reference/delta/action/done/error`、引用、traceId/messageId、脱敏请求/响应。

- [ ] **Step 1: 写测试**
  覆盖：事件顺序；事件字段；引用展示；traceId/messageId；原始 JSON 脱敏；事件上限 200 条；清空。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/acceptance/test_demo_debug_events.py -v`
- [ ] **Step 3: 实现事件与原始区**
  不在页面展示 token/系统提示词/完整 PII；事件只保留最近 200 条。
- [ ] **Step 4: 运行测试确认通过**
  同一命令。
- [ ] **Step 5: 提交**
  `git commit -m "feat(demo): add debug event timeline and raw view"`

### Task 9: 调试面板：测试发送、重放与错误视图

**Files:**
- Modify: `cs_service/app/modules/demo/static/demo-debug.js`
- Modify: `cs_service/app/modules/demo/templates/debug.html`
- Test: `cs_service/tests/acceptance/test_demo_debug_tools.py`

**Interfaces:**
- Consumes: `POST /messages`、`POST /messages/stream`
- Produces: 测试发送、重放上一条、错误/中断视图、可重试提示。

- [ ] **Step 1: 写测试**
  覆盖：测试发送；重放使用新 clientMessageId；错误展示；中断；不重复执行写操作。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/acceptance/test_demo_debug_tools.py -v`
- [ ] **Step 3: 实现调试工具**
  重放必须生成新 `clientMessageId`；写操作仍由服务端确认/幂等；不提供绕过确认的开关。
- [ ] **Step 4: 运行测试确认通过**
  同一命令。
- [ ] **Step 5: 提交**
  `git commit -m "feat(demo): add debug send replay and errors"`

### Task 10: 两页联调与验收

**Files:**
- Modify: `cs_service/app/modules/demo/static/demo-common.js`
- Create: `cs_service/tests/acceptance/test_demo_acceptance.py`

**Interfaces:**
- Produces: 两页会话同步、token 过期处理、AC-13/29/31 验收。

- [ ] **Step 1: 写测试**
  覆盖：学员页创建会话→调试面板附着；学员页发送→调试面板刷新可见；token 过期两页处理；演示越权；完整对话流程。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/acceptance/test_demo_acceptance.py -v`
- [ ] **Step 3: 补齐同步逻辑**
  同一会话跨标签页通过 sessionStorage/BroadcastChannel 通知；失败时提示手动刷新。
- [ ] **Step 4: 运行测试确认通过**
  同一命令；手工走查桌面浏览器两页。
- [ ] **Step 5: 提交**
  `git commit -m "feat(demo): add cross-page sync and acceptance"`

---

## 6. 验收映射

| AC | 本模块覆盖 |
|---|---|
| AC-13 流式响应 | Task 4 |
| AC-29 非流式/历史/状态 | Task 3 / Task 7 |
| AC-31 演示权限 | Task 1 / Task 10 |
| AC-11 业务对象消息（前端侧） | Task 5 |
| AC-28 满意度（前端侧） | Task 6 |

---

## 7. 风险与开放问题

| 风险 | 影响 | 对策 |
|---|---|---|
| 学员页泄露调试信息 | 体验/安全问题 | 学员页与调试面板 DOM 分离；测试检查 |
| 调试面板跨用户 | 数据泄露 | token 绑定用户；sessionId 校验；测试覆盖 |
| 两页状态不同步 | 调试结论错误 | 以 `/state` 与历史为准；BroadcastChannel/刷新 |
| 流式解析兼容性 | 部分浏览器失败 | fetch ReadableStream；不依赖 EventSource |
| 重放重复写 | 重复退款/工单 | 新 clientMessageId + 服务端幂等；不绕过确认 |
| token 存 sessionStorage | XSS 风险 | 不渲染未转义 HTML；CSP；演示环境使用 |

---

## 8. 提交策略

- 每个任务一次提交；前缀 `feat(demo)` / `test(demo)`。
- 两页共享代码放在 `demo-common.js`，避免复制。
- 页面不引入构建链；静态资源可直接部署。
- 不提交演示 access code、真实用户数据。
