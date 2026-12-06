# 演示页模块 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 提供一个可运行的前端调试/演示页，能创建/恢复会话、发送文本与业务对象消息、展示流式回复、任务/槽位状态、引用来源、转人工结果与满意度反馈。

**Architecture:** 由 FastAPI 直接托管静态页面（Jinja2 + 原生 JS），不引入额外构建链；页面只调用客服服务 API，不直接访问 edu-data；SSE 使用 fetch + ReadableStream 解析，支持断线提示与重连；演示身份通过白名单 + access code 获取，不信任任意 userId。

**Tech Stack:** FastAPI、Jinja2、原生 HTML/CSS/JS、fetch（SSE 读取）、Playwright（验收，可选）。

**Spec:** `docs/prd/PROJECT_PRD.md`（FR-11、AC-13/29/31）

## Global Constraints

- 页面只调用 `/api/v1/cs/*`，不直接访问 edu-data。
- 演示模式只允许白名单账号 + access code；页面不得提供任意 userId 输入并直接创建会话。
- 不展示系统提示词、内部错误码、其他用户数据。
- 移动端适配不是首版目标，桌面浏览器可用即可。
- 演示页不提供管理功能；运营后台是独立入口。

## Review Focus

- **流式中断**：网络断开/刷新后页面要明确提示，不能把半截回复当完整；测试覆盖中断、重连、重复发送。
- **token 过期**：页面在 401 时要引导刷新/重新进入，不能静默失败；测试覆盖过期后发送。
- **任务状态不同步**：页面展示的任务/槽位必须与 `/state` 一致；测试覆盖切换、取消、恢复后刷新。
- **演示越权**：非白名单账号/错误 access code 不能进入；测试覆盖直接改请求、改本地存储。
- **业务对象消息伪造**：页面只能从服务端返回的候选对象生成消息，不能手填任意 ID；测试覆盖篡改 ID。

---

## 1. 模块边界

### 1.1 负责

- 演示登录（白名单 + access code）。
- 会话创建、列表、切换、恢复。
- 文本消息、非流式/流式回复展示。
- 业务对象消息（课程/班次/订单/退款/工单卡片）模拟。
- 任务状态、槽位、缺失槽位、任务栈面板。
- 引用来源、快捷回复、转人工结果、满意度。
- 错误、空态、加载、断线提示。

### 1.2 不负责

- 后台管理页面（kb-admin）。
- 真实 App/微信/小程序接入。
- 业务逻辑与校验（服务端负责）。

---

## 2. 对外接口与页面状态

### 2.1 调用的服务端接口

| 方法 | 路径 | 用途 |
|---|---|---|
| POST | `/api/v1/cs/sessions` | 创建会话 |
| GET | `/api/v1/cs/sessions` | 会话列表 |
| POST | `/api/v1/cs/sessions/{id}/token/refresh` | 刷新 token |
| GET | `/api/v1/cs/sessions/{id}/messages` | 历史 |
| POST | `/api/v1/cs/sessions/{id}/messages` | 非流式 |
| POST | `/api/v1/cs/sessions/{id}/messages/stream` | SSE |
| GET | `/api/v1/cs/sessions/{id}/state` | 任务/槽位 |
| POST | `/api/v1/cs/sessions/{id}/feedback` | 满意度 |
| POST | `/api/v1/cs/sessions/{id}/close` | 关闭 |

### 2.2 页面状态

| 状态 | 内容 |
|---|---|
| `auth` | 演示 access code、白名单用户选择、token |
| `session` | 当前 sessionId、状态、历史消息 |
| `stream` | 是否流式中、当前 messageId、已接收文本、错误 |
| `task` | 当前任务、槽位、缺失槽位、任务栈 |
| `sources` | 最近回复的引用来源 |
| `ui` | 加载、空态、错误、确认弹窗 |

### 2.3 页面布局

```text
┌────────────────────┬──────────────────────────────┐
│ 会话列表 / 新建     │ 对话区（消息气泡 + 流式回复）   │
│ 演示用户切换        │ 快捷回复 / 业务对象选择        │
│                    ├──────────────────────────────┤
│                    │ 任务面板：类型/状态/槽位/缺失   │
│                    │ 来源面板：FAQ/KB/业务数据       │
└────────────────────┴──────────────────────────────┘
```

