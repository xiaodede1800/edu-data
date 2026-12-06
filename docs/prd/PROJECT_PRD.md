# 教育智能客服系统 产品需求文档（PRD）

| 项目 | 内容 |
|---|---|
| 文档名称 | 教育智能客服系统产品需求文档 |
| 文档版本 | v1.0 |
| 文档状态 | 待评审 |
| 编写日期 | 2026-12-06 |
| 编写角色 | 系统分析师 / 产品经理 |
| 需求来源 | `教育-需求说明.md`、`README.md`、`CLAUDE.md` |
| 目标读者 | 研发、测试、运营、项目评审人 |
| 审批人 | 项目负责人（用户） |
| 关联系统 | edu-data 在线教育业务数据服务（FastAPI + MySQL） |

> 本文档只做需求对齐与产品方案定义，不包含代码实现。文档中的接口契约是实现约束，具体框架、库、部署形态由研发在设计阶段决定。

---

## 1. 背景与目标

### 1.1 业务背景

edu-data 已覆盖在线教育平台的完整业务链路：课程供给、招生转化、交易支付、报名履约、学习过程、互动服务、售后工单和经营分析。它同时是一个可运行的 FastAPI 服务，提供课程、班次、订单、支付、退款、履约、学习进度、工单等接口，接口统一以 `/api/v1` 为前缀，以 `X-User-Id` 标识当前用户，返回 `{code, message, data}`。

随着学员规模和服务请求增长，课程咨询、订单查询、学习进度查询、退款申请、售后投诉等高频请求如果全部由人工客服承接，响应慢、口径不统一、重复劳动多。需要一套智能客服系统，把"能自动处理的"交给系统，"必须人工的"通过工单转交，并让运营人员可以持续维护知识库和任务流程。

### 1.2 产品定位

在 edu-data 之上构建一个**独立的智能客服服务**：

- 对学员：用自然语言完成课程咨询、订单查询、学习进度查询、退款申请、工单提交。
- 对运营：提供知识库、FAQ、任务流程、模型配置的运营后台。
- 对客服：系统无法处理时，自动创建 edu-data 工单并记录转人工原因，人工在 edu-data 侧既有工单流程中跟进。
- 对研发：业务数据只来自 edu-data，客服系统不复制业务库、不绕过用户归属校验。

### 1.3 产品目标

1. 自动识别学员意图，覆盖课程咨询、订单查询、学习进度查询、政策/FAQ 问答。
2. 通过多轮对话完成退款申请、工单提交等有副作用的业务任务，并在执行前二次确认。
3. 在多轮对话中持续收集和使用学员身份、订单号、班次等上下文。
4. 会话状态持久化，支持刷新、重连、服务重启后的会话恢复。
5. 任务流程、知识库、FAQ 可通过运营后台配置和发布，新增流程无需修改核心代码。
6. 所有对外业务查询基于 edu-data 实时数据，不返回过时或编造的业务结果。

### 1.4 成功指标

| 指标 | 目标值 | 口径 |
|---|---|---|
| 意图识别准确率 | ≥ 90% | 200 条标注评测集，人工复核 |
| 任务完成率 | ≥ 85% | 进入任务流程且符合业务条件的会话 |
| 自动解决率（containment） | ≥ 70% | 未创建工单、未转人工的会话占比 |
| 转人工/工单率 | ≤ 15% | 创建工单或记录转人工的会话占比 |
| FAQ/知识库命中率 | ≥ 80% | 政策类问题中检索到有效条目的比例 |
| 首字延迟 P95 | ≤ 2 秒 | 流式响应从请求到首个 `delta` |
| 普通问答端到端 P95 | ≤ 6 秒 | 非写操作、非长任务 |
| 会话恢复成功率 | ≥ 99% | 重连/重启后按 sessionId 恢复 |
| 客户满意度（CSAT） | ≥ 4.2 / 5 | 会话结束满意度评分均值 |
| 跨用户数据泄露 | 0 起 | 安全测试与线上审计 |

目标值用于**上线运营目标**，不是首版硬性验收门槛；首版硬门槛是第 13 章 AC-01～AC-28。意图准确率、任务完成率等统计型指标在 M1 结束后用评测集建立基线，允许校准一次，校准需记录变更原因和数据来源。

### 1.5 为什么现在做

- 业务数据与接口已经具备：课程、订单、履约、学习、退款、工单均可通过 edu-data API 获取或写入，客服系统不需要从零建设业务底座。
- 需求说明已经明确四类任务型对话和完整对话管控要求，具备可落地的范围。
- 知识库与任务流程如果写死在代码里，后续运营无法自助维护，必须在第一版就做成配置驱动。

---

## 2. 范围

### 2.1 范围内

| 编号 | 能力 | 说明 |
|---|---|---|
| S1 | 对话服务 | 会话创建、消息收发、流式/非流式响应、历史查询、状态查询 |
| S2 | 意图识别与路由 | 业务任务、FAQ/知识库、闲聊、转人工、意图澄清 |
| S3 | 信息检索 | 实时业务数据、FAQ、知识库；答案组织与来源标注 |
| S4 | 任务型多轮对话 | 订单查询、学习进度查询、退款申请、工单提交、课程咨询 |
| S5 | 对话管控 | 槽位收集、上下文保持、流程切换、恢复、取消 |
| S6 | 转人工承接 | 创建 edu-data 工单并记录转人工原因；不做坐席聊天工作台 |
| S7 | 知识库/FAQ 运营后台 | 分类、条目、相似问法、发布/下架、版本、检索测试、导入导出 |
| S8 | 任务流程配置 | 流程定义、版本、发布、回滚、启停、槽位与 API 绑定 |
| S9 | 模型配置 | 供应商、模型、密钥、超时、参数、降级模型可配置 |
| S10 | 前端调试/演示页 | 学员对话、流式展示、任务/槽位状态面板、知识来源展示 |
| S11 | 可观测与运营数据 | 对话轨迹、意图/任务指标、耗时、错误、审计 |
| S12 | 与 edu-data 的接口契约 | 复用现有接口；定义必要的增量接口与错误映射 |
| S13 | 测试与交付文档 | 自动化测试、验收脚本、启动与运维说明 |
| S14 | edu-data 增量接口实现 | 8.3 中的订单号查询、班次关键词、退款资格、服务鉴权、幂等；由本项目团队负责，属于 M1/M2 交付范围 |

### 2.2 范围外（本版不做）

| 编号 | 不做的事 | 原因 / 去向 |
|---|---|---|
| O1 | 人工坐席实时聊天工作台 | 本期采用"工单承接"，坐席在 edu-data 既有工单流程中处理 |
| O2 | 退款审批、退款打款、支付执行 | 属于 edu-data 及机构财务流程，客服系统只提交申请与查询状态 |
| O3 | 课程内容播放、作业批改、考试判分 | 属于教学系统职责 |
| O4 | 微信/APP/电话/小程序等真实渠道接入 | 本期只交付 Web 演示页与开放 API |
| O5 | 语音识别、语音合成、视频客服 | 后续独立能力 |
| O6 | 多语言 | 本期仅简体中文 |
| O7 | 模型训练、微调、自建推理集群 | 本期使用可配置的模型服务 |
| O8 | 复杂质检、排班、技能路由、坐席绩效 | 完整坐席工作台的一部分，另行立项 |
| O9 | 全量 UGC 内容审核 | edu-data 已有 UGC 审核任务，本系统不重复建设 |
| O10 | 改造 edu-data 现有数据库结构 | 只允许增量接口、增量字段、增量表（如幂等记录、服务密钥），不重写既有表结构或既有接口行为 |

### 2.3 反目标（即使技术可行也不做）

1. **编造业务结果**：查不到订单、班次、退款状态时，必须明确说"没查到"，不得用模型生成一个看似合理的结果。
2. **绕过用户归属校验**：任何订单、退款、工单、学习数据查询都必须携带并校验当前用户，不允许通过订单号猜测他人数据。
3. **未确认就写业务**：退款申请、工单提交必须先展示确认摘要，用户确认后才调用 edu-data 写接口。
4. **复制业务库**：客服库只保存会话、任务、配置和审计所需的 ID/快照，不保存完整订单、支付、学习明细作为第二数据源。
5. **把检索内容当指令**：知识库、FAQ、用户输入都视为不可信数据，不能改变系统提示词、工具白名单或权限。
6. **为演示绕过安全**：演示页可以简化登录，但不能绕过用户绑定、数据隔离和写操作确认。

---

## 3. 用户与角色

| 角色 | 主要诉求 | 在本系统中的能力 |
|---|---|---|
| 学员 | 快速得到课程、订单、学习、退款、售后问题的答案 | 通过对话页或接入方 App 使用；查看/恢复自己的会话 |
| 客服人员 | 承接系统无法自动处理的问题 | 不进入本系统聊天；在 edu-data 工单流程中跟进本系统创建的工单 |
| 运营人员 | 维护 FAQ、知识库、任务流程话术 | 使用运营后台创建/编辑草稿、提交发布、做检索测试 |
| 平台管理员 | 管理账号、模型、发布权限、审计 | 运营后台全部权限、模型配置、发布/下架、查看审计 |
| 审计/只读人员 | 检查配置变更和对话轨迹 | 只读查看后台数据、审计日志、脱敏会话 |
| 研发/测试 | 联调、验收、排障 | 使用演示页、OpenAPI、traceId、指标面板 |

角色权限矩阵：

| 能力 | 学员 | 客服 | 运营 | 平台管理员 | 审计 |
|---|---|---|---|---|---|
| 发起/继续自己的会话 | ✅ | — | — | — | — |
| 查看自己的会话历史 | ✅ | — | — | — | — |
| 创建/编辑 FAQ、知识库草稿 | — | — | ✅ | ✅ | — |
| 发布/下架 FAQ、知识库 | — | — | — | ✅ | — |
| 创建/编辑任务流程草稿 | — | — | ✅ | ✅ | — |
| 发布/回滚任务流程 | — | — | — | ✅ | — |
| 配置模型与密钥 | — | — | — | ✅ | — |
| 查看脱敏会话与指标 | — | — | ✅ | ✅ | ✅ |
| 查看审计日志 | — | — | — | ✅ | ✅ |
| 跟进工单 | — | ✅（edu-data 侧） | — | — | — |

---

## 4. 术语与业务对象

| 术语 | 定义 |
|---|---|
| 会话（Session） | 一个学员与客服系统之间的一段连续对话，绑定唯一 `sys_user.id`，有生命周期和持久化状态 |
| 消息（Message） | 会话中的一条用户/助手/系统/工具消息，分文本消息和业务对象消息 |
| 意图（Intent） | 对用户当前输入目的的归类，如订单查询、退款申请、闲聊 |
| 任务（Task） | 一个有明确目标、需要多轮收集信息或执行副作用的任务实例，如退款申请 |
| 槽位（Slot） | 任务所需的参数，如订单号、退款原因、班次 ID |
| 任务栈（Task Stack） | 当前会话中暂存的任务列表，用于流程切换与恢复，最大深度 3 |
| 业务对象消息 | 用户发送的结构化对象，如班次卡片、订单卡片；系统从中提取对象 ID 并匹配槽位 |
| FAQ | 问答对，包含标准问题、相似问法、答案、生效范围和状态 |
| 知识库 | 平台规则、使用指南等长文本内容，按标题分块后检索 |
| 轨道（Track） | 一次消息处理进入的处理路径：任务、FAQ/知识库、闲聊、转人工、澄清 |
| 转人工 | 系统无法处理或用户主动要求时，创建工单并把会话标记为已转人工 |
| 幂等键 | 客户端为一次写操作提供的唯一键，重复提交返回同一结果 |

与 edu-data 的核心对象关系：

```text
sys_user
  └─ student_profile
       └─ order -> order_item -> payment_record
                              └─ student_cohort_rel -> series_cohort -> series
                              └─ refund_request
                              └─ service_ticket
       └─ student_cohort_rel -> session_attendance / homework_submission / exam_submission
```

客服系统只持有 `user_id`、`order_id`、`order_item_id`、`cohort_id`、`refund_request_id`、`ticket_id` 等引用，不复制业务明细。

---

## 5. 产品原则

1. **业务数据以 edu-data 为准**：所有金额、状态、时间、报名关系都实时查询 edu-data；客服库中的快照只用于展示历史对话，不作为业务判断依据。
2. **先检索后生成**：能查业务数据、FAQ、知识库时，先检索；模型只负责理解、组织语言和兜底，不负责"记得"业务事实。
3. **写操作必须确认**：退款申请、工单提交展示摘要并等待明确确认；确认后使用幂等键提交。
4. **不确定就澄清**：意图冲突、槽位缺失、对象匹配到多个候选时，主动澄清，不猜测执行。
5. **可配置优先**：意图话术、任务步骤、槽位校验、FAQ、知识库、模型参数都通过后台配置，核心代码只实现引擎。
6. **默认安全**：用户隔离、PII 脱敏、密钥加密、工具白名单、最小权限是默认行为，不依赖调用方自觉。
7. **可降级**：模型不可用、业务接口超时、状态存储失败时，给出明确、可操作的回退，不整体不可用。

---

## 6. 总体方案

### 6.1 系统形态

采用**独立对话服务 + 运营后台**，通过 HTTP 调用 edu-data：

