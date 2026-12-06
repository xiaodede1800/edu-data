/* 问津 · 模型配置 */
(async function () {
  'use strict';
  const C = window.CS;
  const M = window.MOCK;
  if (window.CSApi) await CSApi.bootAdmin('models');
  const { $ } = C;

  const names = { chat: '聊天模型', embed: 'Embedding 服务', rerank: 'Rerank 服务' };

  const CONFIG_KEYS = { chat: 'llm.chat.default', embed: 'llm.embedding.default', rerank: 'llm.rerank.default' };

  function cfg(type) { return (M.modelConfigs || {})[type === 'embed' ? 'embedding' : type] || {}; }

  function setConnected(type, connected = true) {
    const status = $(`#${type}-status`);
    if (status) status.innerHTML = `<span class="dot"></span>${connected ? '已连接' : '未连接'}`;
    if (status) status.className = `badge ${connected ? 'badge-jade' : 'badge-rose'}`;
  }

  function applyConfig() {
    const map = [
      ['chat', 'chat'], ['embed', 'embedding'], ['rerank', 'rerank'],
    ];
    map.forEach(([ui, key]) => {
      const c = cfg(ui);
      const set = (id, value) => { const el = $(`#${id}`); if (el && value !== undefined && value !== null) el.value = value; };
      set(`${ui}-provider`, c.provider);
      set(`${ui}-model`, c.model);
      set(`${ui}-base`, c.baseUrl);
      set(`${ui}-key`, c.apiKey);
      set(`${ui}-timeout`, c.timeout);
      if (ui === 'chat') {
        set('chat-temp', c.temperature);
        set('chat-max', c.maxTokens);
        set('chat-context', c.contextTokens);
        set('chat-fallback', c.fallback);
      }
      if (ui === 'embed') { set('embed-dim', c.dimension); set('embed-batch', c.batchSize); }
      if (ui === 'rerank') { set('rerank-top', c.topN); }
      setConnected(ui, c.status === 'connected');
    });
  }

  async function testConnection(type, btn, silent = false) {
    if (!C.requirePerm('model.edit', '测试模型连接')) return;
    const label = btn.innerHTML;
    btn.disabled = true;
    btn.innerHTML = '<span class="spinner"></span>';
    try {
      const result = await CSApi.admin.testModelConfig(CONFIG_KEYS[type]);
      setConnected(type, Boolean(result.connected));
      if (!silent) C.toast(`${names[type]}${result.connected ? '连接正常' : '连接失败'} · ${result.model || ''}`, {
        tone: result.connected ? 'jade' : 'rose', icon: result.connected ? 'check-circle' : 'alert',
      });
    } catch (err) {
      setConnected(type, false);
      CSApi.toastError(err);
    } finally {
      btn.disabled = false;
      btn.innerHTML = label;
    }
  }

  async function save(type) {
    if (!C.requirePerm('model.edit', '保存模型配置')) return;
    const value = id => $(`#${id}`)?.value;
    const params = {};
    if (type === 'chat') {
      params.temperature = Number(value('chat-temp'));
      params.maxOutputTokens = Number(value('chat-max'));
      params.maxContextTokens = Number(value('chat-context'));
      params.fallbackModel = value('chat-fallback');
    }
    if (type === 'embed') { params.dimension = Number(value('embed-dim')); params.batchSize = Number(value('embed-batch')); }
    if (type === 'rerank') { params.topN = Number(value('rerank-top')); }
    try {
      await CSApi.admin.updateModelConfig({
        configKey: CONFIG_KEYS[type],
        provider: value(`${type}-provider`),
        baseUrl: value(`${type}-base`),
        modelName: value(`${type}-model`),
        timeoutMs: Number(value(`${type}-timeout`)),
        params,
      });
      await CSApi.bootAdmin('models');
      applyConfig();
      C.toast(`${names[type]}配置已保存`, { tone: 'jade' });
    } catch (err) { CSApi.toastError(err); }
  }

  function updateKey(type) {
    if (!C.requirePerm('model.edit', '更新模型密钥')) return;
    const inputId = `${type}-key`;
    const current = $(`#${inputId}`).value;
    C.openModal({
      title: '更新 API Key',
      subtitle: `${names[type]} · 密钥只写不读；保存后接口只返回掩码，日志不记录明文。`,
      body: `<div class="stack-16">
        <div class="field"><label class="field-label" for="new-key">新密钥</label>
          <input class="input" id="new-key" type="password" placeholder="输入新的 API Key" autocomplete="off">
          <span class="field-help">当前：${C.escapeHtml(current)}。长度至少 8 位。</span>
        </div>
        <div class="notice notice-gold">${C.icon('shield')}<div><strong>只写不读</strong><p>弹窗关闭后，明文密钥不会保留在页面、日志或响应中；审计只记录“密钥已更新”。</p></div></div>
        <div class="login-error" id="key-error" hidden>${C.icon('alert', 'i-sm')}<span>密钥长度至少 8 位</span></div>
      </div>`,
      footer: `<button class="btn btn-quiet" data-close>取消</button><button class="btn btn-primary" id="save-key">更新密钥</button>`,
      onMount(dialog, close) {
        dialog.querySelector('#save-key').addEventListener('click', async () => {
          const value = dialog.querySelector('#new-key').value.trim();
          if (value.length < 8) { dialog.querySelector('#key-error').hidden = false; return; }
          try {
            await CSApi.admin.updateModelConfig({ configKey: CONFIG_KEYS[type], apiKey: value });
            await CSApi.bootAdmin('models');
            applyConfig();
            close();
            C.toast('密钥已更新 · 响应仅显示掩码', { tone: 'jade' });
          } catch (err) { CSApi.toastError(err); }
        });
      }
    });
  }

  async function testAll() {
    if (!C.requirePerm('model.edit', '测试模型连接')) return;
    C.toast('正在依次测试 3 个服务连接…', { icon: 'refresh' });
    for (const type of ['chat', 'embed', 'rerank']) {
      const btn = $(`[data-test="${type}"]`);
      if (btn) await testConnection(type, btn, true);
    }
    C.toast('模型连接测试完成', { tone: 'jade', icon: 'check-circle' });
  }

  function initReadOnly() {
    if (C.can('model.edit')) return;
    document.querySelectorAll('.model-form input, .model-form select').forEach(el => { el.disabled = true; });
    document.querySelectorAll('#test-all, [data-test], [data-save], #save-all, [id^="update-"]').forEach(el => { el.disabled = true; });
    const banner = document.createElement('div');
    banner.className = 'notice notice-rose role-gate-banner';
    banner.innerHTML = `${C.icon('lock')}<div><strong>当前身份为${C.roleName()}，模型配置只读</strong><p>模型、密钥与降级策略仅平台管理员可修改；本页仍可查看当前配置与用量。</p></div>`;
    document.querySelector('.page').insertBefore(banner, document.querySelector('.notice'));
  }

  function bind() {
    document.querySelectorAll('[data-test]').forEach(btn => {
      btn.addEventListener('click', () => testConnection(btn.dataset.test, btn));
    });
    document.querySelectorAll('[data-save]').forEach(btn => {
      btn.addEventListener('click', () => save(btn.dataset.save));
    });
    document.querySelectorAll('[id^="update-"][id$="-key"]').forEach(btn => {
      const type = btn.id.replace('update-', '').replace('-key', '');
      btn.addEventListener('click', () => updateKey(type));
    });
    $('#test-all').addEventListener('click', testAll);
    $('#save-all').addEventListener('click', () => {
      if (!C.requirePerm('model.edit', '保存模型配置')) return;
      ['chat', 'embed', 'rerank'].forEach(save);
    });
  }

  if (CSApi.live.admin) applyConfig();
  initReadOnly();
  bind();
})();
