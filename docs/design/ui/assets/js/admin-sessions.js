/* 问津 · 会话与轨迹 */
(async function () {
  'use strict';
  const C = window.CS;
  const M = window.MOCK;
  if (window.CSApi) await CSApi.bootAdmin('sessions');
  const { $ } = C;

  let query = '';
  let status = 'all';
  let handoff = 'all';

  function filtered() {
    return M.adminSessions.filter(s => {
      if (status !== 'all' && s.status !== status) return false;
      if (handoff !== 'all' && s.handoff !== handoff) return false;
      if (query) {
        const hay = `${s.no} ${s.user} ${s.intent} ${s.task} ${s.traceId}`.toLowerCase();
        if (!hay.includes(query.toLowerCase())) return false;
      }
      return true;
    });
  }

  function renderSessions() {
    const list = filtered();
    $('#session-note').textContent = `${list.length} 条记录`;
    $('#session-body').innerHTML = list.map(s => `
      <tr class="is-clickable" data-session-id="${s.id}" tabindex="0">
        <td>
          <div class="cell-title">${s.no}</div>
          <div class="cell-sub"><span class="user-cell" style="display:inline-flex"><span class="avatar avatar-sm">${s.user.slice(0, 1)}</span>${s.user} · ${s.userId}</span></div>
        </td>
        <td><span class="tag">${s.channel}</span></td>
        <td><div class="intent-tag">${s.intent}</div><div class="cell-sub">${s.task}</div></td>
        <td>${C.statusBadge(s.status)}</td>
        <td>${s.handoff === 'none' ? '<span class="tiny text-4">—</span>' : C.statusBadge(s.handoff, s.handoff === 'created' ? '已创建' : '无工单')}</td>
        <td class="num">${s.duration}</td>
        <td><div class="tiny" style="color:var(--text-3)">${s.createdAt.slice(5, 16)}</div></td>
      </tr>`).join('');
    if (!list.length) {
      $('#session-body').innerHTML = `<tr><td colspan="7"><div class="empty"><div class="empty-mark">${C.icon('search')}</div><h4>没有匹配的会话</h4><p>尝试更换关键词、状态或转人工筛选。</p></div></td></tr>`;
    }
  }

  function renderHandoffs() {
    $('#handoff-body').innerHTML = M.handoffRecords.map(h => `
      <tr class="is-clickable" data-handoff-id="${h.id}" tabindex="0">
        <td class="num" style="color:var(--text-3)">${h.time.slice(5, 16)}</td>
        <td class="sess-id">${h.sessionNo}</td>
        <td>${h.user}</td>
        <td><div class="cell-title" style="font-weight:400;max-width:280px">${h.reason}</div><div class="cell-sub">${h.summary}</div></td>
        <td class="mono" style="font-size:10px">${h.ticketNo}</td>
        <td>${C.statusBadge(h.status)}</td>
      </tr>`).join('');
  }

  function makeTrace(session) {
    const failed = session.status === 'failed';
    let steps = M.trace.steps.map((s, i) => {
      if (failed && i === 4) {
        return { ...s, name: '业务 API', detail: 'GET /orders?orderNo=... · 超时（3000ms）', ms: 3001, status: 'error', tone: 'rose' };
      }
      if (failed && i > 4) return null;
      return { ...s, detail: s.detail.replace('1001', session.userId) };
    }).filter(Boolean);
    if (failed) {
      steps.push({ name: 'SSE 响应', detail: 'error · CS_BUSINESS_API_TIMEOUT · retryable=true', ms: 12, status: 'error', tone: 'rose' });
    }
    return {
      sessionNo: session.no,
      traceId: session.traceId,
      messageId: String(500130 + session.id % 100),
      userId: session.userId,
      startedAt: session.createdAt,
      totalMs: steps.reduce((sum, s) => sum + s.ms, 0),
      steps,
      messages: [
        { role: 'user', text: session.intent === '退款申请' ? '孩子春季时间冲突了，这门课想申请退款。' : `帮我查一下${session.intent}相关信息。`, time: session.createdAt.slice(11, 16) },
        { role: 'assistant', text: session.status === 'failed'
          ? '系统繁忙，暂时无法确认结果，请稍后再试。'
          : `已为你查询到结果：${session.task}状态已更新。${session.handoff !== 'none' ? '已记录转人工请求。' : ''}`, time: session.createdAt.slice(11, 16) }
      ],
      references: session.intent === '退款申请'
        ? M.trace.references
        : session.intent === '政策 / FAQ'
          ? [{ type: 'faq', id: '801', title: '课程可以退款吗？', score: '0.89' }]
          : []
    };
  }

  function traceStepHtml(step) {
    const tone = step.status === 'error' ? 'is-rose' : step.tone === 'gold' ? 'is-gold' : 'is-ok';
    return `<div class="trace-step">
      <span class="trace-dot ${tone}"></span>
      <div class="trace-main"><strong>${C.escapeHtml(step.name)}</strong><span>${C.escapeHtml(step.detail)}</span></div>
      <span class="trace-ms">${step.ms} ms</span>
    </div>`;
  }

  async function openSessionDrawer(session) {
    let t;
    if (CSApi.live.admin) {
      try {
        const data = await CSApi.admin.traces(session.id);
        const messages = (data.messages || []).map(m => ({
          role: m.role, text: m.content, time: (m.createdAt || '').slice(11, 16),
        }));
        const intents = data.intents || [];
        const calls = data.apiCalls || [];
        const steps = [
          { name: '会话鉴权', detail: `sessionToken 校验通过 · user_id=${data.session?.userId || session.userId}`, ms: 12, status: 'ok', tone: 'jade' },
          ...intents.map(i => ({ name: '意图识别', detail: `${i.chosen} · ${Number(i.confidence || 0).toFixed(2)} · ${i.route}`, ms: i.latencyMs || 0, status: 'ok', tone: 'jade' })),
          ...calls.map(c => ({ name: '业务 API', detail: `${c.method} ${c.path} · ${c.statusCode ?? '—'}${c.errorCode ? ' · ' + c.errorCode : ''}`, ms: c.latencyMs || 0, status: c.statusCode >= 400 ? 'error' : 'ok', tone: c.statusCode >= 400 ? 'rose' : 'jade' })),
        ];
        t = {
          traceId: messages.length ? (data.messages[data.messages.length - 1].traceId || '—') : '—',
          userId: data.session?.userId || session.userId,
          totalMs: steps.reduce((sum, x) => sum + x.ms, 0),
          steps,
          messages,
          references: [],
        };
        session.traceId = t.traceId;
      } catch (err) { CSApi.toastError(err); return; }
    } else {
      t = makeTrace(session);
    }
    let dtab = 'trace';
    const close = C.openDrawer({
      title: `会话 ${session.no}`,
      subtitle: `${session.user} · ${session.channel} · ${session.createdAt}`,
      width: '680px',
      body: `<div class="session-info-grid">
          <div class="session-info-item"><span>会话状态</span><strong>${C.STATUS_MAP[session.status]?.[0] || session.status}</strong></div>
          <div class="session-info-item"><span>意图 / 任务</span><strong>${session.intent} / ${session.task}</strong></div>
          <div class="session-info-item"><span>traceId</span><strong>${t.traceId}</strong></div>
          <div class="session-info-item"><span>消息数 / 时长</span><strong>${session.messages} 条 / ${session.duration}</strong></div>
        </div>
        <div class="tabs" style="padding:0;margin-bottom:12px" id="drawer-tabs">
          <button class="tab is-active" data-dtab="trace" role="tab" aria-selected="true">轨迹</button>
          <button class="tab" data-dtab="messages" role="tab" aria-selected="false">消息</button>
          <button class="tab" data-dtab="refs" role="tab" aria-selected="false">引用</button>
        </div>
        <div id="drawer-tab-content"></div>`,
      footer: `<button class="btn btn-danger btn-sm" id="delete-session" data-gate="session.delete">合规删除</button><span class="spacer"></span><button class="btn btn-quiet" data-close>关闭</button>`,
      onMount(drawer) {
        const content = drawer.querySelector('#drawer-tab-content');
        const tabs = drawer.querySelectorAll('[data-dtab]');
        function renderTab() {
          if (dtab === 'trace') {
            content.innerHTML = `<div class="trace-summary">
              <div><div class="label">端到端耗时</div><div class="big">${(t.totalMs / 1000).toFixed(2)}s</div></div>
              <div><div class="label">LLM 首 token</div><div class="big">0.82s</div></div>
              <div><div class="label">业务 API</div><div class="big">${t.steps.filter(s => s.name.includes('API')).reduce((a, b) => a + b.ms, 0)}ms</div></div>
              <div><div class="label">结果</div><div class="big" style="color:${session.status === 'failed' ? 'var(--rose)' : 'var(--jade)'}">${session.status === 'failed' ? '失败' : '成功'}</div></div>
            </div>
            <div class="trace-timeline">${t.steps.map(traceStepHtml).join('')}</div>
            <div class="notice notice-gold" style="margin-top:12px">${C.icon('info')}<div><strong>脱敏轨迹</strong><p>不展示完整手机号、邮箱、sessionToken 或系统提示词；业务 API 详情仅保留路径、耗时、状态码与错误码。</p></div></div>`;
          } else if (dtab === 'messages') {
            content.innerHTML = `<div class="panel" style="padding:14px;border-radius:8px">${t.messages.map(m => `<div class="drawer-message">
              <div class="drawer-message-top"><span>${m.role === 'user' ? '学员' : '问津'} · 脱敏</span><span>${m.time}</span></div>
              <p>${C.escapeHtml(m.text)}</p>
            </div>`).join('')}</div>`;
          } else {
            content.innerHTML = t.references.length
              ? `<div class="panel" style="padding:14px;border-radius:8px">${t.references.map(r => `<div class="debug-ref" style="display:flex;gap:8px;padding:8px 0;border-bottom:1px dashed var(--line)">
                  ${C.icon(r.type === 'faq' ? 'message' : r.type === 'kb' ? 'book' : 'card', 'i-sm')}
                  <div style="flex:1"><div style="font-size:10.5px;color:var(--text-2)">${C.escapeHtml(r.title)}</div><div class="tiny text-4">${r.type} · ${r.id}</div></div>
                  <span class="mono" style="font-size:10px;color:var(--jade)">${r.score}</span>
                </div>`).join('')}</div>`
              : `<div class="empty"><div class="empty-mark">${C.icon('book')}</div><h4>本轮没有引用来源</h4><p>业务查询或闲聊回合可能不产生 FAQ / 知识库引用。</p></div>`;
          }
          tabs.forEach(b => {
            const on = b.dataset.dtab === dtab;
            b.classList.toggle('is-active', on);
            b.setAttribute('aria-selected', String(on));
          });
        }
        tabs.forEach(btn => btn.addEventListener('click', () => { dtab = btn.dataset.dtab; renderTab(); }));
        renderTab();

        drawer.querySelector('#delete-session')?.addEventListener('click', () => {
          if (!C.requirePerm('session.delete', '删除会话')) return;
          C.confirmDialog({
            title: '合规删除这个会话？',
            subtitle: '会话与消息将逻辑删除，不参与统计与学员查询；审计记录保留。',
            confirmText: '确认删除',
            tone: 'danger',
            body: `<div class="notice notice-rose">${C.icon('alert')}<div><strong>不可恢复</strong><p>删除后学员无法在会话列表中恢复该记录，审计记录仍保留。</p></div></div>`
          }).then(async ok => {
            if (!ok) return;
            try {
              await CSApi.admin.deleteSession(session.id);
              await CSApi.bootAdmin('sessions');
              renderSessions();
              renderHandoffs();
              close();
              C.toast('会话已逻辑删除，审计保留', { tone: 'jade' });
            } catch (err) { CSApi.toastError(err); }
          });
        });
      }
    });
  }

  function openHandoffDrawer(record) {
    C.openDrawer({
      title: record.id,
      subtitle: `${record.sessionNo} · ${record.time}`,
      body: `<div class="session-info-grid">
        <div class="session-info-item"><span>用户</span><strong>${record.user}</strong></div>
        <div class="session-info-item"><span>结果</span><strong>${record.status === 'created' ? '工单已创建' : '无工单'}</strong></div>
        <div class="session-info-item"><span>工单号</span><strong>${record.ticketNo}</strong></div>
        <div class="session-info-item"><span>工单类型</span><strong>${record.ticketType}</strong></div>
      </div>
      <div class="panel" style="padding:15px;border-radius:8px;margin-bottom:12px">
        <div class="tiny text-4">触发原因</div><p style="margin-top:4px;font-size:12px;color:var(--text-2)">${record.reason}</p>
        <div class="rule" style="margin:12px 0"></div>
        <div class="tiny text-4">对话摘要</div><p style="margin-top:4px;font-size:11.5px;color:var(--text-3);line-height:1.7">${record.summary}</p>
      </div>
      ${record.status === 'no_ticket' ? `<div class="notice notice-gold">${C.icon('phone')}<div><strong>无订单兜底</strong><p>edu-data 工单为订单明细级对象；没有可关联明细时不创建工单，返回配置的 handoff.contact 并记录 no_ticket。</p></div></div>` : `<div class="notice notice-jade">${C.icon('check-circle')}<div><strong>工单已创建</strong><p>人工客服将在 edu-data 的既有工单流程中跟进；本系统只查询状态，不替代工单工作台。</p></div></div>`}`,
      footer: `<button class="btn btn-quiet" data-close>关闭</button>`
    });
  }

  function bind() {
    $('#session-search').addEventListener('input', C.debounce((e) => { query = e.target.value.trim(); renderSessions(); }, 140));
    $('#session-status').addEventListener('change', (e) => { status = e.target.value; renderSessions(); });
    $('#session-handoff').addEventListener('change', (e) => { handoff = e.target.value; renderSessions(); });

    $('#session-body').addEventListener('click', (e) => {
      const row = e.target.closest('[data-session-id]');
      if (!row) return;
      const session = M.adminSessions.find(s => s.id === Number(row.dataset.sessionId));
      if (session) openSessionDrawer(session);
    });
    $('#session-body').addEventListener('keydown', (e) => {
      if (e.key !== 'Enter') return;
      const row = e.target.closest('[data-session-id]');
      if (!row) return;
      const session = M.adminSessions.find(s => s.id === Number(row.dataset.sessionId));
      if (session) openSessionDrawer(session);
    });

    $('#handoff-body').addEventListener('click', (e) => {
      const row = e.target.closest('[data-handoff-id]');
      if (!row) return;
      const record = M.handoffRecords.find(h => h.id === row.dataset.handoffId);
      if (record) openHandoffDrawer(record);
    });

    document.querySelectorAll('[data-session-tab]').forEach(tab => {
      tab.addEventListener('click', () => {
        const target = tab.dataset.sessionTab;
        document.querySelectorAll('[data-session-tab]').forEach(t => {
          const on = t === tab;
          t.classList.toggle('is-active', on);
          t.setAttribute('aria-selected', String(on));
        });
        document.querySelectorAll('[data-session-panel]').forEach(panel => {
          panel.hidden = panel.dataset.sessionPanel !== target;
        });
      });
    });

    $('#export-sessions').addEventListener('click', () => {
      const rows = filtered();
      const csv = ['会话号,用户,渠道,意图,状态,转人工,消息数,创建时间']
        .concat(rows.map(x => [x.no, x.user, x.channel, x.intent, x.status, x.handoff, x.messages, x.createdAt].join(',')))
        .join('\n');
      const blob = new Blob(['﻿' + csv], { type: 'text/csv;charset=utf-8' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url; a.download = 'sessions.csv'; a.click();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
      C.toast('脱敏会话 CSV 已导出', { tone: 'jade' });
    });
  }

  bind();
  renderSessions();
  renderHandoffs();
})();