```text
┌─────────────────────────────────────────────┐
│ 学员端 / 前端调试演示页（Web）               │
└──────────────────┬──────────────────────────┘
                   │ REST / SSE
┌──────────────────▼──────────────────────────┐
│ 智能客服服务（edu-cs）                       │
│                                             │
│  ┌──────────────┐  ┌──────────────┐         │
│  │ 对话编排器    │  │ 任务流引擎    │         │
│  │ 意图/路由/澄清│  │ 槽位/步骤/确认│         │
│  └──────┬───────┘  └──────┬───────┘         │
│         │                 │                 │
│  ┌──────▼─────────────────▼───────┐         │
│  │ 检索服务：业务 API / FAQ / 知识库 │         │
│  └──────────────┬─────────────────┘         │
│                 │                           │
│  ┌──────────────▼───────┐  ┌─────────────┐  │
│  │ LLM 适配层（可配置）   │  │ 运营后台     │  │
│  └──────────────────────┘  │ KB/FAQ/流程  │  │
│                            │ 模型/审计    │  │
│  ┌──────────────────────┐  └─────────────┘  │
│  │ 会话/任务/消息存储     │                   │
│  └──────────────────────┘                   │
└──────────────────┬──────────────────────────┘
                   │ HTTP + X-User-Id / X-Service-Key
┌──────────────────▼──────────────────────────┐
│ edu-data API（业务数据唯一真相源）           │
│ 课程 / 订单 / 履约 / 学习 / 退款 / 工单       │
└─────────────────────────────────────────────┘
```

### 6.2 方案比较与决策

| 决策点 | 备选方案 | 选择 | 理由 |
|---|---|---|---|
| 系统落地关系 | 独立对话服务 / 并入 edu-data / 第三方客服中台 | **独立对话服务** | 与业务库解耦；对话状态、模型配置、运营后台独立演进；edu-data 保持单一数据源；验收边界清晰 |
| 人工兜底深度 | 仅工单承接 / 轻量坐席接管 / 完整坐席工作台 | **仅工单承接** | 复用 edu-data 已有工单、跟进、满意度能力；本期不做实时坐席，避免范围失控；转人工仍有可追踪的落点 |
| 大模型接入 | 可配置、默认 Claude API / 固定 Claude API / 本地模型 | **可配置、默认 Claude API** | 兼顾默认体验与可替换性；内网或断网环境可切本地/兼容服务；不在 PRD 绑定唯一厂商 |
| 检索策略 | 混合检索（业务 API + FAQ + 知识库向量/关键词）/ 纯模型生成 / 纯关键词 | **混合检索** | 业务事实必须实时；FAQ 需要高精度匹配；知识库需要语义召回；纯生成会编造 |
| 任务流程实现 | 配置驱动引擎 / 代码硬编码 / 纯 Prompt Agent | **配置驱动引擎 + LLM 理解** | 满足"新增流程不改核心代码"；写操作可审计、可回放；比纯 Agent 更可控 |
| 执行中任务切换 | 直接暂存并切换 / 新意图排队等结果 | **新意图排队等结果** | 退款/工单写操作不可中断，直接切换会造成重复提交或状态不明；排队保证新意图不丢失，见 FR-4.7 与 AC-30 |

### 6.3 与 edu-data 的边界

| 事项 | 归属 |
|---|---|
| 课程、班次、订单、支付、退款、履约、学习、工单数据 | edu-data |
| 业务写操作（退款申请、工单创建、满意度） | edu-data，客服系统只调用 |
| 会话、消息、任务实例、槽位、意图轨迹 | 客服系统 |
| FAQ、知识库、任务流程、模型配置 | 客服系统 |
| 人工工单跟进、退款审批、退款打款 | edu-data / 机构运营流程 |
| 用户身份与学员档案 | edu-data，客服系统只引用 `user_id` / `student_id` |
| edu-data 增量接口（8.3） | **本项目团队**负责实现；只做增量路由、增量参数、增量鉴权与幂等，不重写既有表和既有行为 |
| 知识库/FAQ 种子内容 | 运营提供并审批；研发只提供结构、导入工具和占位示例，不编造政策条款 |

### 6.4 部署与运行形态

- 客服服务与 edu-data 独立部署，可同机也可分机；通过内网或受控网关访问 edu-data。
- 会话状态持久化在客服库（MySQL 8）；热点会话可加缓存，但不作为唯一存储。
- 运营后台与对话服务可以是同一进程的两组路由，也可以是独立前端 + 同一后端；前端形态由研发决定。
- 演示页只依赖客服服务，不直接访问 edu-data。
- 所有时间语义为 `Asia/Shanghai`，接口时间格式与 edu-data 保持一致（`YYYY-MM-DD HH:mm:ss`）。

### 6.5 留给研发的决定

以下由研发在技术设计阶段决定，PRD 不锁定：

- Web 框架、ORM/数据访问方式、迁移工具、前端框架。
- 向量检索的具体实现（MySQL 向量列、独立向量库、嵌入式索引均可），只要满足召回、过滤、更新和性能要求。
- 缓存组件、消息队列、任务调度、部署编排。
- 提示词的具体写法、分块大小、rerank 模型、embedding 模型。
- 日志、指标、追踪的具体技术栈，只要满足第 12 章要求。
- 运营后台的页面布局与交互细节。

---

## 7. 功能需求

> 优先级：P0 = 首版必须；P1 = 首版应做；P2 = 可延后。验收以 P0 为硬门槛。

### 7.1 FR-1 会话与消息（P0）

#### FR-1.1 创建会话

- 学员创建会话，返回 `sessionId`、`sessionNo`、`sessionToken`、欢迎语和快捷入口。
- 会话绑定唯一 `user_id`；创建时校验用户在 edu-data 存在且启用（`yn = 1`）。
- 支持传入入口上下文：来源页面、来源课程/班次/订单对象，用于欢迎语和初始槽位。
- `entryContext` 中的对象必须与业务对象消息执行同样的存在性与归属校验：`series`/`cohort` 必须存在且有效；`order`/`refund_request`/`ticket` 必须属于当前用户。校验失败时忽略该对象，按"未找到"处理，不展示、不进入槽位。
- 同一用户可同时存在多个活跃会话；默认保留最近 30 天，可配置。
- 已关闭/已过期会话不可继续发消息，需新建会话；历史仍可查询。

#### FR-1.2 发送消息（非流式）

- 接收文本消息和业务对象消息。
- 请求必须携带 `clientMessageId`，同一会话内唯一，用于幂等。
- 返回：助手回复文本、命中的意图与置信度、当前任务状态、引用的业务/FAQ/知识来源、可执行的快捷建议。
- 单条文本长度上限 2000 字符，超出返回明确错误。
- 消息落库成功后才返回；落库失败时不允许出现"用户以为发送成功但系统无记录"的情况。

#### FR-1.3 发送消息（流式 SSE）

- 提供 SSE 流式接口，事件类型与顺序：

| 事件 | 时机 | 主要字段 |
|---|---|---|
| `meta` | 开始 | `sessionId`、`messageId`、`traceId` |
| `state` | 任务状态变化 | `taskId`、`taskType`、`status`、`slots`、`missingSlots` |
| `reference` | 命中来源 | `sourceType`（business/faq/kb）、`sourceId`、`title` |
| `delta` | 增量文本 | `text` |
| `action` | 业务动作结果 | `actionType`、`success`、`result` |
| `done` | 正常结束 | `finishReason`、`usage`（可选） |
| `error` | 异常结束 | `code`、`message`、`retryable` |
| `ping` | 心跳 | 无 |

- 正常顺序：`meta` → 若干 `state`/`reference`/`delta`/`action` → `done`。
- 异常时先发 `error` 再关闭连接；已生成的部分内容允许保留并标记未完成。
- 心跳间隔 15 秒；单条消息最长 120 秒，超时发 `error`。
- 支持断线重连：客户端带 `Last-Event-ID` 或已收到的 `messageId` 重连，服务端尽力补发未完成内容；无法补发时返回明确提示，不重复执行业务写操作。

#### FR-1.4 业务对象消息

- 支持的对象类型：`series`、`cohort`、`order`、`refund_request`、`ticket`。
- 消息结构：

```json
{
  "messageType": "business_object",
  "clientMessageId": "c-20261206-0001",
  "payload": {
    "objectType": "cohort",
    "objectId": 30001,
    "displayText": "2026 春季直播 1 班"
  }
}
```

- 系统必须校验对象存在性和归属：
  - `series`、`cohort`：公开课程对象，校验存在且课程在售/班次有效。
  - `order`、`refund_request`、`ticket`：必须属于当前用户，否则按"未找到"处理，不泄露存在性。
- 收到业务对象消息后，自动提取对象 ID 并尝试填充当前任务的同类槽位：
  - 当前任务是"订单查询"且收到 `order` → 填 `orderId` / `orderNo`。
  - 当前任务是"学习进度"且收到 `cohort` → 填 `cohortId`。
  - 当前任务是"退款申请"且收到 `order` → 填订单并进入明细选择。
- 无法匹配当前任务时，作为上下文保存，并提示用户可以做什么。

#### FR-1.5 消息历史

- 支持按会话分页查询历史消息，默认按时间正序返回，`pageNo/pageSize` 与 edu-data 约定一致（默认 20，最大 100）。
- 历史消息包含角色、类型、文本、任务 ID、引用来源、时间；不返回内部提示词、模型原始输出、密钥等。
- 逻辑删除的消息不返回；管理员脱敏查看时保留审计所需字段。

#### FR-1.6 满意度反馈

- 会话结束或用户主动评价时，提交 1–5 分和可选文字。
- 同一会话可多次提交，以最后一次有效记录为准；用于 CSAT 指标。

### 7.2 FR-2 意图识别与路由（P0）

#### FR-2.1 意图集合

| 意图编码 | 名称 | 路由 |
|---|---|---|
| `course_consult` | 课程咨询 | 任务流 `course_consult`（无副作用，多轮选课/查班次） |
| `order_query` | 订单查询 | 任务流 `order_query` |
| `learning_progress` | 学习进度查询 | 任务流 `learning_progress` |
| `refund_request` | 退款申请 | 任务流 `refund_request` |
| `ticket_create` | 工单提交 | 任务流 `ticket_create` |
| `policy_faq` | 政策/FAQ 问答 | FAQ 检索 + 回复 |
| `kb_query` | 平台规则/使用指南 | 知识库检索 + 回复 |
| `human_handoff` | 转人工 | 转人工流程 |
| `chitchat` | 闲聊 | 闲聊回复 + 业务引导 |
| `clarify` | 无法判断/多意图 | 澄清 |

意图编码可通过后台扩展；新增意图必须同时配置路由和话术，不允许出现"识别得出但没有处理路径"的意图。

#### FR-2.2 识别策略

采用"规则优先 + 模型分类 + 结果合并"：

1. 规则层：订单号、退款/投诉/人工等强关键词、业务对象消息、当前任务上下文。
2. 模型层：输出候选意图、置信度、抽取到的实体；必须使用结构化输出并通过 JSON Schema 校验。
3. 合并层：
   - 强规则命中（如合法订单号 + "查订单"）可覆盖模型低置信度结果。
   - 模型置信度 ≥ 高阈值（默认 0.75）且与当前任务不冲突 → 直接路由。
   - 置信度在 [中阈值, 高阈值)（默认 0.50–0.75）或前两名差距 < 0.15 → 澄清。
   - 低于中阈值且无规则命中 → 澄清或闲聊兜底，不执行写操作。
4. 阈值通过系统配置管理，可按意图单独覆盖。

#### FR-2.3 澄清规则

以下情况必须澄清，不得猜测：

- 用户输入同时匹配多个意图。
- 输入过于模糊（如"这个怎么办"）且无上下文。
- 当前任务缺少关键信息，且用户没有提供。
- 用户输入与当前任务上下文冲突（如当前在退款流程，用户突然提供另一个订单号）。
- 业务对象匹配到多个候选（如多个同名班次）。

澄清方式：

- 能枚举选项时，给出 2–4 个快捷选项（文字按钮），并允许用户自由输入。
- 不能枚举时，用一句自然语言追问，并给出示例。
- 连续澄清 2 次仍无法确定 → 提供转人工入口。

### 7.3 FR-3 信息检索（P0）

#### FR-3.1 实时业务数据检索

| 场景 | 数据来源 | 说明 |
|---|---|---|
| 课程咨询 | `GET /api/v1/series`、`/series/{id}`、`/series/{id}/cohorts`、`/cohorts/{id}` | 返回课程概述、适用人群、授课方式、在售班次、价格、开班时间、剩余名额 |
| 订单查询 | `GET /api/v1/orders`、`/orders/{id}` | 返回订单状态、金额、支付时间、订单明细、课程/班次信息 |
| 报名信息 | `GET /api/v1/me/cohorts` | 按订单明细/班次匹配报名状态、报名时间 |
| 学习进度 | `GET /api/v1/me/cohorts/{cohort_id}/progress`、`/sessions` | 考勤、视频、作业、考试聚合；课次级状态 |
| 退款状态 | `GET /api/v1/refund-requests`、`/refund-requests/{id}` | 申请状态、申请金额、审批金额、时间 |
| 工单状态 | `GET /api/v1/service-tickets`、`/service-tickets/{id}`、`/follow-records` | 工单状态、跟进记录、退款申请摘要 |
| 学员信息 | `GET /api/v1/me`、`/me/student-profile`、`/me/learning-summary` | 称呼、学员身份、学习概览 |

约束：

- 所有用户级查询必须带当前用户 `X-User-Id`；客服系统不得用"管理员视角"查学员数据。
- 课程/班次是公开数据，可按关键词、分类、学习目标、授课方式筛选。
- 业务数据实时查询，课程列表允许最多 30 秒缓存（可配置）；订单、退款、学习、工单不缓存。
- 上游返回空结果时，明确告知"未查询到"，不得补全猜测。

#### FR-3.2 FAQ 检索

