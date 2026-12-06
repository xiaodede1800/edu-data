/* 问津 · 审计日志 */
(async function () {
  'use strict';
  const C = window.CS;
  const M = window.MOCK;
  if (window.CSApi) await CSApi.bootAdmin('audit');
  const { $ } = C;

  let query = '';
  let action = 'all';
  let result = 'all';

  const RESULT = {
    success: { label: '成功', cls: 'result-success', dot: 'var(--jade)' },
    denied: { label: '权限拒绝', cls: 'result-denied', dot: 'var(--rose)' },
    partial: { label: '部分成功', cls: 'result-partial', dot: 'var(--gold)' }
  };

  function initActions() {
    const actions = [...new Set(M.auditLogs.map(l => l.action))];
    $('#audit-action').innerHTML = `<option value="all">全部动作</option>` + actions.map(a => `<option value="${a}">${a}</option>`).join('');
  }

  function filtered() {
    return M.auditLogs.filter(l => {
      if (action !== 'all' && l.action !== action) return false;
      if (result !== 'all' && l.result !== result) return false;
      if (query) {
        const hay = `${l.operator} ${l.target} ${l.ip} ${l.action} ${l.id}`.toLowerCase();
        if (!hay.includes(query.toLowerCase())) return false;
      }
      return true;
    });
  }

  function resultPill(r) {
    const item = RESULT[r] || RESULT.success;
    return `<span class="result-pill ${item.cls}"><span class="dot" style="background:${item.dot}"></span>${item.label}</span>`;
  }

  function render() {
    const list = filtered();
    $('#audit-note').textContent = `${list.length} 条记录`;
    $('#audit-body').innerHTML = list.map(l => `
      <tr class="is-clickable" data-audit-id="${l.id}" tabindex="0">
        <td class="num" style="color:var(--text-3);white-space:nowrap">${l.time.slice(5, 16)}</td>
        <td><div class="cell-title">${l.operator}</div><div class="cell-sub">${l.role}</div></td>
        <td>${l.action}</td>
        <td><div class="audit-target" style="font-size:10.5px;color:var(--text-3);line-height:1.5">${l.target}</div><div class="cell-sub mono">${l.targetType}</div></td>
        <td class="mono" style="font-size:10px;color:var(--text-4)">${l.ip}</td>
        <td>${resultPill(l.result)}</td>
      </tr>`).join('');
    if (!list.length) {
      $('#audit-body').innerHTML = `<tr><td colspan="6"><div class="empty"><div class="empty-mark">${C.icon('search')}</div><h4>没有匹配的审计记录</h4><p>尝试更换关键词、动作或结果筛选。</p></div></td></tr>`;
    }
  }

  function openDetail(log) {
    const before = log.before ? C.highlightJSON(log.before) : '<span class="p" style="color:var(--text-4)">— 无</span>';
    const after = log.after ? C.highlightJSON(log.after) : '<span class="p" style="color:var(--text-4)">— 无</span>';
    C.openDrawer({
      title: log.action,
      subtitle: `${log.id} · ${log.time} · ${log.operator}（${log.role}）`,
      width: '640px',
      body: `<div class="session-info-grid">
          <div class="session-info-item"><span>结果</span><strong>${RESULT[log.result]?.label || log.result}</strong></div>
          <div class="session-info-item"><span>对象类型</span><strong>${log.targetType}</strong></div>
          <div class="session-info-item"><span>IP</span><strong>${log.ip}</strong></div>
          <div class="session-info-item"><span>审计编号</span><strong>${log.id}</strong></div>
        </div>
        <div class="panel" style="padding:13px;border-radius:8px;margin-bottom:14px">
          <div class="tiny text-4">操作对象</div>
          <p style="margin-top:4px;font-size:12px;color:var(--text-2)">${log.target}</p>
          ${log.error ? `<div class="rule" style="margin:10px 0"></div><div class="tiny text-4">失败原因</div><p style="margin-top:4px;font-size:11px;color:var(--rose)">${log.error}</p>` : ''}
        </div>
        ${log.result === 'denied' ? `<div class="notice notice-rose" style="margin-bottom:14px">${C.icon('shield')}<div><strong>权限拒绝已留痕</strong><p>运营人员只能编辑草稿与提交发布；发布、下架、回滚与模型配置需要平台管理员权限。</p></div></div>` : ''}
        ${log.result === 'partial' ? `<div class="notice notice-gold" style="margin-bottom:14px">${C.icon('alert')}<div><strong>部分行导入失败</strong><p>失败行未写入，逐行原因已返回；不会产生半套数据。</p></div></div>` : ''}
        <div class="diff-grid">
          <div class="diff-pane">
            <h5><span>变更前</span><span>before_json</span></h5>
            <div class="diff-code">${before}</div>
          </div>
          <div class="diff-pane">
            <h5><span>变更后</span><span>after_json</span></h5>
            <div class="diff-code">${after}</div>
          </div>
        </div>
        <div class="notice notice-gold" style="margin-top:14px">${C.icon('lock')}<div><strong>只追加，不可修改</strong><p>审计日志不提供编辑与删除接口；合规保留至少 1 年。</p></div></div>`,
      footer: `<button class="btn btn-quiet" data-close>关闭</button>`
    });
  }

  function bind() {
    $('#audit-search').addEventListener('input', C.debounce((e) => { query = e.target.value.trim(); render(); }, 140));
    $('#audit-action').addEventListener('change', (e) => { action = e.target.value; render(); });
    $('#audit-result').addEventListener('change', (e) => { result = e.target.value; render(); });
    $('#audit-body').addEventListener('click', (e) => {
      const row = e.target.closest('[data-audit-id]');
      if (!row) return;
      const log = M.auditLogs.find(l => l.id === row.dataset.auditId);
      if (log) openDetail(log);
    });
    $('#audit-body').addEventListener('keydown', (e) => {
      if (e.key !== 'Enter') return;
      const row = e.target.closest('[data-audit-id]');
      if (!row) return;
      const log = M.auditLogs.find(l => l.id === row.dataset.auditId);
      if (log) openDetail(log);
    });
    $('#audit-export').addEventListener('click', () => {
      const rows = filtered();
      const csv = ['审计编号,时间,操作人,动作,对象,结果,IP']
        .concat(rows.map(x => [x.id, x.time, x.operator, x.action, x.target, x.result, x.ip].join(',')))
        .join('\n');
      const blob = new Blob(['﻿' + csv], { type: 'text/csv;charset=utf-8' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url; a.download = 'audit-logs.csv'; a.click();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
      C.toast('审计日志 CSV 已导出', { tone: 'jade' });
    });
  }

  initActions();
  bind();
  render();
})();