---

## 3. 数据与状态

- 页面不持久化业务数据；只保存 token 与 sessionId（localStorage/sessionStorage，视安全要求）。
- 历史消息以服务端为准；刷新后重新拉取。
- 任务状态以 `/state` 为准；流式 `state` 事件只做增量更新。
- 引用来源只展示标题/编号，不展示内部 ID。

---

## 4. 文件结构

```text
cs_service/app/modules/demo/
  api.py              # 页面路由与静态资源
  templates/
    demo.html
  static/
    demo.js
    demo.css
tests/
  acceptance/
    test_demo_page.py
```

---

## 5. 任务分解

### Task 1: 页面骨架与演示登录

**Files:**
- Create: `cs_service/app/modules/demo/api.py`
- Create: `cs_service/app/modules/demo/templates/demo.html`
- Create: `cs_service/app/modules/demo/static/demo.css`
- Test: `cs_service/tests/acceptance/test_demo_page.py`

**Interfaces:**
- Consumes: `POST /sessions`、白名单配置
- Produces: 登录区、用户选择、access code 输入、错误提示。

- [ ] **Step 1: 写测试**
  覆盖：页面可访问；无 access code 不能创建；白名单外用户不可选；错误提示可见。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/acceptance/test_demo_page.py -v`
- [ ] **Step 3: 实现页面骨架与登录**
  不提供任意 userId 手填；用户列表来自服务端白名单接口或配置。
- [ ] **Step 4: 运行测试确认通过**
  同一命令。
- [ ] **Step 5: 提交**
  `git commit -m "feat(demo): add page shell and demo login"`

### Task 2: 会话列表、创建与恢复

**Files:**
- Modify: `cs_service/app/modules/demo/static/demo.js`
- Modify: `cs_service/app/modules/demo/templates/demo.html`
- Test: `cs_service/tests/acceptance/test_demo_sessions.py`

**Interfaces:**
- Consumes: `GET/POST /sessions`、`token/refresh`
- Produces: 会话列表、新建、切换、恢复、token 过期提示。

- [ ] **Step 1: 写测试**
  覆盖：创建新会话；列表展示；切换会话；token 过期后刷新；刷新页面恢复。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/acceptance/test_demo_sessions.py -v`
- [ ] **Step 3: 实现会话区**
  token 存 sessionStorage；401 时提示重新进入；不展示他人会话。
- [ ] **Step 4: 运行测试确认通过**
  同一命令。
- [ ] **Step 5: 提交**
  `git commit -m "feat(demo): add session list create and resume"`

### Task 3: 非流式对话与历史

**Files:**
- Modify: `cs_service/app/modules/demo/static/demo.js`
- Test: `cs_service/tests/acceptance/test_demo_chat.py`

**Interfaces:**
- Consumes: `POST /messages`、`GET /messages`
- Produces: 消息气泡、发送、加载、错误、历史回填。

- [ ] **Step 1: 写测试**
  覆盖：发送文本；显示回复；历史加载；发送失败提示；重复点击不重复发送。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/acceptance/test_demo_chat.py -v`
- [ ] **Step 3: 实现非流式对话**
  发送时禁用按钮；失败恢复；消息按时间排序。
- [ ] **Step 4: 运行测试确认通过**
  同一命令。
- [ ] **Step 5: 提交**
  `git commit -m "feat(demo): add non-stream chat and history"`

### Task 4: SSE 流式展示与中断处理

**Files:**
- Modify: `cs_service/app/modules/demo/static/demo.js`
- Test: `cs_service/tests/acceptance/test_demo_stream.py`

**Interfaces:**
- Consumes: `POST /messages/stream`
- Produces: 增量文本、`state`/`reference`/`action`/`done`/`error` 处理、断线提示。

- [ ] **Step 1: 写测试**
  覆盖：流式增量；事件顺序；中断提示；重连；`error` 事件展示；不重复渲染。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/acceptance/test_demo_stream.py -v`
- [ ] **Step 3: 实现 SSE**
  fetch + ReadableStream 解析；按事件更新 DOM；中断标记未完成。
- [ ] **Step 4: 运行测试确认通过**
  同一命令。