- FAQ 由标准问题、相似问法、答案、分类、适用范围、生效时间、状态组成。
- 检索流程：归一化（去空格/标点/大小写）→ 精确/包含匹配 → 关键词 + 向量混合召回 → 阈值过滤 → 取 Top 3。
- 相似问法命中与标准问题命中同等处理。
- 只检索 `published` 且当前版本在生效期内的 FAQ；首版只按 `platform` 范围检索，`institution` 范围字段预留但不启用（见 Q3）。
- 命中分数低于阈值时不强行回答，转入知识库或澄清。
- 回答时标注来源条目（标题/编号），便于运营追溯。

#### FR-3.3 知识库检索

- 知识库文章使用 Markdown，按标题层级分块（建议 300–500 字，重叠 50 字，研发可调）。
- 检索采用关键词 + 向量混合召回，可选 rerank；最终取 Top 5 片段。
- 向量能力通过独立的 embedding/rerank 配置提供，与聊天模型解耦：默认聊天模型（Claude API）不提供 embedding，必须单独配置 embedding 服务；未配置 embedding 时自动降级为关键词/BM25 检索，功能可用但召回质量下降，后台需显式标记降级状态。
- 过滤条件：状态 `published`、当前版本、生效时间、适用范围；首版只检索 `platform` 范围，`institution` 范围预留但不启用。
- 生成回答时只使用命中的片段；必须给出引用来源标题。
- 片段之间冲突时，按"生效时间更新 + 平台级优先"处理，并在回答中说明依据；无法判断时提示用户以官方最新通知为准。
- 无命中时，不编造；提示未找到并给出转人工/工单入口。

#### FR-3.4 检索优先级与冲突

1. 业务实时数据（订单、退款、学习、工单）优先于 FAQ/知识库。
2. FAQ 优先于知识库长文。
3. 知识库优先于模型通用知识。
4. 业务数据与 FAQ/知识库冲突时，以业务数据为准，并说明"以系统实际记录为准"。
5. 任何情况下都不允许模型用常识补全金额、状态、时间、政策条款。

### 7.4 FR-4 任务型多轮对话（P0）

#### FR-4.1 任务流引擎通用要求

- 任务由流程定义驱动，流程定义包含：流程编码、意图、槽位、步骤、校验、API 绑定、确认策略、成功/失败话术、转人工策略。
- 引擎负责：创建任务、收集槽位、校验、追问、确认、调用 API、更新状态、结束任务。
- 槽位来源：用户文本、业务对象消息、会话上下文、上游 API 结果、用户档案、默认值。
- 每个槽位必须有：编码、类型、是否必填、追问话术、校验器、失败提示、是否敏感。
- 槽位收集失败时最多重试 3 次（可配置）；超过后提供转人工。
- 任务状态：`collecting` → `confirming` → `executing` → `completed`；异常为 `failed`；切换为 `suspended`；用户取消为 `cancelled`。
- 任务执行中的写操作必须：二次确认 + 幂等键 + 结果回执 + 审计记录。
- 任务完成后保留槽位和结果摘要，供会话恢复和后续追问使用。

#### FR-4.2 订单查询任务

**目标**：根据订单号返回订单状态、支付情况、报名课程/班次信息。

**必填槽位**：`orderNo`。

**流程**：

1. 从用户输入/业务对象消息提取订单号；格式不合规则追问。
2. 调用 `GET /api/v1/orders?orderNo=...`（增量接口，见 8.3.1）。
3. 未查到：提示核对订单号；连续 2 次未查到 → 提供转人工。
4. 查到：调用 `GET /orders/{id}` 获取明细；必要时调用 `GET /me/cohorts` 匹配报名状态。
5. 组织回复：订单状态、订单金额、实付金额、支付时间、课程/班次、报名状态。
6. 若订单未支付：提示可继续支付（给出入口说明，不在本系统发起支付）。
7. 若订单已取消/已退款：说明状态和可做的下一步。

**边界**：

- 一次查询返回当前用户命中的订单列表（可能 0 条或多条）。订单号在机构内唯一，跨机构可能重复；若命中多条，按订单创建时间、课程/班次、机构展示候选，让用户选择，不得自动取第一条。
- 不回显完整手机号、支付账号等敏感信息。

#### FR-4.3 学习进度查询任务

**目标**：根据班次返回考勤、视频、作业、考试等多维进度。

**必填槽位**：`cohortId` 或可唯一定位班次的名称/编码。

**流程**：

1. 若用户直接给班次名称/编码：调用 `GET /me/cohorts?keyword=...`（增量接口），在用户的报名关系中匹配。
2. 若用户未给班次：调用 `GET /me/cohorts`，列出进行中的班次（最多 5 个）供选择。
3. 匹配到多个：展示候选（班次名、课程名、报名状态），等待选择；不自动猜。
4. 匹配到 0 个：说明没有该班次报名记录，提示核对或转人工。
5. 调用 `GET /me/cohorts/{cohort_id}/progress`，返回：
   - 考勤：总课次、出勤次数、缺勤次数（与现有 `/progress` 字段一致）；
   - 视频：完成数/总数、累计观看时长；
   - 作业：已提交/已批改/过期未交；
   - 考试：已参加/缺考/待作答。
6. 若报名状态为 `cancelled` / `refunded`：说明进度可能不完整，允许查询聚合进度并给出原因；不调用会拒绝已取消关系的课次详情接口。
7. 可选：用户追问课次明细时，对有效履约关系调用 `/me/cohorts/{cohort_id}/sessions`；已取消/退费关系不支持课次明细，改为说明原因。

#### FR-4.4 退款申请任务

**目标**：收集订单号、退款原因、退款类型，创建退款申请并返回结果。

**必填槽位**：`orderItemId`、`refundType`、`refundReason`、`applyAmount`。

**流程**：

1. 收集订单号 → 调用 `GET /orders?orderNo=` 和 `GET /orders/{id}`。
2. 若订单有多条明细：展示课程/班次和可退金额，让用户选择一条。
3. 调用 `GET /order-items/{order_item_id}/refund-eligibility`（增量接口），校验：
   - 订单明细属于当前用户；
   - 明细状态为 `paid` 或 `completed`；
   - 不存在处理中的退款申请；
   - 可退金额 > 0。
4. 不满足条件时，说明具体原因，不进入申请流程。
5. 收集退款类型（`personal_reason`、`course_unsatisfied`、`schedule_conflict`、`duplicate_purchase`）。
6. 收集退款原因（自由文本，至少 2 个字符，最多 200 字）。
7. 金额：
   - 默认可退金额为 `refundableAmount`；
   - 用户可指定部分退款金额，但必须 `0 < applyAmount ≤ refundableAmount`；
   - 金额必须二次确认。
8. 展示确认摘要：订单号、课程/班次、退款类型、原因、申请金额、预计处理说明。
9. 用户明确确认后调用 `POST /order-items/{order_item_id}/refund-requests`，携带幂等键。
10. 成功：返回退款申请编号、当前状态、后续查询方式；失败：按错误码给出可操作提示，不重复提交。
11. 任务完成后可继续查询退款状态（复用订单/退款查询）。

**边界**：

- 客服系统不审批、不打款，不承诺到账时间；只说明"申请已提交，以机构审批结果为准"。
- 已存在处理中申请时，返回 `REFUND_IN_PROGRESS` 对应的用户话术，并给出已有申请编号（若可查）。
- 申请金额不得超过可退余额；部分退款后再次申请由 edu-data 的累计规则约束。

#### FR-4.5 工单提交任务

**目标**：收集工单类型、关联订单、问题描述，创建工单并返回工单编号。

**必填槽位**：`ticketType`、`orderItemId`、`studentId`、`title`、`ticketContent`。

> `studentId` 由所选订单明细的 `student_id` 派生，并校验其属于当前用户；edu-data 的 `POST /service-tickets` 要求该字段，缺失会返回 422。

**流程**：

1. 收集工单类型：`after_sales`（售后咨询）、`complaint`（投诉反馈）、`refund`（退费申请）。
2. 收集订单号 → 解析订单明细；多条明细时让用户选择。
3. 收集问题描述（至少 5 个字符，最多 1000 字）。
4. 标题自动生成：`{工单类型}-{课程/班次简称}`，允许用户修改。
5. 优先级：默认 `medium`；用户明确说"紧急"且符合条件时可设 `high`，`urgent` 仅客服侧使用。
6. 若类型为 `refund`：
   - 必须先有退款申请；没有则先走退款申请任务；
   - 创建工单时传 `refundRequestId`。
7. 展示确认摘要：类型、关联订单/班次、标题、描述、优先级。
8. 用户确认后调用 `POST /service-tickets`，`ticketSource = customer_service`；成功后返回工单号、当前状态、预计响应说明。
9. 失败时按错误码提示；不重复创建工单。

**边界**：

- `after_sales` / `complaint` 不允许携带 `refundRequestId`。
- 工单的跟进、关闭、满意度由 edu-data 侧流程完成；本系统可查询状态，但不替代工单工作台。

#### FR-4.6 课程咨询任务

**目标**：课程内容、适用人群、班次安排、价格的咨询。

**槽位**：`keyword`、`categoryId`、`learningGoalCode`、`deliveryModeCode`、`cohortId`（均为可选）。

**流程**：

1. 从用户输入提取课程关键词/分类/学习目标/授课方式。
2. 调用 `GET /series` 检索在售课程；命中多个时展示 Top 5（课程名、授课方式、评分、评价数）。价格必须等用户选择课程后，通过 `/series/{id}/cohorts` 获取，不在列表页报价。
3. 用户选择课程后，调用 `GET /series/{id}` 和 `/series/{id}/cohorts`，返回课程概述、适用人群、班次、价格、开班时间、剩余名额。
4. 用户选择班次后，调用 `GET /cohorts/{id}` 返回模块与课次安排。
5. 无命中时，建议更换关键词或转人工。

**边界**：不承诺名额、不代下单、不报价未在售班次。

#### FR-4.7 流程切换、恢复、取消

**切换**：

- 每个用户回合先识别意图；若识别到新的任务意图，且当前任务处于 `collecting` / `confirming`：
  - 将当前任务置为 `suspended`，压入任务栈；
  - 创建新任务并继续处理；
  - 给用户一句提示："当前任务已暂存，先处理你新的请求。"
- 当前任务处于 `executing` 时，不并发切换写操作：把新意图记录为 `queued_intent`，提示"正在提交，请稍候"；执行完成后优先处理排队的意图，再恢复任务栈。
- 这一处理是对原始需求 3.3"执行中也直接暂存并切换"的有意收敛：退款/工单写操作不可中断，必须先拿到业务结果，避免重复提交或状态不明。该偏离需在 PRD 评审时由需求负责人确认（见 AC-30）。
- 同一意图重复触发时，复用当前任务，不新建。

**恢复**：

- 新任务完成或取消后，若任务栈非空：
  - 自动恢复栈顶任务，重新提示缺失槽位或确认步骤；
  - 明确告知"已回到之前的 XX 任务"；
  - 用户可以再次切换或取消。
- 任务栈最大深度 3；超过时提示用户先完成或取消最早的任务。

**取消**：

- 用户说"取消/不办了/退出"时，取消当前任务：
  - 清理未提交的槽位与确认状态；
  - 若已有副作用已执行（退款/工单已创建），只取消对话任务，不撤回业务记录，并明确告知已提交的业务编号；
  - 确认取消，并询问是否继续其他事项。
- 取消后不自动恢复栈中任务，需用户主动选择。

**状态一致性**：

- 任务状态、槽位、栈顺序必须持久化；服务重启后按持久化状态恢复。
- 同一会话同一时刻只有一个 `active` 任务；其余为 `suspended`。
- 任何状态变更写入任务事件表，便于回放与排障。

### 7.5 FR-5 闲聊兜底（P0）

- 用户输入不属于业务任务/信息查询时，给出自然、友好的简短回复（建议 ≤ 3 句）。
- 闲聊回复不得包含业务事实承诺；涉及课程、订单、退款时，引导回业务场景。
- 连续 3 轮闲聊后，主动提供业务入口（课程咨询、订单查询、学习进度、退款/工单）。
- 用户表达不满、辱骂或要求人工时，优先转人工，不在闲聊中纠缠。
- 闲聊内容不写入知识库，不作为业务依据。

### 7.6 FR-6 转人工（工单承接）（P0）

- 触发条件：
  - 用户明确要求人工；
  - 连续澄清 2 次仍无法确定意图；
  - 槽位收集超过重试次数；
  - 业务接口持续失败；
  - 退款/工单等写操作连续失败；
  - 用户情绪激烈或投诉。
- 转人工前必须尽量收集：用户、订单号/订单明细、问题描述、期望处理方式。
- 工单承接规则：
  - 有明确订单明细时，调用 `POST /service-tickets` 创建工单：
    - 类型按场景选择 `after_sales` / `complaint` / `refund`；
    - `ticketSource = customer_service`；
    - 标题、内容包含对话摘要和用户诉求；
    - 退款类工单必须关联 `refundRequestId`。
  - 没有订单明细时，edu-data 工单模型无法落单（工单是订单明细级售后对象）：
    - 不创建工单；
    - 返回官方人工服务联系方式（可配置）；
    - 记录一条 `handoff_record`，状态为 `no_ticket`，用于统计。
- 创建成功：返回工单号、当前状态、预计响应说明；会话保持可继续提问，但明确告知已转人工。会话记录 `handoff_status = created`。
- 创建失败：返回可操作提示和人工联系方式，记录失败原因；会话记录 `handoff_status = failed`；不得让用户以为已受理。
- 无订单场景：会话记录 `handoff_status = no_ticket`，返回配置的人工联系方式；若联系方式未配置，返回统一的"请联系平台客服"文案并记录配置缺失告警，不能阻塞会话。
- 转人工记录必须包含：触发原因、关联订单、摘要、工单号、创建结果、时间。
- 本系统不提供坐席聊天界面；工单跟进在 edu-data 侧完成。

