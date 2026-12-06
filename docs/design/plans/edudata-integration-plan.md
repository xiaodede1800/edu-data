# edu-data 集成模块 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 建立客服系统与 edu-data 之间唯一、受控、可测试的集成层，覆盖现有接口、PRD §8.3 增量接口、服务鉴权、幂等、超时/重试与错误映射。

**Architecture:** 使用 httpx 封装 edu-data 客户端，按业务域拆分为只读适配器与写入适配器；所有调用统一注入 `X-User-Id`、`X-Service-Key`、`X-Operator-User-Id`、`X-Request-Id`；读接口可重试，写接口只使用幂等键且不自动重试；上游错误统一映射为客服错误与用户话术。

**Tech Stack:** Python 3.11+、httpx、pydantic、pytest、respx（HTTP mock）、MySQL 8（edu-data 侧增量接口）。

**Spec:** `docs/prd/PROJECT_PRD.md`（§4、§8、§8.5、§10.4、AC-02/03/22/32/33/34）

## Global Constraints

- 只通过 HTTP 调用 edu-data；禁止直连 edu-data 数据库。
- 用户级调用必须携带当前 `X-User-Id`；服务间写调用必须携带 `X-Service-Key`。
- 读接口默认 3 秒超时、最多 1 次重试；写接口默认 5 秒超时、不自动重试。
- 写接口必须携带 `Idempotency-Key`；超时后先回查，不重复提交。
- 错误码以 PRD §10.4 为基线；上游错误不得直接透传给学员。
- 金额两位小数；时间 `Asia/Shanghai`；分页默认 20、最大 100。

## Review Focus

- **跨用户订单/班次/退款/工单**：任何查询都必须以当前 `user_id` 为边界，查不到统一按"未找到"处理，不泄露存在性；测试覆盖他人订单号、他人 orderItemId。
- **写操作超时后的未知结果**：退款/工单请求超时不能直接判定失败；测试覆盖"上游已成功但响应丢失"的回查路径。
- **幂等冲突**：同一幂等键不同请求体必须返回 `IDEMPOTENCY_CONFLICT`；测试覆盖重复提交、并发提交、键复用。
- **服务鉴权缺失/伪造**：没有合法 `X-Service-Key` 时不得创建 `customer_service` 工单；测试覆盖缺失、错误、操作人无效。
- **同号订单跨机构**：同一用户在不同机构可能有同号订单；测试覆盖 0 条、1 条、多条候选与消歧字段。

---

## 1. 模块边界

### 1.1 负责

- edu-data HTTP 客户端、超时、重试、连接池、trace 头。
- 现有读接口的强类型适配器。
- 退款/工单写接口的适配器与幂等键。
- PRD §8.3 增量接口的实现（edu-data 侧）与客户端调用。
- 服务鉴权头、操作人审计头。
- 上游错误码到客服错误码/用户话术的映射。
- 契约测试、fake、真实集成测试。

### 1.2 不负责

- 退款/工单的业务规则（属于 business-flows）。
- 意图识别、检索策略、任务状态。
- 客服库业务表（除幂等记录由 foundation 提供）。
- 管理后台。

---

## 2. 对外接口

### 2.1 客户端方法

| 方法 | 入参 | 返回 | 说明 |
|---|---|---|---|
| `get_me` | `user_id` | 用户摘要 | `GET /me` |
| `get_student_profile` | `user_id` | 学员档案或 null | `GET /me/student-profile` |
| `list_series` | `keyword, category_id, goal_code, delivery_mode, page_no, page_size` | 分页课程列表 | `GET /series` |
| `get_series` | `series_id, user_id?` | 课程详情 | `GET /series/{id}` |
| `list_cohorts` | `series_id, user_id?` | 班次列表 | `GET /series/{id}/cohorts` |
| `get_cohort` | `cohort_id, user_id?` | 班次详情 | `GET /cohorts/{id}` |
| `list_my_orders` | `user_id, status?, order_no?, page_no, page_size` | 分页订单 | `GET /orders`（含扩展 `orderNo`） |
| `get_order` | `user_id, order_id` | 订单详情 | `GET /orders/{id}` |
| `list_my_cohorts` | `user_id, status?, keyword?, page_no, page_size` | 分页报名关系 | `GET /me/cohorts`（含扩展 `keyword`） |
| `get_my_cohort` | `user_id, cohort_id` | 报名详情 | `GET /me/cohorts/{id}` |
| `get_cohort_progress` | `user_id, cohort_id` | 进度聚合 | `GET /me/cohorts/{id}/progress` |
| `list_cohort_sessions` | `user_id, cohort_id` | 课次状态 | `GET /me/cohorts/{id}/sessions` |
| `list_refund_requests` | `user_id, status?, order_item_id?, page_no, page_size` | 分页退款 | `GET /refund-requests`（含扩展 `orderItemId`） |
| `get_refund_request` | `user_id, refund_id` | 退款详情 | `GET /refund-requests/{id}` |
| `get_refund_eligibility` | `user_id, order_item_id` | 可退资格与金额 | `GET /order-items/{id}/refund-eligibility` |
| `create_refund_request` | `user_id, order_item_id, idempotency_key, refund_type, reason, amount, operator_id?` | 退款申请摘要 | `POST /order-items/{id}/refund-requests` |
| `list_service_tickets` | `user_id, ticket_type?, status?, page_no, page_size` | 分页工单 | `GET /service-tickets` |
| `get_service_ticket` | `user_id, ticket_id` | 工单详情 | `GET /service-tickets/{id}` |
| `list_ticket_follows` | `user_id, ticket_id` | 跟进记录 | `GET /service-tickets/{id}/follow-records` |
| `create_service_ticket` | `user_id, idempotency_key, ticket_type, source, title, content, student_id, order_item_id, refund_request_id?, operator_id?` | 工单摘要 | `POST /service-tickets` |

