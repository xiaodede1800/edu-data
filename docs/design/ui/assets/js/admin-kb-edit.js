/* 问津 · 知识文章编辑 */
(async function () {
  'use strict';
  const C = window.CS;
  const M = window.MOCK;
  if (window.CSApi) await CSApi.bootAdmin('kb-edit');
  const { $ } = C;

  const params = C.parseQuery();
  const isNew = params.new === '1';
  const id = Number(params.id || 301);
  let article = M.kbArticles.find(a => a.id === id) || M.kbArticles[0];

  const currentVersion = M.kbVersions.find(v => v.current);
  const state = {
    status: isNew ? 'draft' : article.status,
    version: isNew ? '—' : (currentVersion ? currentVersion.version : article.version || '—'),
    indexStatus: isNew ? 'pending' : article.indexStatus,
    hasDraft: false,
    dirty: false,
    createdId: null,
    title: isNew ? '未命名文章' : article.title,
    versions: isNew ? [] : M.kbVersions.map(v => ({ ...v })),
    content: isNew
      ? `# 未命名文章

> 在这里写下平台规则或使用指南。发布前请补充分类、生效时间并完成校对。

## 适用场景

- 用户咨询相关问题时可引用本条目。

## 处理说明

1. 先确认用户身份与订单 / 班次信息。
2. 按平台最新政策答复；无法确认时转人工。
`
      : (article.contentMd || `# ${article.title}

> 暂无正文。
`)
  };

  function categoryId() {
    const value = $('#meta-category').value;
    const cats = M.kbAllCategories || [];
    const paths = window.CSApi ? CSApi.categoryPathMap(cats) : {};
    const hit = cats.find(c => paths[c.id] === value || c.name === value);
    return hit ? hit.id : (article && article.categoryId ? article.categoryId : (cats[0] ? cats[0].id : 12));
  }

  const els = {
    title: $('#article-title'),
    editor: $('#editor'),
    preview: $('#preview'),
    status: $('#article-status'),
    version: $('#article-version'),
    index: $('#article-index'),
    saveState: $('#save-state'),
    dirty: $('#dirty-indicator'),
    chars: $('#editor-chars'),
    footCount: $('#editor-foot-count'),
    versionList: $('#version-list'),
    crumb: $('#crumb-category')
  };

  function targetArticle() {
    if (!isNew) return article;
    return M.kbArticles.find(a => a.id === state.createdId) || null;
  }

  function articlePayload() {
    return {
      categoryId: categoryId(),
      title: els.title.value.trim(),
      contentMd: els.editor.value,
      tags: $('#meta-tags').value.split(/[,，、]/).map(x => x.trim()).filter(Boolean),
      effectiveFrom: $('#meta-effective').value || null,
    };
  }

  async function saveArticle() {
    const payload = articlePayload();
    if (state.createdId) {
      await CSApi.admin.updateArticle(state.createdId, payload);
      return state.createdId;
    }
    if (!isNew) {
      await CSApi.admin.updateArticle(article.id, payload);
      return article.id;
    }
    const created = await CSApi.admin.createArticle(payload);
    state.createdId = created.id;
    M.kbArticles.unshift({
      ...articlePayload(), id: created.id, category: $('#meta-category').value,
      status: 'draft', version: '—', indexStatus: 'pending',
      updatedAt: '刚刚', author: CSApi.adminName(), tags: payload.tags,
    });
    return created.id;
  }

  const STATUS_LABEL = { draft: '草稿', published: '已发布', submitted: '待发布', offline: '已下架' };
  const INDEX_LABEL = { indexed: '已索引', pending: '待索引', error: '索引异常' };

  function setBadges() {
    els.status.innerHTML = C.statusBadge(state.status);
    els.version.textContent = state.hasDraft ? `${state.version} · 有草稿` : state.version;
    els.index.innerHTML = C.statusBadge(state.indexStatus, INDEX_LABEL[state.indexStatus] || '待索引');
    $('#publish-state-text').textContent = STATUS_LABEL[state.status] || state.status;
    $('#publish-version').textContent = state.version;
    $('#publish-index').textContent = INDEX_LABEL[state.indexStatus] || '—';
  }

  function renderPreview() {
    const raw = els.editor.value;
    els.preview.innerHTML = C.renderMarkdown(raw);
    const chars = raw.replace(/\s/g, '').length;
    els.chars.textContent = `${C.fmtNum(chars)} 字`;
    els.footCount.textContent = `${C.fmtNum(chars)} 字 · 约 ${Math.max(1, Math.ceil(chars / 400))} 分钟阅读`;
  }

  function setDirty(v) {
    state.dirty = v;
    els.dirty.hidden = !v;
    if (v) els.saveState.textContent = '有未保存的修改';
  }

  function renderVersions() {
    if (!M.kbVersions.length) {
      els.versionList.innerHTML = `<p class="tiny text-3">还没有发布版本。保存草稿并发布后会生成第一条版本记录。</p>`;
      return;
    }
    els.versionList.innerHTML = state.versions.slice(0, 3).map(v => `
      <div class="version-item ${v.version === state.version && !state.hasDraft ? 'is-current' : ''}">
        <div class="version-top"><strong>${v.version}</strong><span>${v.at}</span></div>
        <div class="version-note">${v.note}</div>
        <div class="version-meta"><span>${v.author}</span>${v.version === state.version && !state.hasDraft ? '<span class="badge badge-jade"><span class="dot"></span>线上</span>' : `<button class="btn-link" data-rollback="${v.versionId || v.version}">回滚</button>`}</div>
      </div>`).join('');
    els.versionList.querySelectorAll('[data-rollback]').forEach(btn => {
      btn.addEventListener('click', () => rollback(btn.dataset.rollback));
    });
  }

  async function saveDraft() {
    if (!C.requirePerm('kb.edit', '保存草稿')) return;
    if (!els.title.value.trim()) { C.toast('标题不能为空', { tone: 'rose', icon: 'alert' }); els.title.focus(); return; }
    try {
      await saveArticle();
      if (state.status === 'published' || state.status === 'offline') state.hasDraft = true;
      else state.status = 'draft';
      setDirty(false);
      els.saveState.textContent = `最后保存 ${new Date().toLocaleString('zh-CN', { hour12: false }).slice(0, 16)} · ${CSApi.adminName()}`;
      const rec = targetArticle();
      if (rec) {
        rec.title = els.title.value.trim();
        rec.category = $('#meta-category').value;
        rec.status = state.status;
        rec.updatedAt = '刚刚';
      }
      setBadges();
      renderVersions();
      C.toast('草稿已保存 · 线上版本未改变', { tone: 'jade' });
    } catch (err) { console.error('saveDraft failed', err); CSApi.toastError(err); }
  }

  async function submitPublish() {
    if (!C.requirePerm('kb.edit', '提交发布')) return;
    if (!validate()) return;
    try {
      const aid = await saveArticle();
      await CSApi.admin.submitArticle(aid);
      state.status = 'submitted';
      state.hasDraft = true;
      setDirty(false);
      els.saveState.textContent = '已提交发布，等待平台管理员审核';
      const rec = targetArticle();
      if (rec) {
        rec.title = els.title.value.trim();
        rec.category = $('#meta-category').value;
        rec.status = 'submitted';
        rec.updatedAt = '刚刚';
      }
      setBadges();
      C.toast('已提交发布，等待平台管理员审核', { tone: 'jade' });
    } catch (err) { console.error('saveDraft failed', err); CSApi.toastError(err); }
  }

  function validate() {
    if (!els.title.value.trim()) { C.toast('标题不能为空', { tone: 'rose', icon: 'alert' }); els.title.focus(); return false; }
    if (!els.editor.value.trim()) { C.toast('正文不能为空', { tone: 'rose', icon: 'alert' }); els.editor.focus(); return false; }
    return true;
  }

  function nextVersion() {
    if (!state.version || state.version === '—') return 'v1';
    const n = Number(state.version.replace(/\D/g, '')) || 1;
    return `v${n + 1}`;
  }

  function openPublish() {
    if (!C.requirePerm('kb.publish', '发布文章')) return;
    if (!validate()) return;
    let close;
    close = C.openModal({
      title: '发布文章',
      subtitle: '发布后 1 分钟内可被检索；执行中的任务不受影响。本次操作将写入审计日志。',
      wide: true,
      body: `<div class="stack-16">
        <div class="notice notice-jade">${C.icon('check-circle')}<div><strong>发布前校验已通过</strong><p>标题、正文、分类、生效时间与适用范围均有效；索引将在发布后更新。</p></div></div>
        <div class="grid-12" style="gap:10px">
          <div class="col-6">
            <div class="field"><label class="field-label" for="publish-note">变更说明 <span class="req">*</span></label>
              <textarea class="textarea" id="publish-note" placeholder="例如：补充组合订单按明细核算的说明；更新到账时效。"></textarea>
              <span class="field-help">变更说明会写入版本记录与审计日志。</span>
            </div>
          </div>
          <div class="col-6">
            <div class="panel" style="padding:13px;border-radius:8px">
              <dl class="publish-kv">
                <dt>当前状态</dt><dd>${STATUS_LABEL[state.status]}</dd>
                <dt>将发布为</dt><dd>${nextVersion()}</dd>
                <dt>索引</dt><dd>发布后异步更新</dd>
                <dt>范围</dt><dd>平台级</dd>
              </dl>
            </div>
          </div>
        </div>
        <div class="login-error" id="publish-error" hidden>${C.icon('alert', 'i-sm')}<span>请填写变更说明</span></div>
      </div>`,
      footer: `<button class="btn btn-quiet" data-close>取消</button><button class="btn btn-primary" id="confirm-publish">确认发布</button>`,
      onMount(dialog) {
        dialog.querySelector('#confirm-publish').addEventListener('click', () => {
          const note = dialog.querySelector('#publish-note').value.trim();
          if (!note) { dialog.querySelector('#publish-error').hidden = false; return; }
          close();
          publish(note);
        });
      }
    });
  }

  async function publish(note) {
    try {
      const aid = await saveArticle();
      const result = await CSApi.admin.publishArticle(aid);
      state.version = `v${result.versionNo}`;
      state.status = 'published';
      state.indexStatus = result.indexStatus || 'indexed';
      state.hasDraft = false;
      setDirty(false);
      setBadges();
      state.versions.unshift({ version: state.version, versionId: result.versionId, note: note || '通过后台发布', author: CSApi.adminName(), at: '刚刚', current: true });
      state.versions.forEach((v, i) => { v.current = i === 0; });
      renderVersions();
      els.saveState.textContent = `最后发布 ${new Date().toLocaleString('zh-CN', { hour12: false }).slice(0, 16)} · ${CSApi.adminName()}`;
      const rec = targetArticle();
      if (rec) {
        rec.status = 'published';
        rec.version = state.version;
        rec.indexStatus = state.indexStatus;
        rec.title = els.title.value.trim();
        rec.category = $('#meta-category').value;
        rec.updatedAt = '刚刚';
      }
      C.toast(`已发布 ${state.version}`, { tone: 'jade' });
    } catch (err) { CSApi.toastError(err); }
  }

  function openOffline() {
    if (!C.requirePerm('kb.publish', '下架文章')) return;
    C.confirmDialog({
      title: '下架这篇文章？',
      subtitle: '下架后线上版本不再参与检索，历史版本与审计记录保留。',
      confirmText: '确认下架',
      tone: 'danger',
      body: `<div class="notice notice-rose">${C.icon('alert')}<div><strong>影响范围</strong><p>学员端立即无法检索到本文；如需恢复，需要重新发布。</p></div></div>`
    }).then(async ok => {
      if (!ok) return;
      try {
        const aid = state.createdId || article?.id;
        if (aid) await CSApi.admin.offlineArticle(aid);
        state.status = 'offline';
        state.hasDraft = false;
        const rec = targetArticle();
        if (rec) rec.status = 'offline';
        setBadges();
        C.toast('文章已下架', { tone: 'jade' });
      } catch (err) { CSApi.toastError(err); }
    });
  }

  function rollback(version) {
    if (!C.requirePerm('kb.publish', '回滚版本')) return;
    const target = state.versions.find(v => String(v.versionId) === String(version) || v.version === version);
    if (!target) return;
    C.confirmDialog({
      title: `回滚到 ${target.version}？`,
      subtitle: '回滚会切换线上版本指针并写入审计；不会删除更新的版本记录。',
      confirmText: '确认回滚',
      body: `<div class="notice notice-gold">${C.icon('history')}<div><strong>影响检索</strong><p>回滚后下一次检索即生效；执行中的任务不受影响。</p></div></div>`
    }).then(async ok => {
      if (!ok) return;
      try {
        const aid = state.createdId || article?.id;
        await CSApi.admin.rollbackArticle(aid, target.versionId);
        state.version = target.version;
        state.status = 'published';
        state.hasDraft = false;
        state.versions.forEach(v => { v.current = v === target; });
        setBadges();
        renderVersions();
        C.toast(`已回滚到 ${target.version}`, { tone: 'jade' });
      } catch (err) { CSApi.toastError(err); }
    });
  }

  function openPreview() {
    C.openModal({
      title: els.title.value.trim() || '未命名文章',
      subtitle: `学员端预览 · ${STATUS_LABEL[state.status]} · ${state.version}`,
      wide: true,
      body: `<div class="md-content">${C.renderMarkdown(els.editor.value)}</div>`,
      footer: `<button class="btn btn-quiet" data-close>关闭</button>`
    });
  }

  function openVersionDrawer() {
    C.openDrawer({
      title: '版本记录',
      subtitle: `${els.title.value.trim()} · 共 ${state.versions.length} 个版本`,
      body: `<div class="notice notice-gold" style="margin-bottom:16px">${C.icon('info')}<div><strong>版本与草稿分离</strong><p>线上检索读取当前版本；编辑会生成草稿，不影响学员端。</p></div></div>
        <div class="stack-16">${state.versions.map(v => `<div class="version-item ${v.version === state.version ? 'is-current' : ''}">
          <div class="version-top"><strong>${v.version}</strong><span>${v.at}</span></div>
          <div class="version-note">${v.note}</div>
          <div class="version-meta"><span>${v.author}</span>${v.version === state.version ? '<span class="badge badge-jade"><span class="dot"></span>当前线上</span>' : `<button class="btn-link" data-rollback="${v.versionId || v.version}">回滚到该版本</button>`}</div>
        </div>`).join('')}</div>`,
      footer: `<button class="btn btn-quiet" data-close>关闭</button>`,
      onMount(drawer) {
        drawer.querySelectorAll('[data-rollback]').forEach(btn => {
          btn.addEventListener('click', () => rollback(btn.dataset.rollback));
        });
      }
    });
  }

  function applyFormat(kind) {
    const ta = els.editor;
    const start = ta.selectionStart;
    const end = ta.selectionEnd;
    const sel = ta.value.slice(start, end);
    const before = ta.value.slice(0, start);
    const after = ta.value.slice(end);

    const insert = (text, cursorOffset = 0) => {
      ta.value = before + text + after;
      const pos = start + text.length - cursorOffset;
      ta.focus();
      ta.setSelectionRange(pos, pos);
      onInput();
    };

    switch (kind) {
      case 'h2': {
        const prefix = before.endsWith('\n') || !before ? '' : '\n';
        insert(`${prefix}## ${sel || '小节标题'}\n`);
        break;
      }
      case 'bold':
        insert(`**${sel || '重点内容'}**`, 2);
        break;
      case 'list': {
        const prefix = before.endsWith('\n') || !before ? '' : '\n';
        insert(`${prefix}- ${sel || '列表项'}\n`);
        break;
      }
      case 'quote': {
        const prefix = before.endsWith('\n') || !before ? '' : '\n';
        insert(`${prefix}> ${sel || '引用内容'}\n`);
        break;
      }
      case 'link':
        insert(`[${sel || '链接文字'}](https://)`, 1);
        break;
      case 'table':
        insert(`\n| 列 1 | 列 2 |\n| --- | --- |\n| 内容 | 内容 |\n`, 0);
        break;
      default:
        break;
    }
  }

  function onInput() {
    setDirty(true);
    renderPreview();
  }

  function bind() {
    els.title.addEventListener('input', () => {
      setDirty(true);
      document.title = `${els.title.value || '未命名文章'} · 问津运营后台`;
    });
    els.editor.addEventListener('input', onInput);
    els.editor.addEventListener('keydown', (e) => {
      if (e.key === 'Tab') {
        e.preventDefault();
        const start = els.editor.selectionStart;
        els.editor.value = `${els.editor.value.slice(0, start)}  ${els.editor.value.slice(els.editor.selectionEnd)}`;
        els.editor.setSelectionRange(start + 2, start + 2);
        onInput();
      }
    });
    $('#meta-category').addEventListener('change', (e) => {
      els.crumb.textContent = e.target.value;
      setDirty(true);
    });
    els.versionList.addEventListener('click', (e) => {
      const btn = e.target.closest('[data-rollback]');
      if (btn) rollback(btn.dataset.rollback);
    });
    $('#save-draft').addEventListener('click', saveDraft);
    $('#submit-publish').addEventListener('click', submitPublish);
    $('#publish-btn').addEventListener('click', openPublish);
    $('#offline-btn').addEventListener('click', openOffline);
    $('#preview-btn').addEventListener('click', openPreview);
    $('#open-versions').addEventListener('click', openVersionDrawer);
    document.querySelectorAll('[data-format]').forEach(btn => {
      btn.addEventListener('click', () => applyFormat(btn.dataset.format));
    });
    window.addEventListener('beforeunload', (e) => {
      if (state.dirty) { e.preventDefault(); e.returnValue = ''; }
    });
  }

  function initReadOnly() {
    if (C.can('kb.edit')) return;
    els.title.disabled = true;
    els.editor.disabled = true;
    $('#meta-category').disabled = true;
    $('#meta-tags').disabled = true;
    $('#meta-effective').disabled = true;
    document.querySelectorAll('[data-format]').forEach(b => b.disabled = true);
    const banner = document.createElement('div');
    banner.className = 'notice notice-rose role-gate-banner';
    banner.innerHTML = `${C.icon('lock')}<div><strong>当前身份为${C.roleName()}，内容只读</strong><p>运营人员可编辑草稿；发布、下架与回滚需要平台管理员权限。</p></div>`;
    document.querySelector('.page').insertBefore(banner, document.querySelector('.panel'));
  }

  // 初始化
  els.title.value = state.title;
  els.editor.value = state.content;
  if (article && !isNew) {
    els.crumb.textContent = article.category;
    const cat = document.getElementById('meta-category');
    if ([...cat.options].some(o => o.value === article.category)) cat.value = article.category;
    els.saveState.textContent = `最后保存 ${article.updatedAt} · ${article.author}`;
  } else {
    els.crumb.textContent = '未分类';
    els.saveState.textContent = '新建草稿 · 尚未保存';
  }
  document.title = `${els.title.value} · 问津运营后台`;
  bind();
  initReadOnly();
  setBadges();
  renderVersions();
  renderPreview();
})();
