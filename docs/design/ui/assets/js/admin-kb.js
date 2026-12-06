/* 问津 · 知识库列表 */
(async function () {
  'use strict';
  const C = window.CS;
  const M = window.MOCK;
  if (window.CSApi) await CSApi.bootAdmin('kb');
  const { $ } = C;

  let category = 'all';
  let status = 'all';
  let query = '';

  function renderCategories() {
    const roots = M.kbCategories;
    const total = roots.reduce((sum, c) => sum + c.count, 0);
    const html = [`<button class="category-item ${category === 'all' ? 'is-active' : ''}" data-category="all">
      ${C.icon('book', 'i-sm')}<span>全部文章</span><span class="n">${total}</span>
    </button>`];
    roots.forEach(cat => {
      html.push(`<button class="category-item ${category === cat.name ? 'is-active' : ''}" data-category="${cat.name}">
        ${C.icon('file', 'i-sm')}<span>${cat.name}</span><span class="n">${cat.count}</span>
      </button>`);
      (cat.children || []).forEach(child => {
        html.push(`<button class="category-item is-child ${category === cat.name + ' / ' + child.name ? 'is-active' : ''}" data-category="${cat.name} / ${child.name}">
          ${C.icon('file', 'i-sm')}<span>${child.name}</span><span class="n">${child.count}</span>
        </button>`);
      });
    });
    $('#category-list').innerHTML = html.join('');
  }

  function filtered() {
    return M.kbArticles.filter(a => {
      if (status !== 'all' && a.status !== status) return false;
      if (category !== 'all' && !a.category.startsWith(category)) return false;
      if (query && !(`${a.title} ${a.category} ${a.tags.join(' ')}`.toLowerCase().includes(query.toLowerCase()))) return false;
      return true;
    });
  }

  function renderTable() {
    const list = filtered();
    $('#kb-filter-note').textContent = `共 ${list.length} 条数据`;
    const total = M.kbArticles.length;
    $('#kb-count').textContent = list.length
      ? `显示 1–${list.length} 条，共 ${category === 'all' && status === 'all' && !query ? total : list.length} 条`
      : '没有匹配的文章';
    $('#kb-body').innerHTML = list.map(a => `
      <tr>
        <td>
          <div class="cell-title"><a href="admin-kb-edit.html?id=${a.id}" style="display:inline-block">${a.title}</a></div>
          <div class="cell-sub">${a.category}</div>
        </td>
        <td>${C.statusBadge(a.status)}</td>
        <td><span class="version-tag">${a.version}</span></td>
        <td>${C.statusBadge(a.indexStatus, a.indexStatus === 'indexed' ? '已索引' : a.indexStatus === 'pending' ? '待索引' : '索引异常')}</td>
        <td><div class="tiny" style="color:var(--text-3)">${a.updatedAt}</div><div class="cell-sub">${a.author}</div></td>
        <td class="cell-actions">
          <a class="icon-btn" href="admin-kb-edit.html?id=${a.id}" title="编辑草稿" aria-label="编辑 ${a.title}">${C.icon('edit', 'i-sm')}</a>
          <button class="icon-btn" data-copy-id="${a.id}" title="复制为新草稿" aria-label="复制 ${a.title}">${C.icon('copy', 'i-sm')}</button>
          <button class="icon-btn" data-version-id="${a.id}" title="版本记录" aria-label="查看 ${a.title} 的版本">${C.icon('history', 'i-sm')}</button>
        </td>
      </tr>`).join('');

    if (!list.length) {
      $('#kb-body').innerHTML = `<tr><td colspan="6"><div class="empty">
        <div class="empty-mark">${C.icon('search')}</div>
        <h4>没有找到匹配的文章</h4>
        <p>尝试更换关键词、分类或状态；也可以新建一篇草稿。</p>
      </div></td></tr>`;
    }
  }

  async function openVersions(article) {
    let versions = [];
    if (window.CSApi && CSApi.live.admin) {
      try {
        const rows = await CSApi.admin.articleVersions(article.id);
        versions = (rows || []).map(v => ({
          version: `v${v.versionNo}`, versionId: v.id, note: v.changeNote || '',
          author: v.createdBy ? `#${v.createdBy}` : '—', at: CSApi.fmt(v.createdAt),
          current: v.id === article.currentVersionId,
        }));
      } catch (err) { CSApi.toastError(err); return; }
    } else {
      versions = [{ version: article.version, note: '当前线上版本。', author: article.author, at: article.updatedAt, current: true }];
    }
    C.openDrawer({
      title: `版本记录 · ${article.title}`,
      subtitle: `文章 #${article.id} · 线上版本 ${article.version}`,
      body: `<div class="notice notice-gold" style="margin-bottom:16px">${C.icon('info')}<div><strong>草稿与线上版本分离</strong><p>编辑已发布文章会创建草稿版本，线上仍使用当前版本；发布时才切换指针。</p></div></div>
        <div class="stack-16">${versions.map(v => `<div class="version-item ${v.current ? 'is-current' : ''}">
          <div class="version-top"><strong>${v.version}</strong><span>${v.at}</span></div>
          <div class="version-note">${v.note}</div>
          <div class="version-meta"><span>${v.author}</span>${v.current ? '<span class="badge badge-jade"><span class="dot"></span>当前线上</span>' : `<button class="btn-link" data-rollback="${v.versionId}" data-version-label="${v.version}" data-gate="kb.publish">回滚到此版本</button>`}</div>
        </div>`).join('')}</div>`,
      footer: `<button class="btn btn-quiet" data-close>关闭</button>`,
      onMount(drawer, close) {
        drawer.querySelectorAll('[data-rollback]').forEach(btn => {
          btn.addEventListener('click', () => {
            if (!C.requirePerm('kb.publish', '回滚版本')) return;
            C.confirmDialog({
              title: `回滚到 ${btn.dataset.versionLabel}？`,
              subtitle: '回滚会切换线上版本指针并写入审计日志；不会删除更新的版本记录。',
              confirmText: '确认回滚',
              body: `<div class="notice notice-gold">${C.icon('history')}<div><strong>影响检索</strong><p>回滚后下一次检索即生效，执行中的任务不受影响。</p></div></div>`
            }).then(async ok => {
              if (!ok) return;
              try {
                await CSApi.admin.rollbackArticle(article.id, Number(btn.dataset.rollback));
                C.toast(`已回滚到 ${btn.dataset.versionLabel}`, { tone: 'jade' });
                close();
                await CSApi.bootAdmin('kb');
                renderTable();
              } catch (err) { CSApi.toastError(err); }
            });
          });
        });
      }
    });
  }

  async function copyArticle(id) {
    if (!C.requirePerm('kb.edit', '复制文章')) return;
    if (window.CSApi && CSApi.live.admin) {
      try {
        await CSApi.admin.copyArticle(Number(id));
        await CSApi.bootAdmin('kb');
        renderCategories();
        renderTable();
        C.toast('已复制为新草稿', { tone: 'jade' });
      } catch (err) { CSApi.toastError(err); }
      return;
    }
    C.toast('后端未连接，无法复制文章', { tone: 'rose', icon: 'alert' });
  }

  function bind() {
    $('#category-list').addEventListener('click', (e) => {
      const btn = e.target.closest('[data-category]');
      if (!btn) return;
      category = btn.dataset.category;
      renderCategories();
      renderTable();
    });

    $('#kb-search').addEventListener('input', C.debounce((e) => {
      query = e.target.value.trim();
      renderTable();
    }, 140));

    $('#kb-status').addEventListener('change', (e) => {
      status = e.target.value;
      renderTable();
    });

    $('#kb-body').addEventListener('click', (e) => {
      const copyBtn = e.target.closest('[data-copy-id]');
      if (copyBtn) { copyArticle(copyBtn.dataset.copyId); return; }
      const verBtn = e.target.closest('[data-version-id]');
      if (verBtn) {
        const article = M.kbArticles.find(a => a.id === Number(verBtn.dataset.versionId));
        if (article) openVersions(article);
      }
    });
  }

  bind();
  renderCategories();
  renderTable();
})();