### 2.2 返回模型

所有方法返回强类型对象或分页对象，字段名与 edu-data 响应一致；金额为 Decimal 或两位小数字符串，对外序列化时转 number。分页对象包含 `list/pageNo/pageSize/total`。

### 2.3 错误映射

| 上游错误 | 客服错误 | 用户话术方向 |
|---|---|---|
| `ORDER_NOT_FOUND` | `CS_ORDER_NOT_FOUND` | 没查到这笔订单，请核对订单号 |
| `COHORT_NOT_FOUND` | `CS_COHORT_NOT_FOUND` | 没查到这个班次 |
| `ORDER_ITEM_NOT_FOUND` | `CS_ORDER_ITEM_NOT_FOUND` | 没找到这笔订单明细 |
| `ORDER_ITEM_NOT_REFUNDABLE` | `CS_REFUND_NOT_ALLOWED` | 该课程当前不可退款 |
| `REFUND_AMOUNT_EXCEEDED` | `CS_REFUND_AMOUNT_EXCEEDED` | 申请金额超过可退余额 |
| `REFUND_IN_PROGRESS` | `CS_REFUND_IN_PROGRESS` | 已有退款申请在处理中 |
| `MISSING_REFUND_REQUEST` | `CS_REFUND_REQUIRED` | 退款工单需要先生成退款申请 |
| `STUDENT_MISMATCH` | `CS_STUDENT_MISMATCH` | 学员信息与订单不匹配 |
| `SERVICE_KEY_REQUIRED` / `INVALID_SERVICE_KEY` | `CS_SERVICE_AUTH_FAILED` | 系统暂时无法代提交，请稍后再试 |
| `IDEMPOTENCY_CONFLICT` | `CS_IDEMPOTENCY_CONFLICT` | 请求重复且内容不一致，请核对 |
| 5xx / 超时 | `CS_BUSINESS_API_TIMEOUT` / `CS_BUSINESS_API_ERROR` | 系统繁忙，请稍后再试 |

未登记的上游错误统一映射为 `CS_BUSINESS_API_ERROR`，并记录原始错误码到内部日志。

---

## 3. 数据与状态

| 数据 | 归属 | 说明 |
|---|---|---|
| 客服幂等记录 | foundation `cs_idempotency_record` | 客服侧写入前记录 key/scope/request_hash |
| 上游调用日志 | observability `cs_api_call_log` | 方法、路径、状态、耗时、错误码 |
| 业务数据 | edu-data | 不复制；只在任务槽位/结果中保存引用与展示快照 |

---

## 4. 文件结构

```text
cs_service/app/modules/edudata/
  client.py          # httpx 客户端、头注入、超时、重试
  errors.py          # 上游错误解析与映射
  models.py          # 强类型响应模型
  read.py            # 只读适配器
  write.py           # 写适配器与幂等
  incremental.py     # 8.3 增量接口的客户端调用约定
edu-data 侧（现有仓库）：
  app/routers/orders.py        # orderNo 扩展
  app/routers/enrollments.py   # keyword 扩展
  app/routers/payments.py      # refund-eligibility、orderItemId 过滤
  app/routers/tickets.py       # 服务鉴权
  app/dependencies.py          # X-Service-Key / X-Operator-User-Id
  tests/                       # 契约测试
```

---

## 5. 任务分解

