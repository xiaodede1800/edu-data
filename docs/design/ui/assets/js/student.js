/* =========================================================================
   问津 · 学员对话页交互
   - 默认连接真实会话 API；后端不可用时回退本地演示数据
   - 展示真实任务状态、引用来源、转人工与满意度
   ========================================================================= */
(async function () {
  'use strict';
  const C = window.CS;
  const M = window.MOCK;
  const { $, $$, icon, escapeHtml, fmtMoney, toast, openModal, confirmDialog, openDrawer, read, store } = C;

  const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const params = C.parseQuery();
  let live = false;
  let liveDetail = null;

  const state = {
    user: M.user,
    sessions: M.studentSessions.map(s => ({ ...s })),
    activeSessionId: M.studentSessions[0].id,
    messages: [],
    task: null,
    handoff: null,
    closed: false,
    busy: false,
    quickReplies: [],
    clock: 20 * 60 + 47,
    mode: params.state || 'refund',
    feedbackRating: 0
  };

  const els = {
    chatScroll: $('#chat-scroll'),
    chat: $('#chat'),
    messages: $('#messages'),
    quick: $('#quick-replies'),
    input: $('#composer-input'),
    send: $('#send-btn'),
    composer: $('#composer'),
    sessionList: $('#session-list'),
    taskMini: $('#task-mini'),
    sessionState: $('#session-state'),
    agentStatus: $('#agent-status'),
    live: $('#live-region')
  };

  let welcomeHost = null;
  let streamTimer = null;
  let scrollTick = 0;

  /* ---------------------------------------------------------------------
     时间与滚动
     --------------------------------------------------------------------- */
  function pad(n) { return String(n).padStart(2, '0'); }
  function nextTime() {
    state.clock += 1;
    return `${pad(Math.floor(state.clock / 60) % 24)}:${pad(state.clock % 60)}`;
  }
  function scrollBottom(immediate = false) {
    if (!els.chatScroll) return;
    if (immediate) {
      els.chatScroll.scrollTop = els.chatScroll.scrollHeight;
      return;
    }
    if (scrollTick) return;
    scrollTick = requestAnimationFrame(() => {
      scrollTick = 0;
      els.chatScroll.scrollTop = els.chatScroll.scrollHeight;
    });
  }
  function announce(text) {
    if (els.live) els.live.textContent = text;
  }

  /* ---------------------------------------------------------------------
     数据辅助
     --------------------------------------------------------------------- */
  function firstName() { return state.user.name; }
  function greet() {
    const hour = new Date().getHours();
    const salutation = hour < 11 ? '早上好' : hour < 18 ? '下午好' : '晚上好';
    return `${salutation}，${firstName()}。`;
  }
  function isNoOrderUser() { return Number(state.user.id) === 1003; }
  function mapRefs(refs) {
    return (refs || []).map(r => ({ type: r.sourceType || r.type || 'business', id: r.sourceId || r.id || '', title: r.title || '' }));
  }

  function mapQuick(list) {
    const mapped = [];
    (list || []).forEach(q => {
      if (typeof q === 'string') { mapped.push({ label: q, send: q }); return; }
      if (!q) return;
      if (q.send) { mapped.push({ label: q.label || q.send, send: q.send, icon: q.icon }); return; }
      const action = q.action;
      if (action === 'handoff') { mapped.push({ label: q.label || '转人工', action: 'handoff', icon: 'phone' }); return; }
      if (action === 'close') { mapped.push({ label: q.label || '结束会话', action: 'endSession', icon: 'check' }); return; }
      const sendMap = {
        confirm: '确认提交', cancel: '取消', refund_status: '我的退款进度怎么样了？',
        ticket_status: '工单现在是什么状态？', restart: '重新开始', start_refund: '我想申请退款',
        continue: '继续咨询', wait: '稍后再看',
      };
      mapped.push({ label: q.label || sendMap[action] || action || '继续', send: sendMap[action] || q.label || action });
    });
    return mapped;
  }

  function mapTask(t) {
    if (!t) return null;
    const meta = {
      collecting: ['收集中', 'gold', [true, false, false, false], '正在收集本次办理所需信息'],
      confirming: ['待确认', 'gold', [true, true, true, false], '确认后提交至机构处理'],
      executing: ['执行中', 'sky', [true, true, true, true], '正在提交业务操作，请稍候'],
      completed: ['已完成', 'jade', [true, true, true, true], '业务操作已提交'],
      failed: ['未完成', 'rose', [true, true, false, false], '本次未产生业务写入'],
      suspended: ['已暂存', 'violet', [true, false, false, false], '处理完当前请求后会回到本任务'],
      cancelled: ['已取消', 'muted', [true, false, false, false], '未产生业务写入'],
    };
    const m = meta[t.status] || meta.collecting;
    const slots = t.slots || {};
    const rows = [];
    if (slots.orderNo) rows.push(['订单', slots.orderNo]);
    if (slots.orderItemId) rows.push(['明细', String(slots.orderItemId)]);
    if (slots.refundType) rows.push(['退款类型', slots.refundType]);
    if (slots.refundReason) rows.push(['原因', slots.refundReason]);
    if (slots.applyAmount !== undefined && slots.applyAmount !== null) rows.push(['申请金额', `¥${Number(slots.applyAmount).toFixed(2)}`]);
    if (slots.ticketType) rows.push(['工单类型', slots.ticketType]);
    if (!rows.length) rows.push(['任务', t.taskType || '—']);
    return {
      type: t.taskType, title: (window.CSApi ? CSApi.TASK_TITLE[t.taskType] : t.taskType) || '当前事项',
      status: t.status, statusLabel: m[0], tone: m[1], progress: m[2], note: m[3], rows,
    };
  }

  function applyLiveTurn(result) {
    if (result.taskState) state.task = mapTask(result.taskState);
    if (result.handoff) {
      state.handoff = {
        ticketNo: result.handoff.ticketNo || null,
        noTicket: result.handoff.status === 'no_ticket',
        status: result.handoff.status,
      };
    }
    state.closed = false;
    if (result.taskState && result.taskState.status === 'completed') {
      state.task = mapTask(result.taskState);
    }
  }

  function applyLiveData(data) {
    const user = CSApi.studentUser() || state.user;
    state.user = {
      id: user.id, name: user.name || '学员', studentId: data.session?.sessionId,
      grade: (user.grade || '学员').split(' · ')[0], city: user.city || '杭州',
      phone: '—', avatar: (user.name || '学').slice(0, 1),
    };
    const list = (data.sessions?.list || []).map(x => ({
      id: x.sessionId, no: x.sessionNo, title: x.summary || '学员会话',
      preview: x.summary || '查看会话记录', time: (x.lastMessageAt || x.createdAt || '').slice(11, 16),
      status: x.status, handoff: x.handoffStatus,
    }));
    state.sessions = list.length ? list : [{ id: data.session.sessionId, no: data.session.sessionNo,
      title: '新会话', preview: '等待你的第一个问题', time: '刚刚', status: 'active' }];
    state.activeSessionId = data.session.sessionId;
    state.closed = data.detail.status !== 'active';
    state.handoff = data.detail.handoffStatus && data.detail.handoffStatus !== 'none'
      ? { ticketNo: data.detail.handoffStatus === 'created' ? '已创建' : null,
          noTicket: data.detail.handoffStatus === 'no_ticket', status: data.detail.handoffStatus }
      : null;
    state.messages = (data.messages?.list || [])
      .filter(m => m.role === 'user' || m.role === 'assistant')
      .map(m => ({
        id: m.messageId, role: m.role, text: m.content || '',
        time: (m.createdAt || '').slice(11, 16),
        refs: mapRefs(m.references || []),
      }));
    state.task = mapTask(data.state?.currentTask);
    const lastAssistant = [...state.messages].reverse().find(m => m.role === 'assistant');
    const lastQuick = (data.messages?.list || []).filter(m => m.role === 'assistant').pop();
    state.quickReplies = mapQuick(lastQuick?.quickReplies || []);
    liveDetail = data.detail;
    render();
  }

  async function sendLiveText(raw) {
    const text = String(raw || '').trim();
    if (!text) return;
    if (state.closed) { toast('会话已结束，请新建会话后再发送', { tone: 'rose', icon: 'info' }); return; }
    if (state.busy) return;
    if (text.length > 2000) { toast('消息不能超过 2000 字', { tone: 'rose', icon: 'alert' }); return; }
    pushMessage({ role: 'user', text });
    els.input.value = '';
    autoGrow();
    setQuickReplies([]);
    setBusy(true);
    scrollBottom();
    try {
      const sid = CSApi.studentSession().sessionId;
      const result = await CSApi.student.sendMessage(sid, {
        clientMessageId: `c-${Date.now()}-${Math.random().toString(36).slice(2, 7)}`,
        messageType: 'text', content: text,
      });
      applyLiveTurn(result);
      streamAssistant({
        text: result.reply || '',
        refs: mapRefs(result.references || []),
        quick: mapQuick(result.quickReplies || []),
      }, () => setBusy(false));
    } catch (err) {
      setBusy(false);
      CSApi.toastError(err);
      pushMessage({ role: 'system', text: '消息发送失败，请稍后重试' });
    }
  }

  async function sendLiveObject(type, payload, label, meta) {
    if (state.busy) return;
    pushMessage({ role: 'user', object: { label, meta } });
    setBusy(true);
    setQuickReplies([]);
    try {
      const sid = CSApi.studentSession().sessionId;
      const result = await CSApi.student.sendMessage(sid, {
        clientMessageId: `c-${Date.now()}-${Math.random().toString(36).slice(2, 7)}`,
        messageType: 'business_object', payload,
      });
      applyLiveTurn(result);
      streamAssistant({
        text: result.reply || '', refs: mapRefs(result.references || []),
        quick: mapQuick(result.quickReplies || []),
      }, () => setBusy(false));
    } catch (err) {
      setBusy(false);
      CSApi.toastError(err);
    }
  }

  function makeRefundTask(status = 'confirming') {
    const map = {
      confirming: { label: '待确认', tone: 'gold', progress: [true, true, true, true], note: '确认后提交至机构审批' },
      completed: { label: '已提交', tone: 'jade', progress: [true, true, true, true], note: '预计 1–3 个工作日反馈' },
      cancelled: { label: '已取消', tone: 'muted', progress: [true, true, false, false], note: '未产生业务写操作' },
      handoff: { label: '已转人工', tone: 'sky', progress: [true, true, true, true], note: '工单已由客服跟进' }
    };
    const meta = map[status] || map.confirming;
    return {
      type: 'refund',
      title: '退款申请',
      status,
      statusLabel: meta.label,
      tone: meta.tone,
      progress: meta.progress,
      note: meta.note,
      rows: [
        ['订单', M.refundSummary.orderNo],
        ['申请金额', fmtMoney(M.refundSummary.amount)]
      ]
    };
  }

  /* ---------------------------------------------------------------------
     消息渲染
     --------------------------------------------------------------------- */
  function mdLite(text) {
    return escapeHtml(text)
      .replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>')
      .replace(/\n/g, '<br>');
  }

  function refsHtml(refs) {
    return `<div class="msg-refs">${refs.map(r => {
      const iconName = r.type === 'business' ? 'card' : r.type === 'faq' ? 'message' : 'book';
      return `<button class="ref-chip" data-ref-type="${r.type}" data-ref-id="${r.id || ''}">
        ${icon(iconName)}<span>${escapeHtml(r.title)}</span>
      </button>`;
    }).join('')}</div>`;
  }

  function courseCardHtml() {
    const course = M.courses[0];
    return `<div class="biz-card">
      <div class="biz-head">
        <div class="biz-mark">数</div>
        <div class="biz-head-text">
          <div class="biz-head-title">${course.title}<span class="badge badge-jade"><span class="dot"></span>在售</span></div>
          <div class="biz-head-sub">${course.category} · ${course.mode} · ${course.rating} 分（${C.fmtNum(course.reviews)} 条评价）</div>
        </div>
      </div>
      <div class="biz-body">
        <div class="biz-row"><span class="biz-row-label">适用人群</span><span class="biz-row-value">${course.audience}</span></div>
        <div class="biz-row"><span class="biz-row-label">课程特点</span><span class="biz-row-value">${course.tagline}</span></div>
        <div style="margin-top:8px;font-size:10.5px;color:var(--text-4)">在售班次</div>
        ${course.cohorts.map(c => `<button class="cohort-option" data-action="pickCohort" data-cohort-id="${c.id}">
          <span>
            <span class="cohort-option-name">${c.name}</span>
            <span class="cohort-option-meta">${c.startDate} 开班 · ${c.teacher} 主讲 · ${c.code}</span>
          </span>
          <span class="cohort-option-right">
            <span class="cohort-option-price">${fmtMoney(c.price)}</span>
            <span class="cohort-option-seats ${c.remaining <= 25 ? 'is-low' : ''}">剩 ${c.remaining} / ${c.seats} 个名额</span>
          </span>
        </button>`).join('')}
      </div>
      <div class="biz-foot">
        <span class="biz-foot-note">价格与名额来自 edu-data 实时查询</span>
        <button class="btn btn-sm" data-action="courseDetail">课程详情</button>
      </div>
    </div>`;
  }

  function orderCardHtml() {
    const o = M.order;
    const item = o.items[0];
    return `<div class="biz-card">
      <div class="biz-head">
        <div class="biz-mark" style="color:var(--jade);border-color:rgba(111,188,165,.24);background:var(--jade-wash)">订</div>
        <div class="biz-head-text">
          <div class="biz-head-title">订单 ${o.orderNo} ${C.statusBadge('paid', '已支付')}</div>
          <div class="biz-head-sub">${o.institutionName} · ${o.paidAt.slice(0, 10)} 下单</div>
        </div>
      </div>
      <div class="biz-body">
        <div class="biz-row"><span class="biz-row-label">订单状态</span><span class="biz-row-value"><strong>已支付</strong> · 支付时间 ${o.paidAt.slice(0, 16)}</span></div>
        <div class="biz-row"><span class="biz-row-label">实付金额</span><span class="biz-row-value"><span class="price">${fmtMoney(o.paidAmount)}</span></span></div>
        <div class="biz-row"><span class="biz-row-label">报名课程</span><span class="biz-row-value"><strong>${item.seriesName}</strong></span></div>
        <div class="biz-row"><span class="biz-row-label">班次</span><span class="biz-row-value">${item.cohortName}</span></div>
        <div class="biz-row"><span class="biz-row-label">报名状态</span><span class="biz-row-value">已报名 · 待开班</span></div>
      </div>
      <div class="biz-foot">
        <span class="biz-foot-note">用户级数据实时查询 · 不缓存</span>
        <button class="btn btn-sm" data-action="orderDetail">查看订单详情</button>
      </div>
    </div>`;
  }

  function progressCardHtml() {
    return `<div class="biz-card">
      <div class="biz-head">
        <div class="biz-mark" style="color:var(--sky);border-color:rgba(132,172,216,.24);background:var(--sky-wash)">学</div>
        <div class="biz-head-text">
          <div class="biz-head-title">学习进度 · 2026 春季直播 1 班</div>
          <div class="biz-head-sub">高考数学冲刺班 · 程屿 主讲 · 已开课 4 周</div>
        </div>
      </div>
      <div class="biz-body">
        <div class="progress-grid">
          <div class="progress-cell"><span>考勤</span><strong>12<small> / 16 课次</small></strong></div>
          <div class="progress-cell"><span>视频</span><strong>68<small>%</small></strong></div>
          <div class="progress-cell"><span>作业</span><strong>5<small> / 6 次</small></strong></div>
          <div class="progress-cell"><span>考试</span><strong>1<small> / 2 场</small></strong></div>
        </div>
        <div class="biz-row" style="margin-top:10px"><span class="biz-row-label">最近学习</span><span class="biz-row-value">12-05 · 解析几何第 2 讲 · 观看 46 分钟</span></div>
        <div class="biz-row"><span class="biz-row-label">待完成</span><span class="biz-row-value">本周作业（12-08 截止）· 第 2 次模考</span></div>
      </div>
      <div class="biz-foot">
        <span class="biz-foot-note">数据来自 /me/cohorts/{id}/progress</span>
        <button class="btn btn-sm" data-action="sessionDetail">查看课次明细</button>
      </div>
    </div>`;
  }

  function refundConfirmHtml() {
    const r = M.refundSummary;
    return `<div class="confirm-card" data-card="refund-confirm">
      <div class="confirm-head">
        <div class="confirm-title">${icon('shield', 'i-sm')}退款申请 · 待确认</div>
        <span class="badge badge-gold"><span class="dot"></span>请确认</span>
      </div>
      <div class="confirm-body">
        <dl style="margin:0">
          <div class="confirm-row"><dt>订单号</dt><dd><strong>${r.orderNo}</strong></dd></div>
          <div class="confirm-row"><dt>课程 / 班次</dt><dd>${r.course} · ${r.cohort}</dd></div>
          <div class="confirm-row"><dt>退款类型</dt><dd>${r.type}</dd></div>
          <div class="confirm-row"><dt>退款原因</dt><dd>${escapeHtml(r.reason)}</dd></div>
        </dl>
        <div class="confirm-amount"><span>申请金额</span><strong>${fmtMoney(r.amount)}</strong></div>
        <div class="confirm-note">${icon('info')}<span>${r.note} 提交后将使用幂等键，重复确认不会重复创建申请。</span></div>
      </div>
      <div class="confirm-actions">
        <span class="tiny" style="color:var(--text-4)">写操作需二次确认</span>
        <span class="spacer"></span>
        <button class="btn btn-quiet btn-sm" data-action="cancelRefund">取消</button>
        <button class="btn btn-sm" data-action="editRefund">修改</button>
        <button class="btn btn-primary btn-sm" data-action="confirmRefund">确认提交</button>
      </div>
    </div>`;
  }

  function refundResultHtml(data = M.refundRecord) {
    return `<div class="result-card">
      <div class="result-icon">${icon('check')}</div>
      <div class="result-body">
        <div class="result-title">退款申请已提交</div>
        <div class="result-desc">机构将在 1–3 个工作日内完成审批。审批通过后，款项按原支付渠道退回；可在「退款进度」查看最新状态。</div>
        <div class="result-meta">
          <div>申请编号 <strong>${data.refundNo}</strong></div>
          <div>当前状态 <strong>${data.statusName}</strong></div>
          <div>申请金额 <strong>${fmtMoney(data.applyAmount)}</strong></div>
        </div>
      </div>
    </div>`;
  }

  function refundStatusHtml() {
    return `<div class="result-card">
      <div class="result-icon" style="color:var(--gold);background:var(--gold-wash);border-color:var(--line-gold)">${icon('clock')}</div>
      <div class="result-body">
        <div class="result-title">退款申请 · 审核中</div>
        <div class="result-desc">申请已提交，机构尚未给出审批结果。请耐心等待，暂不需要重复提交。</div>
        <div class="result-meta">
          <div>申请编号 <strong>${M.refundRecord.refundNo}</strong></div>
          <div>提交时间 <strong>${M.refundRecord.requestedAt.slice(0, 16)}</strong></div>
          <div>预计反馈 <strong>1–3 个工作日</strong></div>
        </div>
      </div>
    </div>`;
  }

  function ticketHtml(noOrder = false) {
    if (noOrder) {
      return `<div class="result-card is-handoff">
        <div class="result-icon">${icon('phone')}</div>
        <div class="result-body">
          <div class="result-title">已记录转人工请求</div>
          <div class="result-desc">当前没有可关联的订单明细，工单无法落单。请拨打官方客服电话 400-820-2026（工作日 9:00–21:00），或联系在线客服。</div>
          <div class="result-meta">
            <div>记录状态 <strong>无工单</strong></div>
            <div>触发原因 <strong>用户主动要求人工</strong></div>
          </div>
        </div>
      </div>`;
    }
    return `<div class="result-card is-handoff">
      <div class="result-icon">${icon('phone')}</div>
      <div class="result-body">
        <div class="result-title">已转人工 · 工单已创建</div>
        <div class="result-desc">客服会结合对话摘要和订单信息跟进，预计 1 个工作日内首次响应。本会话仍可继续提问。</div>
        <div class="result-meta">
          <div>工单号 <strong>TK202612060088</strong></div>
          <div>工单类型 <strong>售后咨询</strong></div>
          <div>当前状态 <strong>待处理</strong></div>
          <div>关联订单 <strong>ORD202601010001</strong></div>
        </div>
      </div>
    </div>`;
  }

  function feedbackDoneHtml(score) {
    return `<div class="feedback-done">${icon('check-circle')}<span>已收到你的 ${score} 分评价，感谢反馈。本次会话已结束。</span></div>`;
  }

  function cardHtml(card) {
    if (!card) return '';
    switch (card.type) {
      case 'course': return courseCardHtml();
      case 'order': return orderCardHtml();
      case 'progress': return progressCardHtml();
      case 'refundConfirm': return refundConfirmHtml();
      case 'refundResult': return refundResultHtml(card.data);
      case 'refundStatus': return refundStatusHtml();
      case 'ticket': return ticketHtml(Boolean(card.noOrder));
      case 'feedback': return feedbackDoneHtml(card.score);
      default: return '';
    }
  }

  function objectBubbleHtml(obj) {
    return `<div class="object-bubble">
      <span class="object-bubble-mark">${icon('card')}</span>
      <span class="object-bubble-text"><strong>${escapeHtml(obj.label)}</strong><span>${escapeHtml(obj.meta)}</span></span>
    </div>`;
  }

  function messageHtml(msg) {
    if (msg.role === 'system') {
      return `<div class="msg-system" data-mid="${msg.id}">${escapeHtml(msg.text)}</div>`;
    }
    if (msg.role === 'user') {
      const body = msg.object
        ? objectBubbleHtml(msg.object)
        : `<div class="user-bubble">${escapeHtml(msg.text).replace(/\n/g, '<br>')}</div>`;
      return `<div class="msg msg-user" data-mid="${msg.id}">
        <div class="msg-main">
          <div class="msg-meta"><span>${msg.time} · 你</span></div>
          ${body}
        </div>
      </div>`;
    }
    return `<div class="msg msg-assistant" data-mid="${msg.id}">
      <div class="msg-avatar" aria-hidden="true">津</div>
      <div class="msg-main">
        <div class="msg-meta"><strong>问津</strong><span>${msg.time}</span>${msg.tag ? `<span class="tag ${msg.tagClass || ''}">${msg.tag}</span>` : ''}</div>
        <div class="msg-prose ${msg.streaming ? 'is-streaming' : ''}">${msg.streaming && !msg.text ? `<span class="thinking"><span class="dots"><i></i><i></i><i></i></span>正在组织回答</span>` : mdLite(msg.text)}${msg.streaming ? '<span class="caret"></span>' : ''}</div>
        ${msg.refs && msg.refs.length ? refsHtml(msg.refs) : ''}
        ${msg.card ? cardHtml(msg.card) : ''}
      </div>
    </div>`;
  }

  /* ---------------------------------------------------------------------
     欢迎区
     --------------------------------------------------------------------- */
  function welcomeHtml() {
    return `<div class="welcome">
      <div class="welcome-mark" aria-hidden="true">津</div>
      <h1 class="welcome-title">${greet()}</h1>
      <p class="welcome-lede">我是问津，教育平台的智能助手。课程、订单、学习进度和售后问题，都可以直接问我；需要写入业务的操作，我会先和你确认。</p>
      <div class="welcome-prompts">
        ${M.quickPrompts.map(p => `<button class="welcome-prompt" data-prompt="${escapeHtml(p.text)}">
          <span class="welcome-prompt-icon">${icon(p.icon)}</span>
          <span class="welcome-prompt-text"><strong>${p.label}</strong><span>${escapeHtml(p.text)}</span></span>
          ${icon('chevron-right', 'i-sm')}
        </button>`).join('')}
      </div>
      <p class="welcome-note">演示环境 · 对话会用于服务与质量分析 · 不展示内部意图与调试信息</p>
    </div>`;
  }

  /* ---------------------------------------------------------------------
     渲染
     --------------------------------------------------------------------- */
  function ensureWelcomeHost() {
    if (welcomeHost) return welcomeHost;
    welcomeHost = document.createElement('div');
    welcomeHost.id = 'welcome-host';
    const divider = $('#date-divider');
    els.chat.insertBefore(welcomeHost, divider);
    return welcomeHost;
  }

  function renderSessions() {
    els.sessionList.innerHTML = state.sessions.map(s => {
      const current = s.id === state.activeSessionId;
      return `<button class="session-item ${current ? 'is-active' : ''} ${s.status === 'expired' ? 'is-expired' : ''}" data-session-id="${s.id}">
        <span class="session-item-top"><span class="session-item-title">${escapeHtml(s.title)}</span><span class="session-item-time">${s.time}</span></span>
        <span class="session-item-preview">${escapeHtml(s.preview)}</span>
      </button>`;
    }).join('');
    $('#session-count').textContent = String(state.sessions.length);
  }

  function render() {
    // 会话列表
    renderSessions();

    // 欢迎
    const host = ensureWelcomeHost();
    host.innerHTML = state.messages.length === 0 ? welcomeHtml() : '';
    $('#date-divider').hidden = state.messages.length === 0;

    // 消息
    els.messages.innerHTML = state.messages.map(messageHtml).join('');
    renderQuickReplies();
    renderSide();
    renderComposer();
    scrollBottom(true);
  }

  function renderQuickReplies() {
    els.quick.innerHTML = state.quickReplies.map((qr, i) => `<button class="quick-pill" data-qr="${i}">
      ${icon(qr.icon || 'spark', 'i-sm')}<span>${escapeHtml(qr.label)}</span>
    </button>`).join('');
  }

  function renderSide() {
    $('#rail-avatar').textContent = state.user.avatar;
    $('#rail-name').textContent = state.user.name;
    $('#rail-meta').textContent = `${state.user.grade} · 学员 ${state.user.id}`;
    $('#side-avatar').textContent = state.user.avatar;
    $('#side-name').textContent = state.user.name;
    $('#side-meta').textContent = `${state.user.grade} · 学员 ${state.user.id} · ${state.user.city || '杭州'}`;

    // 会话状态
    let badge = '<span class="dot"></span>进行中';
    let tone = 'jade';
    if (state.closed) { badge = '<span class="dot"></span>已结束'; tone = 'muted'; }
    else if (state.handoff) { badge = '<span class="dot"></span>已转人工'; tone = 'sky'; }
    els.sessionState.className = `badge badge-${tone}`;
    els.sessionState.innerHTML = badge;
    els.agentStatus.className = `badge badge-${state.handoff ? 'sky' : 'jade'}`;
    els.agentStatus.innerHTML = `<span class="dot"></span>${state.handoff ? '人工已受理' : '在线'}`;

    // 当前事项
    if (state.task) {
      const t = state.task;
      els.taskMini.innerHTML = `<div class="task-mini-top">
          <span class="task-mini-title">${escapeHtml(t.title)}</span>
          <span class="badge badge-${t.tone}"><span class="dot"></span>${escapeHtml(t.statusLabel)}</span>
        </div>
        <div class="task-mini-rows">${t.rows.map(([k, v]) => `<div class="task-mini-row"><span>${escapeHtml(k)}</span><strong>${escapeHtml(v)}</strong></div>`).join('')}</div>
        <div class="task-progress">${t.progress.map(on => `<i class="${on ? 'on' : ''}"></i>`).join('')}</div>
        <div class="task-mini-row" style="margin-top:8px"><span>${escapeHtml(t.note)}</span></div>`;
    } else {
      els.taskMini.innerHTML = `<div class="task-mini-top"><span class="task-mini-title">暂无进行中的事项</span></div>
        <div class="task-mini-row" style="margin-top:6px"><span>从下方快捷入口开始咨询</span></div>`;
    }

    // 人工 / 结束状态的帮助卡
    const helpTitle = $('#help-title');
    const helpDesc = $('#help-desc');
    const helpBtn = $('#handoff-2');
    if (helpTitle && helpDesc && helpBtn) {
      if (state.closed) {
        helpTitle.textContent = '会话已结束';
        helpDesc.textContent = '如需继续咨询，请点击「新建会话」。历史会话仍可查看。';
        helpBtn.disabled = true;
        helpBtn.innerHTML = '会话已结束';
      } else if (state.handoff) {
        helpTitle.textContent = '人工客服跟进中';
        helpDesc.textContent = state.handoff.noTicket
          ? '当前没有可关联的订单，已记录转人工请求并返回人工联系方式。'
          : `工单 ${state.handoff.ticketNo} 已创建，客服会结合对话摘要跟进。`;
        helpBtn.disabled = true;
        helpBtn.innerHTML = '已转人工';
      } else {
        helpTitle.textContent = '需要人工协助？';
        helpDesc.textContent = '如果系统无法解决问题，可以转接人工并创建售后工单。';
        helpBtn.disabled = false;
        helpBtn.innerHTML = `${icon('phone', 'i-sm')}转接人工客服`;
      }
    }

    // 本次参考仅在对话开始后显示
    const sources = $('#side-sources');
    if (sources) sources.hidden = state.messages.length === 0;

    // 关联记录
    const orderLink = $('[data-side-order]');
    const cohortLink = $('[data-side-cohort]');
    if (isNoOrderUser()) {
      orderLink.innerHTML = '暂无订单记录 <span>—</span>';
      cohortLink.innerHTML = '暂无在读班次 <span>—</span>';
    } else if (Number(state.user.id) === 1002) {
      orderLink.innerHTML = '订单 ORD202512150007 <span>已完成</span>';
      cohortLink.innerHTML = 'Python 全栈 · 2025 冬季晚班 <span>已完成</span>';
    } else {
      orderLink.innerHTML = '订单 ORD202601010001 <span>已支付</span>';
      cohortLink.innerHTML = '高考数学冲刺班 · 1 班 <span>已报名</span>';
    }
  }

  function renderComposer() {
    const disabled = state.closed;
    els.composer.classList.toggle('is-disabled', disabled);
    els.input.disabled = disabled;
    els.send.disabled = disabled || state.busy;
    if (disabled) {
      els.input.placeholder = '会话已结束，点击「新建会话」继续';
    } else if (window.matchMedia('(max-width: 800px)').matches) {
      els.input.placeholder = '输入你的问题…';
    } else {
      els.input.placeholder = '输入你的问题，例如：帮我查一下订单 ORD202601010001';
    }
  }

  /* ---------------------------------------------------------------------
     基础消息操作
     --------------------------------------------------------------------- */
  function pushMessage(msg) {
    if (state.messages.length === 0) {
      ensureWelcomeHost().innerHTML = '';
      const divider = $('#date-divider');
      if (divider) divider.hidden = false;
    }
    const full = {
      id: C.uid('m'), time: nextTime(), ...msg
    };
    state.messages.push(full);
    els.messages.insertAdjacentHTML('beforeend', messageHtml(full));
    renderSide();
    scrollBottom();
    return full;
  }

  function setBusy(v) {
    state.busy = v;
    els.send.disabled = v || state.closed;
    renderComposer();
  }

  function setQuickReplies(list) {
    state.quickReplies = list;
    renderQuickReplies();
  }

  /* ---------------------------------------------------------------------
     流式回复
     --------------------------------------------------------------------- */
  function streamAssistant(plan, onDone) {
    const msg = {
      id: C.uid('m'),
      role: 'assistant',
      time: nextTime(),
      text: '',
      streaming: true,
      refs: [],
      card: null,
      tag: plan.tag || null,
      tagClass: plan.tagClass || null
    };
    state.messages.push(msg);
    els.messages.insertAdjacentHTML('beforeend', messageHtml(msg));
    scrollBottom();

    const node = els.messages.querySelector(`[data-mid="${msg.id}"]`);
    const prose = node?.querySelector('.msg-prose');

    const start = () => {
      const text = plan.text || '';
      if (reduceMotion) {
        finish();
        return;
      }
      let i = 0;
      streamTimer = setInterval(() => {
        i += 2 + Math.floor(Math.random() * 2);
        if (i >= text.length) { i = text.length; }
        msg.text = text.slice(0, i);
        if (prose) prose.innerHTML = mdLite(msg.text) + '<span class="caret"></span>';
        scrollBottom();
        if (i >= text.length) finish();
      }, 26);
    };

    function finish() {
      clearInterval(streamTimer);
      streamTimer = null;
      msg.text = plan.text || '';
      msg.streaming = false;
      msg.refs = plan.refs || [];
      msg.card = plan.card || null;
      const current = els.messages.querySelector(`[data-mid="${msg.id}"]`);
      if (current) current.outerHTML = messageHtml(msg);
      setQuickReplies(plan.quick || []);
      renderSide();
      scrollBottom();
      announce(msg.text);
      if (plan.after) plan.after();
      if (onDone) onDone();
    }

    setTimeout(start, 520);
  }

  /* ---------------------------------------------------------------------
     回复规划
     --------------------------------------------------------------------- */
  function planFor(text) {
    const t = text.toLowerCase();
    if (/人工|投诉|客服|转接/.test(t)) {
      return {
        text: '我理解，这就为你转接人工。我会先把订单信息和对话摘要整理好，客服接手后可以直接跟进。',
        refs: [{ type: 'business', id: '70001', title: '订单 ORD202601010001' }],
        quick: [{ label: '确认转接人工', action: 'handoff', icon: 'phone' }],
        after: null
      };
    }
    if (/退款|退费|退钱/.test(t)) {
      if (state.task && state.task.status === 'confirming') {
        return {
          text: '这笔退款申请还在等待确认。你可以直接在上方的确认卡里提交，或者修改退款信息；确认前不会产生任何业务写入。',
          quick: [
            { label: '确认提交退款申请', action: 'confirmRefund' },
            { label: '修改退款信息', action: 'editRefund' },
            { label: '先不退了', action: 'cancelRefund' }
          ]
        };
      }
      if (state.task && state.task.status === 'completed') {
        return {
          text: '你已经提交过这笔退款申请了（申请编号 RF202612060012，当前状态：审核中）。重复提交不会创建新的申请。',
          refs: [{ type: 'kb', id: '301', title: '退款申请的受理范围与到账时效' }],
          quick: [{ label: '查看退款进度', action: 'refundStatus' }, { label: '需要其他帮助', action: 'newTopic' }]
        };
      }
      state.task = makeRefundTask('confirming');
      return {
        text: '可以，我先核对了订单与可退金额：**订单 ORD202601010001 已支付 ¥3,999.00**，当前没有处理中的退款申请，可退全额。\n\n请确认下面的申请信息，确认后我再提交。',
        refs: [
          { type: 'business', id: '70001', title: '订单 ORD202601010001' },
          { type: 'kb', id: '301', title: '退款申请的受理范围与到账时效' }
        ],
        card: { type: 'refundConfirm' },
        quick: [
          { label: '确认提交退款申请', action: 'confirmRefund' },
          { label: '修改退款信息', action: 'editRefund' },
          { label: '取消本次申请', action: 'cancelRefund' }
        ]
      };
    }
    if (/订单|ord|支付|付款/.test(t)) {
      return {
        text: '查到了，这笔订单目前是**已支付**状态。报名的是「高考数学冲刺班 · 2026 春季直播 1 班」，实付 ¥3,999.00，支付时间是 2026-11-28 21:06。',
        refs: [{ type: 'business', id: '70001', title: '订单 ORD202601010001' }],
        card: { type: 'order' },
        quick: [
          { label: '申请退款', action: 'startRefund' },
          { label: '查看学习进度', action: 'showProgress' },
          { label: '订单相关问题', action: 'orderDetail' }
        ]
      };
    }
    if (/进度|学习|班次|课程安排|课次/.test(t)) {
      return {
        text: '你在「2026 春季直播 1 班」的进度如下：考勤 12/16 课次，视频完成 68%，作业提交 5/6 次，考试参加 1/2 场。最近一次学习是 12-05 的解析几何第 2 讲，观看了 46 分钟。',
        refs: [{ type: 'business', id: '30001', title: '班次 2026 春季直播 1 班' }],
        card: { type: 'progress' },
        quick: [
          { label: '查看课次明细', action: 'sessionDetail' },
          { label: '本周还有什么任务', action: 'send', send: '本周还有什么学习任务？' }
        ]
      };
    }
    if (/课程|数学|冲刺|名额|春季|班/.test(t) && !/退款/.test(t)) {
      return {
        text: '「高考数学冲刺班」春季有两期直播班在招生，内容一致，都是程屿老师主讲：1 班 2026-02-28 开班，2 班 2026-03-14 开班，价格均为 ¥3,999.00。1 班剩余名额较少，2 班名额更充足。',
        refs: [{ type: 'business', id: '9001', title: '课程 高考数学冲刺班' }],
        card: { type: 'course' },
        quick: [
          { label: '看 1 班的课表', action: 'pickCohort', cohortId: 30001 },
          { label: '看 2 班的课表', action: 'pickCohort', cohortId: 30002 },
          { label: '查我的订单', action: 'send', send: '帮我查一下订单 ORD202601010001' }
        ]
      };
    }
    if (/发票|回放|换班|政策|规则|怎么|可以吗|多久|什么时候/.test(t)) {
      return {
        text: '我查到了相关知识库：**退款申请提交后，机构通常在 1–3 个工作日内完成审批**。审批通过后，微信 / 支付宝一般 1–3 个工作日到账，银行卡 3–7 个工作日，平台余额即时到账。\n\n如果你问的是其他平台规则，可以再补充一下具体场景，我继续帮你查。',
        refs: [
          { type: 'faq', id: '802', title: '退款多久能到账？' },
          { type: 'kb', id: '301', title: '退款申请的受理范围与到账时效' }
        ],
        quick: [
          { label: '查看完整退款政策', action: 'openRefundKb' },
          { label: '我的退款进度', action: 'refundStatus' },
          { label: '转人工', action: 'handoff', icon: 'phone' }
        ]
      };
    }
    if (/你好|在吗|谢谢|辛苦|天气|哈哈/.test(t)) {
      return {
        text: '我在的。今天杭州降温，记得给孩子添件外套。\n\n课程、订单、学习进度或售后问题，随时可以交给我。',
        quick: [
          { label: '查订单', action: 'send', send: '帮我查一下订单 ORD202601010001' },
          { label: '看学习进度', action: 'showProgress' },
          { label: '退款 / 售后', action: 'startRefund' }
        ]
      };
    }
    return {
      text: '我理解你的问题了。为了给出准确结果，我需要再确认一下：你想咨询的是**课程与班次**、**订单 / 支付**、**学习进度**，还是**退款 / 售后**？\n\n也可以直接提供订单号或班次名称。',
      quick: [
        { label: '课程咨询', action: 'send', send: '想看看春季的课程' },
        { label: '查订单', action: 'send', send: '帮我查一下订单 ORD202601010001' },
        { label: '退款 / 售后', action: 'startRefund' },
        { label: '转人工', action: 'handoff', icon: 'phone' }
      ]
    };
  }

  function sendUserText(raw) {
    if (live) { sendLiveText(raw); return; }
    const text = String(raw || '').trim();
    if (!text) return;
    if (state.closed) { toast('会话已结束，请新建会话后再发送', { tone: 'rose', icon: 'info' }); return; }
    if (state.busy) return;
    if (text.length > 2000) { toast('消息不能超过 2000 字', { tone: 'rose', icon: 'alert' }); return; }

    pushMessage({ role: 'user', text });
    els.input.value = '';
    autoGrow();
    setQuickReplies([]);
    setBusy(true);
    scrollBottom();

    setTimeout(() => {
      const plan = planFor(text);
      streamAssistant(plan, () => setBusy(false));
    }, 420);
  }

  /* ---------------------------------------------------------------------
     动作
     --------------------------------------------------------------------- */
  const actions = {
    confirmRefund() {
      if (!state.task || state.task.status !== 'confirming') {
        toast('当前没有待确认的退款申请', { tone: 'rose', icon: 'info' });
        return;
      }
      if (state.busy) return;
      setBusy(true);
      setQuickReplies([]);
      const confirmCard = els.messages.querySelector('[data-card="refund-confirm"]');
      if (confirmCard) {
        confirmCard.querySelectorAll('button').forEach(b => { b.disabled = true; });
      }
      pushMessage({ role: 'system', text: '正在提交退款申请，请稍候' });
      setTimeout(() => {
        state.task = makeRefundTask('completed');
        const confirmed = state.messages.find(m => m.card && m.card.type === 'refundConfirm');
        if (confirmed) {
          confirmed.card = null;
          confirmed.text = '退款申请摘要已确认。';
          const oldNode = els.messages.querySelector(`[data-mid="${confirmed.id}"]`);
          if (oldNode) oldNode.outerHTML = messageHtml(confirmed);
        }
        const msg = {
          id: C.uid('m'),
          role: 'assistant',
          time: nextTime(),
          text: '退款申请已提交成功。我帮你把申请编号和后续查询方式一并记下了；审批由机构完成，最终结果以机构通知为准。',
          refs: [{ type: 'business', id: '88012', title: '退款申请 RF202612060012' }],
          card: { type: 'refundResult' }
        };
        state.messages.push(msg);
        els.messages.insertAdjacentHTML('beforeend', messageHtml(msg));
        setQuickReplies([
          { label: '查看退款进度', action: 'refundStatus', icon: 'clock' },
          { label: '再问一个订单问题', action: 'orderDetail' },
          { label: '结束会话', action: 'endSession' }
        ]);
        state.sessions[0].preview = '退款申请已提交 · 审核中';
        state.sessions[0].title = '退款与售后';
        renderSessions();
        renderSide();
        setBusy(false);
        scrollBottom();
        toast('退款申请已提交 · RF202612060012', { tone: 'jade' });
      }, 1100);
    },

    editRefund() {
      if (!state.task || state.task.status !== 'confirming') return;
      const r = M.refundSummary;
      const close = openModal({
        title: '修改退款信息',
        subtitle: '金额不能超过可退余额 ¥3,999.00；保存后需要重新确认。',
        body: `<div class="stack-16">
          <div class="field"><label class="field-label" for="edit-type">退款类型</label>
            <select class="select" id="edit-type">${M.refundTypes.map(t => `<option value="${t.code}" ${t.code === r.typeCode ? 'selected' : ''}>${t.name}</option>`).join('')}</select>
          </div>
          <div class="field"><label class="field-label" for="edit-reason">退款原因</label>
            <textarea class="textarea" id="edit-reason" maxlength="200">${escapeHtml(r.reason)}</textarea>
            <span class="field-help">2–200 字，将展示在确认摘要中。</span>
          </div>
          <div class="field"><label class="field-label" for="edit-amount">申请金额</label>
            <input class="input" id="edit-amount" type="number" min="0.01" max="3999" step="0.01" value="${r.amount.toFixed(2)}">
            <span class="field-help">可退金额 ¥3,999.00，支持部分退款。</span>
          </div>
          <div class="login-error" id="edit-error" hidden>${icon('alert', 'i-sm')}<span>请检查金额与原因</span></div>
        </div>`,
        footer: `<button class="btn btn-quiet" data-close>取消</button><button class="btn btn-primary" id="save-edit">保存修改</button>`,
        onMount(dialog) {
          dialog.querySelector('#save-edit').addEventListener('click', () => {
            const type = dialog.querySelector('#edit-type').value;
            const reason = dialog.querySelector('#edit-reason').value.trim();
            const amount = Number(dialog.querySelector('#edit-amount').value);
            const err = dialog.querySelector('#edit-error');
            if (reason.length < 2 || reason.length > 200 || !(amount > 0 && amount <= r.refundable)) {
              err.hidden = false;
              return;
            }
            const typeName = M.refundTypes.find(t => t.code === type)?.name || type;
            M.refundSummary.type = typeName;
            M.refundSummary.typeCode = type;
            M.refundSummary.reason = reason;
            M.refundSummary.amount = amount;
            const target = state.messages.find(m => m.card && m.card.type === 'refundConfirm');
            if (target) {
              const node = els.messages.querySelector(`[data-mid="${target.id}"]`);
              if (node) node.outerHTML = messageHtml(target);
            }
            state.task = makeRefundTask('confirming');
            renderSide();
            close();
            toast('退款信息已更新，请重新确认');
          });
        }
      });
    },

    cancelRefund() {
      if (!state.task) return;
      confirmDialog({
        title: '取消本次退款申请？',
        subtitle: '取消后，已填写的退款信息会被清除；当前还没有向业务系统提交任何内容。',
        confirmText: '取消申请',
        cancelText: '继续保留',
        tone: 'danger'
      }).then(ok => {
        if (!ok) return;
        state.task = makeRefundTask('cancelled');
        const target = state.messages.find(m => m.card && m.card.type === 'refundConfirm');
        if (target) {
          target.card = null;
          const node = els.messages.querySelector(`[data-mid="${target.id}"]`);
          if (node) node.outerHTML = messageHtml(target);
        }
        pushMessage({ role: 'assistant', text: '已取消本次退款申请，没有产生任何业务写入。之后想重新申请，随时告诉我。', card: null, refs: [] });
        setQuickReplies([
          { label: '重新申请退款', action: 'startRefund' },
          { label: '查一下我的订单', action: 'send', send: '帮我查一下订单 ORD202601010001' }
        ]);
        renderSide();
        toast('已取消退款申请');
      });
    },

    refundStatus() {
      if (state.busy) return;
      pushMessage({ role: 'user', text: '我的退款进度怎么样了？' });
      setBusy(true);
      setQuickReplies([]);
      setTimeout(() => {
        streamAssistant({
          text: '你的退款申请 **RF202612060012** 目前处于「审核中」，机构尚未给出审批结果。不需要重复提交；审批通过后，款项会按原支付渠道退回。',
          refs: [{ type: 'business', id: '88012', title: '退款申请 RF202612060012' }],
          card: state.task && state.task.status === 'completed' ? { type: 'refundStatus' } : null,
          quick: [
            { label: '结束会话', action: 'endSession' },
            { label: '还有其他问题', action: 'newTopic' }
          ]
        }, () => setBusy(false));
      }, 380);
    },

    ticketStatus() {
      if (state.busy) return;
      pushMessage({ role: 'user', text: '工单现在是什么状态？' });
      setBusy(true);
      setQuickReplies([]);
      setTimeout(() => {
        streamAssistant({
          text: state.handoff?.noTicket
            ? '当前没有创建工单。系统已记录转人工请求，请通过官方人工渠道联系客服。'
            : '工单 **TK202612060088** 当前状态为「待处理」。客服会结合本次对话摘要与订单信息跟进，预计 1 个工作日内首次响应。退款申请尚未提交，客服会先和你确认是否继续。',
          refs: state.handoff?.noTicket ? [] : [{ type: 'business', id: 'TK202612060088', title: '工单 TK202612060088' }],
          card: state.handoff?.noTicket ? null : { type: 'ticket' },
          quick: [
            { label: '结束会话', action: 'endSession' },
            { label: '还有其他问题', action: 'newTopic' }
          ]
        }, () => setBusy(false));
      }, 380);
    },

    startRefund() {
      sendUserText('我想申请退款。');
    },

    showProgress() {
      sendUserText('我在 2026 春季直播 1 班的学习进度怎么样？');
    },

    newTopic() {
      sendUserText('我还有其他问题。');
    },

    pickCohort(el) {
      const id = Number(el?.cohortId || el?.dataset?.cohortId || M.courses[0].cohorts[0].id);
      const c = M.courses[0].cohorts.find(x => x.id === id) || M.courses[0].cohorts[0];
      pushMessage({ role: 'user', text: `想看看 ${c.name} 的课表。` });
      setBusy(true);
      setQuickReplies([]);
      setTimeout(() => {
        streamAssistant({
          text: `**${c.name}** 将于 ${c.startDate} 开班，${c.endDate} 结课，每周三、周六 19:30–21:30 直播，程屿老师主讲。\n\n课程共 16 次直播、12 套模考试卷，回放在课后 2 小时内生成，可观看至结课后 180 天。目前剩余 ${c.remaining} 个名额。`,
          refs: [{ type: 'business', id: String(c.id), title: `班次 ${c.name}` }],
          quick: [
            { label: '看看另一期班', action: 'pickCohort', cohortId: c.id === 30001 ? 30002 : 30001 },
            { label: '查我的订单', action: 'send', send: '帮我查一下订单 ORD202601010001' },
            { label: '报名咨询', action: 'send', send: '这个班现在还能报名吗？' }
          ]
        }, () => setBusy(false));
      }, 400);
    },

    courseDetail() {
      const c = M.courses[0];
      openModal({
        title: c.title,
        subtitle: `${c.category} · ${c.mode} · 评分 ${c.rating}（${C.fmtNum(c.reviews)} 条评价）`,
        wide: true,
        body: `<div class="stack-16">
          <p class="lede" style="font-size:13px">${c.tagline}</p>
          <dl class="kv">
            <dt>适用人群</dt><dd>${c.audience}</dd>
            <dt>在售班次</dt><dd>${c.cohorts.map(x => `${x.name}（${x.startDate} 开班，剩 ${x.remaining} 名额）`).join('<br>')}</dd>
            <dt>价格</dt><dd><span class="text-gold">${fmtMoney(c.price)}</span> · 原价 ${fmtMoney(c.originalPrice)}</dd>
            <dt>授课老师</dt><dd>程屿 · 12 年高三数学教学经验</dd>
          </dl>
          <div class="notice notice-gold">${icon('info')}<div><strong>价格与名额以 edu-data 实时数据为准</strong><p>演示原型不提供代下单或支付能力，报名请前往正式课程页。</p></div></div>
        </div>`,
        footer: `<button class="btn btn-quiet" data-close>关闭</button><button class="btn btn-primary" data-close>了解了</button>`
      });
    },

    orderDetail() {
      const o = M.order;
      openModal({
        title: `订单 ${o.orderNo}`,
        subtitle: `${o.institutionName} · 下单时间 ${o.createdAt.slice(0, 16)}`,
        wide: true,
        body: `<div class="stack-16">
          <div class="row-between"><span class="text-3" style="font-size:12px">订单状态</span>${C.statusBadge('paid', '已支付')}</div>
          <div class="panel" style="border-radius:8px">
            <table class="table table-compact">
              <thead><tr><th>课程 / 班次</th><th>学员</th><th>状态</th><th style="text-align:right">金额</th></tr></thead>
              <tbody>${o.items.map(i => `<tr>
                <td><div class="cell-title">${i.seriesName}</div><div class="cell-sub">${i.cohortName}</div></td>
                <td>${i.studentName}</td>
                <td>${C.statusBadge('paid', '已支付')}</td>
                <td class="num" style="text-align:right">${fmtMoney(i.payableAmount)}</td>
              </tr>`).join('')}</tbody>
            </table>
          </div>
          <dl class="kv">
            <dt>订单金额</dt><dd>${fmtMoney(o.payableAmount)}</dd>
            <dt>实付金额</dt><dd class="text-gold">${fmtMoney(o.paidAmount)}</dd>
            <dt>支付时间</dt><dd>${o.paidAt}</dd>
          </dl>
          <div class="notice notice-jade">${icon('shield')}<div><strong>数据来自 edu-data 实时查询</strong><p>客服系统不保存完整订单明细，只记录订单号与必要的引用。</p></div></div>
        </div>`,
        footer: `<button class="btn btn-quiet" data-close>关闭</button><button class="btn btn-primary" id="modal-refund">申请退款</button>`,
        onMount(dialog, close) {
          dialog.querySelector('#modal-refund').addEventListener('click', () => { close(); sendUserText('我想申请退款。'); });
        }
      });
    },

    sessionDetail() {
      openModal({
        title: '课次明细',
        subtitle: '2026 春季直播 1 班 · 最近 4 次课',
        wide: true,
        body: `<div class="panel" style="border-radius:8px"><table class="table table-compact">
          <thead><tr><th>课次</th><th>主题</th><th>考勤</th><th>作业</th><th>回放</th></tr></thead>
          <tbody>
            <tr><td>第 16 次</td><td>解析几何综合训练</td><td>已出勤</td><td>已提交</td><td>已观看</td></tr>
            <tr><td>第 15 次</td><td>圆锥曲线定值问题</td><td>已出勤</td><td>已提交</td><td>已观看</td></tr>
            <tr><td>第 14 次</td><td>数列与不等式</td><td>缺勤</td><td>已提交</td><td>未观看</td></tr>
            <tr><td>第 13 次</td><td>函数与导数专题</td><td>已出勤</td><td>已批改</td><td>已观看</td></tr>
          </tbody>
        </table></div>`,
        footer: `<button class="btn btn-quiet" data-close>关闭</button>`
      });
    },

    handoff() {
      if (state.handoff) { toast('已经转接人工，客服正在跟进', { icon: 'info' }); return; }
      if (state.closed) { toast('会话已结束，请新建会话', { tone: 'rose', icon: 'info' }); return; }
      confirmDialog({
        title: '转接人工客服？',
        subtitle: '系统会先整理订单信息与对话摘要，并在 edu-data 侧创建售后工单；人工客服将在既有工单流程中跟进。',
        body: isNoOrderUser()
          ? `<div class="notice notice-gold">${icon('info')}<div><strong>当前没有可关联的订单明细</strong><p>edu-data 的工单是订单明细级对象，无订单时将返回官方人工联系方式并记录一条无工单的转人工记录。</p></div></div>`
          : `<div class="notice notice-jade">${icon('phone')}<div><strong>将创建售后工单</strong><p>工单类型：退款 / 售后 · 关联订单：ORD202601010001 · 预计 1 个工作日内首次响应。</p></div></div>`,
        confirmText: '转接人工',
        cancelText: '先不用',
        onConfirm() { doHandoff(); }
      });
    },

    endSession() {
      if (state.closed) { toast('会话已经结束', { icon: 'info' }); return; }
      openFeedback();
    },

    openRefundKb() {
      openKbModal();
    }
  };

  async function doHandoff() {
    if (state.handoff) return;
    if (live) {
      setBusy(true);
      setQuickReplies([]);
      pushMessage({ role: 'system', text: '正在整理对话摘要并创建工单' });
      try {
        const result = await CSApi.student.handoff(CSApi.studentSession().sessionId, '用户主动要求人工');
        state.handoff = { ticketNo: result.ticketNo || null, noTicket: result.status === 'no_ticket', status: result.status };
        if (state.task) {
          state.task.status = 'handoff';
          state.task.statusLabel = '已转人工';
          state.task.tone = 'sky';
          state.task.note = result.status === 'no_ticket' ? '无订单，已返回人工联系方式' : '工单将由客服跟进';
        }
        const text = result.status === 'created'
          ? `已为你创建售后工单 **${result.ticketNo}**，客服会结合订单信息和本次对话摘要跟进。`
          : result.status === 'no_ticket'
            ? `已记录转人工请求。当前没有可关联的订单，请联系人工客服：${result.contact || '平台客服'}。`
            : `转人工请求已记录，但工单创建遇到问题。请联系人工客服：${result.contact || '平台客服'}。`;
        streamAssistant({
          text, refs: [], quick: [{ label: '结束会话', action: 'endSession' }],
        }, () => setBusy(false));
      } catch (err) {
        setBusy(false);
        CSApi.toastError(err);
      }
      return;
    }
    setBusy(true);
    setQuickReplies([]);
    pushMessage({ role: 'system', text: '正在整理对话摘要并创建工单' });
    setTimeout(() => {
      const pendingCard = state.messages.find(m => m.card && m.card.type === 'refundConfirm');
      if (pendingCard) {
        pendingCard.card = null;
        pendingCard.text = '退款申请摘要已暂存，尚未提交。';
        const pendingNode = els.messages.querySelector(`[data-mid="${pendingCard.id}"]`);
        if (pendingNode) pendingNode.outerHTML = messageHtml(pendingCard);
      }
      state.handoff = { ticketNo: isNoOrderUser() ? null : 'TK202612060088', noTicket: isNoOrderUser() };
      if (state.task) {
        state.task.status = 'handoff';
        state.task.statusLabel = '已转人工';
        state.task.tone = 'sky';
        state.task.note = isNoOrderUser() ? '无订单，已返回人工联系方式' : '工单将由客服跟进';
      }
      const text = isNoOrderUser()
        ? '已记录你的转人工请求。当前没有可关联的订单，系统无法创建工单，请通过官方人工渠道联系客服。'
        : '已为你创建售后工单，客服会结合订单信息和本次对话摘要跟进。你可以继续留在当前会话提问。';
      const msg = {
        id: C.uid('m'),
        role: 'assistant',
        time: nextTime(),
        text,
        refs: [],
        card: { type: 'ticket', noOrder: isNoOrderUser() }
      };
      state.messages.push(msg);
      els.messages.insertAdjacentHTML('beforeend', messageHtml(msg));
      state.sessions[0].preview = isNoOrderUser() ? '已转人工 · 无工单' : '已转人工 · 工单 TK202612060088';
      state.sessions[0].title = '退款与人工跟进';
      setQuickReplies([
        { label: '查看工单状态', action: 'ticketStatus', icon: 'clock' },
        { label: '结束会话', action: 'endSession' }
      ]);
      renderSide();
      setBusy(false);
      scrollBottom();
      announce(text);
      toast(isNoOrderUser() ? '已记录转人工请求（无工单）' : '工单已创建 · TK202612060088', { tone: isNoOrderUser() ? 'gold' : 'jade', icon: 'phone' });
    }, 1000);
  }

  /* ---------------------------------------------------------------------
     满意度
     --------------------------------------------------------------------- */
  function openFeedback() {
    let rating = 0;
    const captions = ['', '很不满意', '不太满意', '一般', '比较满意', '非常满意'];
    const close = openModal({
      title: '这次服务怎么样？',
      subtitle: '你的评价会用于改进智能客服的回答质量，不会影响本次退款或工单处理。',
      narrow: true,
      body: `<div class="stack-16">
        <div>
          <div class="rating" id="rating">${[1, 2, 3, 4, 5].map(i => `<button type="button" data-star="${i}" aria-label="${i} 分">${icon('star')}</button>`).join('')}</div>
          <div class="rating-caption"><span>很不满意</span><span id="rating-label">点击星星评分</span><span>非常满意</span></div>
        </div>
        <div class="field">
          <label class="field-label" for="feedback-comment">补充说明（可选）</label>
          <textarea class="textarea" id="feedback-comment" maxlength="300" placeholder="哪些地方有帮助？哪些地方还可以更好？"></textarea>
        </div>
        <div class="login-error" id="feedback-error" hidden>${icon('alert', 'i-sm')}<span>请先选择 1–5 分</span></div>
      </div>`,
      footer: `<button class="btn btn-quiet" data-close>稍后再说</button><button class="btn btn-primary" id="submit-feedback">提交评价</button>`,
      onMount(dialog) {
        const stars = Array.from(dialog.querySelectorAll('[data-star]'));
        const label = dialog.querySelector('#rating-label');
        stars.forEach(btn => btn.addEventListener('click', () => {
          rating = Number(btn.dataset.star);
          stars.forEach(b => b.classList.toggle('is-on', Number(b.dataset.star) <= rating));
          label.textContent = captions[rating];
          dialog.querySelector('#feedback-error').hidden = true;
        }));
        dialog.querySelector('#submit-feedback').addEventListener('click', () => {
          if (!rating) { dialog.querySelector('#feedback-error').hidden = false; return; }
          state.feedbackRating = rating;
          close();
          finishSession(rating);
        });
      }
    });
  }

  async function finishSession(score) {
    if (live) {
      try {
        const sid = CSApi.studentSession().sessionId;
        await CSApi.student.feedback(sid, score, '');
        await CSApi.student.close(sid);
      } catch (err) { CSApi.toastError(err); }
    }
    state.closed = true;
    if (state.task && state.task.status === 'confirming') {
      // 未提交的确认状态在会话结束时清理，不产生业务写入
      const target = state.messages.find(m => m.card && m.card.type === 'refundConfirm');
      if (target) {
        target.card = null;
        const node = els.messages.querySelector(`[data-mid="${target.id}"]`);
        if (node) node.outerHTML = messageHtml(target);
      }
      state.task = makeRefundTask('cancelled');
    }
    state.messages.push({
      id: C.uid('m'), role: 'system', time: nextTime(), text: '会话已结束'
    });
    state.messages.push({
      id: C.uid('m'), role: 'assistant', time: nextTime(),
      text: '感谢你的反馈。会话已经结束；如果之后还有问题，可以随时新建会话。',
      card: { type: 'feedback', score },
      refs: []
    });
    render();
    setQuickReplies([]);
    state.sessions[0].status = 'closed';
    state.sessions[0].preview = '会话已结束 · 已提交评价';
    toast(`已记录 ${score} 分评价`, { tone: 'jade' });
  }

  /* ---------------------------------------------------------------------
     引用弹窗
     --------------------------------------------------------------------- */
  function openKbModal() {
    openModal({
      title: '退款申请的受理范围与到账时效',
      subtitle: '知识库 · 退款与售后 · 当前版本 v3 · 2026-12-06 发布',
      wide: true,
      body: `<div class="md-content">${C.renderMarkdown(M.kbContent)}</div>
        <div class="notice notice-gold" style="margin-top:16px">${icon('info')}<div><strong>内容为原型示例</strong><p>正式政策条款由运营在后台维护并审批发布。</p></div></div>`,
      footer: `<button class="btn btn-quiet" data-close>关闭</button>`
    });
  }

  function openFaqModal(id) {
    const faq = M.faqs.find(f => f.id === Number(id)) || M.faqs[1];
    openModal({
      title: faq.question,
      subtitle: `FAQ #${faq.id} · ${faq.category} · 命中 ${faq.hits} 次 · 已发布`,
      body: `<div class="md-content"><p>${escapeHtml(faq.answer)}</p></div>
        ${faq.variants?.length ? `<div style="margin-top:16px"><div class="field-label">相似问法</div><div class="row wrap" style="gap:6px;margin-top:6px">${faq.variants.map(v => `<span class="tag">${escapeHtml(v)}</span>`).join('')}</div></div>` : ''}`,
      footer: `<button class="btn btn-quiet" data-close>关闭</button>`
    });
  }

  function openRef(type, id) {
    if (live) {
      const ref = state.messages.flatMap(m => m.refs || []).find(r => r.type === type && (!id || String(r.id) === String(id)));
      openModal({
        title: ref ? ref.title : '引用来源',
        subtitle: `来源类型：${type} · 来源 ID：${id || '—'}`,
        body: `<div class="notice notice-jade">${icon('check-circle')}<div><strong>来源由后端返回</strong><p>本条回复引用了该来源；详细正文请在运营后台的知识库 / FAQ 页面查看。</p></div></div>`,
        footer: `<button class="btn btn-quiet" data-close>关闭</button>`
      });
      return;
    }
    if (type === 'kb') openKbModal();
    else if (type === 'faq') openFaqModal(id || 802);
    else if (type === 'business') actions.orderDetail();
  }

  /* ---------------------------------------------------------------------
     身份切换 / 新建会话 / 业务对象
     --------------------------------------------------------------------- */
  function openUserSwitch() {
    if (live) {
      toast('联调模式请通过登录页切换学员账号', { icon: 'info' });
      return;
    }
    let selected = state.user.id;
    let accessCode = 'DEMO-2026';
    const close = openModal({
      title: '切换演示身份',
      subtitle: '演示模式只允许白名单账号。生产模式由受信网关注入已签名身份，不信任请求体中的用户 ID。',
      body: `<div class="stack-16">
        <div class="field">
          <label class="field-label" for="access-code">演示访问码</label>
          <input class="input" id="access-code" value="${accessCode}" autocomplete="off">
          <span class="field-help">演示访问码：DEMO-2026，请求头 X-Demo-Access-Code 校验。</span>
        </div>
        <div>
          <div class="field-label" style="margin-bottom:6px">白名单学员</div>
          <div class="login-users" id="user-options">
            ${M.whitelist.map(u => `<button class="login-user ${u.id === selected ? 'is-selected' : ''}" data-user-id="${u.id}">
              <span class="avatar avatar-sm">${u.avatar}</span>
              <span class="login-user-info"><strong>${u.name} <span class="tag" style="margin-left:4px">${u.tag}</span></strong><span>${u.grade} · ${u.note}</span></span>
              <span class="check-mark">${icon('check', 'i-sm')}</span>
            </button>`).join('')}
          </div>
        </div>
        <div class="login-error" id="user-error" hidden>${icon('alert', 'i-sm')}<span>访问码不正确，或所选账号不在白名单内</span></div>
      </div>`,
      footer: `<button class="btn btn-quiet" data-close>取消</button><button class="btn btn-primary" id="enter-demo">以演示身份进入</button>`,
      onMount(dialog) {
        const input = dialog.querySelector('#access-code');
        dialog.querySelectorAll('[data-user-id]').forEach(btn => {
          btn.addEventListener('click', () => {
            selected = Number(btn.dataset.userId);
            dialog.querySelectorAll('[data-user-id]').forEach(b => b.classList.toggle('is-selected', b === btn));
          });
        });
        dialog.querySelector('#enter-demo').addEventListener('click', () => {
          if (input.value.trim() !== 'DEMO-2026') {
            dialog.querySelector('#user-error').hidden = false;
            input.focus();
            return;
          }
          const u = M.whitelist.find(x => x.id === selected);
          if (!u) { dialog.querySelector('#user-error').hidden = false; return; }
          store('cs.demoUserId', u.id);
          state.user = {
            id: u.id, name: u.name, studentId: 21000 + u.id, grade: u.grade.split(' · ')[0],
            city: '杭州', phone: '138****6621', avatar: u.avatar
          };
          close();
          resetToWelcome(true);
          toast(`已切换为 ${u.name}（${u.tag}）`);
        });
      }
    });
  }

  async function resetToWelcome(keepToasts = false) {
    if (live) {
      try {
        const user = CSApi.studentUser();
        const session = await CSApi.student.createSession({ userId: user.id, channel: 'web_demo' });
        CSApi.setStudentSession(session, user);
        location.href = 'student.html';
      } catch (err) { CSApi.toastError(err); }
      return;
    }
    state.messages = [];
    state.task = null;
    state.handoff = null;
    state.closed = false;
    state.quickReplies = [];
    state.busy = false;
    const active = state.sessions.find(s => s.id === state.activeSessionId);
    if (active) {
      active.title = '新会话';
      active.preview = '等待你的第一个问题';
      active.status = 'active';
      active.time = '刚刚';
    }
    render();
    els.chatScroll.scrollTop = 0;
    if (!keepToasts) toast('已创建新会话');
    els.input.focus();
  }

  function openObjectPicker() {
    openModal({
      title: '发送业务对象卡片',
      subtitle: '业务对象消息会先校验存在性与归属，再自动填充当前任务的同类槽位。',
      body: `<div class="object-picker">
        <button class="object-option" data-object="series">
          <span class="object-option-mark">${icon('graduation')}</span>
          <span class="grow"><strong>课程卡片 · 高考数学冲刺班</strong><span>series 9001 · 公开课程对象</span></span>
          ${icon('chevron-right', 'i-sm')}
        </button>
        <button class="object-option" data-object="cohort">
          <span class="object-option-mark">${icon('calendar')}</span>
          <span class="grow"><strong>班次卡片 · 2026 春季直播 1 班</strong><span>cohort 30001 · 公开班次对象</span></span>
          ${icon('chevron-right', 'i-sm')}
        </button>
        <button class="object-option" data-object="order">
          <span class="object-option-mark">${icon('card')}</span>
          <span class="grow"><strong>订单卡片 · ORD202601010001</strong><span>order 70001 · 必须属于当前用户</span></span>
          ${icon('chevron-right', 'i-sm')}
        </button>
      </div>
      <div class="notice notice-gold" style="margin-top:14px">${icon('shield')}<div><strong>归属校验</strong><p>订单、退款、工单对象不属于当前用户时，统一按「未找到」处理，不泄露对象是否存在。</p></div></div>`,
      footer: `<button class="btn btn-quiet" data-close>取消</button>`,
      onMount(dialog, close) {
        dialog.querySelectorAll('[data-object]').forEach(btn => {
          btn.addEventListener('click', () => {
            close();
            sendObjectCard(btn.dataset.object);
          });
        });
      }
    });
  }

  function sendObjectCard(type) {
    if (live) {
      const ids = { series: 9001, cohort: 30001, order: 70001 };
      const labels = {
        series: { label: '课程卡片 · 高考数学冲刺班', meta: 'series 9001 · 在售' },
        cohort: { label: '班次卡片 · 2026 春季直播 1 班', meta: 'cohort 30001 · 在售' },
        order: { label: '订单卡片 · ORD202601010001', meta: 'order 70001 · 已支付' },
      };
      const info = labels[type];
      sendLiveObject(type, { objectType: type, objectId: ids[type], displayText: info.label }, info.label, info.meta);
      return;
    }
    const map = {
      series: { label: '课程卡片 · 高考数学冲刺班', meta: 'series 9001 · 在售', ack: '已收到课程卡片。要看看这个课程的在售班次吗？' },
      cohort: { label: '班次卡片 · 2026 春季直播 1 班', meta: 'cohort 30001 · 在售 · 剩 22 名额', ack: '已收到班次卡片。这个班次的报名与课表我可以继续帮你查。' },
      order: { label: '订单卡片 · ORD202601010001', meta: 'order 70001 · 已支付 · ¥3,999.00', ack: '已收到订单卡片。订单信息已填入当前事项，不需要再次输入订单号。' }
    };
    const info = map[type];
    pushMessage({ role: 'user', object: { label: info.label, meta: info.meta } });
    setBusy(true);
    setQuickReplies([]);
    setTimeout(() => {
      streamAssistant({
        text: type === 'order' && state.task?.type === 'refund'
          ? '已收到订单卡片，**订单 ORD202601010001 已自动填入当前退款任务**。请继续确认退款类型、原因与金额即可。'
          : info.ack,
        refs: type === 'order' ? [{ type: 'business', id: '70001', title: '订单 ORD202601010001' }] : [],
        quick: type === 'order' ? [
          { label: '查看退款确认信息', action: 'startRefund' },
          { label: '查看订单详情', action: 'orderDetail' }
        ] : [
          { label: '查我的订单', action: 'send', send: '帮我查一下订单 ORD202601010001' },
          { label: '退款 / 售后', action: 'startRefund' }
        ]
      }, () => setBusy(false));
    }, 360);
  }

  /* ---------------------------------------------------------------------
     初始化与事件
     --------------------------------------------------------------------- */
  function seed(mode) {
    const savedId = read('cs.demoUserId', 1001);
    const whitelisted = M.whitelist.find(u => u.id === Number(savedId));
    if (whitelisted) {
      state.user = {
        id: whitelisted.id, name: whitelisted.name, studentId: 21000 + whitelisted.id,
        grade: whitelisted.grade.split(' · ')[0], city: '杭州', phone: '138****6621', avatar: whitelisted.avatar
      };
    }
    if (Number(state.user.id) !== 1001 && mode !== 'welcome') {
      mode = 'welcome';
    }

    state.messages = [];
    state.handoff = null;
    state.closed = false;
    state.busy = false;
    state.quickReplies = [];
    state.task = null;

    if (mode === 'welcome') {
      render();
      return;
    }

    const greeting = {
      role: 'assistant',
      text: `你好，${state.user.name}。我是问津，教育平台的智能助手。\n\n课程、订单、学习进度和售后问题，都可以直接问我。涉及退款或工单这类写操作，我会先展示摘要，等你确认后再提交。`,
      refs: []
    };
    state.messages.push({ id: C.uid('m'), time: '20:28', ...greeting });

    if (mode === 'course') {
      state.messages.push({ id: C.uid('m'), role: 'user', time: '20:31', text: '高考数学冲刺班还有名额吗？想看看春季的班。' });
      state.messages.push({
        id: C.uid('m'), role: 'assistant', time: '20:31',
        text: '春季有两期直播班在招生，内容一致，都是程屿老师主讲：1 班 2 月 28 日开班，2 班 3 月 14 日开班，价格均为 ¥3,999.00。1 班剩余 22 个名额，2 班剩余 48 个。',
        refs: [{ type: 'business', id: '9001', title: '课程 高考数学冲刺班' }],
        card: { type: 'course' }
      });
      state.quickReplies = [
        { label: '看 1 班的课表', action: 'pickCohort', cohortId: 30001 },
        { label: '看 2 班的课表', action: 'pickCohort', cohortId: 30002 },
        { label: '查我的订单', action: 'send', send: '帮我查一下订单 ORD202601010001' }
      ];
      render();
      return;
    }

    state.messages.push({ id: C.uid('m'), role: 'user', time: '20:33', text: '帮我查一下订单 ORD202601010001' });
    state.messages.push({
      id: C.uid('m'), role: 'assistant', time: '20:33',
      text: '查到了，这笔订单目前是**已支付**状态。报名的是「高考数学冲刺班 · 2026 春季直播 1 班」，实付 ¥3,999.00，支付时间是 2026-11-28 21:06。',
      refs: [{ type: 'business', id: '70001', title: '订单 ORD202601010001' }],
      card: { type: 'order' }
    });
    state.messages.push({ id: C.uid('m'), role: 'user', time: '20:42', text: '孩子春季时间冲突了，这门课想申请退款。' });

    if (mode === 'handoff') {
      state.messages.push({
        id: C.uid('m'), role: 'assistant', time: '20:43',
        text: '可以。我先核对了订单与可退金额：订单 ORD202601010001 已支付 ¥3,999.00，当前可退全额。退款申请摘要已暂存，尚未提交。',
        refs: [
          { type: 'business', id: '70001', title: '订单 ORD202601010001' },
          { type: 'kb', id: '301', title: '退款申请的受理范围与到账时效' }
        ]
      });
      state.task = makeRefundTask('confirming');
      state.messages.push({ id: C.uid('m'), role: 'user', time: '20:44', text: '帮我转人工确认一下审批进度。' });
      state.handoff = { ticketNo: 'TK202612060088', noTicket: false };
      state.task = makeRefundTask('handoff');
      state.messages.push({
        id: C.uid('m'), role: 'assistant', time: '20:45',
        text: '已经为你创建售后工单，客服会结合订单信息和本次对话摘要跟进。退款申请尚未提交，客服会先和你确认是否继续办理。',
        refs: [{ type: 'business', id: '70001', title: '订单 ORD202601010001' }],
        card: { type: 'ticket' }
      });
      state.quickReplies = [
        { label: '查看工单状态', action: 'ticketStatus', icon: 'clock' },
        { label: '结束会话', action: 'endSession' }
      ];
      render();
      return;
    }

    if (mode === 'feedback') {
      state.messages.push({
        id: C.uid('m'), role: 'assistant', time: '20:43',
        text: '可以。我先核对了订单与可退金额：订单 ORD202601010001 已支付 ¥3,999.00，当前可退全额。退款申请摘要如下，确认后提交。',
        refs: [
          { type: 'business', id: '70001', title: '订单 ORD202601010001' },
          { type: 'kb', id: '301', title: '退款申请的受理范围与到账时效' }
        ],
        card: { type: 'refundConfirm' }
      });
      state.task = makeRefundTask('confirming');
      render();
      setTimeout(() => openFeedback(), 420);
      return;
    }

    // 默认：退款确认
    state.task = makeRefundTask('confirming');
    state.messages.push({
      id: C.uid('m'), role: 'assistant', time: '20:43',
      text: '可以。我先核对了订单与可退金额：**订单 ORD202601010001 已支付 ¥3,999.00**，当前没有处理中的退款申请，可退全额。\n\n请确认下面的申请信息，确认后我再提交。',
      refs: [
        { type: 'business', id: '70001', title: '订单 ORD202601010001' },
        { type: 'kb', id: '301', title: '退款申请的受理范围与到账时效' },
        { type: 'faq', id: '802', title: '退款多久能到账？' }
      ],
      card: { type: 'refundConfirm' }
    });
    state.quickReplies = [
      { label: '确认提交退款申请', action: 'confirmRefund' },
      { label: '修改退款信息', action: 'editRefund' },
      { label: '取消本次申请', action: 'cancelRefund' }
    ];
    render();
  }

  function autoGrow() {
    const ta = els.input;
    ta.style.height = 'auto';
    ta.style.height = `${Math.min(ta.scrollHeight, 160)}px`;
  }

  function handleQuickReply(index) {
    const qr = state.quickReplies[index];
    if (!qr) return;
    if (qr.send) { sendUserText(qr.send); return; }
    if (qr.action && qr.action !== 'send' && actions[qr.action]) {
      actions[qr.action](qr);
      return;
    }
    sendUserText(qr.label);
  }

  function openSessionSummary(s) {
    openModal({
      title: '历史会话摘要',
      subtitle: `${s.no} · ${s.time} · ${s.status === 'expired' ? '已过期，仅可查看' : '已结束'}`,
      body: `<div class="notice notice-gold">${icon('info')}<div><strong>演示原型只加载当前会话的完整记录</strong><p>历史会话在服务端按会话分页查询；过期会话只读，不能继续发消息。你可以新建会话继续咨询。</p></div></div>
        <div class="panel" style="border-radius:8px;margin-top:14px;padding:14px"><div class="tiny text-3">最后一条消息</div><p style="margin-top:6px;font-size:13px;color:var(--text-2)">${escapeHtml(s.preview)}</p></div>`,
      footer: `<button class="btn btn-quiet" data-close>关闭</button><button class="btn btn-primary" id="resume-new">新建会话</button>`,
      onMount(dialog, close) {
        dialog.querySelector('#resume-new').addEventListener('click', () => { close(); resetToWelcome(); });
      }
    });
  }

  function bindEvents() {
    // 发送
    els.send.addEventListener('click', () => sendUserText(els.input.value));
    els.input.addEventListener('keydown', (e) => {
      if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) {
        e.preventDefault();
        sendUserText(els.input.value);
      }
    });
    els.input.addEventListener('input', autoGrow);

    // 快捷回复
    els.quick.addEventListener('click', (e) => {
      const btn = e.target.closest('[data-qr]');
      if (btn) handleQuickReply(Number(btn.dataset.qr));
    });

    // 欢迎入口与消息内动作
    els.chat.addEventListener('click', (e) => {
      const prompt = e.target.closest('[data-prompt]');
      if (prompt) { sendUserText(prompt.dataset.prompt); return; }
      const actionEl = e.target.closest('[data-action]');
      if (actionEl) {
        const fn = actions[actionEl.dataset.action];
        if (fn) fn(actionEl);
        return;
      }
      const refEl = e.target.closest('[data-ref-type]');
      if (refEl) { openRef(refEl.dataset.refType, refEl.dataset.refId); return; }
    });

    // 左侧会话列表
    els.sessionList.addEventListener('click', (e) => {
      const btn = e.target.closest('[data-session-id]');
      if (!btn) return;
      const id = Number(btn.dataset.sessionId);
      if (id === state.activeSessionId) return;
      const s = state.sessions.find(x => x.id === id);
      if (s) openSessionSummary(s);
    });

    // 右侧档案
    $('.s-side').addEventListener('click', (e) => {
      if (e.target.closest('[data-side-order]')) {
        e.preventDefault();
        if (isNoOrderUser()) toast('当前演示身份没有订单记录', { icon: 'info' });
        else actions.orderDetail();
        return;
      }
      if (e.target.closest('[data-side-cohort]')) {
        e.preventDefault();
        if (isNoOrderUser()) toast('当前演示身份没有在读班次', { icon: 'info' });
        else actions.sessionDetail();
        return;
      }
      if (e.target.closest('[data-ref-kb]')) { openKbModal(); return; }
      if (e.target.closest('[data-ref-faq]')) { openFaqModal(802); return; }
    });

    // 顶栏与侧栏
    $('#new-session').addEventListener('click', () => resetToWelcome());
    $('#handoff').addEventListener('click', actions.handoff);
    $('#handoff-2').addEventListener('click', actions.handoff);
    $('#end-session').addEventListener('click', actions.endSession);
    $('#switch-user').addEventListener('click', openUserSwitch);
    $('#attach').addEventListener('click', () => toast('本期演示不支持文件或图片消息', { icon: 'info' }));
    $('#biz-object').addEventListener('click', openObjectPicker);
  }

  // 初始化（联调模式优先使用真实会话；后端不可用时回退演示数据）
  if (window.CSApi) {
    const boot = await CSApi.bootStudent();
    if (boot) { live = true; applyLiveData(boot); }
  }
  bindEvents();
  if (!live) seed(state.mode);
  if (state.mode === 'welcome') {
    // 欢迎态滚动到顶部
    els.chatScroll.scrollTop = 0;
  } else {
    // 字体与卡片布局完成后再次校准到底部
    requestAnimationFrame(() => scrollBottom(true));
    setTimeout(() => scrollBottom(true), 220);
  }
})();
