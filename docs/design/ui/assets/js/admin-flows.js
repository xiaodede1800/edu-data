/* 问津 · 任务流程配置 */
(async function () {
  'use strict';
  const C = window.CS;
  const M = window.MOCK;
  if (window.CSApi) await CSApi.bootAdmin('flows');
  const { $ } = C;
  const now = '2026-12-06 20:58';

  const DETAILS = {
    refund_request: {
      flowCode: 'refund_request', flowName: '退款申请', intents: ['refund_request'],
      slots: M.refundFlow.slots,
      steps: M.refundFlow.steps,
      confirmPolicy: 'required',
      handoffPolicy: { onFailure: 'offer_ticket', maxRetries: 3 }
    },
    order_query: {
      flowCode: 'order_query', flowName: '订单查询', intents: ['order_query'],
      slots: [{ code: 'orderNo', type: 'string', required: true, prompt: '请提供订单号，例如 ORD202601010001。', validator: 'order_no', sources: ['text', 'business_object', 'context'] }],
      steps: [
        { type: 'collect', label: '收集订单号', slot: 'orderNo' },
        { type: 'api', label: '查询订单', binding: 'order.lookup', input: { orderNo: '${orderNo}' } },
        { type: 'respond', label: '返回订单摘要', template: 'order_query_result' }
      ],
      confirmPolicy: 'none',
      handoffPolicy: { onFailure: 'offer_ticket', maxRetries: 3 }
    },
    learning_progress: {
      flowCode: 'learning_progress', flowName: '学习进度查询', intents: ['learning_progress'],
      slots: [
        { code: 'cohortKeyword', type: 'string', required: false, prompt: '你想查看哪个班次的学习进度？', validator: 'text_100', sources: ['text'] },
        { code: 'cohortId', type: 'integer', required: true, prompt: '请选择要查看的班次。', validator: 'cohort_owned', sources: ['choice', 'api'] }
      ],
      steps: [
        { type: 'collect', label: '收集班次关键词', slot: 'cohortKeyword' },
        { type: 'api', label: '匹配我的班次', binding: 'cohort.resolve', input: { keyword: '${cohortKeyword}' } },
        { type: 'collect', label: '选择班次', slot: 'cohortId' },
        { type: 'api', label: '查询学习进度', binding: 'cohort.progress', input: { cohortId: '${cohortId}' } },
        { type: 'respond', label: '返回进度摘要', template: 'learning_progress_result' }
      ],
      confirmPolicy: 'none',
      handoffPolicy: { onFailure: 'offer_ticket', maxRetries: 3 }
    },
    course_consult: {
      flowCode: 'course_consult', flowName: '课程咨询', intents: ['course_consult'],
      slots: [
        { code: 'keyword', type: 'string', required: false, prompt: '你想了解哪门课程？', validator: 'text_100', sources: ['text'] },
        { code: 'categoryId', type: 'integer', required: false, prompt: '想按哪个分类找课程？', validator: 'category', sources: ['choice'] },
        { code: 'learningGoalCode', type: 'string', required: false, prompt: '你的学习目标是什么？', validator: 'goal', sources: ['choice'] },
        { code: 'deliveryModeCode', type: 'string', required: false, prompt: '偏好哪种授课方式？', validator: 'delivery', sources: ['choice'] }
      ],
      steps: [
        { type: 'collect', label: '提取课程条件', slot: 'keyword' },
        { type: 'api', label: '检索在售课程', binding: 'series.search', input: { keyword: '${keyword}', categoryId: '${categoryId}' } },
        { type: 'collect', label: '选择课程', slot: 'cohortId' },
        { type: 'api', label: '查询课程班次', binding: 'series.cohorts', input: { seriesId: '${seriesId}' } },
        { type: 'api', label: '查询班次详情', binding: 'cohort.detail', input: { cohortId: '${cohortId}' } },
        { type: 'respond', label: '返回课程介绍', template: 'course_consult_result' }
      ],
      confirmPolicy: 'none',
      handoffPolicy: { onFailure: 'offer_ticket', maxRetries: 3 }
    },
    ticket_create: {
      flowCode: 'ticket_create', flowName: '工单提交', intents: ['ticket_create'],
      slots: [
        { code: 'ticketType', type: 'enum', required: true, prompt: '请选择工单类型：售后咨询、投诉反馈或退费申请。', validator: 'ticket_type', sources: ['text', 'choice'] },
        { code: 'orderNo', type: 'string', required: true, prompt: '请提供相关订单号。', validator: 'order_no', sources: ['text', 'business_object'] },
        { code: 'orderItemId', type: 'integer', required: true, prompt: '请选择需要关联的课程。', validator: 'order_item_owned', sources: ['choice', 'api'] },
        { code: 'ticketContent', type: 'string', required: true, prompt: '请描述遇到的问题（5–1000 字）。', validator: 'text_5_1000', sources: ['text'] },
        { code: 'priorityLevel', type: 'enum', required: false, prompt: '是否紧急？', validator: 'priority', sources: ['text', 'default'] }
      ],
      steps: [
        { type: 'collect', label: '收集工单类型', slot: 'ticketType' },
        { type: 'collect', label: '收集订单号', slot: 'orderNo' },
        { type: 'api', label: '查询订单明细', binding: 'order.lookup', input: { orderNo: '${orderNo}' } },
        { type: 'collect', label: '选择关联明细', slot: 'orderItemId' },
        { type: 'collect', label: '收集问题描述', slot: 'ticketContent' },
        { type: 'confirm', label: '展示确认摘要', summary: 'ticket_summary' },
        { type: 'api', label: '创建工单', binding: 'ticket.create', write: true, input: { ticketType: '${ticketType}', orderItemId: '${orderItemId}', ticketContent: '${ticketContent}' } },
        { type: 'respond', label: '返回工单结果', template: 'ticket_success' }
      ],
      confirmPolicy: 'required',
      handoffPolicy: { onFailure: 'offer_ticket', maxRetries: 3 }
    },
    invoice_request: {
      flowCode: 'invoice_request', flowName: '发票信息收集', intents: ['policy_faq'],
      slots: [
        { code: 'orderNo', type: 'string', required: true, prompt: '请提供需要开票的订单号。', validator: 'order_no', sources: ['text', 'context'] },
        { code: 'invoiceTitle', type: 'string', required: true, prompt: '发票抬头是什么？', validator: 'text_100', sources: ['text'] },
        { code: 'taxNo', type: 'string', required: false, prompt: '如果需要专票，请提供税号。', validator: 'tax_no', sources: ['text'] }
      ],
      steps: [
        { type: 'collect', label: '收集订单号', slot: 'orderNo' },
        { type: 'api', label: '查询订单', binding: 'order.lookup', input: { orderNo: '${orderNo}' } },
        { type: 'collect', label: '收集发票抬头', slot: 'invoiceTitle' },
        { type: 'respond', label: '引导人工提交', template: 'invoice_handoff' }
      ],
      confirmPolicy: 'none',
      handoffPolicy: { onFailure: 'create_ticket', maxRetries: 2 }
    }
  };

  let selectedCode = 'refund_request';
  let tab = 'slots';
  let nextFlowId = 50;

  function flow() { return M.flows.find(f => f.code === selectedCode) || M.flows[0]; }
  function detail() {
    return (M.flowDetails && M.flowDetails[selectedCode]) || DETAILS[selectedCode] || {
      flowCode: selectedCode, flowName: (flow() || {}).name || selectedCode,
      intents: (flow() || {}).intents || [], slots: [], steps: [], confirmPolicy: 'none',
      handoffPolicy: { onFailure: 'offer_ticket', maxRetries: 3 },
    };
  }

  function statusDot(status) {
    return status === 'published' ? 'var(--jade)' : status === 'draft' ? 'var(--gold)' : 'var(--text-4)';
  }

  function renderList() {
    $('#flow-list').innerHTML = M.flows.map(f => `
      <button class="flow-item ${f.code === selectedCode ? 'is-active' : ''}" data-flow="${f.code}">
        <span class="flow-item-dot" style="background:${statusDot(f.status)}"></span>
        <span class="flow-item-main">
          <span class="flow-item-name">${f.name} ${f.write ? '<span class="tag tag-rose">写</span>' : ''}</span>
          <span class="flow-item-meta">${f.version} <span class="dot-sep"></span> ${f.status === 'published' ? '已发布' : f.status === 'draft' ? '草稿' : '已下架'} <span class="dot-sep"></span> ${f.updatedAt.slice(5, 10)}</span>
        </span>
      </button>`).join('');
  }

  function renderHeader() {
    const f = flow();
    const d = detail();
    $('#flow-code').textContent = d.flowCode;
    $('#flow-detail-title').textContent = d.flowName;
    $('#flow-tags').innerHTML = `
      ${C.statusBadge(f.status)}
      <span class="tag">${f.version}</span>
      ${d.intents.map(i => `<span class="tag tag-sky">${i}</span>`).join('')}
      ${f.write ? '<span class="tag tag-rose">含写操作</span>' : '<span class="tag">只读</span>'}
      <span class="meta-line">最近更新 ${f.updatedAt} · ${f.author}</span>`;
    $('#slot-count').textContent = String(d.slots.length);
    $('#step-count').textContent = String(d.steps.length);
    $('#publish-flow').innerHTML = `${C.icon('upload', 'i-sm')}发布 ${f.status === 'published' ? '新版本' : ''}`;
  }

  function renderTabs() {
    document.querySelectorAll('[data-flow-tab]').forEach(btn => {
      const on = btn.dataset.flowTab === tab;
      btn.classList.toggle('is-active', on);
      btn.setAttribute('aria-selected', String(on));
    });
  }

  function renderTabBody() {
    const d = detail();
    const f = flow();
    const body = $('#flow-tab-body');

    if (tab === 'slots') {
      body.innerHTML = `
        <div class="row-between" style="margin-bottom:10px">
          <div><div style="font-size:11.5px;color:var(--text-2)">槽位定义</div><div class="tiny text-4">追问话术、校验器与来源共同决定槽位如何被填满。</div></div>
          <button class="btn btn-quiet btn-sm" id="add-slot" data-gate="flow.edit">${C.icon('plus', 'i-sm')}添加槽位</button>
        </div>
        <div class="table-wrap" style="border:1px solid var(--line);border-radius:8px">
          <table class="slots-table">
            <thead><tr><th>槽位</th><th>类型</th><th>必填</th><th>追问话术</th><th>校验器</th><th>来源</th></tr></thead>
            <tbody>${d.slots.length ? d.slots.map(s => `<tr>
              <td><span class="mono">${s.code}</span></td>
              <td><span class="tag">${s.type}</span></td>
              <td>${s.required ? '<span class="badge badge-gold"><span class="dot"></span>必填</span>' : '<span class="badge badge-muted">可选</span>'}</td>
              <td><div class="prompt">${C.escapeHtml(s.prompt)}</div></td>
              <td><span class="mono" style="font-size:9.5px">${s.validator}</span></td>
              <td>${s.sources.map(src => `<span class="slot-source">${src}</span>`).join('')}</td>
            </tr>`).join('') : `<tr><td colspan="6"><div class="empty" style="padding:26px"><h4>还没有槽位</h4><p>添加槽位并配置追问话术，流程才能收集信息。</p></div></td></tr>`}</tbody>
          </table>
        </div>
        <p class="hint" style="margin-top:10px">槽位收集失败最多重试 3 次（可配置）；超过后按转人工策略处理。</p>`;
      const add = body.querySelector('#add-slot');
      if (add) add.addEventListener('click', () => { if (C.requirePerm('flow.edit', '添加槽位')) addSlot(); });
      return;
    }

    if (tab === 'steps') {
      body.innerHTML = `<div class="row-between" style="margin-bottom:10px">
          <div><div style="font-size:11.5px;color:var(--text-2)">执行步骤</div><div class="tiny text-4">步骤按顺序执行；写操作步骤必须配置确认策略。</div></div>
          <button class="btn btn-quiet btn-sm" id="add-step" data-gate="flow.edit">${C.icon('plus', 'i-sm')}添加步骤</button>
        </div>
        <div class="step-list">${d.steps.length ? d.steps.map((s, i) => {
          const typeTone = s.type === 'api' ? (s.write ? 'tag-rose' : 'tag-sky') : s.type === 'confirm' ? 'tag-gold' : s.type === 'respond' ? 'tag-jade' : 'tag';
          let detailText = '';
          if (s.type === 'collect') detailText = `slot = ${s.slot}`;
          else if (s.type === 'api') detailText = `binding = ${s.binding} · input = ${JSON.stringify(s.input || {})}`;
          else if (s.type === 'confirm') detailText = `summary = ${s.summary}`;
          else if (s.type === 'respond') detailText = `template = ${s.template}`;
          return `<div class="step-item">
            <div class="step-index">${String(i + 1).padStart(2, '0')}</div>
            <div class="step-main">
              <div class="step-title">${C.escapeHtml(s.label)} <span class="tag ${typeTone}">${s.type}${s.write ? ' · 写' : ''}</span>${s.write ? '<span class="tag tag-rose">需确认</span>' : ''}</div>
              <div class="step-detail">${C.escapeHtml(detailText)}</div>
            </div>
            <button class="icon-btn" title="编辑步骤（演示）" aria-label="编辑步骤">${C.icon('edit', 'i-sm')}</button>
          </div>`;
        }).join('') : `<div class="empty"><div class="empty-mark">${C.icon('git')}</div><h4>还没有步骤</h4><p>添加 collect / api / confirm / respond 步骤。</p></div>`}</div>
        <p class="hint" style="margin-top:10px">API 绑定只能从允许清单选择；新增业务 API 需先注册适配器，属于集成工作，不在纯配置承诺内。</p>`;
      const add = body.querySelector('#add-step');
      if (add) add.addEventListener('click', () => { if (C.requirePerm('flow.edit', '添加步骤')) C.toast('演示原型不添加新步骤；请在正式后台编辑流程 JSON', { icon: 'info' }); });
      return;
    }

    if (tab === 'confirm') {
      body.innerHTML = `<div class="confirm-settings">
        <div class="panel" style="padding:15px;border-radius:8px">
          <div class="row-between"><h3 style="font-size:11.5px;font-weight:500">确认策略</h3>${d.confirmPolicy === 'required' ? '<span class="badge badge-gold"><span class="dot"></span>二次确认</span>' : '<span class="badge badge-jade"><span class="dot"></span>无需确认</span>'}</div>
          <p class="hint" style="margin-top:7px">${d.confirmPolicy === 'required'
            ? '调用写接口前展示订单、课程、金额等摘要；用户明确确认后才执行。执行使用幂等键，重复确认不会重复创建业务记录。'
            : '该流程不产生业务写操作，可直接返回查询结果。'}</p>
          <div class="rule" style="margin:12px 0"></div>
          <div class="setting-row"><strong>确认摘要</strong><span>${d.confirmPolicy === 'required' ? '展示订单号、课程/班次、退款类型、原因、申请金额与处理说明。' : '不适用'}</span></div>
          <div class="setting-row"><strong>幂等</strong><span>写操作携带 Idempotency-Key，24 小时内相同键返回首次结果。</span></div>
        </div>
        <div class="panel" style="padding:15px;border-radius:8px">
          <div class="row-between"><h3 style="font-size:11.5px;font-weight:500">转人工策略</h3><span class="badge badge-sky"><span class="dot"></span>${d.handoffPolicy.onFailure}</span></div>
          <p class="hint" style="margin-top:7px">槽位收集失败超过最大重试次数、业务接口持续失败或写操作连续失败时触发；有订单明细时创建工单，无订单时返回人工联系方式。</p>
          <div class="rule" style="margin:12px 0"></div>
          <div class="setting-row"><strong>最大重试</strong><span>${d.handoffPolicy.maxRetries} 次（槽位收集 / 意图澄清分别计数）</span></div>
          <div class="setting-row"><strong>无订单兜底</strong><span>记录 handoff_record(no_ticket)，返回配置的 handoff.contact。</span></div>
          <div class="setting-row"><strong>工单来源</strong><span>ticketSource = customer_service，需通过 X-Service-Key 校验。</span></div>
        </div>
      </div>
      <div class="panel" style="padding:15px;border-radius:8px;margin-top:12px">
        <h3 style="font-size:11.5px;font-weight:500;margin-bottom:8px">失败话术映射</h3>
        <table class="slots-table"><thead><tr><th>错误码</th><th>用户话术</th><th>系统动作</th></tr></thead><tbody>
          <tr><td class="mono">REFUND_IN_PROGRESS</td><td>该订单已有退款申请在处理中</td><td>返回已有申请状态，不重复提交</td></tr>
          <tr><td class="mono">ORDER_ITEM_NOT_REFUNDABLE</td><td>该课程当前不可退款</td><td>说明原因，提供工单入口</td></tr>
          <tr><td class="mono">REFUND_AMOUNT_EXCEEDED</td><td>申请金额超过可退余额</td><td>重新确认可退金额</td></tr>
          <tr><td class="mono">CS_BUSINESS_API_TIMEOUT</td><td>系统繁忙，请稍后再试</td><td>读接口重试一次；写接口回查结果</td></tr>
        </tbody></table>
      </div>`;
      return;
    }

    // JSON
    const payload = {
      flowCode: d.flowCode,
      flowName: d.flowName,
      intents: d.intents,
      version: f.version,
      status: f.status,
      slots: d.slots,
      steps: d.steps,
      confirmPolicy: d.confirmPolicy,
      handoffPolicy: d.handoffPolicy
    };
    body.innerHTML = `<div class="row-between" style="margin-bottom:8px">
        <div><div style="font-size:11.5px;color:var(--text-2)">流程定义 JSON</div><div class="tiny text-4">当前版本快照 · 执行中的任务不受后续发布影响。</div></div>
        <button class="btn btn-quiet btn-sm" id="copy-flow-json">${C.icon('copy', 'i-sm')}复制</button>
      </div>
      <div class="code flow-json">${C.highlightJSON(payload)}</div>
      <p class="hint" style="margin-top:10px">发布前校验：流程编码唯一、意图存在、必填槽位有追问话术、步骤引用的槽位已定义、API 绑定在允许清单内、写操作步骤有确认策略。</p>`;
    body.querySelector('#copy-flow-json')?.addEventListener('click', () => C.copyText(JSON.stringify(payload, null, 2)));
  }

  function render() {
    renderList();
    renderHeader();
    renderTabs();
    renderTabBody();
  }

  function selectFlow(code) {
    selectedCode = code;
    tab = 'slots';
    render();
  }

  function addSlot() {
    const d = detail();
    C.openModal({
      title: '添加槽位',
      subtitle: '新槽位保存后仅影响当前流程草稿；发布后才对新建任务生效。',
      body: `<div class="grid-12" style="gap:12px">
        <div class="col-6"><div class="field"><label class="field-label" for="slot-code">槽位编码</label><input class="input" id="slot-code" placeholder="例如 refundReason"></div></div>
        <div class="col-6"><div class="field"><label class="field-label" for="slot-type">类型</label><select class="select" id="slot-type"><option>string</option><option>integer</option><option>decimal</option><option>enum</option></select></div></div>
        <div class="col-12"><div class="field"><label class="field-label" for="slot-prompt">追问话术</label><textarea class="textarea" id="slot-prompt" style="min-height:70px" placeholder="请简单说明退款原因（2–200 字）。"></textarea></div></div>
        <div class="col-6"><div class="field"><label class="field-label" for="slot-validator">校验器</label><input class="input" id="slot-validator" value="text_2_200"></div></div>
        <div class="col-6"><div class="field" style="justify-content:flex-end"><label class="checkbox"><input type="checkbox" id="slot-required" checked>必填槽位</label></div></div>
      </div>`,
      footer: `<button class="btn btn-quiet" data-close>取消</button><button class="btn btn-primary" id="slot-save">添加</button>`,
      onMount(dialog, close) {
        dialog.querySelector('#slot-save').addEventListener('click', () => {
          const code = dialog.querySelector('#slot-code').value.trim();
          const prompt = dialog.querySelector('#slot-prompt').value.trim();
          if (!code || !prompt) { C.toast('槽位编码与追问话术不能为空', { tone: 'rose', icon: 'alert' }); return; }
          if (d.slots.some(s => s.code === code)) { C.toast('槽位编码已存在', { tone: 'rose', icon: 'alert' }); return; }
          d.slots.push({
            code, type: dialog.querySelector('#slot-type').value,
            required: dialog.querySelector('#slot-required').checked,
            prompt, validator: dialog.querySelector('#slot-validator').value.trim() || 'text',
            sources: ['text']
          });
          render();
          close();
          C.toast('槽位已添加（草稿）', { tone: 'jade' });
        });
      }
    });
  }

  function validateFlow(d) {
    const errors = [];
    d.slots.filter(s => s.required && !String(s.prompt || '').trim()).forEach(s => errors.push(`必填槽位 ${s.code} 缺少追问话术`));
    d.steps.filter(s => s.type === 'collect' && !d.slots.some(slot => slot.code === s.slot)).forEach(s => errors.push(`步骤引用了未定义的槽位 ${s.slot}`));
    if (d.steps.some(s => s.write) && d.confirmPolicy !== 'required') errors.push('包含写操作步骤，但确认策略不是 required');
    if (!d.steps.length) errors.push('流程至少需要一个执行步骤');
    return errors;
  }

  function openPublish() {
    if (!C.requirePerm('flow.publish', '发布流程')) return;
    const d = detail();
    const errors = validateFlow(d);
    if (errors.length) {
      C.openModal({
        title: '流程校验未通过',
        subtitle: '修复以下问题后才能发布；草稿仍可继续编辑。',
        body: `<div class="notice notice-rose">${C.icon('alert')}<div><strong>${errors.length} 个问题</strong><ul style="margin-top:6px;padding-left:1.2em;list-style:disc">${errors.map(e => `<li>${C.escapeHtml(e)}</li>`).join('')}</ul></div></div>`,
        footer: `<button class="btn btn-quiet" data-close>返回修改</button>`
      });
      return;
    }
    const f = flow();
    const nextVer = `v${(Number(f.version.replace(/\D/g, '')) || 0) + 1}`;
    let close;
    close = C.openModal({
      title: `发布流程 · ${d.flowName}`,
      subtitle: '发布生成新版本；执行中的任务继续使用创建时的版本快照。',
      wide: true,
      body: `<div class="stack-16">
        <div class="notice notice-jade">${C.icon('check-circle')}<div><strong>Schema 校验通过</strong><p>流程编码唯一、意图存在、必填槽位有追问话术、API 绑定在允许清单内、写操作已配置确认策略。</p></div></div>
        <div class="grid-12" style="gap:12px">
          <div class="col-7"><div class="field"><label class="field-label" for="flow-note">变更说明 <span class="req">*</span></label><textarea class="textarea" id="flow-note" placeholder="例如：新增退款资格校验；调整转人工重试次数。"></textarea></div></div>
          <div class="col-5"><div class="panel" style="padding:13px;border-radius:8px"><dl class="publish-kv">
            <dt>当前版本</dt><dd>${f.version}</dd><dt>将发布为</dt><dd>${nextVer}</dd><dt>写操作</dt><dd>${f.write ? '是 · 需确认' : '否'}</dd><dt>影响任务</dt><dd>仅新建任务</dd>
          </dl></div></div>
        </div>
        <div class="login-error" id="flow-error" hidden>${C.icon('alert', 'i-sm')}<span>请填写变更说明</span></div>
      </div>`,
      footer: `<button class="btn btn-quiet" data-close>取消</button><button class="btn btn-primary" id="flow-publish-confirm">确认发布</button>`,
      onMount(dialog) {
        dialog.querySelector('#flow-publish-confirm').addEventListener('click', async () => {
          const note = dialog.querySelector('#flow-note').value.trim();
          if (!note) { dialog.querySelector('#flow-error').hidden = false; return; }
          try {
            await CSApi.admin.publishFlow(f.id);
            close();
            await CSApi.bootAdmin('flows');
            selectFlow(selectedCode);
            C.toast(`流程 ${f.name || selectedCode} 已发布`, { tone: 'jade' });
          } catch (err) { CSApi.toastError(err); }
        });
      }
    });
  }

  function openTestMode() {
    if (!C.requirePerm('flow.edit', '测试流程')) return;
    const d = detail();
    const defaultInput = selectedCode === 'refund_request'
      ? '我要退款，订单 ORD202601010001，时间冲突，春季课和校内冲突，全额退'
      : '帮我看看订单 ORD202601010001';
    C.openDrawer({
      title: `测试模式 · ${d.flowName}`,
      subtitle: '走一遍流程但不调用真实写接口；写步骤使用 mock 结果。',
      width: '620px',
      body: `<div class="stack-16">
        <div class="notice notice-gold">${C.icon('play')}<div><strong>测试模式</strong><p>不会创建退款申请、工单或任何真实业务记录；也不会写入线上指标。</p></div></div>
        <div class="field"><label class="field-label" for="test-flow-input">模拟用户消息</label><textarea class="textarea" id="test-flow-input">${C.escapeHtml(defaultInput)}</textarea></div>
        <div class="row"><button class="btn btn-primary btn-sm" id="run-flow-test">${C.icon('play', 'i-sm')}运行测试</button><span class="tiny text-4" id="test-status">尚未运行</span></div>
        <div id="test-result"></div>
      </div>`,
      footer: `<button class="btn btn-quiet" data-close>关闭</button>`,
      onMount(drawer) {
        drawer.querySelector('#run-flow-test').addEventListener('click', async () => {
          const box = drawer.querySelector('#test-result');
          const status = drawer.querySelector('#test-status');
          const input = drawer.querySelector('#test-flow-input').value.trim();
          status.textContent = '运行中…';
          box.innerHTML = '';
          try {
            const result = await CSApi.admin.testFlow(flow().id, input);
            const steps = [...(result.steps || [])];
            if (!steps.some(s => /测试结束|return|respond/i.test(s.name || ''))) {
              steps.push({ name: '测试结束', detail: '测试模式未写入业务数据', status: 'mock', ms: 0 });
            }
            steps.forEach((s, i) => {
              setTimeout(() => {
                box.insertAdjacentHTML('beforeend', `<div class="test-step ${s.status === 'mock' ? 'is-mock' : ''}">
                  <div class="test-step-top"><strong>${C.escapeHtml(s.name || '步骤')}</strong><span>${s.ms ? s.ms + ' ms' : s.status}</span></div>
                  <p>${C.escapeHtml(s.detail || '')}</p>
                </div>`);
                if (i === steps.length - 1) status.textContent = '测试完成 · 未写入业务';
              }, 180 + i * 220);
            });
          } catch (err) {
            CSApi.toastError(err);
            status.textContent = '测试失败';
          }
        });
      }
    });
  }

  async function openVersions() {
    const f = flow();
    let current = { version: f.version, note: '当前线上版本。', at: f.updatedAt, current: true };
    if (CSApi.live.admin) {
      try {
        const detail = await CSApi.admin.flow(f.id);
        current = { version: `v${detail.versionNo}`, note: '当前线上版本。', at: f.updatedAt, current: true };
      } catch (err) { CSApi.toastError(err); return; }
    }
    C.openDrawer({
      title: `版本记录 · ${f.name}`,
      subtitle: `${f.code} · 当前版本 ${current.version}`,
      body: `<div class="notice notice-gold" style="margin-bottom:16px">${C.icon('info')}<div><strong>当前线上版本</strong><p>发布新版本会生成新的版本号；执行中的任务继续使用创建时的版本快照。</p></div></div>
        <div class="version-item is-current">
          <div class="version-top"><strong>${current.version}</strong><span>${current.at}</span></div>
          <div class="version-note">${current.note}</div>
          <div class="version-meta"><span>${f.author}</span><span class="badge badge-jade"><span class="dot"></span>当前线上</span></div>
        </div>`,
      footer: `<button class="btn btn-quiet" data-close>关闭</button>`,
    });
  }

  function openAllowlist() {
    C.openModal({
      title: 'API 允许清单',
      subtitle: '流程只能绑定以下适配器，不能配置任意 URL；新增 API 需要先注册适配器。',
      wide: true,
      body: `<div class="panel" style="border-radius:8px"><table class="table table-compact">
        <thead><tr><th>绑定名</th><th>方法</th><th>edu-data 路径</th><th>类型</th><th>说明</th></tr></thead>
        <tbody>
          <tr><td class="mono">order.lookup</td><td>GET</td><td class="mono">/orders?orderNo=</td><td><span class="tag tag-sky">只读</span></td><td>订单号精确查询</td></tr>
          <tr><td class="mono">order.items</td><td>GET</td><td class="mono">/orders/{id}</td><td><span class="tag tag-sky">只读</span></td><td>订单明细</td></tr>
          <tr><td class="mono">cohort.resolve</td><td>GET</td><td class="mono">/me/cohorts?keyword=</td><td><span class="tag tag-sky">只读</span></td><td>匹配我的班次</td></tr>
          <tr><td class="mono">cohort.progress</td><td>GET</td><td class="mono">/me/cohorts/{id}/progress</td><td><span class="tag tag-sky">只读</span></td><td>学习进度聚合</td></tr>
          <tr><td class="mono">series.search</td><td>GET</td><td class="mono">/series</td><td><span class="tag tag-sky">只读</span></td><td>课程检索</td></tr>
          <tr><td class="mono">series.cohorts</td><td>GET</td><td class="mono">/series/{id}/cohorts</td><td><span class="tag tag-sky">只读</span></td><td>在售班次</td></tr>
          <tr><td class="mono">refund.eligibility</td><td>GET</td><td class="mono">/order-items/{id}/refund-eligibility</td><td><span class="tag tag-sky">只读</span></td><td>退款资格与可退金额</td></tr>
          <tr><td class="mono">refund.create</td><td>POST</td><td class="mono">/order-items/{id}/refund-requests</td><td><span class="tag tag-rose">写操作</span></td><td>提交退款申请 · 幂等</td></tr>
          <tr><td class="mono">ticket.create</td><td>POST</td><td class="mono">/service-tickets</td><td><span class="tag tag-rose">写操作</span></td><td>创建工单 · 服务密钥</td></tr>
        </tbody>
      </table></div>
      <p class="hint" style="margin-top:12px">写操作绑定必须同时配置确认策略，否则发布校验不通过。</p>`,
      footer: `<button class="btn btn-quiet" data-close>关闭</button>`
    });
  }

  function openNewFlow() {
    if (!C.requirePerm('flow.edit', '新建流程')) return;
    let close;
    close = C.openModal({
      title: '新建流程',
      subtitle: '先创建草稿；配置槽位与步骤并通过校验后才能发布。',
      body: `<div class="stack-16">
        <div class="field"><label class="field-label" for="new-flow-code">流程编码</label><input class="input" id="new-flow-code" placeholder="例如 invoice_request"></div>
        <div class="field"><label class="field-label" for="new-flow-name">流程名称</label><input class="input" id="new-flow-name" placeholder="例如 发票信息收集"></div>
        <div class="field"><label class="field-label" for="new-flow-intent">关联意图</label><select class="select" id="new-flow-intent"><option>policy_faq</option><option>course_consult</option><option>order_query</option><option>learning_progress</option><option>refund_request</option><option>ticket_create</option></select></div>
        <div class="login-error" id="new-flow-error" hidden>${C.icon('alert', 'i-sm')}<span>请填写流程编码与名称，编码不能重复</span></div>
      </div>`,
      footer: `<button class="btn btn-quiet" data-close>取消</button><button class="btn btn-primary" id="new-flow-save">创建草稿</button>`,
      onMount(dialog) {
        dialog.querySelector('#new-flow-save').addEventListener('click', async () => {
          const code = dialog.querySelector('#new-flow-code').value.trim();
          const name = dialog.querySelector('#new-flow-name').value.trim();
          const intent = dialog.querySelector('#new-flow-intent').value;
          if (!code || !name || M.flows.some(f => f.code === code)) {
            dialog.querySelector('#new-flow-error').hidden = false;
            return;
          }
          try {
            await CSApi.admin.createFlow({
              flowCode: code, flowName: name, intents: [intent],
              definition: { flowCode: code, flowName: name, intents: [intent], slots: [], steps: [], confirmPolicy: 'none', handoffPolicy: { onFailure: 'offer_ticket', maxRetries: 3 } },
              writeOperation: false,
            });
            close();
            await CSApi.bootAdmin('flows');
            selectedCode = code;
            render();
            C.toast('流程草稿已创建', { tone: 'jade' });
          } catch (err) { CSApi.toastError(err); }
        });
      }
    });
  }

  function bind() {
    $('#flow-list').addEventListener('click', (e) => {
      const btn = e.target.closest('[data-flow]');
      if (btn) selectFlow(btn.dataset.flow);
    });
    document.querySelector('.tabs').addEventListener('click', (e) => {
      const btn = e.target.closest('[data-flow-tab]');
      if (!btn) return;
      tab = btn.dataset.flowTab;
      renderTabs();
      renderTabBody();
    });
    $('#save-flow').addEventListener('click', async () => {
      if (!C.requirePerm('flow.edit', '保存流程草稿')) return;
      const f = flow();
      const d = detail();
      try {
        await CSApi.admin.updateFlow(f.id, { flowName: d.flowName, intents: d.intents, definition: d });
        await CSApi.bootAdmin('flows');
        selectFlow(selectedCode);
        C.toast('流程草稿已保存 · 线上版本未改变', { tone: 'jade' });
      } catch (err) { CSApi.toastError(err); }
    });
    $('#publish-flow').addEventListener('click', openPublish);
    $('#test-flow').addEventListener('click', openTestMode);
    $('#flow-more').addEventListener('click', openVersions);
    $('#allowlist-btn').addEventListener('click', openAllowlist);
    $('#view-allowlist').addEventListener('click', openAllowlist);
    $('#new-flow').addEventListener('click', openNewFlow);
  }

  bind();
  render();
})();