- [ ] **Step 5: 提交**
  `git commit -m "feat(demo): add sse streaming and interruption handling"`

### Task 5: 业务对象消息与快捷选择

**Files:**
- Modify: `cs_service/app/modules/demo/static/demo.js`
- Modify: `cs_service/app/modules/demo/templates/demo.html`
- Test: `cs_service/tests/acceptance/test_demo_business_objects.py`

**Interfaces:**
- Consumes: 回复中的候选对象/快捷回复
- Produces: 点击卡片发送业务对象消息；不手填 ID；非法对象提示。

- [ ] **Step 1: 写测试**
  覆盖：课程卡片；班次卡片；订单卡片；篡改 ID 被服务端拒绝并提示；快捷回复。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/acceptance/test_demo_business_objects.py -v`
- [ ] **Step 3: 实现对象消息**
  只从服务端返回值构造 payload；发送前校验类型/ID 存在。
- [ ] **Step 4: 运行测试确认通过**
  同一命令。
- [ ] **Step 5: 提交**
  `git commit -m "feat(demo): add business object messages"`

### Task 6: 任务状态、槽位、来源与反馈

**Files:**
- Modify: `cs_service/app/modules/demo/static/demo.js`
- Modify: `cs_service/app/modules/demo/templates/demo.html`
- Test: `cs_service/tests/acceptance/test_demo_task_panel.py`

**Interfaces:**
- Consumes: `/state`、`state` 事件、`reference` 事件、`/feedback`
- Produces: 任务面板、缺失槽位、来源列表、满意度、转人工结果。

- [ ] **Step 1: 写测试**
  覆盖：任务类型/状态；缺失槽位；来源标题；提交评分；转人工工单号/联系方式。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/acceptance/test_demo_task_panel.py -v`
- [ ] **Step 3: 实现面板**
  以 `/state` 为准；流式事件增量更新；反馈 1–5。
- [ ] **Step 4: 运行测试确认通过**
  同一命令。
- [ ] **Step 5: 提交**
  `git commit -m "feat(demo): add task state and sources panel"`

### Task 7: 错误、空态与演示验收

**Files:**
- Modify: `cs_service/app/modules/demo/static/demo.js`
- Modify: `cs_service/app/modules/demo/templates/demo.html`
- Test: `cs_service/tests/acceptance/test_demo_acceptance.py`

**Interfaces:**
- Produces: 统一错误展示、空态、加载态；AC-13/29/31 验收。

- [ ] **Step 1: 写测试**
  覆盖：无会话空态；加载态；网络错误；限流错误；演示越权；完整对话流程。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/acceptance/test_demo_acceptance.py -v`
- [ ] **Step 3: 实现状态处理**
  错误文案面向用户；不展示内部错误码；关键操作有确认。
- [ ] **Step 4: 运行测试确认通过**
  同一命令；手工走查桌面浏览器。
- [ ] **Step 5: 提交**
  `git commit -m "feat(demo): add states and acceptance"`

---

## 6. 验收映射

| AC | 本模块覆盖 |
|---|---|
| AC-13 流式响应 | Task 4 |
| AC-29 非流式/历史/状态 | Task 3 / Task 6 |
| AC-31 演示权限 | Task 1 |
| AC-11 业务对象消息（前端侧） | Task 5 |
| AC-28 满意度（前端侧） | Task 6 |

---

## 7. 风险与开放问题

| 风险 | 影响 | 对策 |
|---|---|---|
| 流式解析兼容性 | 部分浏览器失败 | 使用 fetch ReadableStream；不依赖 EventSource（POST 不支持） |
| token 存 localStorage 被 XSS | 安全风险 | 演示用 sessionStorage；CSP；不渲染未转义 HTML |
| 任务状态双写 | 面板不一致 | 以 `/state` 为准；流式事件只增量 |
| 演示白名单泄露 | 越权 | access code + 服务端校验；不提供任意 ID |
| 手工验收不可重复 | 质量不稳定 | Playwright 脚本 + AC 记录 |

---

## 8. 提交策略

- 每个任务一次提交；前缀 `feat(demo)` / `test(demo)`。
- 页面不引入构建链；静态资源可直接部署。
- 不提交演示 access code、真实用户数据。