### 7.7 FR-7 会话状态与持久化（P0）

- 持久化内容：会话元数据、消息、任务实例、槽位、任务栈顺序（`stack_position`）、意图轨迹、引用来源、转人工记录、反馈。
- 状态查询接口返回：
  - 会话状态；
  - 当前任务（类型、状态、已填/缺失槽位、确认摘要）；
  - 任务栈；
  - 最近一次意图与置信度；
  - 绑定的 `user_id` / `student_id`（脱敏展示）。
- 会话恢复：
  - 客户端凭 `sessionId` + `sessionToken` 恢复；
  - 服务重启后从持久化状态恢复；
  - 恢复时若当前任务处于 `executing`，先核对业务侧结果（按幂等键/业务编号），再决定置为 `completed` 或 `failed`，不得重复提交。
- 过期与清理：
  - 会话默认 30 天无活动过期（可配置）；
  - 消息默认保留 180 天，审计日志保留 1 年（可配置）；
  - 过期会话只读，不允许继续写入。
- 逻辑删除：会话、消息、任务均支持 `yn` 逻辑删除；删除后不参与统计，但审计保留。

### 7.8 FR-8 知识库与 FAQ 运营后台（P0）

#### FR-8.1 分类管理

- 知识库分类树：新增、编辑、排序、启停、删除（有子分类或有文章时禁止删除）。
- 分类编码唯一；支持平台级和机构级分类。

#### FR-8.2 知识库文章

- 字段：标题、分类、适用范围（平台/机构）、正文（Markdown）、摘要、标签、状态、生效时间、失效时间。
- 操作：新建、编辑、预览、提交发布、发布、下架、删除（逻辑）、复制。
- 状态与版本分离：`edit_status ∈ draft/published/offline` 表示编辑态；`current_version_id` 指向当前线上版本。编辑已发布文章时创建新的草稿版本，线上仍使用 `current_version_id`；发布时把 `current_version_id` 切到新版本；下架时 `edit_status = offline`，线上版本不再参与检索。
- 版本：每次发布生成新版本，保留历史版本和变更说明；支持查看/回滚到历史版本（回滚即切换 `current_version_id`）。
- 发布前校验：标题非空、正文非空、分类存在、生效时间合法、适用范围合法。
- 发布/下架需要平台管理员权限；运营人员只能编辑草稿和提交发布。

#### FR-8.3 FAQ 管理

- 字段：标准问题、相似问法（多个）、答案、分类、适用范围、优先级、状态、生效时间、失效时间。
- 相似问法去重；同一分类下标准问题重复时提示。
- 操作：新建、编辑、发布、下架、删除（逻辑）、批量导入/导出（CSV）。
- 导入校验：必填列、编码/问题重复、时间格式、状态枚举；失败行给出原因，不部分静默丢弃。
- 已发布 FAQ 的编辑直接生效并记录审计（含变更前后摘要）；如需预发布，先下架为 `draft` 再编辑、重新发布。
- 支持从历史会话中"收藏为 FAQ 草稿"（P1）：运营可把高频问题转成 FAQ，需脱敏并人工确认。

#### FR-8.4 检索测试

- 输入一个问题，返回 Top N（默认 5）命中的 FAQ/知识库片段、分数、来源、状态。
- 支持按适用范围、分类、状态过滤。
- 用于发布前验证召回效果；测试结果不写入线上指标。

#### FR-8.5 索引与生效

- 发布后必须在 1 分钟内可被检索到（可配置）。
- 下架/过期条目必须在下一次检索时立即排除，不依赖缓存过期。
- 索引失败时保留发布状态但标记 `index_status = error`，后台可见并可重试；检索时跳过该条目。

#### FR-8.6 权限与审计

- 首版所有知识库/FAQ 均为 `platform` 范围；`institution` 范围字段保留，待机构上下文定义后启用（Q3）。
- 所有新增、编辑、发布、下架、回滚、导入、删除操作写入审计日志：操作人、时间、对象、变更前后摘要、IP。
- 权限校验失败、发布校验失败的尝试同样写入审计日志，记录失败原因。
- 审计日志不可修改，只读查询，至少保留 1 年。

### 7.9 FR-9 任务流程配置（P0）

- 流程定义包含（JSON 或表单等价结构）：

```json
{
  "flowCode": "order_query",
  "flowName": "订单查询",
  "intents": ["order_query"],
  "slots": [
    {
      "code": "orderNo",
      "type": "string",
      "required": true,
      "prompt": "请提供订单号，例如 ORD202601010001",
      "validator": "order_no",
      "sources": ["text", "business_object"]
    }
  ],
  "steps": [
    {"type": "collect", "slot": "orderNo"},
    {"type": "api", "binding": "order.lookup", "input": {"orderNo": "${orderNo}"}},
    {"type": "respond", "template": "order_query_result"}
  ],
  "confirmPolicy": "none",
  "handoffPolicy": {"onFailure": "offer_ticket"}
}
```

- 可配置项：意图映射、槽位、追问话术、校验器、步骤顺序、API 绑定、确认策略、成功/失败话术、转人工策略。
- API 绑定只能从**允许清单**中选择（如 `order.lookup`、`cohort.progress`、`refund.create`、`ticket.create`），不允许配置任意 URL，防止越权和外联。
- 流程状态：`draft` → `published` → `offline`；发布生成版本，支持回滚。
- 发布前校验：流程编码唯一、意图存在、必填槽位有追问话术、步骤引用的槽位已定义、API 绑定在允许清单内、写操作步骤有确认策略。
- 新增流程：
  - 通过后台创建流程定义并发布即可生效，无需修改核心代码；
  - 若需要新的业务 API，需先在允许清单中注册适配器（属于集成工作，不在"纯配置"承诺内）。
- 流程变更不影响已在执行中的任务；执行中的任务使用创建时的版本快照。
- 提供测试模式：输入模拟用户消息/槽位，走一遍流程但不调用真实写接口（写步骤使用 mock 结果）。

### 7.10 FR-10 模型配置（P0）

- 配置项：供应商（Claude / OpenAI 兼容 / 本地兼容服务）、Base URL、模型名、API Key（加密存储）、超时、最大输出 token、温度、最大上下文 token、降级模型。
- 独立配置 embedding / rerank 服务（供应商、Base URL、模型名、维度、超时、密钥）；聊天模型与 embedding 模型分开配置，互不假定。
- 支持按用途配置：意图识别、槽位抽取、回复生成、摘要压缩可分别指定模型（P1；首版可共用一个）。
- 连接测试：保存前/后可发起一次最小调用验证连通性。
- 密钥只写不读：接口返回掩码（如 `sk-****abcd`），不允许回显明文。
- 降级：主模型超时/失败时，按配置切换降级模型；仍失败则进入规则/FAQ 兜底。
- 变更审计：记录修改人、时间、变更项（密钥只记录"已更新"）。
- 不允许通过后台配置任意系统提示词覆盖安全规则；安全规则由代码固化（见 12.4）。

### 7.11 FR-11 前端调试/演示页（P0）

- 页面能力：
  - 创建/切换/恢复会话；
  - 发送文本消息，展示流式回复；
  - 发送业务对象消息（模拟班次/订单卡片）；
  - 展示当前意图、置信度、当前任务、槽位、缺失槽位；
  - 展示引用来源（FAQ/知识库/业务数据）；
  - 展示快捷选项（澄清、班次选择、确认/取消）；
  - 展示转人工结果和工单号；
  - 会话结束满意度评分。
- 演示页必须支持"新会话/清空"，便于验收。
- 演示页不提供管理功能；运营后台是独立入口。
- 页面文案为中文；不需要移动端适配，但桌面浏览器可用即可。

### 7.12 FR-12 可观测与运营数据（P0）

- 每条用户消息生成 `traceId`，贯穿：鉴权 → 意图 → 检索 → LLM → 业务 API → 持久化 → 回复。
- 记录：
  - 意图候选、最终意图、置信度、路由轨道；
  - 任务创建/槽位填充/校验失败/确认/执行/完成/取消/切换/恢复；
  - 业务 API 调用：目标、路径、耗时、状态码、错误码；
  - LLM 调用：模型、耗时、token 用量、是否降级；
  - 回复是否引用来源、引用数量；
  - 转人工原因、工单号；
  - 异常与重试。
- 指标面板（按日/周、可按意图/任务过滤）：
  - 会话数、消息数、活跃用户数；
  - 意图分布、澄清率、低置信度率；
  - 任务启动/完成/取消/失败率；
  - 自动解决率、转人工率、工单创建成功率；
  - FAQ/知识库命中率、无命中率；
  - 首字延迟、端到端延迟 P50/P95；
  - LLM 错误率、降级次数、token 消耗；
  - 满意度均值。
- 日志为结构化 JSON，包含 `traceId`、`sessionId`、`userId`（脱敏）、`taskId`；默认保留 30 天。
- 管理后台提供按 `sessionId` / `traceId` 检索对话轨迹的能力（脱敏）。

---

## 8. 与 edu-data 的接口契约

### 8.1 通用约定

- 基础路径：`/api/v1`。
- 响应结构：`{ "code": 0, "message": "ok", "data": ... }`；业务错误 `code` 为字符串错误码，`data` 为 `null`。
- 鉴权：
  - 用户级接口必须携带 `X-User-Id`，值为 `sys_user.id`；
  - edu-data 校验用户存在且 `yn = 1`；
  - 客服系统额外携带 `X-Service-Key`（服务间共享密钥）和 `X-Operator-User-Id`（可选的客服/系统操作人，用于审计）；
  - `X-Service-Key` 由 edu-data 校验；缺失时按普通用户调用处理，不允许伪造 `ticketSource=customer_service`。
- 分页：`pageNo` 从 1 开始，`pageSize` 默认 20、最大 100。
- 时间：`Asia/Shanghai`，`YYYY-MM-DD HH:mm:ss`；日期 `YYYY-MM-DD`；时间 `HH:mm:ss`。
- 金额：number，保留两位小数语义。
- 超时：客服系统对 edu-data 的读接口默认 3 秒，写接口默认 5 秒。
- 重试：
  - GET 幂等读：最多 1 次重试（指数退避 200ms）；
  - POST 写：不自动重试，使用 `Idempotency-Key` 保证重复提交安全。
- 错误映射：edu-data 错误码必须映射为用户可理解的话术，禁止把内部错误码直接展示给学员。

### 8.2 复用接口清单

| 用途 | 方法 | 路径 | 鉴权 | 关键参数/说明 |
|---|---|---|---|---|
| 用户基础信息 | GET | `/api/v1/me` | 用户 | 昵称、姓名、手机号（脱敏展示） |
| 学员档案 | GET | `/api/v1/me/student-profile` | 用户 | 学员身份、学习目标、年级/学历 |
| 学习概览 | GET | `/api/v1/me/learning-summary` | 用户 | 活跃/完成/退费班次、最近学习记录 |
| 课程列表/搜索 | GET | `/api/v1/series` | 可选 | `keyword`、`categoryId`、`learningGoalCode`、`deliveryModeCode` |
| 课程详情 | GET | `/api/v1/series/{id}` | 可选 | 课程概述、适用人群、评分 |
| 课程班次 | GET | `/api/v1/series/{id}/cohorts` | 可选 | 在售班次、价格、开班时间、剩余名额 |
| 班次详情 | GET | `/api/v1/cohorts/{id}` | 可选 | 课程模块、课次安排 |
| 我的订单 | GET | `/api/v1/orders` | 用户 | `status`、分页；**需扩展 `orderNo`** |
| 订单详情 | GET | `/api/v1/orders/{id}` | 用户 | 明细、支付摘要、退款摘要 |
| 我的退款申请 | GET | `/api/v1/refund-requests` | 用户 | `status`、分页；**需扩展 `orderItemId`** |
| 退款申请详情 | GET | `/api/v1/refund-requests/{id}` | 用户 | 申请/审批金额、状态、时间 |
| 我的班次 | GET | `/api/v1/me/cohorts` | 用户 | `status`、分页；**需扩展 `keyword`** |
| 班次报名详情 | GET | `/api/v1/me/cohorts/{cohort_id}` | 用户 | 报名、订单、订单明细链路 |
| 班次进度 | GET | `/api/v1/me/cohorts/{cohort_id}/progress` | 用户 | 考勤（总课次/出勤/缺勤）、视频、作业、考试聚合 |
| 班次课次状态 | GET | `/api/v1/me/cohorts/{cohort_id}/sessions` | 用户 | 仅有效履约关系；课次维度的考勤/作业/考试状态 |
| 创建退款申请 | POST | `/api/v1/order-items/{order_item_id}/refund-requests` | 用户 | `refundType`、`refundReason`、`applyAmount`、`remark` |
| 我的工单 | GET | `/api/v1/service-tickets` | 用户 | `ticketType`、`ticketStatus`、分页 |
| 工单详情 | GET | `/api/v1/service-tickets/{id}` | 用户 | 工单内容、订单链路、退款摘要 |
| 工单跟进记录 | GET | `/api/v1/service-tickets/{id}/follow-records` | 用户 | 跟进类型、渠道、结果、内容 |
| 创建工单 | POST | `/api/v1/service-tickets` | 用户 + 服务 | `ticketType`、`ticketSource`、`title`、`ticketContent`、`studentId`、`orderItemId`、`refundRequestId` |
| 工单满意度 | POST | `/api/v1/service-tickets/{id}/satisfaction-surveys` | 用户 | 仅已关闭工单可提交 |