### Task 1: HTTP 客户端与请求头契约

**Files:**
- Create: `cs_service/app/modules/edudata/client.py`
- Create: `cs_service/app/modules/edudata/errors.py`
- Test: `cs_service/tests/unit/edudata/test_client.py`

**Interfaces:**
- Consumes: `get_settings()`、`RequestContext`
- Produces: `EduDataClient`，方法 `request(method, path, user_id, json, params, idempotency_key, operator_id)`；统一超时、头、trace、错误解析。

- [ ] **Step 1: 写测试**
  覆盖：自动注入 `X-User-Id`/`X-Service-Key`/`X-Request-Id`；读接口超时重试 1 次；写接口超时不重试；5xx 映射；响应非 JSON 的错误处理。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/unit/edudata/test_client.py -v`
- [ ] **Step 3: 实现客户端**
  httpx 超时分成 connect/read；只对 GET 重试；写方法要求幂等键；日志脱敏。
- [ ] **Step 4: 运行测试确认通过**
  同一命令。
- [ ] **Step 5: 提交**
  `git commit -m "feat(edudata): add http client and header contract"`

### Task 2: 只读适配器

**Files:**
- Create: `cs_service/app/modules/edudata/models.py`
- Create: `cs_service/app/modules/edudata/read.py`
- Test: `cs_service/tests/unit/edudata/test_read.py`

**Interfaces:**
- Consumes: `EduDataClient`
- Produces: §2.1 全部只读方法；强类型模型；分页模型。

- [ ] **Step 1: 写测试**
  覆盖：每个方法的路径/参数正确；空列表；404 映射；分页上限；金额/时间反序列化。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/unit/edudata/test_read.py -v`
- [ ] **Step 3: 实现只读适配器**
  每个方法只做请求与模型转换，不含业务判断；不缓存用户级数据。
- [ ] **Step 4: 运行测试确认通过**
  同一命令。
- [ ] **Step 5: 提交**
  `git commit -m "feat(edudata): add read adapters"`

### Task 3: 写适配器与幂等

**Files:**
- Create: `cs_service/app/modules/edudata/write.py`
- Test: `cs_service/tests/unit/edudata/test_write.py`

**Interfaces:**
- Consumes: `EduDataClient`、`cs_idempotency_record`
- Produces: `create_refund_request(...)`、`create_service_ticket(...)`；幂等键生成/校验；超时回查接口。

- [ ] **Step 1: 写测试**
  覆盖：同一 key 只调用一次上游；不同请求体同 key 返回冲突；超时后调用回查而不是重试；`REFUND_IN_PROGRESS` 映射。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/unit/edudata/test_write.py -v`
- [ ] **Step 3: 实现写适配器**
  写入前记录幂等记录；上游返回后保存响应；超时先按业务条件回查；不自动重试。
- [ ] **Step 4: 运行测试确认通过**
  同一命令。
- [ ] **Step 5: 提交**
  `git commit -m "feat(edudata): add write adapters with idempotency"`

### Task 4: edu-data 增量只读接口

**Files:**
- Modify: `edu-data/app/routers/orders.py`
- Modify: `edu-data/app/routers/enrollments.py`
- Modify: `edu-data/app/routers/payments.py`
- Test: `edu-data/tests/test_api_orders_lookup.py`
- Test: `edu-data/tests/test_api_cohorts_lookup.py`
- Test: `edu-data/tests/test_api_refund_eligibility.py`

**Interfaces:**
- Produces: `GET /orders?orderNo=`、`GET /me/cohorts?keyword=`、`GET /order-items/{id}/refund-eligibility`、`GET /refund-requests?orderItemId=`；保持原有参数不传时行为不变。

- [ ] **Step 1: 写测试**
  覆盖：同号跨机构返回多条；他人订单返回空列表；keyword 匹配班次名/编码/课程名；可退金额累计；无权限返回空/404 不泄露。
- [ ] **Step 2: 运行测试确认失败**
  `pytest edu-data/tests/test_api_orders_lookup.py ... -v`
- [ ] **Step 3: 实现增量查询**
  只新增可选参数与路由；复用现有鉴权与分页；资格接口在服务端计算累计金额；不改变现有响应字段。
- [ ] **Step 4: 运行测试确认通过**
  同一命令；原有测试全量通过。
- [ ] **Step 5: 提交**
  `git commit -m "feat(edudata): add order/cohort/refund lookup extensions"`

### Task 5: edu-data 服务鉴权与工单来源收紧

**Files:**
- Modify: `edu-data/app/dependencies.py`
- Modify: `edu-data/app/routers/tickets.py`
- Test: `edu-data/tests/test_api_service_auth.py`

**Interfaces:**
- Produces: `X-Service-Key` 校验、`X-Operator-User-Id` 校验；`ticketSource=customer_service` 需服务密钥；错误码 `SERVICE_KEY_REQUIRED` / `INVALID_SERVICE_KEY` / `INVALID_OPERATOR`。

- [ ] **Step 1: 写测试**
  覆盖：无密钥创建 `customer_service` 工单被拒；错误密钥被拒；有效密钥 + 无效操作人被拒；有效密钥 + 有效操作人成功；`user_app` 行为不变。
- [ ] **Step 2: 运行测试确认失败**
  `pytest edu-data/tests/test_api_service_auth.py -v`
- [ ] **Step 3: 实现校验**
  服务密钥从环境变量读取，常数时间比较；操作人必须是有效职员；不改变现有 `X-User-Id` 逻辑。
- [ ] **Step 4: 运行测试确认通过**
  同一命令；现有工单测试通过。
- [ ] **Step 5: 提交**
  `git commit -m "feat(edudata): enforce service key for customer service tickets"`

### Task 6: 错误映射与降级

**Files:**
- Modify: `cs_service/app/modules/edudata/errors.py`
- Create: `cs_service/app/modules/edudata/degradation.py`
- Test: `cs_service/tests/unit/edudata/test_error_mapping.py`

**Interfaces:**
- Consumes: 上游错误响应
- Produces: 统一 `EduDataError(code, user_message, retryable, http_status)`；降级策略（读重试、写回查、服务密钥失败降级）。

- [ ] **Step 1: 写测试**
  覆盖：PRD §8.4 全部错误码；未知错误；5xx/超时；服务密钥失败降级为 `user_app` 且记录审计标记。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/unit/edudata/test_error_mapping.py -v`
