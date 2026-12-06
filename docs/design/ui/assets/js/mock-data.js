/* =========================================================================
   问津 · 演示数据（全部为虚构示例，不含真实用户信息）
   时间基线：2026-12-06（Asia/Shanghai）
   ========================================================================= */
window.MOCK = (function () {
  'use strict';

  const now = '2026-12-06 20:46:12';

  /* ---------------- 学员与白名单 ---------------- */
  const user = {
    id: 1001,
    name: '林知夏',
    studentId: 21003,
    grade: '高三',
    city: '杭州',
    phone: '138****6621',
    avatar: '林'
  };

  const whitelist = [
    { id: 1001, name: '林知夏', grade: '高三 · 高考数学冲刺', avatar: '林', tag: '主演示账号', note: '有可退订单' },
    { id: 1002, name: '陈嘉禾', grade: '在职 · Python 全栈', avatar: '陈', tag: '演示账号', note: '有在读班次' },
    { id: 1003, name: '周予安', grade: '初二 · 少儿编程', avatar: '周', tag: '演示账号', note: '无订单，可演示转人工兜底' }
  ];

  /* ---------------- 课程与班次 ---------------- */
  const courses = [
    {
      id: 9001, code: 'SER-GK-MATH', title: '高考数学冲刺班', subtitle: '函数 · 数列 · 解析几何三大专题',
      category: '高考', mode: '直播 + 录播', rating: 4.8, reviews: 1286,
      tagline: '面向高三一轮复习后的专题突破，配套 12 套模考卷。',
      audience: '高三在读，数学基础 90 分以上，希望冲 125+ 的学生',
      price: 3999, originalPrice: 4599,
      cohorts: [
        { id: 30001, name: '2026 春季直播 1 班', code: 'COH-2026S-MATH-01', startDate: '2026-02-28', endDate: '2026-06-06', price: 3999, seats: 60, remaining: 22, status: '在售', teacher: '程屿' },
        { id: 30002, name: '2026 春季直播 2 班', code: 'COH-2026S-MATH-02', startDate: '2026-03-14', endDate: '2026-06-20', price: 3999, seats: 60, remaining: 48, status: '在售', teacher: '程屿' }
      ]
    },
    {
      id: 9002, code: 'SER-PY-FULL', title: 'Python 全栈工程师', subtitle: '从语法到独立交付一个 Web 项目',
      category: '职业技能', mode: '直播 + 项目实战', rating: 4.7, reviews: 862,
      tagline: '16 周项目制训练，覆盖 Python、FastAPI、MySQL 与部署。',
      audience: '有基础电脑操作能力，希望转行或补齐工程能力的在职学习者',
      price: 4599, originalPrice: 5299,
      cohorts: [
        { id: 30011, name: '2026 春季周末班', code: 'COH-2026S-PY-01', startDate: '2026-03-07', endDate: '2026-06-27', price: 4599, seats: 40, remaining: 9, status: '在售', teacher: '沈拓' }
      ]
    },
    {
      id: 9003, code: 'SER-IELTS-65', title: '雅思 6.5 直通班', subtitle: '听说读写四项小班带练',
      category: '出国留学', mode: '小班直播', rating: 4.6, reviews: 431,
      tagline: '8 人小班，入学测评后按短板分项训练。',
      audience: '目标 6.5 分，大学英语四级以上水平',
      price: 6880, originalPrice: 7600,
      cohorts: [
        { id: 30021, name: '2026 寒假集训班', code: 'COH-2026W-IELTS-01', startDate: '2026-01-18', endDate: '2026-02-26', price: 6880, seats: 24, remaining: 5, status: '在售', teacher: '梁斯年' }
      ]
    },
    {
      id: 9004, code: 'SER-KID-SCRATCH', title: '少儿编程启蒙', subtitle: 'Scratch 图形化编程 · 12 次直播',
      category: '素质教育', mode: '直播 + 作品点评', rating: 4.9, reviews: 2041,
      tagline: '从动画故事出发，建立顺序、循环与条件判断思维。',
      audience: '小学三年级至六年级，零基础可学',
      price: 1980, originalPrice: 2380,
      cohorts: [
        { id: 30031, name: '2026 春季周三班', code: 'COH-2026S-SCR-01', startDate: '2026-03-04', endDate: '2026-05-27', price: 1980, seats: 30, remaining: 17, status: '在售', teacher: '唐果' }
      ]
    }
  ];

  /* ---------------- 订单 / 退款 ---------------- */
  const order = {
    id: 70001,
    orderNo: 'ORD202601010001',
    institutionId: 201,
    institutionName: '问津教育 · 杭州西湖校区',
    statusCode: 'paid',
    statusName: '已支付',
    payableAmount: 3999.00,
    paidAmount: 3999.00,
    discountAmount: 0.00,
    paidAt: '2026-11-28 21:06:42',
    createdAt: '2026-11-28 20:58:10',
    items: [
      {
        orderItemId: 71001,
        seriesId: 9001,
        seriesName: '高考数学冲刺班',
        cohortId: 30001,
        cohortName: '2026 春季直播 1 班',
        payableAmount: 3999.00,
        statusCode: 'paid',
        statusName: '已支付',
        studentId: 21003,
        studentName: '林知夏'
      }
    ]
  };

  const orderList = [
    order,
    {
      id: 70008, orderNo: 'ORD202512150007', statusCode: 'completed', statusName: '已完成',
      payableAmount: 4599.00, paidAmount: 4599.00, paidAt: '2025-12-15 10:22:08',
      items: [{ orderItemId: 71018, seriesName: 'Python 全栈工程师', cohortName: '2025 冬季晚班', payableAmount: 4599.00, statusName: '已完成' }]
    },
    {
      id: 70021, orderNo: 'ORD202603080014', statusCode: 'unpaid', statusName: '待支付',
      payableAmount: 1980.00, paidAmount: 0.00, paidAt: null,
      items: [{ orderItemId: 71034, seriesName: '少儿编程启蒙', cohortName: '2026 春季周三班', payableAmount: 1980.00, statusName: '待支付' }]
    }
  ];

  const refundEligibility = {
    orderItemId: 71001,
    orderId: 70001,
    orderStatusCode: 'paid',
    orderItemStatusCode: 'paid',
    itemPaidAmount: 3999.00,
    refundedAmount: 0.00,
    pendingAmount: 0.00,
    refundableAmount: 3999.00,
    hasPendingRefund: false,
    allowedRefundTypes: ['personal_reason', 'course_unsatisfied', 'schedule_conflict', 'duplicate_purchase'],
    ineligibilityReason: null
  };

  const refundTypes = [
    { code: 'schedule_conflict', name: '时间冲突' },
    { code: 'course_unsatisfied', name: '课程不符合预期' },
    { code: 'personal_reason', name: '个人原因' },
    { code: 'duplicate_purchase', name: '重复购买' }
  ];

  const refundRecord = {
    id: 88012,
    refundNo: 'RF202612060012',
    status: 'pending',
    statusName: '审核中',
    applyAmount: 3999.00,
    refundType: 'schedule_conflict',
    refundTypeName: '时间冲突',
    requestedAt: '2026-12-06 20:47:10',
    estimate: '预计 1–3 个工作日反馈审批结果'
  };

  /* ---------------- 学员会话 ---------------- */
  const studentSessions = [
    { id: 100001, no: 'CS202612060001', title: '课程与订单咨询', status: 'active', preview: '退款申请待确认', time: '20:42', unread: 0, current: true },
    { id: 100000, no: 'CS202612050014', title: '学习进度与回放', status: 'closed', preview: '已查看本周学习进度', time: '昨天', unread: 0 },
    { id: 99987, no: 'CS202612030008', title: '发票与支付问题', status: 'closed', preview: '发票预计 3 个工作日内开出', time: '12-03', unread: 0 },
    { id: 99652, no: 'CS202611280003', title: '春季班报名咨询', status: 'expired', preview: '会话已过期，可新建会话', time: '11-28', unread: 0 }
  ];

  const quickPrompts = [
    { icon: 'graduation', label: '课程咨询', text: '高考数学冲刺班还有名额吗？想看看春季的班。' },
    { icon: 'card', label: '查订单', text: '帮我查一下订单 ORD202601010001' },
    { icon: 'chart', label: '学习进度', text: '我在 2026 春季直播 1 班的学习进度怎么样？' },
    { icon: 'history', label: '退款 / 售后', text: '春季课程和校内安排冲突了，想申请退款。' }
  ];

  /* ---------------- 运营指标 ---------------- */
  const metrics = {
    d7: {
      range: '2026-11-30 至 2026-12-06',
      sessions: 12480,
      messages: 76320,
      activeUsers: 4218,
      containment: 74.6,
      containmentDelta: 2.8,
      taskCompletion: 86.2,
      taskDelta: 1.4,
      handoffRate: 12.4,
      handoffDelta: -0.9,
      firstTokenP95: 1.4,
      firstTokenDelta: -0.2,
      e2eP95: 4.8,
      csat: 4.4,
      csatResponses: 2864,
      trend: [
        { date: '11-30', sessions: 1480 },
        { date: '12-01', sessions: 1620 },
        { date: '12-02', sessions: 1715 },
        { date: '12-03', sessions: 1688 },
        { date: '12-04', sessions: 1860 },
        { date: '12-05', sessions: 1925 },
        { date: '12-06', sessions: 2192 }
      ],
      latency: [
        { date: '11-30', v: 1.62 },
        { date: '12-01', v: 1.55 },
        { date: '12-02', v: 1.48 },
        { date: '12-03', v: 1.42 },
        { date: '12-04', v: 1.45 },
        { date: '12-05', v: 1.38 },
        { date: '12-06', v: 1.34 }
      ]
    },
    d30: {
      range: '2026-11-07 至 2026-12-06',
      sessions: 48260,
      messages: 296140,
      activeUsers: 9862,
      containment: 73.2,
      containmentDelta: 1.9,
      taskCompletion: 85.1,
      taskDelta: 0.7,
      handoffRate: 13.1,
      handoffDelta: -0.4,
      firstTokenP95: 1.5,
      firstTokenDelta: -0.1,
      e2eP95: 5.0,
      csat: 4.3,
      csatResponses: 11028,
      trend: [
        { date: '11-07', sessions: 5480 }, { date: '11-10', sessions: 5720 },
        { date: '11-13', sessions: 6010 }, { date: '11-16', sessions: 6580 },
        { date: '11-19', sessions: 6820 }, { date: '11-22', sessions: 7140 },
        { date: '11-25', sessions: 7360 }, { date: '11-28', sessions: 7810 },
        { date: '12-01', sessions: 8140 }, { date: '12-04', sessions: 8620 },
        { date: '12-06', sessions: 9210 }
      ],
      latency: [
        { date: '11-07', v: 1.71 }, { date: '11-13', v: 1.66 }, { date: '11-19', v: 1.58 },
        { date: '11-25', v: 1.52 }, { date: '12-01', v: 1.47 }, { date: '12-06', v: 1.39 }
      ]
    },
    intentDistribution: [
      { name: '课程咨询', count: 4045, pct: 32.4 },
      { name: '订单查询', count: 3095, pct: 24.8 },
      { name: '学习进度', count: 2022, pct: 16.2 },
      { name: '政策 / FAQ', count: 1448, pct: 11.6 },
      { name: '退款申请', count: 973, pct: 7.8 },
      { name: '闲聊', count: 374, pct: 3.0 },
      { name: '转人工', count: 524, pct: 4.2 }
    ],
    taskCompletion: [
      { name: '订单查询', pct: 94.2, count: 3095 },
      { name: '学习进度', pct: 91.5, count: 2022 },
      { name: '课程咨询', pct: 88.7, count: 4045 },
      { name: '工单提交', pct: 82.1, count: 486 },
      { name: '退款申请', pct: 76.4, count: 973 }
    ],
    handoffReasons: [
      { name: '用户主动要求人工', count: 204, pct: 38 },
      { name: '业务接口失败 / 超时', count: 113, pct: 21 },
      { name: '连续澄清未果', count: 91, pct: 17 },
      { name: '写操作失败', count: 64, pct: 12 },
      { name: '投诉 / 情绪', count: 43, pct: 8 },
      { name: '其他', count: 21, pct: 4 }
    ],
    faqTop: [
      { q: '退款多久能到账？', hits: 328, source: 'FAQ' },
      { q: '课程可以更换班次吗？', hits: 196, source: 'FAQ' },
      { q: '如何申请发票？', hits: 154, source: 'KB' },
      { q: '直播课有回放吗？', hits: 141, source: 'FAQ' }
    ],
    unmatched: [
      { q: '直播回放可以下载吗？', count: 42 },
      { q: '可以开具增值税专用发票吗？', count: 37 },
      { q: '课程可以转让给朋友吗？', count: 29 }
    ],
    recentHandoffs: [
      { time: '20:41', user: '林**', reason: '退款审批进度', ticketNo: 'TK202612060088', status: 'created' },
      { time: '20:26', user: '陈**', reason: '课程视频无法播放', ticketNo: 'TK202612060087', status: 'created' },
      { time: '19:58', user: '王**', reason: '发票抬头问题', ticketNo: '—', status: 'no_ticket' },
      { time: '19:42', user: '周**', reason: '用户明确要求人工', ticketNo: 'TK202612060084', status: 'created' },
      { time: '19:15', user: '李**', reason: '退款金额争议', ticketNo: 'TK202612060081', status: 'created' }
    ]
  };

  /* ---------------- 知识库 ---------------- */
  const kbCategories = [
    { id: 11, name: '平台规则', code: 'platform_rules', count: 8, children: [] },
    { id: 12, name: '退款与售后', code: 'refund', count: 12, children: [
      { id: 121, name: '退款流程', code: 'refund_flow', count: 7 },
      { id: 122, name: '工单与投诉', code: 'tickets', count: 5 }
    ] },
    { id: 13, name: '课程与班次', code: 'courses', count: 9, children: [
      { id: 131, name: '报名与换班', code: 'enrollment', count: 6 },
      { id: 132, name: '上课方式', code: 'delivery', count: 3 }
    ] },
    { id: 14, name: '学习平台', code: 'platform_use', count: 7, children: [] },
    { id: 15, name: '账户与支付', code: 'account', count: 6, children: [] }
  ];

  const kbArticles = [
    { id: 301, title: '退款申请的受理范围与到账时效', category: '退款与售后 / 退款流程', status: 'published', version: 'v3', indexStatus: 'indexed', updatedAt: '2026-12-06 17:24', author: '姜晚', scope: 'platform', effectiveFrom: '2026-12-01', effectiveTo: '长期', tags: ['退款', '到账', '政策'] },
    { id: 302, title: '开课前如何调整班次', category: '课程与班次 / 报名与换班', status: 'published', version: 'v2', indexStatus: 'indexed', updatedAt: '2026-12-05 11:08', author: '苏叶', scope: 'platform', effectiveFrom: '2026-11-20', effectiveTo: '长期', tags: ['换班', '开班'] },
    { id: 303, title: '直播回放的观看方式与有效期', category: '学习平台', status: 'published', version: 'v1', indexStatus: 'indexed', updatedAt: '2026-12-04 16:42', author: '许川', scope: 'platform', effectiveFrom: '2026-11-01', effectiveTo: '长期', tags: ['回放', '直播'] },
    { id: 304, title: '发票申请与抬头变更', category: '账户与支付', status: 'published', version: 'v2', indexStatus: 'indexed', updatedAt: '2026-12-04 10:12', author: '苏叶', scope: 'platform', effectiveFrom: '2026-11-15', effectiveTo: '长期', tags: ['发票', '支付'] },
    { id: 305, title: '未成年人报名与监护人确认', category: '平台规则', status: 'draft', version: 'v1', indexStatus: 'pending', updatedAt: '2026-12-06 15:47', author: '苏叶', scope: 'platform', effectiveFrom: '待定', effectiveTo: '长期', tags: ['未成年人', '报名'] },
    { id: 306, title: '账号合并与手机号变更', category: '账户与支付', status: 'offline', version: 'v1', indexStatus: 'indexed', updatedAt: '2026-11-26 09:20', author: '许川', scope: 'platform', effectiveFrom: '2026-10-01', effectiveTo: '2026-12-31', tags: ['账号'] },
    { id: 307, title: '课程转让规则（草稿）', category: '课程与班次 / 报名与换班', status: 'submitted', version: 'v1', indexStatus: 'pending', updatedAt: '2026-12-06 16:03', author: '苏叶', scope: 'platform', effectiveFrom: '待定', effectiveTo: '长期', tags: ['转让'] },
    { id: 308, title: '服务工单的处理时效与进度查询', category: '退款与售后 / 工单与投诉', status: 'published', version: 'v1', indexStatus: 'error', updatedAt: '2026-12-06 14:31', author: '姜晚', scope: 'platform', effectiveFrom: '2026-12-01', effectiveTo: '长期', tags: ['工单', '售后'] },
    { id: 309, title: '直播间设备与网络要求', category: '学习平台', status: 'published', version: 'v1', indexStatus: 'indexed', updatedAt: '2026-11-29 18:55', author: '许川', scope: 'platform', effectiveFrom: '2026-11-01', effectiveTo: '长期', tags: ['直播', '设备'] },
    { id: 310, title: '优惠券使用与退单返还规则', category: '账户与支付', status: 'published', version: 'v3', indexStatus: 'indexed', updatedAt: '2026-11-28 13:10', author: '姜晚', scope: 'platform', effectiveFrom: '2026-11-28', effectiveTo: '长期', tags: ['优惠券', '退款'] }
  ];

  const kbContent = `# 退款申请的受理范围与到账时效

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

> 客服助手只负责提交申请与查询状态，不参与审批，也不承诺最终退款结果。`;

  const kbVersions = [
    { version: 'v3', note: '补充组合订单按明细核算的说明；更新到账时效表述。', author: '姜晚', at: '2026-12-06 17:24', current: true },
    { version: 'v2', note: '新增退款类型表格；调整受理范围措辞。', author: '苏叶', at: '2026-11-22 15:08', current: false },
    { version: 'v1', note: '首次发布。', author: '姜晚', at: '2026-11-15 09:36', current: false }
  ];

  /* ---------------- FAQ ---------------- */
  const faqs = [
    { id: 801, question: '课程可以退款吗？', variants: ['不想学了能退吗', '买错了可以退款吗', '退款政策是什么'], category: '退款与售后', status: 'published', priority: 10, hits: 328, updatedAt: '2026-12-06 17:24', answer: '已支付且未开课的订单可以申请全额退款；已开课订单按已消耗课时比例核算可退金额。你可以在对话中提供订单号，我会帮你核对可退金额并提交申请。' },
    { id: 802, question: '退款多久能到账？', variants: ['退款什么时候到账', '退款多久到银行卡'], category: '退款与售后', status: 'published', priority: 9, hits: 286, updatedAt: '2026-12-05 10:20', answer: '机构通常在 1–3 个工作日内完成审批。审批通过后，微信/支付宝一般 1–3 个工作日到账，银行卡 3–7 个工作日，平台余额即时到账。具体以机构审批结果为准。' },
    { id: 803, question: '课程可以更换班次吗？', variants: ['可以换班吗', '想调到别的班'], category: '课程与班次', status: 'published', priority: 8, hits: 196, updatedAt: '2026-12-05 11:08', answer: '开课前可以申请调整到同课程的其他在售班次。请在对话中提供原订单号和目标班次，我会先查询目标班次名额，再引导你提交换班申请。' },
    { id: 804, question: '直播课有回放吗？', variants: ['错过直播怎么办', '回放可以看多久'], category: '学习平台', status: 'published', priority: 7, hits: 141, updatedAt: '2026-12-04 16:42', answer: '直播课在课后 2 小时内生成回放，可在「学习中心 — 我的班次」中观看。回放有效期与课程有效期一致，班次结束后仍可观看 180 天。' },
    { id: 805, question: '如何申请发票？', variants: ['可以开发票吗', '发票抬头写错了'], category: '账户与支付', status: 'published', priority: 6, hits: 154, updatedAt: '2026-12-04 10:12', answer: '订单支付完成后，可在「我的订单 — 订单详情」中申请电子普通发票。发票抬头和税号在开出前可以修改；纸质专票需联系人工客服提交资料。' },
    { id: 806, question: '开课前会提醒吗？', variants: ['开班通知在哪里看', '上课时间提醒'], category: '课程与班次', status: 'published', priority: 4, hits: 88, updatedAt: '2026-11-30 14:05', answer: '开班前 3 天、1 天和开课当天，系统会通过站内消息和短信提醒。请确认账号绑定手机号可用，并在「通知设置」中开启课程提醒。' },
    { id: 807, question: '孩子还没满 18 岁可以报名吗？', variants: ['未成年人可以买课吗', '需要监护人吗'], category: '平台规则', status: 'draft', priority: 5, hits: 0, updatedAt: '2026-12-06 15:47', answer: '未满 18 周岁的学员可以报名，但需要监护人阅读并确认《未成年人报名须知》。涉及退款时，由监护人发起申请。' },
    { id: 808, question: '订单支付失败怎么办？', variants: ['付款没成功', '扣款了但订单没支付'], category: '账户与支付', status: 'published', priority: 5, hits: 112, updatedAt: '2026-12-02 09:36', answer: '请先在「我的订单」确认订单状态。如果显示待支付，可重新发起支付；如果已扣款但状态未更新，请保留支付凭证并转人工，我们会在 24 小时内核对。' },
    { id: 809, question: '课程视频打不开怎么办？', variants: ['视频一直在加载', '直播进不去'], category: '学习平台', status: 'published', priority: 6, hits: 97, updatedAt: '2026-12-01 18:20', answer: '请先切换网络并刷新页面；建议使用最新版 Chrome 或 Edge 浏览器，关闭可能拦截脚本的插件。如果仍然无法播放，请提供班次和课次，我会为你创建售后工单。' },
    { id: 810, question: '退款申请可以撤销吗？', variants: ['不想退了', '撤销退款'], category: '退款与售后', status: 'offline', priority: 3, hits: 41, updatedAt: '2026-11-25 10:14', answer: '退款申请处于「审核中」时，可联系人工客服申请撤销。审批通过或已打款后无法撤销，请在提交前确认退款金额。' }
  ];

  const faqCategories = ['全部', '退款与售后', '课程与班次', '学习平台', '账户与支付', '平台规则'];

  /* ---------------- 任务流程 ---------------- */
  const flows = [
    { id: 41, code: 'refund_request', name: '退款申请', intents: ['refund_request'], status: 'published', version: 'v4', updatedAt: '2026-12-06 16:10', author: '姜晚', write: true, slotCount: 5, stepCount: 10 },
    { id: 42, code: 'order_query', name: '订单查询', intents: ['order_query'], status: 'published', version: 'v2', updatedAt: '2026-12-03 10:28', author: '苏叶', write: false, slotCount: 1, stepCount: 4 },
    { id: 43, code: 'learning_progress', name: '学习进度查询', intents: ['learning_progress'], status: 'published', version: 'v3', updatedAt: '2026-12-02 15:44', author: '苏叶', write: false, slotCount: 1, stepCount: 5 },
    { id: 44, code: 'course_consult', name: '课程咨询', intents: ['course_consult'], status: 'published', version: 'v5', updatedAt: '2026-11-30 17:12', author: '姜晚', write: false, slotCount: 4, stepCount: 7 },
    { id: 45, code: 'ticket_create', name: '工单提交', intents: ['ticket_create'], status: 'published', version: 'v2', updatedAt: '2026-11-29 11:36', author: '姜晚', write: true, slotCount: 5, stepCount: 9 },
    { id: 46, code: 'invoice_request', name: '发票信息收集', intents: ['policy_faq'], status: 'draft', version: 'v1', updatedAt: '2026-12-06 18:02', author: '苏叶', write: false, slotCount: 3, stepCount: 4 }
  ];

  const refundFlow = {
    flowCode: 'refund_request',
    flowName: '退款申请',
    intents: ['refund_request'],
    slots: [
      { code: 'orderNo', type: 'string', required: true, prompt: '请提供需要退款的订单号，例如 ORD202601010001。', validator: 'order_no', sources: ['text', 'business_object', 'context'] },
      { code: 'orderItemId', type: 'integer', required: true, prompt: '这笔订单包含多门课程，请选择需要退款的课程。', validator: 'order_item_owned', sources: ['api', 'choice'] },
      { code: 'refundType', type: 'enum', required: true, prompt: '请选择退款原因类型。', validator: 'refund_type', sources: ['text', 'choice'] },
      { code: 'refundReason', type: 'string', required: true, prompt: '请简单说明退款原因（2–200 字）。', validator: 'text_2_200', sources: ['text'] },
      { code: 'applyAmount', type: 'decimal', required: true, prompt: '本次可退金额为 ¥3,999.00，是否全额退款？', validator: 'lte_refundable', sources: ['text', 'default'] }
    ],
    steps: [
      { type: 'collect', label: '收集订单号', slot: 'orderNo' },
      { type: 'api', label: '查询订单与明细', binding: 'order.lookup', input: { orderNo: '${orderNo}' } },
      { type: 'collect', label: '选择退款明细', slot: 'orderItemId' },
      { type: 'api', label: '核对退款资格', binding: 'refund.eligibility', input: { orderItemId: '${orderItemId}' } },
      { type: 'collect', label: '收集退款类型', slot: 'refundType' },
      { type: 'collect', label: '收集退款原因', slot: 'refundReason' },
      { type: 'collect', label: '确认退款金额', slot: 'applyAmount' },
      { type: 'confirm', label: '展示确认摘要', summary: 'refund_summary' },
      { type: 'api', label: '创建退款申请', binding: 'refund.create', write: true, input: { orderItemId: '${orderItemId}', refundType: '${refundType}', refundReason: '${refundReason}', applyAmount: '${applyAmount}' } },
      { type: 'respond', label: '返回申请结果', template: 'refund_success' }
    ],
    confirmPolicy: 'required',
    handoffPolicy: { onFailure: 'offer_ticket', maxRetries: 3 }
  };

  const flowTestSteps = [
    { name: '意图识别', detail: 'refund_request · 置信度 0.94 · 规则命中订单号', status: 'ok', ms: 312 },
    { name: '槽位提取', detail: 'orderNo = ORD202601010001；refundType = schedule_conflict', status: 'ok', ms: 86 },
    { name: '调用业务 API', detail: 'order.lookup → 订单 70001 · 已支付 · ¥3,999.00', status: 'ok', ms: 241 },
    { name: '核对退款资格', detail: 'refund.eligibility → 可退 ¥3,999.00 · 无处理中申请', status: 'ok', ms: 198 },
    { name: '补全槽位', detail: 'refundReason = 春季课程与校内安排冲突；applyAmount = 3999.00', status: 'ok', ms: 64 },
    { name: '生成确认摘要', detail: '已生成退款摘要，测试模式不会等待用户确认', status: 'ok', ms: 42 },
    { name: '写操作（Mock）', detail: 'refund.create → MOCK-OK · 未调用真实接口，未写入业务库', status: 'mock', ms: 0 }
  ];

  /* ---------------- 模型配置 ---------------- */
  const modelConfigs = {
    chat: {
      configKey: 'llm.chat.default', provider: 'Anthropic', baseUrl: 'https://api.anthropic.com',
      model: 'claude-sonnet-5-5', apiKey: 'sk-ant-••••••••7f2a', timeout: 15000,
      temperature: 0.3, maxTokens: 2048, contextTokens: 8000, fallback: 'claude-haiku-5-5',
      status: 'connected', note: '意图识别、槽位抽取与回复生成共用'
    },
    embedding: {
      configKey: 'llm.embedding.default', provider: '兼容 OpenAI 协议', baseUrl: 'http://embedding.internal:8080/v1',
      model: 'bge-m3', apiKey: 'emb-••••••••c41d', timeout: 5000, dimension: 1024,
      batchSize: 32, status: 'connected', note: '知识库 / FAQ 混合召回'
    },
    rerank: {
      configKey: 'llm.rerank.default', provider: '兼容 OpenAI 协议', baseUrl: 'http://rerank.internal:8080/v1',
      model: 'bge-reranker-v2-m3', apiKey: 'rrk-••••••••90bf', timeout: 4000,
      topN: 5, status: 'connected', note: '知识库片段重排序（可选）'
    },
    usage: {
      requests: 12480, tokens: '1.24M', inputTokens: 986400, outputTokens: 253600,
      cost: 86.40, degraded: 23, degradationRate: 0.18
    }
  };

  /* ---------------- 会话与轨迹 ---------------- */
  const adminSessions = [
    { id: 100001, no: 'CS202612060001', user: '林**', userId: '1001', channel: 'web_demo', intent: '退款申请', task: '退款申请', status: 'active', handoff: 'none', duration: '18 分 04 秒', messages: 12, createdAt: '2026-12-06 20:28:11', traceId: 'tr_8f3a91c2e7', csat: null },
    { id: 100002, no: 'CS202612060002', user: '陈**', userId: '1002', channel: 'web_demo', intent: '学习进度', task: '学习进度查询', status: 'completed', handoff: 'none', duration: '06 分 42 秒', messages: 8, createdAt: '2026-12-06 20:19:35', traceId: 'tr_2b7c40aa91', csat: 5 },
    { id: 100003, no: 'CS202612060003', user: '周**', userId: '1003', channel: 'web_demo', intent: '转人工', task: '—', status: 'closed', handoff: 'created', duration: '04 分 18 秒', messages: 6, createdAt: '2026-12-06 20:03:02', traceId: 'tr_5d81e0ff34', csat: 4 },
    { id: 100004, no: 'CS202612060004', user: '王**', userId: '1004', channel: 'web_demo', intent: '政策 / FAQ', task: '—', status: 'closed', handoff: 'no_ticket', duration: '02 分 51 秒', messages: 4, createdAt: '2026-12-06 19:58:44', traceId: 'tr_9c02a7b18d', csat: null },
    { id: 100005, no: 'CS202612060005', user: '李**', userId: '1005', channel: 'web_demo', intent: '退款申请', task: '退款申请', status: 'failed', handoff: 'created', duration: '11 分 26 秒', messages: 15, createdAt: '2026-12-06 19:15:20', traceId: 'tr_71bd3f8820', csat: 3 },
    { id: 100006, no: 'CS202612060006', user: '赵**', userId: '1006', channel: 'web_demo', intent: '订单查询', task: '订单查询', status: 'completed', handoff: 'none', duration: '03 分 07 秒', messages: 5, createdAt: '2026-12-06 18:52:09', traceId: 'tr_4e8f2c6a11', csat: 5 },
    { id: 100007, no: 'CS202612060007', user: '孙**', userId: '1007', channel: 'web_demo', intent: '课程咨询', task: '课程咨询', status: 'completed', handoff: 'none', duration: '08 分 33 秒', messages: 10, createdAt: '2026-12-06 18:30:51', traceId: 'tr_a0c49e7b52', csat: 4 },
    { id: 100008, no: 'CS202612060008', user: '吴**', userId: '1008', channel: 'web_demo', intent: '退款申请', task: '退款申请', status: 'expired', handoff: 'none', duration: '21 分 12 秒', messages: 9, createdAt: '2026-12-06 17:44:27', traceId: 'tr_d93b62f1aa', csat: null }
  ];

  const trace = {
    sessionNo: 'CS202612060001',
    traceId: 'tr_8f3a91c2e7',
    messageId: '500128',
    userId: '1001',
    channel: 'web_demo',
    startedAt: '2026-12-06 20:42:51',
    totalMs: 2417,
    steps: [
      { name: '会话鉴权', detail: 'sessionToken 校验通过 · user_id=1001', ms: 12, status: 'ok', tone: 'jade' },
      { name: '幂等检查', detail: 'clientMessageId=c-20261206-0047 · 首次请求', ms: 8, status: 'ok', tone: 'jade' },
      { name: '意图识别', detail: 'refund_request · 0.94 · 规则命中订单号', ms: 324, status: 'ok', tone: 'jade' },
      { name: 'FAQ 检索', detail: '命中「退款多久能到账？」· 0.91 · Top 3', ms: 176, status: 'ok', tone: 'jade' },
      { name: '业务 API', detail: 'GET /orders?orderNo=ORD202601010001 · 200 · 241ms', ms: 241, status: 'ok', tone: 'jade' },
      { name: '退款资格', detail: 'GET /order-items/71001/refund-eligibility · 200', ms: 188, status: 'ok', tone: 'jade' },
      { name: 'LLM 生成', detail: 'claude-sonnet-5-5 · 首 token 0.82s · 412 tokens', ms: 1284, status: 'ok', tone: 'gold' },
      { name: '消息落库', detail: 'cs_message #500128 · task #600214', ms: 18, status: 'ok', tone: 'jade' },
      { name: 'SSE 响应', detail: 'done · finishReason=stop', ms: 166, status: 'ok', tone: 'jade' }
    ],
    messages: [
      { role: 'user', text: '孩子春季时间冲突了，这门课想申请退款。', time: '20:42:51' },
      { role: 'assistant', text: '可以。我先核对了订单与可退金额：订单 ORD202601010001 已支付 ¥3,999.00，当前可退全额。请确认退款类型、原因与金额后，我再提交申请。', time: '20:42:54' }
    ],
    references: [
      { type: 'business', id: '70001', title: '订单 ORD202601010001', score: '—' },
      { type: 'faq', id: '802', title: '退款多久能到账？', score: '0.91' },
      { type: 'kb', id: '301', title: '退款申请的受理范围与到账时效', score: '0.84' }
    ]
  };

  /* ---------------- 转人工记录 ---------------- */
  const handoffRecords = [
    { id: 'HO-20261206-0088', time: '2026-12-06 20:41:22', sessionNo: 'CS202612060001', user: '林**', reason: '用户询问退款审批进度，要求人工跟进', ticketNo: 'TK202612060088', ticketType: '退款', status: 'created', summary: '订单 ORD202601010001 退款申请已提交，用户希望确认审批时效。' },
    { id: 'HO-20261206-0087', time: '2026-12-06 20:26:05', sessionNo: 'CS202612060009', user: '陈**', reason: '课程视频持续无法播放', ticketNo: 'TK202612060087', ticketType: '售后', status: 'created', summary: '2026 春季 Python 周末班第 3 次课回放无法加载，已尝试切换网络。' },
    { id: 'HO-20261206-0086', time: '2026-12-06 19:58:40', sessionNo: 'CS202612060004', user: '王**', reason: '发票抬头问题，无订单明细可关联', ticketNo: '—', ticketType: '—', status: 'no_ticket', summary: '用户咨询能否开具增值税专用发票；系统返回人工联系方式。' },
    { id: 'HO-20261206-0084', time: '2026-12-06 19:42:18', sessionNo: 'CS202612060003', user: '周**', reason: '用户明确要求人工客服', ticketNo: 'TK202612060084', ticketType: '投诉', status: 'created', summary: '用户对课程提醒频率不满，希望由人工回访。' },
    { id: 'HO-20261206-0081', time: '2026-12-06 19:15:47', sessionNo: 'CS202612060005', user: '李**', reason: '退款金额与用户预期不一致', ticketNo: 'TK202612060081', ticketType: '退款', status: 'created', summary: '订单部分课次已消耗，用户对可退金额存在疑问。' }
  ];

  /* ---------------- 审计日志 ---------------- */
  const auditLogs = [
    { id: 'A-20261206-0642', time: '2026-12-06 17:24:02', operator: '姜晚', role: '平台管理员', action: '发布知识库文章', target: 'KB #301 · 退款申请的受理范围与到账时效', targetType: 'kb_article', result: 'success', ip: '10.20.4.18', before: { edit_status: 'submitted', current_version_id: 'v2', index_status: 'indexed' }, after: { edit_status: 'published', current_version_id: 'v3', index_status: 'pending' } },
    { id: 'A-20261206-0641', time: '2026-12-06 17:22:10', operator: '苏叶', role: '运营人员', action: '提交发布', target: 'KB #301 · 退款申请的受理范围与到账时效', targetType: 'kb_article', result: 'success', ip: '10.20.4.31', before: { edit_status: 'draft' }, after: { edit_status: 'submitted' } },
    { id: 'A-20261206-0638', time: '2026-12-06 16:10:44', operator: '姜晚', role: '平台管理员', action: '发布任务流程', target: 'refund_request · 退款申请 v4', targetType: 'flow', result: 'success', ip: '10.20.4.18', before: { version: 'v3' }, after: { version: 'v4', confirmPolicy: 'required' } },
    { id: 'A-20261206-0634', time: '2026-12-06 15:48:19', operator: '苏叶', role: '运营人员', action: '发布 FAQ', target: 'FAQ #802 · 退款多久能到账？', targetType: 'faq', result: 'denied', ip: '10.20.4.31', before: { status: 'draft' }, after: null, error: 'PERMISSION_DENIED：运营人员无发布权限' },
    { id: 'A-20261206-0629', time: '2026-12-06 14:32:05', operator: '姜晚', role: '平台管理员', action: '更新模型配置', target: 'llm.chat.default', targetType: 'model_config', result: 'success', ip: '10.20.4.18', before: { model: 'claude-sonnet-5-5', api_key: '已更新' }, after: { model: 'claude-sonnet-5-5', api_key: '已更新', temperature: 0.3 } },
    { id: 'A-20261206-0617', time: '2026-12-06 12:05:37', operator: '许川', role: '运营人员', action: '导入 FAQ（CSV）', target: 'faq-import-20261206.csv', targetType: 'faq_import', result: 'partial', ip: '10.20.4.52', before: null, after: { total: 10, success: 8, failed: 2 } },
    { id: 'A-20261206-0609', time: '2026-12-06 11:20:18', operator: '顾清', role: '审计 / 只读', action: '查看脱敏会话', target: 'CS202612060001', targetType: 'session', result: 'success', ip: '10.20.7.9', before: null, after: null },
    { id: 'A-20261206-0588', time: '2026-12-06 10:02:55', operator: '姜晚', role: '平台管理员', action: '创建后台账号', target: '后台账号 · hanmei', targetType: 'admin_user', result: 'success', ip: '10.20.4.18', before: null, after: { username: 'hanmei', role: 'operator', status: 'active' } },
    { id: 'A-20261206-0571', time: '2026-12-06 09:47:12', operator: '苏叶', role: '运营人员', action: '编辑草稿', target: 'KB #305 · 未成年人报名与监护人确认', targetType: 'kb_article', result: 'success', ip: '10.20.4.31', before: { edit_status: 'draft', words: 612 }, after: { edit_status: 'draft', words: 704 } }
  ];

  /* ---------------- 后台账号 ---------------- */
  const adminUsers = [
    { id: 1, username: 'jiangwan', name: '姜晚', role: 'admin', roleName: '平台管理员', staffId: 8802, status: 'active', lastLogin: '2026-12-06 09:12', createdAt: '2026-10-02' },
    { id: 2, username: 'suye', name: '苏叶', role: 'operator', roleName: '运营人员', staffId: 8815, status: 'active', lastLogin: '2026-12-06 08:47', createdAt: '2026-10-08' },
    { id: 3, username: 'xuchuan', name: '许川', role: 'operator', roleName: '运营人员', staffId: 8821, status: 'active', lastLogin: '2026-12-05 18:20', createdAt: '2026-10-12' },
    { id: 4, username: 'guqing', name: '顾清', role: 'auditor', roleName: '审计 / 只读', staffId: 8830, status: 'active', lastLogin: '2026-12-04 11:03', createdAt: '2026-11-01' },
    { id: 5, username: 'hanmei', name: '韩梅', role: 'operator', roleName: '运营人员', staffId: 8833, status: 'disabled', lastLogin: '2026-11-26 16:41', createdAt: '2026-11-02' }
  ];

  /* ---------------- 调试面板事件 ---------------- */
  const debugSessions = [
    {
      id: '100001', no: 'CS202612060001', title: '退款申请 · 正常回合', user: '林**', status: 'active',
      messages: [
        { role: 'user', text: '孩子春季时间冲突了，这门课想申请退款。', time: '20:42:51', messageId: '500127' },
        { role: 'assistant', text: '可以。我先核对了订单与可退金额……', time: '20:42:54', messageId: '500128' },
        { role: 'user', text: '原因选时间冲突，全额退。', time: '20:44:02', messageId: '500129' },
        { role: 'assistant', text: '请确认退款申请摘要，确认后提交。', time: '20:44:04', messageId: '500130' }
      ],
      events: [
        { t: '20:44:01.102', type: 'meta', summary: 'SSE 连接已建立', payload: { sessionId: 100001, messageId: 500130, traceId: 'tr_8f3a91c2e7' } },
        { t: '20:44:01.128', type: 'state', summary: '当前任务 refund_request · collecting', payload: { taskId: 600214, taskType: 'refund_request', status: 'collecting', missingSlots: ['refundReason', 'applyAmount'] } },
        { t: '20:44:01.296', type: 'reference', summary: '命中 FAQ #802「退款多久能到账？」', payload: { sourceType: 'faq', sourceId: 802, title: '退款多久能到账？', score: 0.91 } },
        { t: '20:44:01.342', type: 'reference', summary: '命中知识库 #301「退款申请的受理范围与到账时效」', payload: { sourceType: 'kb', sourceId: 301, title: '退款申请的受理范围与到账时效', score: 0.84 } },
        { t: '20:44:01.418', type: 'delta', summary: '可以。', payload: { text: '可以。' } },
        { t: '20:44:01.462', type: 'delta', summary: '我先核对了订单与可退金额……', payload: { text: '我先核对了订单与可退金额：订单 ORD202601010001 已支付 ¥3,999.00，当前可退全额。' } },
        { t: '20:44:01.910', type: 'action', summary: 'refund.eligibility → 可退 ¥3,999.00', payload: { actionType: 'refund.eligibility', success: true, result: { orderItemId: 71001, refundableAmount: 3999.0, hasPendingRefund: false } } },
        { t: '20:44:02.014', type: 'state', summary: '槽位已齐 · 进入 confirming', payload: { taskId: 600214, taskType: 'refund_request', status: 'confirming', slots: { orderNo: 'ORD202601010001', orderItemId: 71001, refundType: 'schedule_conflict', refundReason: '春季课程与校内安排冲突', applyAmount: 3999.0 }, missingSlots: [] } },
        { t: '20:44:02.160', type: 'delta', summary: '请确认退款申请摘要，确认后提交。', payload: { text: '请确认退款申请摘要，确认后提交。' } },
        { t: '20:44:02.411', type: 'ping', summary: 'heartbeat', payload: {} },
        { t: '20:44:02.620', type: 'done', summary: 'finishReason=stop · 1,284 tokens', payload: { finishReason: 'stop', usage: { inputTokens: 1086, outputTokens: 198 } } }
      ],
      raw: {
        request: { clientMessageId: 'c-20261206-0048', messageType: 'text', content: '原因选时间冲突，全额退。' },
        response: {
          messageId: 500130,
          intent: { code: 'refund_request', confidence: 0.94 },
          taskState: { taskId: 600214, taskType: 'refund_request', status: 'confirming', slots: { orderNo: 'ORD202601010001', orderItemId: 71001, refundType: 'schedule_conflict', refundReason: '春季课程与校内安排冲突', applyAmount: 3999.0 }, missingSlots: [] },
          references: [{ sourceType: 'faq', sourceId: 802 }, { sourceType: 'kb', sourceId: 301 }],
          traceId: 'tr_8f3a91c2e7'
        }
      }
    },
    {
      id: '100005', no: 'CS202612060005', title: '退款申请 · 上游超时', user: '李**', status: 'failed',
      messages: [
        { role: 'user', text: '我要退款，订单 ORD202511200033。', time: '19:15:20', messageId: '500221' },
        { role: 'assistant', text: '系统繁忙，暂时无法确认结果……', time: '19:15:34', messageId: '500222' }
      ],
      events: [
        { t: '19:15:20.044', type: 'meta', summary: 'SSE 连接已建立', payload: { sessionId: 100005, messageId: 500222, traceId: 'tr_71bd3f8820' } },
        { t: '19:15:20.382', type: 'state', summary: '创建任务 refund_request', payload: { taskId: 600188, taskType: 'refund_request', status: 'collecting' } },
        { t: '19:15:22.910', type: 'action', summary: 'order.lookup → 超时（3000ms）', payload: { actionType: 'order.lookup', success: false, error: { code: 'CS_BUSINESS_API_TIMEOUT', retryable: true } } },
        { t: '19:15:23.104', type: 'delta', summary: '系统繁忙，暂时无法确认结果……', payload: { text: '系统繁忙，暂时无法确认结果，请稍后再试。' } },
        { t: '19:15:23.340', type: 'error', summary: 'CS_BUSINESS_API_TIMEOUT · retryable=true', payload: { code: 'CS_BUSINESS_API_TIMEOUT', message: '订单查询超时，请稍后重试', retryable: true } },
        { t: '19:15:23.510', type: 'done', summary: 'finishReason=error', payload: { finishReason: 'error' } }
      ],
      raw: {
        request: { clientMessageId: 'c-20261206-0056', messageType: 'text', content: '我要退款，订单 ORD202511200033。' },
        response: { code: 'CS_BUSINESS_API_TIMEOUT', message: '订单查询超时，请稍后重试', data: null, traceId: 'tr_71bd3f8820' }
      }
    }
  ];

  /* ---------------- 检索测试预置结果 ---------------- */
  const retrievalResults = [
    { sourceType: 'faq', sourceId: 801, title: '课程可以退款吗？', score: 0.94, status: 'published', snippet: '已支付且未开课的订单可以申请全额退款；已开课订单按已消耗课时比例核算可退金额。' },
    { sourceType: 'kb', sourceId: 301, title: '退款申请的受理范围与到账时效', score: 0.88, status: 'published', snippet: '已支付、尚未开课的订单，可申请全额退款。已开课订单按已消耗课时比例核算可退金额。' },
    { sourceType: 'faq', sourceId: 802, title: '退款多久能到账？', score: 0.82, status: 'published', snippet: '机构通常在 1–3 个工作日内完成审批。审批通过后，微信/支付宝一般 1–3 个工作日到账。' },
    { sourceType: 'kb', sourceId: 308, title: '服务工单的处理时效与进度查询', score: 0.41, status: 'published', snippet: '工单创建后，客服团队将在 1 个工作日内首次响应，退款类工单需关联退款申请。' },
    { sourceType: 'faq', sourceId: 810, title: '退款申请可以撤销吗？', score: 0.33, status: 'offline', snippet: '退款申请处于「审核中」时，可联系人工客服申请撤销。' }
  ];

  /* ---------------- 学员退款消息卡片 ---------------- */
  const refundSummary = {
    orderNo: 'ORD202601010001',
    course: '高考数学冲刺班',
    cohort: '2026 春季直播 1 班',
    type: '时间冲突',
    typeCode: 'schedule_conflict',
    reason: '春季课程与校内安排冲突，无法继续上课',
    amount: 3999.00,
    refundable: 3999.00,
    note: '提交后由机构审批，预计 1–3 个工作日反馈；你可以在「退款进度」查看结果。'
  };

  return {
    now,
    user, whitelist,
    courses, order, orderList, refundEligibility, refundTypes, refundRecord,
    studentSessions, quickPrompts,
    metrics,
    kbCategories, kbArticles, kbContent, kbVersions,
    faqs, faqCategories,
    flows, refundFlow, flowTestSteps,
    modelConfigs,
    adminSessions, trace, handoffRecords, auditLogs, adminUsers,
    debugSessions, retrievalResults, refundSummary
  };
})();