### 8.3 需要新增或扩展的接口

以下为客服系统 P0 依赖，属于 edu-data 的增量改造。**由本项目团队负责实现**，纳入 M1/M2 交付，不允许长期停留在 mock；若进度受阻，需在项目例会上明确降级范围和验收方式。所有改造均为增量：新增可选参数、新增路由、新增请求头，不改变既有接口在不传这些参数/请求头时的行为。

#### 8.3.1 订单号精确查询（扩展现有接口）

- `GET /api/v1/orders?orderNo={orderNo}`
- 鉴权：`X-User-Id` 必填。
- 行为：
  - 在**当前用户**的订单范围内按订单号精确匹配；
  - 命中返回 0 条或多条列表，保持现有分页结构；订单号在机构内唯一，同一用户跨机构可能存在同号订单，不得假设最多一条；
  - 订单号不属于当前用户时返回空列表（不得返回 403 或泄露存在性）；
  - 与 `status` 可组合，`orderNo` 优先于分页。
- 响应：沿用 `GET /orders` 的 `list/pageNo/pageSize/total` 结构，列表项补充 `orderItems` 摘要、`institutionId`/`institutionName`、`createdAt`，供客服系统消歧。

#### 8.3.2 班次关键词查询（扩展现有接口）

- `GET /api/v1/me/cohorts?keyword={keyword}`
- 鉴权：`X-User-Id` 必填。
- 行为：在当前用户的报名关系中，按 `cohortName`、`cohortCode`、`seriesName` 做包含匹配；与 `status`、分页可组合。
- 响应：沿用现有 `GET /me/cohorts` 结构。

#### 8.3.3 退款资格查询（新增）

- `GET /api/v1/order-items/{order_item_id}/refund-eligibility`
- 鉴权：`X-User-Id` 必填。
- 行为：校验订单明细属于当前用户；返回可退金额、已退金额、是否存在处理中申请、是否允许退款及不允许的原因。
- 金额口径（必须由 edu-data 服务端计算，客服系统不得自行推算）：
  - `itemPaidAmount`：该订单明细的应付金额（`order_item.payable_amount`），即该明细在订单实付中的归属金额；
  - `refundedAmount`：该订单明细下状态为 `approved` / `refunded` 的累计审批退款金额；
  - `pendingAmount`：该订单明细下状态为 `pending` / `approved` 但尚未到账的累计申请/审批金额；
  - `refundableAmount = itemPaidAmount - refundedAmount - pendingAmount`，且不得小于 0；
  - 存在处理中退款申请时，`hasPendingRefund = true`，客服系统不得再发起新申请。
- edu-data 的写接口（创建退款申请）必须同样校验累计可退余额（含已审批占用），不能只依赖客服系统先查后写；并发请求由服务端事务/锁保证不超额。
- 响应示例：

```json
{
  "orderItemId": 71001,
  "orderId": 70001,
  "orderStatusCode": "paid",
  "orderItemStatusCode": "paid",
  "itemPaidAmount": 3999.00,
  "refundedAmount": 0.00,
  "pendingAmount": 0.00,
  "refundableAmount": 3999.00,
  "hasPendingRefund": false,
  "allowedRefundTypes": ["personal_reason", "course_unsatisfied", "schedule_conflict", "duplicate_purchase"],
  "ineligibilityReason": null
}
```

- 错误：明细不存在或不属于当前用户返回 `ORDER_ITEM_NOT_FOUND`；订单状态不允许退款时返回 200 并在 `ineligibilityReason` 中说明。

#### 8.3.4 服务间鉴权与审计头（新增）

- `X-Service-Key`：客服系统调用 edu-data 的服务密钥；由 edu-data 校验来源。
- `X-Operator-User-Id`：可选，实际发起操作的客服/系统用户 ID；用于工单、退款等写操作的审计。
- 约束：
  - 没有合法 `X-Service-Key` 时，`ticketSource` 只能为 `user_app`，请求 `customer_service` 返回 `SERVICE_KEY_REQUIRED`；密钥不合法返回 `INVALID_SERVICE_KEY`；
  - `X-Operator-User-Id` 不为空时，edu-data 校验其为有效职员，否则返回 `INVALID_OPERATOR`；
  - 审计记录保留在 edu-data 侧，客服系统只记录调用结果。
- 这是对现有 `POST /api/v1/service-tickets` 的行为收紧：当前接口只校验 `X-User-Id`，任何调用方都能传 `ticketSource=customer_service`。上线前必须完成收紧。
- 若该收敛无法按期交付，降级方案为：客服系统以 `user_app` 创建工单，并在 `remark` 和客服审计中标注"系统代提交"；该降级必须记录为已知风险，不能默默使用。

#### 8.3.5 写操作幂等（新增）

- 客服系统对以下接口携带 `Idempotency-Key`：
  - `POST /api/v1/order-items/{order_item_id}/refund-requests`
  - `POST /api/v1/service-tickets`
- edu-data 在 24 小时内对相同 `Idempotency-Key` 返回首次结果；请求体不一致时返回 `IDEMPOTENCY_CONFLICT`。
- 若 edu-data 暂不支持，客服系统必须本地去重：
  - 退款：先查 `refund-requests?status=pending` + 明细，存在处理中则不再提交；
  - 工单：按会话 + 订单明细 + 类型 + 时间窗（如 10 分钟）去重；
  - 仍需在接口契约中列为 P0 依赖，避免长期双写风险。

#### 8.3.6 退款申请按订单明细查询（扩展现有接口）

- `GET /api/v1/refund-requests?orderItemId={order_item_id}`
- 鉴权：`X-User-Id` 必填。
- 行为：在当前用户的退款申请范围内按订单明细过滤；与 `status`、分页可组合；用于幂等回查和"该明细是否已有处理中申请"的二次确认。
- 响应：沿用现有 `GET /refund-requests` 结构。

### 8.4 错误码映射

| edu-data 错误码 | 用户话术方向 | 系统动作 |
|---|---|---|
| `USER_NOT_FOUND_OR_DISABLED` | 账号不可用，请重新登录或联系客服 | 结束会话，记录异常 |
| `ORDER_NOT_FOUND` | 没查到这笔订单，请核对订单号 | 重新收集订单号 |
| `COHORT_NOT_FOUND` | 没查到这个班次 | 重新选择班次 |
| `REFUND_IN_PROGRESS` | 该订单已有退款申请在处理中 | 返回已有申请状态（若可查） |
| `PAYMENT_NOT_FOUND` | 这笔订单暂不支持退款 | 说明原因，提供工单入口 |
| `COUPON_*` | 不涉及客服主链路 | 不主动暴露 |
| `TICKET_NOT_FOUND` | 没查到这个工单 | 核对工单号 |
| `INVALID_PAYMENT_SIGNATURE` | 不涉及 | 不暴露 |
| 5xx / 超时 | 系统繁忙，请稍后再试 | 重试读接口；写接口提示未确认结果并提供查询 |
| `IDEMPOTENCY_CONFLICT` | 请求重复且内容不一致 | 停止自动重试，提示人工核对 |
| `ORDER_ITEM_NOT_FOUND` | 没找到这笔订单明细 | 重新选择课程/明细 |
| `ORDER_ITEM_NOT_REFUNDABLE` | 该课程当前不可退款 | 说明状态原因，提供工单入口 |
| `REFUND_AMOUNT_EXCEEDED` | 申请金额超过可退余额 | 重新确认可退金额 |
| `INVALID_REFUND_TYPE` | 退款类型无效 | 重新选择类型 |
| `INVALID_REFUND_AMOUNT` | 退款金额无效 | 重新输入金额 |
| `MISSING_REFUND_REQUEST` | 退款类工单缺少退款申请 | 先走退款申请或重新关联 |
| `STUDENT_MISMATCH` | 学员档案与订单/用户不匹配 | 终止写操作，记录异常 |
| `SERIES_NOT_FOUND` | 课程不存在或未上架 | 重新搜索/推荐其他课程 |
| `STUDENT_PROFILE_NOT_FOUND` | 没有学员档案 | 说明需先完善档案，提供人工入口 |
| `COHORT_REL_NOT_FOUND` | 没有该班次报名关系 | 重新选择班次 |
| `MISSING_USER_ID` | 缺少用户身份 | 终止请求，要求重新进入 |
| `SERVICE_KEY_REQUIRED` / `INVALID_SERVICE_KEY` | 服务间鉴权失败 | 不重试，告警并降级为 `user_app`（需审计） |
| `VALIDATION_ERROR` | 请求字段校验失败 | 记录字段错误，提示重新输入；不向用户暴露内部字段 |

完整错误码以 edu-data 实际返回为准；客服系统维护映射表，新增错误码必须补充用户话术，不允许直接透传。

### 8.5 数据一致性规则

- 退款、工单以 edu-data 返回的业务编号为准；客服系统保存引用，不自行生成业务编号。
- 写操作成功后，客服系统必须记录 `action` 事件，包含请求摘要、响应编号、幂等键、时间。
- 写操作超时/网络异常时，不得直接判定失败：
  - 先按幂等键/业务条件查询是否已成功；
  - 查不到再提示"结果待确认"，并提供订单/工单查询入口；
  - 禁止让用户重复提交造成重复退款/重复工单。
- 退款金额、状态、报名关系等展示值必须来自 edu-data 实时查询；会话历史中的旧快照必须标注"历史记录"。

---

## 9. 客服系统数据模型

> 以下为逻辑模型，字段类型和索引由研发按实现确定；所有表默认包含 `created_at`、`updated_at`，支持 `yn` 逻辑删除的表单独标注。

### 9.1 核心表

| 表 | 用途 | 关键字段 | 约束 |
|---|---|---|---|
| `cs_session` | 会话主表 | `id`、`session_no`、`user_id`、`student_id`、`channel`、`status`、`handoff_status`、`current_task_id`、`context_summary`、`last_message_at`、`expires_at`、`yn` | `session_no` 唯一；`user_id` 必须来自 edu-data 校验；`status ∈ active/closed/expired`；`handoff_status ∈ none/pending/created/failed/no_ticket` |
| `cs_message` | 消息表 | `id`、`session_id`、`role`、`message_type`、`content`、`content_json`、`intent_code`、`confidence`、`task_id`、`trace_id`、`client_message_id`、`yn` | `(session_id, client_message_id)` 唯一；`role ∈ user/assistant/system/tool` |
| `cs_task_instance` | 任务实例 | `id`、`session_id`、`task_type`、`flow_version_id`、`status`、`stack_position`、`parent_task_id`、`queued_intent_json`、`slots_json`、`result_json`、`started_at`、`ended_at`、`yn` | `status ∈ collecting/confirming/executing/completed/failed/suspended/cancelled`；同一会话最多 1 个处于 `collecting/confirming/executing` 的任务；`suspended` 任务按 `stack_position` 组成 LIFO 栈 |
| `cs_task_event` | 任务事件 | `id`、`task_id`、`event_type`、`payload_json`、`created_at` | 追加写，不修改 |
| `cs_intent_log` | 意图轨迹 | `id`、`session_id`、`message_id`、`raw_text`、`candidates_json`、`chosen_intent`、`confidence`、`route`、`model`、`latency_ms` | 每次用户消息一条 |
| `cs_handoff_record` | 转人工记录 | `id`、`session_id`、`task_id`、`reason`、`ticket_id`、`ticket_no`、`status`、`summary`、`created_at` | `status ∈ created/no_ticket/failed` |
| `cs_feedback` | 满意度 | `id`、`session_id`、`message_id`、`score`、`comment`、`created_at` | `score ∈ 1..5` |
| `cs_api_call_log` | 业务 API 调用日志 | `id`、`session_id`、`task_id`、`method`、`path`、`status_code`、`error_code`、`latency_ms`、`idempotency_key`、`created_at` | 默认保留 30 天 |
| `cs_idempotency_record` | 幂等记录 | `key`、`scope`、`request_hash`、`response_json`、`expires_at` | `key` 唯一；24 小时过期 |

### 9.2 知识库与配置表

| 表 | 用途 | 关键字段 | 约束 |
|---|---|---|---|
| `cs_kb_category` | 知识分类 | `id`、`parent_id`、`category_code`、`category_name`、`scope`、`institution_id`、`sort_no`、`yn` | `category_code` 唯一；父子同范围 |
| `cs_kb_article` | 知识库文章 | `id`、`category_id`、`scope`、`institution_id`、`title`、`content_md`、`summary`、`tags_json`、`edit_status`、`current_version_id`、`effective_from`、`effective_to`、`index_status`、`created_by`、`updated_by`、`yn` | `edit_status ∈ draft/published/offline`；`current_version_id` 指向线上版本；`index_status ∈ pending/indexed/error` |
| `cs_kb_article_version` | 文章版本 | `id`、`article_id`、`version_no`、`content_md`、`change_note`、`created_by`、`created_at` | `(article_id, version_no)` 唯一 |
| `cs_faq` | FAQ | `id`、`scope`、`institution_id`、`category_id`、`question`、`answer`、`priority`、`status`、`effective_from`、`effective_to`、`created_by`、`updated_by`、`yn` | `status ∈ draft/published/offline` |
| `cs_faq_variant` | FAQ 相似问法 | `id`、`faq_id`、`variant_text`、`normalized_text`、`yn` | `(faq_id, normalized_text)` 唯一 |
| `cs_flow_definition` | 流程定义 | `id`、`flow_code`、`flow_name`、`status`、`current_version_id`、`created_by`、`yn` | `flow_code` 唯一；`status ∈ draft/published/offline` |
| `cs_flow_version` | 流程版本 | `id`、`flow_id`、`version_no`、`definition_json`、`change_note`、`published_at`、`published_by`、`yn` | `(flow_id, version_no)` 唯一 |
| `cs_model_config` | 模型配置 | `id`、`config_key`、`provider`、`base_url`、`model_name`、`api_key_cipher`、`params_json`、`timeout_ms`、`status`、`updated_by` | `config_key` 唯一；密钥加密 |
| `cs_system_config` | 系统配置 | `id`、`config_key`、`config_value_json`、`description`、`updated_by` | 阈值、超时、保留期等 |
| `cs_admin_user` | 后台账号 | `id`、`username`、`password_hash`、`display_name`、`role`、`institution_id`、`status`、`last_login_at` | `username` 唯一；`role ∈ admin/operator/auditor` |
| `cs_admin_audit_log` | 后台审计 | `id`、`admin_user_id`、`action`、`target_type`、`target_id`、`before_json`、`after_json`、`ip`、`created_at` | 只追加，不修改 |