- [ ] **Step 3: 实现映射与降级**
  映射表集中维护；用户话术不包含内部字段；降级必须显式记录风险标记。
- [ ] **Step 4: 运行测试确认通过**
  同一命令。
- [ ] **Step 5: 提交**
  `git commit -m "feat(edudata): add error mapping and degradation"`

### Task 7: 契约测试与真实集成测试

**Files:**
- Create: `cs_service/tests/contract/test_edudata_contract.py`
- Create: `cs_service/tests/integration/test_edudata_live.py`（标记 `live`）
- Create: `cs_service/tests/fakes/edu_data.py`（与 foundation 协作）

**Interfaces:**
- Consumes: 全部客户端方法
- Produces: 每个方法一份请求/响应样例；真实接口冒烟。

- [ ] **Step 1: 写测试**
  覆盖：每个方法的成功/错误契约；真实集成测试覆盖 AC-02/03/22/34；测试默认跳过 live。
- [ ] **Step 2: 运行测试确认失败**
  `pytest cs_service/tests/contract -v`
- [ ] **Step 3: 实现契约夹具**
  使用固定响应样例；不复制业务规则；live 测试通过环境变量开关。
- [ ] **Step 4: 运行测试确认通过**
  `pytest cs_service/tests/contract -v`；有环境时运行 `-m live`。
- [ ] **Step 5: 提交**
  `git commit -m "test(edudata): add contract and live integration tests"`

---

## 6. 验收映射

| AC | 本模块覆盖 |
|---|---|
| AC-02 订单查询 | Task 2 / Task 4 |
| AC-03 订单越权 | Task 2 / Task 4 |
| AC-22 业务接口超时 | Task 1 / Task 6 |
| AC-32 服务鉴权 | Task 5 / Task 6 |
| AC-33 累计退款 | Task 4 |
| AC-34 同号订单 | Task 4 / Task 7 |
| PRD §8.3 增量接口 | Task 4 / Task 5 |

---

## 7. 风险与开放问题

| 风险 | 影响 | 对策 |
|---|---|---|
| edu-data 增量接口排期 | M2 阻塞 | 先 fake，验收用真实接口；契约先冻结 |
| 服务密钥轮换 | 调用中断 | 支持多密钥并存（P1）；记录 `kid` |
| 幂等表膨胀 | 存储增长 | 24 小时过期清理任务 |
| 上游超时误判 | 重复退款/工单 | 超时回查；写接口不重试 |
| 金额/时区格式 | 展示错误 | 统一 Decimal/本地时区转换；契约测试 |

---

## 8. 提交策略

- 每个任务一次提交；前缀 `feat(edudata)` / `test(edudata)`。
- edu-data 改动必须保持既有测试全绿；新增可选参数不改变旧行为。
- 不提交真实服务密钥；测试使用 fake/环境变量。
