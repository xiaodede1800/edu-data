/* 问津 · 运营概览 */
(async function () {
  'use strict';
  const C = window.CS;
  const M = window.MOCK;
  if (window.CSApi) await CSApi.bootAdmin('dashboard');
  const { $ } = C;

  let range = 'd7';

  const SERIES = {
    containedSessions: { d7: 9310, d30: 35326 },
    sessionsDelta: { d7: '+8.4%', d30: '+12.1%' },
    taskDelta: { d7: '1.4', d30: '0.7' },
    handoffDelta: { d7: '−0.9', d30: '−0.4' },
    latencyDelta: { d7: '−0.2', d30: '−0.1' },
    handoffCount: { d7: 535, d30: 2124 }
  };

  function render(rangeKey) {
    const m = M.metrics[rangeKey];
    const d = SERIES;
    $('#range-desc').textContent = `${m.range} 的会话、任务与检索表现。图表数值可直接读取，亦可展开数据表核对。`;

    // Hero
    $('#containment-value').textContent = m.containment.toFixed(1);
    $('#containment-delta').textContent = (window.CSApi && CSApi.live.admin) ? '—' : `${m.containmentDelta >= 0 ? '+' : '−'}${Math.abs(m.containmentDelta).toFixed(1)}pt`;
    $('#containment-desc').textContent = `未创建工单、未转人工的会话占比 · ${rangeKey === 'd7' ? '近 7 天' : '近 30 天'}`;
    $('#containment-fill').style.width = `${m.containment}%`;
    $('#containment-note').textContent = '当前周期自动解决率';
    $('#contained-sessions').textContent = C.fmtNum(Math.round((m.sessions || 0) * (m.containment || 0) / 100));

    // KPI
    $('#kpi-sessions').textContent = C.fmtNum(m.sessions);
    $('#kpi-task').innerHTML = `${m.taskCompletion.toFixed(1)}<small>%</small>`;
    $('#kpi-handoff').innerHTML = `${m.handoffRate.toFixed(1)}<small>%</small>`;
    $('#kpi-latency').innerHTML = `${m.firstTokenP95.toFixed(1)}<small>秒</small>`;
    const kpiDeltas = document.querySelectorAll('.kpi .stat-delta');
    const hasDelta = !(window.CSApi && CSApi.live.admin) && Boolean(d.sessionsDelta && d.sessionsDelta[rangeKey]);
    if (kpiDeltas[0]) kpiDeltas[0].textContent = hasDelta ? d.sessionsDelta[rangeKey] : '—';
    if (kpiDeltas[0]) kpiDeltas[0].className = 'stat-delta up';
    if (kpiDeltas[1]) kpiDeltas[1].textContent = hasDelta ? `+${d.taskDelta[rangeKey]}pt` : '—';
    if (kpiDeltas[2]) kpiDeltas[2].textContent = hasDelta ? `${d.handoffDelta[rangeKey]}pt` : '—';
    if (kpiDeltas[3]) kpiDeltas[3].textContent = hasDelta ? `${d.latencyDelta[rangeKey]}s` : '—';
    if (kpiDeltas[2]) kpiDeltas[2].className = 'stat-delta up';
    if (kpiDeltas[3]) kpiDeltas[3].className = 'stat-delta up';

    $('#trend-peak').textContent = `峰值 ${C.fmtNum(Math.max(...m.trend.map(x => x.sessions)))}`;
    const handoffSub = document.querySelector('#handoff-title + .panel-sub');
    if (handoffSub) handoffSub.textContent = `${rangeKey === 'd7' ? '近 7 天' : '近 30 天'} · 共 ${C.fmtNum((M.metrics.handoffReasons || []).reduce((sum, x) => sum + x.count, 0))} 次`;

    // Charts
    CSCharts.areaChart($('#trend-chart'), m.trend, {
      valueKey: 'sessions', labelKey: 'date', color: 'var(--viz-1)',
      height: 212, ariaLabel: '每日新建会话数趋势',
      yFormat: v => C.fmtNum(Math.round(v))
    });
    $('#trend-table').innerHTML = CSCharts.dataTable(m.trend, {
      label: '日期', value: '会话数', valueKey: 'sessions', format: v => C.fmtNum(v)
    });
    CSCharts.lineChart($('#latency-chart'), m.latency, {
      threshold: 2, thresholdLabel: 'P95 目标 2s', height: 212,
      ariaLabel: '首字延迟 P95 趋势', color: 'var(--viz-2)'
    });
    $('#latency-table').innerHTML = CSCharts.dataTable(m.latency, {
      label: '日期', value: '首字 P95', valueKey: 'v', format: v => `${Number(v).toFixed(2)}s`
    });

    CSCharts.rankedBars($('#intent-bars'), M.metrics.intentDistribution, {
      valueKey: 'pct', color: 'var(--viz-1)', max: 35
    });
    CSCharts.meterList($('#task-meters'), M.metrics.taskCompletion, {
      valueKey: 'pct', color: 'var(--viz-2)'
    });
    CSCharts.rankedBars($('#handoff-bars'), M.metrics.handoffReasons, {
      valueKey: 'pct', color: 'var(--viz-3)', max: 40
    });

    CSCharts.sparkline($('#hero-spark'), m.trend.map(x => x.sessions), { color: 'var(--gold)', width: 78, height: 26 });
    CSCharts.sparkline($('#kpi-spark-sessions'), m.trend.map(x => x.sessions), { color: 'var(--gold)', width: 76, height: 26 });
  }

  function renderStatic() {
    $('#recent-handoff-body').innerHTML = M.metrics.recentHandoffs.map(h => `
      <tr>
        <td class="num" style="color:var(--text-4)">${h.time}</td>
        <td><span class="user-cell"><span class="avatar avatar-sm">${h.user.slice(0, 1)}</span>${h.user}</span></td>
        <td><div class="cell-title" style="font-weight:400">${h.reason}</div><div class="cell-sub">${h.ticketNo === '—' ? '无订单明细，返回人工联系方式' : '退款 / 售后 · 已创建工单'}</div></td>
        <td class="mono" style="font-size:10px;color:var(--text-3)">${h.ticketNo}</td>
        <td>${C.statusBadge(h.status)}</td>
      </tr>`).join('');

    $('#knowledge-top').innerHTML = (M.metrics.faqTop && M.metrics.faqTop.length ? M.metrics.faqTop : [{ q: '暂无检索统计', hits: 0, source: '—' }]).map(item => `
      <div class="top-row">
        <span class="tag ${item.source === 'FAQ' ? 'tag-gold' : 'tag-sky'}">${item.source}</span>
        <span class="name">${item.q}</span>
        <span class="val">${C.fmtNum(item.hits)} 次</span>
      </div>`).join('');

    $('#unmatched-list').innerHTML = (M.metrics.unmatched && M.metrics.unmatched.length ? M.metrics.unmatched : [{ q: '暂无未命中统计', count: 0 }]).map(item => `
      <div class="top-row">
        <span class="name">${item.q}</span>
        <span class="val">${item.count} 次</span>
        <button class="btn-link" data-draft-q="${C.escapeHtml(item.q)}">转草稿</button>
      </div>`).join('');
  }

  function openAllIntents() {
    C.openModal({
      title: '意图分布 · 全部',
      subtitle: `按最终意图统计 · ${M.metrics.d7.range} · 共 ${C.fmtNum(M.metrics.d7.sessions)} 个会话`,
      wide: true,
      body: `<div class="panel" style="border-radius:8px"><table class="table table-compact">
        <thead><tr><th>意图</th><th>会话数</th><th>占比</th><th>路由</th></tr></thead>
        <tbody>${M.metrics.intentDistribution.map(i => `<tr>
          <td class="cell-title">${i.name}</td>
          <td class="num">${C.fmtNum(i.count)}</td>
          <td class="num">${i.pct.toFixed(1)}%</td>
          <td><span class="intent-tag">${i.name === '政策 / FAQ' ? 'faq' : i.name === '转人工' ? 'handoff' : i.name === '闲聊' ? 'chitchat' : 'task'}</span></td>
        </tr>`).join('')}</tbody>
      </table></div>`,
      footer: `<button class="btn btn-quiet" data-close>关闭</button>`
    });
  }

  function draftModal(question = '') {
    C.openModal({
      title: '从高频问题生成 FAQ 草稿',
      subtitle: '内容需脱敏并人工确认后才会提交发布；演示环境不写入真实数据。',
      body: `<div class="stack-16">
        <div class="notice notice-gold">${C.icon('shield')}<div><strong>脱敏与人工确认</strong><p>会话中的手机号、姓名、订单号将被替换为占位符；生成的草稿由运营编辑后提交发布。</p></div></div>
        <div class="field"><label class="field-label" for="draft-question">标准问题</label>
          <input class="input" id="draft-question" value="${C.escapeHtml(question || '直播回放可以下载吗？')}">
        </div>
        <div class="field"><label class="field-label" for="draft-answer">参考答案</label>
          <textarea class="textarea" id="draft-answer">回放目前支持在线观看，暂不提供下载。回放有效期与课程有效期一致，班次结束后仍可观看 180 天。</textarea>
          <span class="field-help">该答案来自高频会话归纳，需运营核对后发布。</span>
        </div>
      </div>`,
      footer: `<button class="btn btn-quiet" data-close>取消</button><button class="btn btn-primary" id="draft-confirm">生成草稿</button>`,
      onMount(dialog, close) {
        dialog.querySelector('#draft-confirm').addEventListener('click', () => {
          close();
          C.toast('FAQ 草稿已生成（演示，不写入内容库）', { tone: 'jade' });
        });
      }
    });
  }

  function bind() {
    $('#range-seg').addEventListener('click', (e) => {
      const btn = e.target.closest('[data-range]');
      if (!btn || btn.dataset.range === range) return;
      range = btn.dataset.range;
      C.$$('[data-range]', $('#range-seg')).forEach(b => b.classList.toggle('is-active', b === btn));
      render(range);
    });

    $('#view-all-intents').addEventListener('click', openAllIntents);
    $('#draft-faq').addEventListener('click', () => draftModal());
    $('#unmatched-list').addEventListener('click', (e) => {
      const btn = e.target.closest('[data-draft-q]');
      if (btn) draftModal(btn.dataset.draftQ);
    });

    $('#export-btn').addEventListener('click', () => {
      const m = M.metrics[range];
      const rows = ['日期,会话数'].concat((m.trend || []).map(x => `${x.date},${x.sessions}`)).join('\n');
      const blob = new Blob(['﻿' + rows], { type: 'text/csv;charset=utf-8' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url; a.download = `metrics-${range}.csv`; a.click();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
      C.toast('指标趋势 CSV 已导出', { tone: 'jade' });
    });

    $('#refresh-btn').addEventListener('click', async (e) => {
      const btn = e.currentTarget;
      btn.animate?.([{ transform: 'rotate(0)' }, { transform: 'rotate(360deg)' }], { duration: 600, easing: 'ease-out' });
      if (CSApi.live.admin) await CSApi.bootAdmin('dashboard');
      renderStatic();
      render(range);
      C.toast('数据已刷新', { tone: 'jade' });
    });
  }

  bind();
  renderStatic();
  render(range);
})();