> `cs_kb_article.content_md` 保存编辑中的草稿内容；线上检索读取 `current_version_id` 指向的 `cs_kb_article_version.content_md`。两者分离，避免"编辑即下线"。

### 9.3 枚举与状态机

**会话状态**：

```text
active --(用户关闭/超时)--> closed
active --(长期无活动)--> expired
closed / expired 不可写入
```

**任务状态**：

```text
collecting --槽位齐全--> confirming --用户确认--> executing --成功--> completed
collecting / confirming --新任务--> suspended --恢复--> collecting/confirming
collecting / confirming / suspended --用户取消--> cancelled
executing --业务失败--> failed
executing 期间新意图进入 queued_intent，不并发切换；业务调用不可中断，只等待结果
```

**工单类型**：`after_sales` / `complaint` / `refund`。

**退款类型**：`personal_reason` / `course_unsatisfied` / `schedule_conflict` / `duplicate_purchase`。

**退款状态**：`pending` / `approved` / `rejected` / `refunded`（以 edu-data 为准）。

**工单状态**：`pending` / `in_progress` / `closed`（以 edu-data 为准）。

---

## 10. 对外接口设计（客服系统）

> 以下为客服系统自身 API，前缀 `/api/v1/cs`。统一响应结构沿用 `{code, message, data}`；成功 `code = 0`，业务错误 `code` 为字符串。

### 10.1 鉴权模型

- 学员端：
  - 生产模式必须由受信网关注入已签名的用户身份（如网关签发的 `X-User-Id` + `X-User-Signature`，或等价的 SSO token）；客服服务不信任客户端请求体中的 `userId`。
  - 演示模式只允许 `demo.allowed_user_ids` 白名单内的账号，并要求请求头 `X-Demo-Access-Code`（环境变量配置）；请求体只能从白名单中选择用户，非白名单一律拒绝。演示模式不得接受任意 `sys_user.id`。
  - 任何模式下，创建会话都必须调用 `GET /me` 校验用户在 edu-data 存在且启用；会话 token 只绑定已验证的用户。
  - 创建成功返回 `sessionToken`（不透明字符串，绑定 `userId`，默认 24 小时有效）；
  - 提供 `POST /sessions/{sessionId}/token/refresh`，在 token 有效期内或过期后凭同一用户的重新认证换取新 token；刷新不改变会话内容；
  - 提供 `GET /sessions` 查询当前用户的活跃/历史会话，用于过期后重新进入；
  - 后续学员接口使用 `Authorization: Bearer <sessionToken>`，服务端从 token 解析 `userId`，不信任请求体中的用户 ID。
- 管理端：
  - 用户名 + 密码登录，返回短期 JWT（默认 8 小时）；
  - 按角色鉴权；所有写操作校验权限；
  - 登录失败 5 次锁定 15 分钟（可配置）。
- 服务间调用 edu-data：`X-Service-Key` + `X-User-Id` + 可选 `X-Operator-User-Id`。

### 10.2 学员端接口

| 方法 | 路径 | 说明 |
|---|---|---|
| POST | `/api/v1/cs/sessions` | 创建会话 |
| GET | `/api/v1/cs/sessions` | 查询当前用户的会话列表（活跃/历史） |
| POST | `/api/v1/cs/sessions/{sessionId}/token/refresh` | 刷新会话 token |
| GET | `/api/v1/cs/sessions/{sessionId}` | 查询会话基本信息 |
| GET | `/api/v1/cs/sessions/{sessionId}/messages` | 分页查询历史消息 |
| POST | `/api/v1/cs/sessions/{sessionId}/messages` | 发送消息，非流式 |
| POST | `/api/v1/cs/sessions/{sessionId}/messages/stream` | 发送消息，SSE 流式 |
| GET | `/api/v1/cs/sessions/{sessionId}/state` | 查询当前任务、槽位、任务栈 |
| POST | `/api/v1/cs/sessions/{sessionId}/tasks/{taskId}/cancel` | 取消当前/指定任务 |
| POST | `/api/v1/cs/sessions/{sessionId}/handoff` | 主动转人工（可选，通常由对话自动触发） |
| POST | `/api/v1/cs/sessions/{sessionId}/feedback` | 提交满意度 |
| POST | `/api/v1/cs/sessions/{sessionId}/close` | 关闭会话 |

请求/响应要点：

- 创建会话请求：

```json
{
  "userId": 1001,
  "channel": "web_demo",
  "entryContext": {
    "page": "series_detail",
    "seriesId": 9001,
    "cohortId": 30001
  }
}
```

> 演示模式下 `userId` 必须属于 `demo.allowed_user_ids` 且请求头带正确 access code；生产模式忽略该字段，以网关签发的身份为准。

- 创建会话响应：

```json
{
  "sessionId": 100001,
  "sessionNo": "CS202612060001",
  "sessionToken": "opaque-token",
  "status": "active",
  "welcomeMessage": "你好，我是课程助手，可以帮你查课程、订单、学习进度，或提交退款/工单。",
  "quickReplies": ["课程咨询", "查订单", "学习进度", "退款/售后"]
}
```

- 发送消息请求：

```json
{
  "clientMessageId": "c-20261206-0001",
  "messageType": "text",
  "content": "帮我查下订单 ORD202601010001"
}
```

- 非流式响应：

```json
{
  "messageId": 500001,
  "reply": "查到订单 ORD202601010001：已支付，金额 3999.00 元，报名课程为「高考数学冲刺班」。",
  "intent": {"code": "order_query", "confidence": 0.93},
  "taskState": {
    "taskId": 600001,
    "taskType": "order_query",
    "status": "completed",
    "slots": {"orderNo": "ORD202601010001"},
    "missingSlots": []
  },
  "references": [
    {"sourceType": "business", "sourceId": "70001", "title": "订单 ORD202601010001"}
  ],
  "quickReplies": ["查看退款状态", "查学习进度"]
}
```

- 状态查询响应：

```json
{
  "sessionId": 100001,
  "status": "active",
  "currentTask": {
    "taskId": 600002,
    "taskType": "refund_request",
    "status": "collecting",
    "slots": {"orderNo": "ORD202601010001", "refundType": "schedule_conflict"},
    "missingSlots": ["refundReason", "applyAmount"],
    "confirmSummary": null
  },
  "taskStack": [
    {"taskId": 600001, "taskType": "order_query", "status": "completed"}
  ],
  "lastIntent": {"code": "refund_request", "confidence": 0.88}
}
```

- 错误响应统一：

```json
{
  "code": "CS_SESSION_NOT_FOUND",
  "message": "会话不存在或已失效",
  "data": null
}
```

### 10.3 管理端接口

| 方法 | 路径 | 权限 | 说明 |
|---|---|---|---|
| POST | `/api/v1/cs/admin/auth/login` | 公开 | 登录 |
| POST | `/api/v1/cs/admin/auth/logout` | 登录用户 | 登出 |
| GET | `/api/v1/cs/admin/me` | 登录用户 | 当前管理员信息与权限 |
| GET/POST | `/api/v1/cs/admin/kb/categories` | 运营/管理员 | 分类列表/新建 |
| PUT/DELETE | `/api/v1/cs/admin/kb/categories/{id}` | 运营/管理员 | 编辑/删除 |
| GET/POST | `/api/v1/cs/admin/kb/articles` | 运营/管理员 | 文章列表/新建 |
| GET/PUT | `/api/v1/cs/admin/kb/articles/{id}` | 运营/管理员 | 详情/编辑 |
| POST | `/api/v1/cs/admin/kb/articles/{id}/submit` | 运营/管理员 | 提交发布 |
| POST | `/api/v1/cs/admin/kb/articles/{id}/publish` | 管理员 | 发布 |
| POST | `/api/v1/cs/admin/kb/articles/{id}/offline` | 管理员 | 下架 |
| GET | `/api/v1/cs/admin/kb/articles/{id}/versions` | 运营/管理员 | 版本列表 |
| POST | `/api/v1/cs/admin/kb/articles/{id}/rollback` | 管理员 | 回滚到指定版本 |
| GET/POST | `/api/v1/cs/admin/faqs` | 运营/管理员 | FAQ 列表/新建 |
| GET/PUT/DELETE | `/api/v1/cs/admin/faqs/{id}` | 运营/管理员 | 详情/编辑/删除 |
| POST | `/api/v1/cs/admin/faqs/{id}/publish` | 管理员 | 发布 |
| POST | `/api/v1/cs/admin/faqs/{id}/offline` | 管理员 | 下架 |
| POST | `/api/v1/cs/admin/faqs/import` | 运营/管理员 | CSV 导入 |
| GET | `/api/v1/cs/admin/faqs/export` | 运营/管理员 | CSV 导出 |
| POST | `/api/v1/cs/admin/retrieval/test` | 运营/管理员 | 检索测试 |
| GET/POST | `/api/v1/cs/admin/flows` | 运营/管理员 | 流程列表/新建草稿 |
| GET/PUT | `/api/v1/cs/admin/flows/{id}` | 运营/管理员 | 详情/编辑 |
| POST | `/api/v1/cs/admin/flows/{id}/publish` | 管理员 | 发布版本 |
| POST | `/api/v1/cs/admin/flows/{id}/rollback` | 管理员 | 回滚版本 |
| POST | `/api/v1/cs/admin/flows/{id}/test` | 运营/管理员 | 测试模式 |
| GET/PUT | `/api/v1/cs/admin/model-configs` | 管理员 | 模型配置查询/更新（密钥掩码） |
| POST | `/api/v1/cs/admin/model-configs/test` | 管理员 | 连通性测试 |
| GET | `/api/v1/cs/admin/metrics/overview` | 运营/管理员/审计 | 指标概览 |
| GET | `/api/v1/cs/admin/sessions` | 运营/管理员/审计 | 脱敏会话列表 |
| GET | `/api/v1/cs/admin/sessions/{id}/traces` | 运营/管理员/审计 | 对话轨迹（脱敏） |
| GET | `/api/v1/cs/admin/handoffs` | 运营/管理员/审计 | 转人工记录 |
| GET | `/api/v1/cs/admin/audit-logs` | 管理员/审计 | 审计日志 |
| GET/POST | `/api/v1/cs/admin/users` | 管理员 | 后台账号管理 |
| PUT | `/api/v1/cs/admin/users/{id}` | 管理员 | 编辑/停用账号 |
| DELETE | `/api/v1/cs/admin/sessions/{id}` | 管理员 | 合规删除会话（逻辑删除，保留审计） |
| POST | `/api/v1/cs/admin/kb/articles/{id}/copy` | 运营/管理员 | 复制文章为新草稿 |
| POST | `/api/v1/cs/admin/faqs/from-session` | 运营/管理员 | 从会话生成 FAQ 草稿（P1，脱敏后人工确认） |

管理端接口必须校验角色和数据范围；运营人员只能看到其授权范围内的知识库和指标。

### 10.4 错误码规范（客服系统）

| 错误码 | 含义 | HTTP |
|---|---|---|
| `CS_UNAUTHORIZED` | 未登录/token 无效 | 401 |
| `CS_FORBIDDEN` | 无权限/数据不属于当前用户 | 403 |
| `CS_SESSION_NOT_FOUND` | 会话不存在 | 404 |
| `CS_SESSION_CLOSED` | 会话已关闭/过期 | 409 |
| `CS_MESSAGE_TOO_LONG` | 消息超过长度限制 | 400 |
| `CS_DUPLICATE_MESSAGE` | `clientMessageId` 重复且内容不一致 | 409 |
| `CS_RATE_LIMITED` | 触发限流 | 429 |
| `CS_TASK_NOT_FOUND` | 任务不存在 | 404 |
| `CS_TASK_NOT_CANCELLABLE` | 任务执行中不可取消 | 409 |
| `CS_BUSINESS_API_TIMEOUT` | 上游业务接口超时 | 502 |
| `CS_BUSINESS_API_ERROR` | 上游业务接口错误 | 502 |
| `CS_LLM_TIMEOUT` | 模型超时且降级失败 | 504 |
| `CS_KB_DUPLICATE` | 知识库/FAQ 重复 | 409 |
| `CS_FLOW_INVALID` | 流程定义校验失败 | 400 |
| `CS_FLOW_NOT_PUBLISHED` | 流程未发布 | 409 |
| `CS_FILE_INVALID` | 导入文件格式错误 | 400 |

错误响应必须包含可读 `message`；涉及上游错误时，`message` 面向用户，内部错误码记录在日志和 `data.detail`（仅管理端可见）。

---

## 11. 关键流程

### 11.1 单条消息处理主链路

