/* =========================================================================
   问津 · 调试面板交互（演示）
   ========================================================================= */
(function () {
  'use strict';
  const C = window.CS;
  const M = window.MOCK;
  const { $, $$, icon, escapeHtml } = C;

  if (window.CSApi && !CSApi.isStudentLoggedIn()) {
    location.replace('student-login.html');
  }

  const META = {
    '100001': {
      intent: {
        code: 'refund_request', label: '退款申请', confidence: 0.94, route: 'task',
        model: 'claude-sonnet-5-5',
        candidates: [['refund_request', 0.94], ['policy_faq', 0.41], ['order_query', 0.12]]
      },
      task: {
        id: 600214, type: 'refund_request', status: 'confirming',
        slots: [
          ['orderNo', 'ORD202601010001'],
          ['orderItemId', '71001'],
          ['refundType', 'schedule_conflict'],
          ['refundReason', '春季课程与校内安排冲突'],
          ['applyAmount', '3999.00']
        ],
        missing: []
      },
      stack: [{ id: 600202, type: 'order_query', status: 'completed' }],
      refs: M.trace.references,
      error: null,
      lastMessageId: '500130'
    },
    '100005': {
      intent: {
        code: 'refund_request', label: '退款申请', confidence: 0.81, route: 'task',
        model: 'claude-haiku-5-5',
        candidates: [['refund_request', 0.81], ['policy_faq', 0.29], ['order_query', 0.18]]
      },
      task: {
        id: 600188, type: 'refund_request', status: 'collecting',
        slots: [['orderNo', 'ORD202511200033']],
        missing: ['orderItemId', 'refundType', 'refundReason', 'applyAmount']
      },
      stack: [],
      refs: [],
      error: { code: 'CS_BUSINESS_API_TIMEOUT', message: '订单查询超时，请稍后重试', retryable: true },
      lastMessageId: '500222'
    }
  };

  const state = {
    sessions: M.debugSessions,
    activeId: M.debugSessions[0].id,
    events: [],
    filter: 'all',
    paused: false,
    pending: [],
    tab: 'state',
    mode: 'stream',
    activeMessage: null,
    runId: 0,
    seq: 49
  };

  const els = {
    sessionCard: $('#current-session-card'),
    sessionOptions: $('#debug-session-options'),
    messages: $('#debug-messages'),
    messageCount: $('#message-count'),
    filters: $('#event-filters'),
    eventScroll: $('#event-scroll'),
    liveDot: $('#live-dot'),
    pauseBtn: $('#pause-btn'),
    clearBtn: $('#clear-btn'),
    streamIds: $('#stream-ids'),
    tabBody: $('#debug-tab-body'),
    refCount: $('#ref-count'),
    testInput: $('#test-input'),
    testSend: $('#test-send'),
    replayBtn: $('#replay-btn'),
    clientMsgId: $('#client-msg-id'),
    modeSeg: $('#mode-seg')
  };

  function current() { return state.sessions.find(s => s.id === state.activeId); }
  function meta() { return META[state.activeId] || META['100001']; }
  function currentMessage() {
    const s = current();
    return s.messages.find(m => m.messageId === state.activeMessage) || s.messages[s.messages.length - 1];
  }
  function stamp() {
    const d = new Date();
    return `${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}:${String(d.getSeconds()).padStart(2, '0')}.${String(d.getMilliseconds()).padStart(3, '0')}`;
  }
  function nextClientId() {
    state.seq += 1;
    return `c-20261206-00${state.seq}`;
  }

  /* ---------------- 左栏 ---------------- */
  function renderLeft() {
    const s = current();
    els.sessionCard.innerHTML = `<div class="row-between">
        <strong>${s.no}</strong>
        ${C.statusBadge(s.status === 'active' ? 'active' : 'failed')}
      </div>
      <p>用户 ${s.user} · userId ${s.id}<br>sessionToken 绑定用户 · 不允许跨会话读取</p>`;
    els.sessionOptions.innerHTML = state.sessions.map(sess => `
      <button class="debug-session-option ${sess.id === state.activeId ? 'is-active' : ''}" data-dsession="${sess.id}">
        <span class="status-dot" style="background:${sess.status === 'active' ? 'var(--jade)' : 'var(--rose)'}"></span>
        <span class="name">${escapeHtml(sess.title)}</span>
        <span class="no">${sess.no.slice(-4)}</span>
      </button>`).join('');

    els.messages.innerHTML = s.messages.map(m => {
      const active = m.messageId === state.activeMessage || (!state.activeMessage && m === s.messages[s.messages.length - 1]);
      return `<button class="debug-msg ${active ? 'is-active' : ''}" data-message-id="${m.messageId}">
        <span class="debug-msg-top">
          <span class="role">${m.role === 'user' ? 'user' : 'assistant'}</span>
          <span>${m.time}</span>
          <span class="mid">#${m.messageId}</span>
        </span>
        <span class="debug-msg-text">${escapeHtml(m.text)}</span>
      </button>`;
    }).join('');
    els.messageCount.textContent = `${s.messages.length} 条`;
    els.streamIds.textContent = `message #${meta().lastMessageId} · trace ${M.trace.traceId}`;
    els.clientMsgId.textContent = nextClientIdPreview();
  }
  function nextClientIdPreview() { return `c-20261206-00${state.seq + 1}`; }

  /* ---------------- 事件流 ---------------- */
  function filteredEvents() {
    if (state.filter === 'all') return state.events;
    return state.events.filter(e => e.type === state.filter);
  }

  function renderFilters() {
    const types = ['all', 'meta', 'state', 'reference', 'delta', 'action', 'done', 'error', 'ping'];
    els.filters.innerHTML = types.map(type => {
      const n = type === 'all' ? state.events.length : state.events.filter(e => e.type === type).length;
      const label = type === 'all' ? 'all' : type;
      return `<button class="filter-chip ${state.filter === type ? 'is-active' : ''}" data-filter="${type}">
        ${label}<span class="n">${n}</span>
      </button>`;
    }).join('');
  }

  function renderEvents(autoScroll = false) {
    renderFilters();
    const list = filteredEvents();
    if (!list.length) {
      els.eventScroll.innerHTML = `<div class="event-empty">
        ${state.events.length ? '当前筛选下没有事件。' : '事件流已清空。点击左侧「发送」生成一轮新事件。'}
      </div>`;
      return;
    }
    els.eventScroll.innerHTML = list.map((e, i) => {
      const open = e._open ? 'is-open' : '';
      return `<div class="event-row e-${e.type} ${open}" data-event-idx="${state.events.indexOf(e)}">
        <span class="event-time">${e.t}</span>
        <span class="event-type">${e.type}</span>
        <div class="event-main">
          <div class="event-summary">${escapeHtml(e.summary)}</div>
        </div>
        <button class="event-toggle" data-toggle="${state.events.indexOf(e)}" aria-label="展开事件数据" aria-expanded="${Boolean(e._open)}">
          ${icon('chevron-down', 'i-sm')}
        </button>
        ${e._open ? `<div class="event-payload">${C.highlightJSON(e.payload || {})}</div>` : ''}
      </div>`;
    }).join('');
    if (autoScroll && !state.paused) {
      requestAnimationFrame(() => { els.eventScroll.scrollTop = els.eventScroll.scrollHeight; });
    }
  }

  function loadSession(id) {
    state.activeId = id;
    state.runId += 1;
    const s = current();
    state.events = s.events.map(e => ({ ...e, _open: false }));
    state.activeMessage = s.messages[s.messages.length - 1]?.messageId || null;
    state.filter = 'all';
    state.paused = false;
    state.pending = [];
    state.seq = 49;
    els.liveDot.classList.remove('is-paused');
    els.pauseBtn.innerHTML = icon('pause');
    renderLeft();
    renderEvents();
    renderTab();
    C.toast(`已附着会话 ${s.no}`, { icon: 'link' });
  }

  /* ---------------- 右栏 ---------------- */
  function renderTab() {
    $$('.debug-tab').forEach(btn => {
      const on = btn.dataset.dtab === state.tab;
      btn.classList.toggle('is-active', on);
      btn.setAttribute('aria-selected', String(on));
    });
    const m = meta();
    els.refCount.textContent = String(m.refs.length);
    if (state.tab === 'state') renderState(m);
    else if (state.tab === 'refs') renderRefs(m);
    else renderRaw();
  }

  function renderState(m) {
    const s = current();
    const curMsg = currentMessage();
    const filledSlots = m.task.slots;
    const errorBanner = m.error
      ? `<div class="debug-error-banner" style="margin-bottom:14px">${icon('alert')}<div><strong>${m.error.code}</strong><br>${escapeHtml(m.error.message)} · retryable=${m.error.retryable}</div></div>`
      : '';
    els.tabBody.innerHTML = `${errorBanner}
      <div class="debug-section">
        <div class="debug-section-title"><span>最近意图</span><span>cs_intent_log</span></div>
        <div class="debug-card">
          <div class="intent-main"><strong>${m.intent.code}</strong><span class="intent-conf">${m.intent.confidence.toFixed(2)}</span></div>
          <div class="conf-track"><span class="conf-fill" style="width:${m.intent.confidence * 100}%"></span></div>
          <div class="intent-meta"><span>route: ${m.intent.route}</span><span>${m.intent.model}</span></div>
          <div class="intent-meta" style="margin-top:6px"><span>候选：${m.intent.candidates.map(c => `${c[0]} ${c[1].toFixed(2)}`).join(' · ')}</span></div>
        </div>
      </div>

      <div class="debug-section">
        <div class="debug-section-title"><span>当前任务</span><span>cs_task_instance #${m.task.id}</span></div>
        <div class="debug-card">
          <div class="row-between" style="margin-bottom:8px">
            <span class="mono" style="font-size:11px;color:var(--text)">${m.task.type}</span>
            ${C.statusBadge(m.task.status)}
          </div>
          <table class="slot-table"><tbody>
            ${filledSlots.map(([k, v]) => `<tr><td class="k">${k}</td><td class="v">${escapeHtml(v)}<span class="ok">已填</span></td></tr>`).join('')}
            ${m.task.missing.map(k => `<tr><td class="k">${k}</td><td class="v is-missing">缺失 · 待追问</td></tr>`).join('')}
          </tbody></table>
        </div>
      </div>

      <div class="debug-section">
        <div class="debug-section-title"><span>任务栈</span><span>LIFO · max 3</span></div>
        <div class="debug-card">
          ${m.stack.length ? `<div class="stack-list">${m.stack.map((t, i) => `<div class="stack-item">
            <span class="pos">0${i + 1}</span><span class="label">${t.type}</span>${C.statusBadge(t.status)}
          </div>`).join('')}</div>` : `<div class="tiny text-3">任务栈为空</div>`}
        </div>
      </div>

      <div class="debug-section">
        <div class="debug-section-title"><span>会话与消息</span><span>脱敏</span></div>
        <div class="debug-card">
          <dl class="debug-kv">
            <dt>sessionNo</dt><dd>${s.no}</dd>
            <dt>userId</dt><dd>${s.id} · ${s.user}</dd>
            <dt>messageId</dt><dd>#${curMsg?.messageId || '—'}</dd>
            <dt>traceId</dt><dd><button class="btn-link" data-copy-text="${M.trace.traceId}">${M.trace.traceId}</button></dd>
            <dt>taskId</dt><dd>#${m.task.id}</dd>
          </dl>
        </div>
      </div>

      <div class="debug-note">学员页不展示意图、置信度、槽位、任务栈与 traceId；这些只出现在调试面板。调试面板只能读取当前登录用户自己的会话。</div>`;
  }

  function renderRefs(m) {
    els.tabBody.innerHTML = `<div class="debug-section">
      <div class="debug-section-title"><span>最近回复引用</span><span>${m.refs.length} 条</span></div>
      <div class="debug-card">
        ${m.refs.length ? m.refs.map(r => `<div class="debug-ref">
          <span class="debug-ref-icon">${icon(r.type === 'faq' ? 'message' : r.type === 'kb' ? 'book' : 'card', 'i-sm')}</span>
          <div class="debug-ref-main">
            <div class="debug-ref-title">${escapeHtml(r.title)}</div>
            <div class="debug-ref-meta">${r.type} · ${r.id} · sourceType=${r.type}</div>
          </div>
          <span class="debug-ref-score">${r.score}</span>
        </div>`).join('') : `<div class="tiny text-3">本轮没有命中引用。</div>`}
      </div>
    </div>
    <div class="debug-section">
      <div class="debug-section-title"><span>检索策略</span><span>retrieval</span></div>
      <div class="debug-card">
        <dl class="debug-kv">
          <dt>业务数据</dt><dd>实时查询，不缓存</dd>
          <dt>FAQ</dt><dd>关键词 + 向量混合召回 · Top 3</dd>
          <dt>知识库</dt><dd>Top 5 片段 · 可选 rerank</dd>
          <dt>优先级</dt><dd>业务数据 &gt; FAQ &gt; 知识库 &gt; 通用知识</dd>
        </dl>
      </div>
    </div>`;
  }

  function renderRaw() {
    const s = current();
    const m = meta();
    els.tabBody.innerHTML = `
      ${m.error ? `<div class="debug-error-banner" style="margin-bottom:12px">${icon('alert')}<div><strong>${m.error.code}</strong><br>本轮以 error 事件结束，未生成完整回复。</div></div>` : ''}
      <div class="raw-block">
        <div class="raw-head"><span>REQUEST · POST /messages</span><button class="btn-link" data-copy-json="request">复制</button></div>
        <div class="debug-code">${C.highlightJSON(s.raw.request)}</div>
      </div>
      <div class="raw-block">
        <div class="raw-head"><span>RESPONSE · 脱敏</span><button class="btn-link" data-copy-json="response">复制</button></div>
        <div class="debug-code">${C.highlightJSON(s.raw.response)}</div>
      </div>
      <div class="raw-block">
        <div class="raw-head"><span>EVENT PAYLOAD · 最近一条</span><button class="btn-link" data-copy-json="event">复制</button></div>
        <div class="debug-code">${C.highlightJSON(state.events[state.events.length - 1]?.payload || {})}</div>
      </div>
      <div class="debug-note">原始视图不包含 sessionToken、系统提示词、完整手机号 / 邮箱或其他用户数据。写操作只能由服务端在用户确认后执行，调试面板不提供绕过确认的开关。</div>`;
  }

  /* ---------------- 测试发送 ---------------- */
  function emitEvent(ev, runId) {
    if (runId !== state.runId) return;
    if (state.paused) {
      state.pending.push(ev);
      updatePauseUI();
      return;
    }
    state.events.push(ev);
    renderEvents(true);
  }

  function updatePauseUI() {
    els.liveDot.classList.toggle('is-paused', state.paused);
    els.pauseBtn.innerHTML = icon(state.paused ? 'play' : 'pause');
    els.pauseBtn.title = state.paused ? '继续事件流' : '暂停事件流';
    if (state.pending.length) {
      els.pauseBtn.title = `继续事件流（${state.pending.length} 条待显示）`;
    }
  }

  function testSend(replay = false) {
    const text = els.testInput.value.trim() || '帮我看看退款进度';
    if (state.paused) {
      C.toast('事件流已暂停，先继续再发送', { tone: 'rose', icon: 'info' });
      return;
    }
    const runId = ++state.runId;
    const messageId = String(500130 + state.seq * 2);
    const clientId = nextClientId();
    const traceId = `tr_demo_${Math.random().toString(16).slice(2, 10)}`;
    state.seq += 1;
    els.clientMsgId.textContent = nextClientIdPreview();

    // 左侧追加用户消息
    const s = current();
    s.messages.push({ role: 'user', text, time: stamp().slice(0, 8), messageId: String(Number(messageId) + 1) });
    state.activeMessage = String(Number(messageId) + 1);
    renderLeft();

    const metaEv = { t: stamp(), type: 'meta', summary: replay ? '重放请求 · 新 clientMessageId' : 'SSE 连接已建立', payload: { sessionId: Number(s.id), messageId: Number(messageId), traceId, clientMessageId: clientId } };
    const stateEv = { t: stamp(), type: 'state', summary: `任务 ${meta().task.type} · ${meta().task.status}`, payload: { taskId: meta().task.id, taskType: meta().task.type, status: meta().task.status, missingSlots: meta().task.missing } };

    const steps = state.mode === 'stream'
      ? [
          metaEv,
          stateEv,
          { t: stamp(), type: 'reference', summary: '命中 FAQ #802「退款多久能到账？」', payload: { sourceType: 'faq', sourceId: 802, score: 0.9 } },
          { t: stamp(), type: 'delta', summary: `已收到：${text}`, payload: { text } },
          { t: stamp(), type: 'delta', summary: '我先核对订单与退款状态，请稍候。', payload: { text: '我先核对订单与退款状态，请稍候。' } },
          { t: stamp(), type: 'done', summary: 'finishReason=stop · 演示事件', payload: { finishReason: 'stop', usage: { inputTokens: 412, outputTokens: 86 } } }
        ]
      : [
          metaEv,
          stateEv,
          { t: stamp(), type: 'done', summary: '非流式响应 · HTTP 200 · 演示事件', payload: { finishReason: 'stop', mode: 'non-stream' } }
        ];

    els.streamIds.textContent = `message #${messageId} · trace ${traceId}`;
    C.toast(replay ? '已重放上一条，使用新的 clientMessageId' : '测试消息已发送', { icon: 'send' });

    steps.forEach((ev, i) => {
      setTimeout(() => emitEvent(ev, runId), 220 + i * 240);
    });
  }

  /* ---------------- 绑定 ---------------- */
  function bind() {
    els.sessionOptions.addEventListener('click', (e) => {
      const btn = e.target.closest('[data-dsession]');
      if (!btn) return;
      const id = btn.dataset.dsession;
      if (id === state.activeId) return;
      loadSession(id);
    });

    els.messages.addEventListener('click', (e) => {
      const btn = e.target.closest('[data-message-id]');
      if (!btn) return;
      state.activeMessage = btn.dataset.messageId;
      renderLeft();
      C.toast(`已定位消息 #${state.activeMessage}`, { icon: 'link' });
    });

    els.filters.addEventListener('click', (e) => {
      const btn = e.target.closest('[data-filter]');
      if (!btn) return;
      state.filter = btn.dataset.filter;
      renderEvents();
    });

    els.eventScroll.addEventListener('click', (e) => {
      const toggle = e.target.closest('[data-toggle]');
      if (!toggle) return;
      const idx = Number(toggle.dataset.toggle);
      if (state.events[idx]) {
        state.events[idx]._open = !state.events[idx]._open;
        renderEvents();
      }
    });

    els.pauseBtn.addEventListener('click', () => {
      state.paused = !state.paused;
      updatePauseUI();
      if (!state.paused && state.pending.length) {
        const n = state.pending.length;
        state.events.push(...state.pending);
        state.pending = [];
        renderEvents(true);
        updatePauseUI();
        C.toast(`已继续事件流，补显示 ${n} 条事件`);
      } else {
        C.toast(state.paused ? '事件流已暂停' : '事件流已继续', { icon: state.paused ? 'pause' : 'play' });
      }
    });

    els.clearBtn.addEventListener('click', () => {
      state.events = [];
      state.pending = [];
      renderEvents();
      C.toast('已清空事件流');
    });

    els.testSend.addEventListener('click', () => testSend(false));
    els.replayBtn.addEventListener('click', () => testSend(true));
    els.testInput.addEventListener('keydown', (e) => {
      if (e.key === 'Enter') { e.preventDefault(); testSend(false); }
    });

    els.modeSeg.addEventListener('click', (e) => {
      const btn = e.target.closest('[data-mode]');
      if (!btn) return;
      state.mode = btn.dataset.mode;
      $$('[data-mode]', els.modeSeg).forEach(b => b.classList.toggle('is-active', b === btn));
    });

    els.tabBody.addEventListener('click', (e) => {
      const copyText = e.target.closest('[data-copy-text]');
      if (copyText) { C.copyText(copyText.dataset.copyText); return; }
      const copyJson = e.target.closest('[data-copy-json]');
      if (copyJson) {
        const s = current();
        const which = copyJson.dataset.copyJson;
        const value = which === 'event'
          ? (state.events[state.events.length - 1]?.payload || {})
          : s.raw[which];
        C.copyText(JSON.stringify(value, null, 2));
      }
    });

    $$('.debug-tab').forEach(tab => {
      tab.addEventListener('click', () => {
        state.tab = tab.dataset.dtab;
        renderTab();
      });
    });
  }

  // 初始化
  bind();
  state.events = current().events.map(e => ({ ...e, _open: false }));
  state.activeMessage = current().messages[current().messages.length - 1].messageId;
  renderLeft();
  renderEvents();
  renderTab();
})();