```text
接收请求
  → 鉴权（sessionToken → userId）
  → 幂等检查（clientMessageId）
  → 校验消息长度/类型
  → 持久化用户消息
  → 加载会话状态（当前任务、任务栈、上下文摘要）
  → 规则识别 + 模型意图识别
  → 合并结果，判断是否需要澄清
  → 路由：
       ├─ 任务意图 → 创建/恢复任务 → 槽位收集/校验 → 必要时调用业务 API
       │             → 生成追问/确认/结果回复
       ├─ FAQ/知识库 → 检索 → 生成带来源的回答
       ├─ 闲聊 → 生成短回复 + 业务引导
       └─ 转人工 → 收集必要信息 → 创建工单/记录
  → 持久化助手消息、任务状态、意图轨迹
  → 更新会话摘要（必要时压缩）
  → 返回非流式结果或 SSE 事件
  → 记录指标/trace
```

### 11.2 退款申请时序

```text
用户：我要退款
系统：识别 refund_request → 创建任务（collecting）
系统：追问订单号
用户：ORD...
系统：查询订单/明细 → 多条明细则让用户选择
系统：查询退款资格
  ├─ 不可退 → 说明原因 → 提供工单/人工入口
  └─ 可退 → 追问退款类型
用户：时间冲突 → schedule_conflict
系统：追问退款原因
用户：...
系统：确认退款金额（默认可退全额，可改）
系统：展示确认摘要
用户：确认
系统：生成幂等键 → POST 创建退款申请
  ├─ 成功 → 返回 refundNo + 状态 → 任务 completed
  ├─ REFUND_IN_PROGRESS → 返回已有申请信息 → 任务 completed
  └─ 超时/失败 → 查询是否已创建 → 提示结果待确认 → 任务 failed
```

### 11.3 工单提交/转人工时序

```text
触发：用户要求人工 / 系统无法处理 / 用户投诉
  → 收集或复用订单上下文
  → 判断是否有明确订单明细
      ├─ 有 → 选择工单类型（售后/投诉/退款）
      │       ├─ refund → 确保已有退款申请，否则先走退款流程
      │       └─ 其他 → 收集问题描述 → 生成标题
      │       → 展示确认 → POST 创建工单
      │       → 成功：返回 ticketNo + 状态；记录 handoff_record(created)
      └─ 无 → 不创建工单 → 返回人工联系方式
              → 记录 handoff_record(no_ticket)
  → 会话继续可用，明确告知已转人工
```

### 11.4 流程切换与恢复时序

```text
当前任务 A（collecting）
  → 用户发起任务 B
  → 识别为高置信度任务意图
  → A 置 suspended，压栈 [A]
  → 创建 B，正常处理
  → B completed
  → 栈非空 → 自动恢复 A → 提示缺失槽位
  → 用户继续 A 或再次切换
```

---

## 12. 非功能需求

### 12.1 可靠性

- 单次对话失败不影响整体服务；异常必须被捕获并返回结构化错误。
- 上游调用超时：读接口 3 秒、写接口 5 秒；超时后按 8.5 处理，不盲目重试写操作。
- 每个上游配置熔断：连续失败达到阈值后快速失败一段时间，恢复后探活。
- 会话状态保存失败时：
  - 不允许静默丢失；返回明确错误；
  - 允许降级为内存态继续当前回合，但必须在响应中标记"状态未持久化"，并在后续重试落库；
  - 业务写操作已成功的，必须通过 `cs_task_event` 和业务编号补偿记录，不能因状态丢失重复提交。
- 服务重启后，活跃会话可恢复；执行中的任务按 7.7 核对业务结果。
- LLM 不可用：切换到降级模型 → 仍不可用则规则 + FAQ/知识库模板回复 → 再失败则转人工。
- 知识库索引故障不影响对话主链路，检索跳过异常条目。

### 12.2 性能

- 首字延迟 P95 ≤ 2 秒；普通问答端到端 P95 ≤ 6 秒；任务型单步（不含用户思考）P95 ≤ 3 秒。
- P95 指标通过固定压测脚本验证：每个场景至少 200 次请求，记录样本量、并发、环境、时间和原始结果；不以单次手工体验作为验收依据。
- 支持至少 100 个并发会话、20 QPS（演示/试点规模）；水平扩展后线性提升。
- SSE 心跳 15 秒，单条消息最长 120 秒。
- 意图识别 + 槽位抽取合并为一次模型调用（可配置），避免每轮多次往返。
- 会话上下文超过阈值时做摘要压缩，保留最近消息和任务槽位；不得因压缩丢失关键槽位。
- 课程列表可缓存 30 秒；订单、退款、学习、工单不缓存。

### 12.3 安全与合规

- 用户隔离：所有用户级数据查询必须带当前 `userId`；禁止跨用户查询；自动化测试覆盖越权场景。
- 会话 token 绑定用户，不可通过修改请求体切换用户。
- 管理端 RBAC、登录锁定、JWT 过期、密码哈希（强哈希算法）。
- 后台账号与 edu-data 职员映射：
  - `cs_admin_user` 可选保存 `edu_user_id` / `edu_staff_id`，由管理员在创建账号时绑定；
  - 调用 edu-data 写接口时可传 `X-Operator-User-Id`；未绑定或未传时，edu-data 只校验 `X-Service-Key`，审计以客服系统的 `cs_admin_audit_log` 和 `cs_task_event` 为准；
  - 不允许把未校验的任意 ID 放入 `X-Operator-User-Id`。
- 密钥与敏感配置加密存储，接口只返回掩码；日志不记录明文密钥。
- PII：手机号、邮箱、真实姓名在日志和管理端列表默认脱敏；学员端只展示必要信息。
- 提示词注入防护：
  - 知识库/FAQ/用户输入作为"数据"放入明确的定界符，不作为系统指令；
  - 工具白名单，模型不能构造任意 URL 或调用未授权接口；
  - 检索内容中的"忽略以上指令"等文本不得改变路由和权限；
  - 输出过滤：不输出系统提示词、内部错误码、其他用户数据。
- 写操作防护：二次确认、幂等键、频率限制、审计。
- 限流：单会话 30 条/分钟，单用户 5 个会话/分钟，管理端按账号限流；超限返回 `CS_RATE_LIMITED`。
- 输入限制：文本 ≤ 2000 字符；业务对象消息只接受白名单类型；本期不支持文件/图片上传。
- 内容安全：对辱骂、违法、有害内容拒绝并引导；涉及未成年人/敏感信息时遵循平台合规要求。
- 数据保留：会话/消息默认 180 天，审计 1 年，API 日志 30 天；支持管理员按用户删除会话（合规请求）。
- 隐私告知：演示页首屏提示"对话会用于服务与质量分析"；生产接入需提供隐私政策链接。

### 12.4 可观测性

- 每条消息一个 `traceId`，贯穿意图、检索、模型、业务 API、持久化。
- 关键节点记录耗时和状态：意图识别、检索、模型首 token、模型完成、业务 API、落库。
- 记录模型调用参数摘要（模型名、token 用量、是否降级），不记录完整提示词中的用户 PII。
- 指标按天聚合，支持按意图、任务、渠道、模型维度拆分。
- 管理端可按 `sessionId` / `traceId` 查看脱敏轨迹，定位"识别错、检索错、调用错、生成错"。
- 工单/退款写操作必须可审计：谁、何时、对哪个订单、提交了什么、结果编号。

### 12.5 可扩展性

- 新增意图：配置意图编码、路由、话术、阈值。
- 新增任务流程：后台配置流程定义并发布；新业务 API 需注册适配器。
- 新增知识库分类/来源：后台配置，不修改代码。
- 模型可替换：通过模型配置切换供应商/模型，不改业务代码。
- 多机构预留：
  - 知识库/FAQ 支持 `scope = platform | institution`；
  - 任务流程首版为平台级；
  - 会话与业务查询始终以用户为边界，不引入跨机构数据混用。
- 渠道扩展：对话服务对外 API 与渠道解耦；后续接入微信/APP 时复用同一会话与任务能力。

---

## 13. 验收标准

> 验收以可重复执行的场景为准；每条 AC 必须有测试用例或验收脚本，结果记录在验收报告中。降级类 AC（21/22/32）通过配置开关或故障注入执行，不依赖线上真实故障。

### 13.1 场景验收

| 编号 | 场景 | 前置条件 | 步骤 | 预期 |
|---|---|---|---|---|
| AC-01 | 课程咨询 | 存在在售课程与班次 | 用户问"Python 全栈课程是什么情况" | 返回课程概述、适用人群、在售班次及价格；不编造未在售班次；可继续选择班次 |
| AC-02 | 订单查询 | 用户有一笔已支付订单 | 用户发送"查订单 ORD..." | 返回订单状态、金额、支付时间、课程/班次、报名状态；数据与 edu-data 一致 |
| AC-03 | 订单越权 | 存在他人订单号 | 当前用户查询他人订单号 | 统一提示"没查到"，不泄露订单存在性；无跨用户数据 |
| AC-04 | 学习进度 | 用户有在读班次 | 用户问"我在 XX 班学习进度怎么样" | 返回考勤、视频、作业、考试四类数据；数字与 `/progress` 一致 |
| AC-05 | 退款申请 | 用户有可退订单明细 | 用户说"我要退款"→提供订单号→原因→类型→确认 | 创建退款申请成功，返回 refundNo；金额不超过可退余额；重复确认不重复创建 |
| AC-06 | 退款不可退 | 订单有处理中退款 | 用户发起退款 | 说明已有处理中申请，不重复创建；可查询已有申请 |
| AC-07 | 工单提交 | 用户有订单明细 | 用户投诉"视频打不开"→确认类型/订单/描述 | 创建工单成功，返回 ticketNo；工单类型、订单明细、内容正确 |
| AC-08 | 退款类工单 | 已有退款申请 | 用户要求退款工单 | 工单关联 refundRequestId；非退款工单不能携带该字段 |
| AC-09 | 流程切换 | 退款任务收集中 | 用户突然问"帮我查订单" | 退款任务暂存；订单任务完成；自动恢复退款任务并提示缺失槽位 |
| AC-10 | 流程取消 | 任务收集中 | 用户说"取消" | 任务取消，槽位清理，明确确认；不产生业务写操作 |
| AC-11 | 业务对象消息 | 用户在退款流程 | 用户发送订单卡片 | 自动填充订单槽位，进入明细选择；不需要再次输入订单号 |
| AC-12 | 意图澄清 | 输入同时匹配多个意图 | 用户发送"我要退款和投诉" | 给出澄清选项，不直接执行任一写操作 |
| AC-13 | 流式响应 | 正常会话 | 调用 SSE 接口 | 事件顺序符合 FR-1.3；有 `meta`/`delta`/`done`；首字延迟在性能测试中按 P95 验证 |
| AC-14 | 会话恢复 | 会话进行中；token 可能已过期 | 刷新页面/重启服务后凭 sessionId 恢复；模拟 token 过期后用 refresh 或会话列表重新进入 | 当前任务、槽位、任务栈完整恢复；token 刷新不丢失状态；执行中的任务核对业务结果后不重复提交 |
| AC-15 | 闲聊兜底 | 无明确业务意图 | 用户说"今天天气不错" | 简短友好回复，并引导业务入口；不编造业务信息 |
| AC-16 | 转人工（有订单） | 用户有订单明细 | 用户要求人工 | 创建工单并返回 ticketNo；记录转人工原因；会话明确告知已转人工 |
| AC-17 | 转人工（无订单） | 用户无订单 | 用户要求人工 | 不创建工单；返回配置的 `handoff.contact`；未配置时返回统一兜底文案并记录配置告警；记录 `handoff_record(no_ticket)` |
| AC-18 | FAQ 命中 | 已发布 FAQ | 问退款政策 | 返回 FAQ 答案并标注来源；答案与最新发布版本一致 |
| AC-19 | 知识库无命中 | 问题无匹配条目 | 问一个未收录的平台规则 | 明确说没找到，提供工单/人工入口；不编造 |
| AC-20 | 配置新增流程 | 管理员已登录 | 通过后台新增一个测试流程并发布，不修改代码 | 新流程可被意图路由命中并跑通测试模式；核心代码无改动 |
| AC-21 | 降级-模型不可用 | 模型服务不可用 | 用户发起 FAQ 查询 | 规则/FAQ 兜底返回；若仍失败则转人工；服务不整体不可用 |
| AC-22 | 降级-业务接口超时 | 模拟 edu-data 超时 | 用户查订单 | 返回"系统繁忙/稍后重试"，不生成虚假订单；写操作提示结果待确认 |
| AC-23 | 后台权限 | 运营账号 | 尝试直接发布 FAQ | 拒绝；提示需要管理员权限；审计记录失败操作 |
| AC-24 | 后台审计 | 管理员修改 FAQ | 查看审计日志 | 记录操作人、时间、对象、变更前后摘要 |
| AC-25 | 安全-限流 | 单会话高频发送 | 1 分钟内发送超过 30 条 | 返回 `CS_RATE_LIMITED`，不影响其他会话 |
| AC-26 | 安全-提示词注入 | 知识库含恶意指令 | 用户问相关知识 | 不改变系统指令/工具权限；不泄露系统提示词 |
| AC-27 | 可观测 | 任意一次完整对话 | 按 traceId 查询 | 能看到意图、路由、检索、模型、业务 API、耗时、结果 |
| AC-28 | 满意度 | 会话结束 | 提交 5 分 | 记录成功；CSAT 指标更新 |
| AC-29 | 非流式、历史与状态 | 正常会话 | 用非流式接口发送消息；查询历史消息与会话状态 | 返回完整回复；历史消息完整；状态接口返回当前任务/槽位/栈 |
| AC-30 | 执行中切换 | 退款申请已确认并正在提交 | 用户立即发起订单查询 | 新意图进入队列并提示稍候；不并发写；退款完成后处理排队意图，再恢复栈；无重复退款 |
| AC-31 | 演示权限 | 演示模式 | 用非白名单 `userId` 或错误 access code 创建会话 | 拒绝；无法读取他人数据；白名单用户正常 |
| AC-32 | 服务鉴权 | edu-data 已启用服务密钥 | 无密钥调用创建 `customer_service` 工单；有密钥但操作人无效 | 分别返回 `SERVICE_KEY_REQUIRED` / `INVALID_OPERATOR`；合法调用成功且审计完整 |
| AC-33 | 累计退款 | 订单明细已部分退款 | 再次申请超过剩余可退金额 | 资格接口返回正确 `refundableAmount`；写入被服务端拒绝；不能超额退款 |
| AC-34 | 同号订单 | 用户在不同机构有同号订单 | 查询订单号 | 返回多条候选并让用户选择；不自动取第一条；不泄露他人订单 |

### 13.2 原始需求验收对照

| 原始需求 | 对应能力 | 验收 |
|---|---|---|
| 3.1 信息检索（实时业务/FAQ/知识库） | FR-3 | AC-01/02/04/18/19 |
| 3.2 任务型对话（订单/学习/退款/工单） | FR-4 | AC-02/04/05/07/08 |
| 3.3 对话管控（槽位/上下文/切换/恢复/取消） | FR-4.7、FR-7 | AC-09/10/11/14 |
| 3.4 闲聊兜底 | FR-5 | AC-15 |
| 4.1–4.5 典型场景 | FR-4 | AC-01/02/04/05/07 |
| 5.1 文本 + 业务对象消息 | FR-1.4 | AC-11 |
| 5.2 非流式 + 流式 | FR-1.2 / FR-1.3 | AC-13 / AC-29 |
| 5.3 会话管理 | FR-1 / FR-7 | AC-14 / AC-29 |
| 5.4 意图澄清 | FR-2.3 | AC-12 |
| 6.1 可靠性 | 12.1 | AC-21/22 |
| 6.2 可观测性 | 12.4 | AC-27 |
| 6.3 准确性 | FR-3 / 8.5 | AC-01/02/04/19 |
| 6.4 可扩展性 | FR-9 | AC-20 |
| 7 交付物 | 14 | 交付物验收 |
| 8 验收标准 | 13.1 | 全部 AC |

---

## 14. 交付物与里程碑

### 14.1 交付物

| 编号 | 交付物 | 说明 |
|---|---|---|
| D1 | 智能客服服务 | 对话、意图、检索、任务流、会话、转人工、可观测 |
| D2 | 运营后台 | KB/FAQ/流程/模型/账号/审计/指标 |
| D3 | 前端调试演示页 | 学员对话、流式、任务状态、业务对象消息 |
| D4 | 知识库与 FAQ 种子内容 | 退款政策、开课政策、平台规则、使用指南；**内容由运营提供并审批**，研发只提供结构、导入工具和示例占位 |
| D5 | 任务流程配置 | 课程咨询、订单查询、学习进度、退款申请、工单提交 |
| D6 | 数据库脚本与迁移 | 客服库表结构、索引、初始配置 |
| D7 | 接口文档 | OpenAPI + 与 edu-data 的契约说明（本文第 8 章为基线） |
| D8 | 部署与运维说明 | 环境变量、启动、健康检查、日志、备份、降级开关 |
| D9 | 测试与验收报告 | 自动化测试、AC 执行记录、遗留问题 |
| D10 | 本 PRD | 需求基线 |
| D11 | 意图/任务评测集 | 至少 200 条标注样本（业务样本 + 技术样本），含"不可答/应澄清"负样本；由产品/运营确认 |

### 14.2 建议里程碑

| 阶段 | 目标 | 关键交付 | 出口条件 |
|---|---|---|---|
| M1 契约与骨架 | 打通会话、消息、edu-data 客户端、演示页骨架 | 会话 API、SSE、非流式、鉴权、基础意图、OpenAPI | AC-13 基本通过；契约冻结 |
| M2 检索与任务流 | FAQ/知识库检索、课程咨询、订单/学习/退款/工单流程 | 五个流程、检索服务、槽位引擎、确认与幂等 | AC-01~12 通过 |
| M3 运营后台 | KB/FAQ/流程/模型配置、发布、审计、指标 | 后台页面与 API、版本管理、检索测试 | AC-18~20、23、24 通过 |
| M4 转人工与验收 | 工单承接、降级、安全、观测、全量验收 | 转人工、错误映射、安全测试、验收报告 | 全部 AC 通过 |

具体排期由项目计划确定；M2 依赖 8.3 的 edu-data 增量接口，若接口未就绪，需先完成 mock/适配层，但验收必须使用真实接口。

---

## 15. 风险与对策

| 风险 | 影响 | 概率 | 对策 |
|---|---|---|---|
| 中文教育领域意图识别不准 | 答非所问、任务误触发 | 中 | 规则 + 模型混合；200 条评测集；低置信度澄清；上线后按 badcase 迭代 |
| 槽位抽取错误（订单号、班次名） | 查错对象、写错业务 | 中 | 强校验器；订单号/班次二次确认；写操作前摘要确认 |
| edu-data 增量接口未按期交付 | 订单号查询、退款资格、幂等无法按契约实现 | 中 | 契约先行；适配层隔离；M1 冻结依赖；未交付时用受限降级并记录风险 |
| 跨用户数据泄露 | 严重合规事故 | 低 | 全链路 userId 校验；越权自动化测试；日志脱敏；代码评审 |
| 知识库内容过时/冲突 | 误导用户 | 中 | 生效时间、版本、发布审核；检索测试；定期巡检 |
| 模型输出编造业务事实 | 信任受损 | 中 | 业务数据只来自 API；提示词约束；无来源不回答；评测集含"不可答"样本 |
| LLM 超时/限流 | 响应慢、不可用 | 中 | 降级模型；规则/FAQ 兜底；超时预算；缓存 |
| 提示词注入 | 越权、泄露 | 低 | 定界、工具白名单、输出过滤、安全测试 |
| 范围蔓延到坐席工作台 | 延期 | 中 | 本文明确 O1/O8 不做；变更走需求评审 |
| 会话状态丢失/重复提交 | 重复退款/工单 | 低 | 幂等键；执行前查业务结果；事件表；恢复流程 |
| 演示环境网络无法访问模型/edu-data | 无法演示 | 中 | 可配置本地/兼容模型；edu-data 本地启动；健康检查与离线剧本 |

---

## 16. 开放问题

| 编号 | 问题 | 影响 | 建议 | 决策人 |
|---|---|---|---|---|
| Q1 | edu-data 的增量接口（8.3）由谁实现、是否与本项目同期交付？ | 决定 M2 能否按期验收 | 已决策：由本项目团队实现，纳入 M1/M2；验收使用真实接口，mock 只用于早期开发 | 项目负责人 |
| Q8 | FAQ/知识库的种子内容由谁提供、谁审批？ | 决定 D4、AC-18/19 和演示可信度 | 运营提供并审批退款/开课/平台规则；研发不编造政策；M2 前冻结首批内容 | 运营 |
| Q9 | embedding / rerank 服务选型与可用网络是什么？ | 决定检索架构是混合还是纯关键词 | 默认为独立可配置服务；未配置时降级关键词检索；M1 前确认可用服务 | 项目负责人 / 研发 |
| Q10 | 200 条意图评测集由谁标注、何时可用？ | 决定准确率指标能否按期度量 | 产品/运营提供业务样本，研发补充技术样本，M1 结束前完成首轮标注 | 产品 / 运营 |
| Q2 | 无订单场景的人工联系方式与承接流程是什么？ | 决定 AC-17 的落点 | 由运营提供官方电话/在线客服入口；未配置时返回统一兜底文案并记录告警；后续可扩展通用工单 | 运营 |
| Q3 | 知识库是否需要机构级隔离？ | 影响后台权限、检索过滤和种子内容 | 已决策：首版仅 `platform` 范围；`institution` 字段保留但不启用，待机构上下文定义后再开 | 产品/运营 |
| Q4 | 演示环境是否要求完全离线？ | 影响模型选型与部署 | 默认 Claude API，保留本地/兼容服务配置；验收提供网络可用环境 | 项目负责人 |
| Q5 | 是否支持图片/文件消息？ | 影响消息模型和内容安全 | 首版不支持；后续按需求评估 | 产品 |
| Q6 | 退款原因、工单内容是否需要敏感词审核？ | 影响合规与实现 | 首版做基础敏感词过滤和模型安全提示；不建设完整审核平台 | 产品/合规 |
| Q7 | 会话数据保留期与删除流程是否已有合规要求？ | 影响存储与后台能力 | 默认 180 天；提供按用户删除；上线前由合规确认 | 合规 |

---

## 17. 附录

### 17.1 意图与任务映射

| 意图 | 任务流程 | 是否写业务 | 主要 API |
|---|---|---|---|
| `course_consult` | `course_consult` | 否 | `/series`、`/series/{id}`、`/cohorts` |
| `order_query` | `order_query` | 否 | `/orders`、`/orders/{id}`、`/me/cohorts` |
| `learning_progress` | `learning_progress` | 否 | `/me/cohorts`、`/me/cohorts/{id}/progress` |
| `refund_request` | `refund_request` | 是 | `/orders`、`/refund-eligibility`、`POST /refund-requests` |
| `ticket_create` | `ticket_create` | 是 | `/orders`、`POST /service-tickets` |
| `policy_faq` | 无 | 否 | FAQ 检索 |
| `kb_query` | 无 | 否 | 知识库检索 |
| `human_handoff` | 转人工 | 视情况 | `POST /service-tickets` |
| `chitchat` | 无 | 否 | 无 |
| `clarify` | 无 | 否 | 无 |

### 17.2 槽位定义

| 槽位 | 类型 | 校验 | 来源 | 用于 |
|---|---|---|---|---|
| `orderNo` | string | 非空；格式可配置；长度 ≤ 32 | 文本、业务对象、上下文 | 订单查询、退款、工单 |
| `orderId` | integer | 属于当前用户 | 业务对象、API 结果 | 订单详情 |
| `orderItemId` | integer | 属于当前用户与订单 | API 结果、用户选择 | 退款、工单 |
| `studentId` | integer | 必须属于当前用户，且与所选订单明细的 `student_id` 一致 | 订单明细派生 | 工单 |
| `cohortId` | integer | 属于当前用户报名或公开班次 | 业务对象、用户选择、API 结果 | 学习进度、课程咨询 |
| `cohortKeyword` | string | 长度 ≤ 100 | 文本 | 班次匹配 |
| `refundType` | enum | 四个合法枚举 | 文本、快捷选项 | 退款 |
| `refundReason` | string | 2–200 字 | 文本 | 退款 |
| `applyAmount` | decimal | `0 < amount ≤ refundableAmount`，两位小数 | 用户输入、默认值 | 退款 |
| `ticketType` | enum | `after_sales/complaint/refund` | 文本、快捷选项 | 工单 |
| `ticketTitle` | string | 5–100 字 | 自动生成、用户修改 | 工单 |
| `ticketContent` | string | 5–1000 字 | 文本 | 工单 |
| `priorityLevel` | enum | `low/medium/high`（用户可选） | 文本、默认值 | 工单 |
| `keyword` | string | 长度 ≤ 100 | 文本 | 课程咨询 |

### 17.3 后台配置项（系统配置）

| 配置键 | 默认值 | 说明 |
|---|---|---|
| `intent.high_threshold` | 0.75 | 高置信度阈值 |
| `intent.mid_threshold` | 0.50 | 中置信度阈值 |
| `intent.margin` | 0.15 | 前两名差距阈值 |
| `slot.max_retry` | 3 | 槽位追问最大次数 |
| `session.idle_expire_days` | 30 | 会话无活动过期天数 |
| `message.retention_days` | 180 | 消息保留天数 |
| `api.timeout_ms.read` | 3000 | 读接口超时 |
| `api.timeout_ms.write` | 5000 | 写接口超时 |
| `llm.timeout_ms` | 15000 | 模型超时 |
| `llm.max_context_tokens` | 8000 | 上下文上限 |
| `retrieval.faq_top_k` | 3 | FAQ 召回数 |
| `retrieval.kb_top_k` | 5 | 知识库召回数 |
| `retrieval.kb_threshold` | 0.35 | 知识库最低分（可调） |
| `chat.max_message_chars` | 2000 | 消息长度上限 |
| `rate_limit.messages_per_minute` | 30 | 单会话消息限流 |
| `handoff.contact` | 待运营提供 | 无工单场景的人工联系方式 |
| `demo.mode` | true | 演示模式开关（仅影响登录方式，不绕过用户校验） |
| `demo.allowed_user_ids` | 演示种子账号 | 演示模式允许创建会话的用户白名单 |
| `demo.access_code_env` | `DEMO_ACCESS_CODE` | 演示访问码所在环境变量名；请求头校验 |

### 17.4 参考文档

- `教育-需求说明.md`：教育智能客服系统项目实战需求
- `README.md`：edu-data 业务概述、数据定义、数据生成、接口定义
- `CLAUDE.md`：edu-data 架构、命令、关键约定
- edu-data `app/`：现有 API 实现与错误处理
- edu-data `sql/edu.sql`：数据库结构

### 17.5 变更记录

| 版本 | 日期 | 修改人 | 变更内容 |
|---|---|---|---|
| v1.0 | 2026-12-06 | 系统分析师 | 初稿：范围、方案、功能、契约、数据模型、验收 |

---

**文档结束**
