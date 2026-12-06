/* =========================================================================
   问津 · 运营后台壳层：侧栏、顶栏、权限闸门、全局搜索、通知
   ========================================================================= */
(function () {
  'use strict';
  const C = window.CS;

  const NAV = [
    { group: '概览', items: [
      { page: 'dashboard', label: '运营概览', icon: 'layout', href: 'admin-dashboard.html', perm: 'metrics.view' }
    ] },
    { group: '内容', items: [
      { page: 'kb', label: '知识库', icon: 'book', href: 'admin-kb.html', perm: 'kb.edit', count: '42' },
      { page: 'faq', label: 'FAQ 管理', icon: 'message', href: 'admin-faq.html', perm: 'faq.edit', count: '78' }
    ] },
    { group: '对话', items: [
      { page: 'flows', label: '任务流程', icon: 'git', href: 'admin-flows.html', perm: 'flow.edit', count: '6' },
      { page: 'sessions', label: '会话与轨迹', icon: 'terminal', href: 'admin-sessions.html', perm: 'sessions.view', count: '12.4k' }
    ] },
    { group: '系统', items: [
      { page: 'models', label: '模型配置', icon: 'cpu', href: 'admin-models.html', perm: 'model.edit' },
      { page: 'audit', label: '审计日志', icon: 'shield', href: 'admin-audit.html', perm: 'audit.view' },
      { page: 'users', label: '后台账号', icon: 'users', href: 'admin-users.html', perm: 'users.manage' }
    ] }
  ];

  const ALL_PAGES = [
    { label: '运营概览', href: 'admin-dashboard.html', perm: 'metrics.view', group: '概览' },
    { label: '知识库', href: 'admin-kb.html', perm: 'kb.edit', group: '内容' },
    { label: 'FAQ 管理', href: 'admin-faq.html', perm: 'faq.edit', group: '内容' },
    { label: '任务流程', href: 'admin-flows.html', perm: 'flow.edit', group: '对话' },
    { label: '会话与轨迹', href: 'admin-sessions.html', perm: 'sessions.view', group: '对话' },
    { label: '模型配置', href: 'admin-models.html', perm: 'model.edit', group: '系统' },
    { label: '审计日志', href: 'admin-audit.html', perm: 'audit.view', group: '系统' },
    { label: '后台账号', href: 'admin-users.html', perm: 'users.manage', group: '系统' },
    { label: '学员对话页', href: 'student.html', perm: null, group: '演示' },
    { label: '调试面板', href: 'debug.html', perm: null, group: '演示' },
    { label: '原型索引', href: 'index.html', perm: null, group: '演示' }
  ];

  const ADMIN_NAMES = {
    admin: { name: '姜晚', avatar: '姜' },
    operator: { name: '苏叶', avatar: '苏' },
    auditor: { name: '顾清', avatar: '顾' }
  };

  let rendered = false;
  function renderShell() {
    if (rendered) return;
    rendered = true;
    if (window.CSApi && !CSApi.isAdminLoggedIn()) {
      const next = encodeURIComponent(location.pathname.split('/').pop() + location.search);
      location.replace(`admin-login.html?next=${next}`);
      return;
    }
    const body = document.body;
    const page = body.dataset.page || 'dashboard';
    const title = body.dataset.title || '运营后台';
    const role = C.getRole();
    const liveUser = window.CSApi ? CSApi.adminUser() : null;
    const adminMe = liveUser
      ? { name: liveUser.displayName || liveUser.username || '管理员', avatar: (liveUser.displayName || liveUser.username || '管').slice(0, 1) }
      : (ADMIN_NAMES[role] || ADMIN_NAMES.admin);

    const sidebar = document.getElementById('sidebar');
    const topbar = document.getElementById('topbar');
    if (!sidebar || !topbar) return;

    const groups = NAV.map(group => {
      const items = group.items.filter(item => !item.perm || C.can(item.perm, role));
      if (!items.length) return '';
      return `<div class="nav-group">
        <div class="nav-label">${group.group}</div>
        ${items.map(item => `<a class="nav-item ${item.page === page ? 'is-active' : ''}" href="${item.href}" data-nav="${item.page}">
          ${C.icon(item.icon)}<span>${item.label}</span>
          ${item.count ? `<span class="nav-count">${item.count}</span>` : ''}
        </a>`).join('')}
      </div>`;
    }).join('');

    sidebar.innerHTML = `
      <a class="brand" href="admin-dashboard.html" aria-label="问津运营后台">
        <span class="brand-seal">津</span>
        <span class="brand-text"><strong>问津</strong><span>运营后台</span></span>
      </a>
      <div class="sidebar-scroll">
        <a class="nav-new" href="admin-kb-edit.html">
          ${C.icon('plus', 'i-sm')}<span>新建知识文章</span><kbd>N</kbd>
        </a>
        <nav class="nav" aria-label="后台导航">${groups}</nav>
        <div class="sidebar-status">
          <div class="status-row"><span class="dot dot-jade"></span><span>主模型</span><b>正常</b></div>
          <div class="status-row"><span class="dot dot-gold"></span><span>知识索引</span><b>1 异常</b></div>
          <div class="status-row"><span class="dot dot-jade"></span><span>edu-data</span><b>正常</b></div>
        </div>
      </div>
      <div class="sidebar-foot">
        <div class="user-mini">
          <span class="avatar avatar-sm">${adminMe.avatar}</span>
          <div class="user-mini-text"><strong>${adminMe.name}</strong><span>${C.roleName(role)}</span></div>
          <a class="icon-btn" href="admin-login.html" id="admin-logout" title="退出登录" aria-label="退出登录">${C.icon('logout', 'i-sm')}</a>
        </div>
      </div>`;

    const roleOptions = Object.entries(C.ROLES).map(([key, val]) =>
      `<option value="${key}" ${key === role ? 'selected' : ''}>${val.name}</option>`).join('');

    topbar.innerHTML = `
      <div class="topbar-left">
        <div class="crumb">
          <span>运营后台</span>
          <span class="crumb-sep">/</span>
          <strong>${title}</strong>
        </div>
        <span class="topbar-date">${C.icon('calendar', 'i-sm')} ${dateLabel()}</span>
      </div>
      <div class="topbar-right">
        <button class="search-trigger" data-search aria-label="全局搜索">
          ${C.icon('search', 'i-sm')}<span>搜索页面或功能</span><kbd>/</kbd>
        </button>
        <button class="icon-btn notif-btn" data-notif aria-label="通知">
          ${C.icon('message')}<span class="notif-dot"></span>
        </button>
        <a class="topbar-link" href="student.html">${C.icon('external', 'i-sm')}<span>学员演示</span></a>
        <span class="topbar-divider"></span>
        ${window.CSApi && CSApi.isAdminLoggedIn()
          ? `<span class="role-picker" title="当前后台账号角色"><span>角色</span><strong style="font-size:11px;color:var(--text-2)">${C.roleName(role)}</strong></span>`
          : `<label class="role-picker" title="切换演示身份以查看 RBAC 效果">
              <span>身份</span>
              <select id="role-switch" aria-label="切换演示身份">${roleOptions}</select>
            </label>`}
        <span class="avatar" title="当前账号">${adminMe.avatar}</span>
      </div>`;

    document.getElementById('role-switch')?.addEventListener('change', (e) => {
      C.setRole(e.target.value);
      location.reload();
    });
    document.getElementById('admin-logout')?.addEventListener('click', (e) => {
      e.preventDefault();
      if (window.CSApi) CSApi.logoutAdmin();
      else location.href = 'admin-login.html';
    });

    document.querySelector('[data-search]')?.addEventListener('click', openSearch);
    document.querySelector('[data-notif]')?.addEventListener('click', openNotifications);

    initGates();
  }

  function dateLabel() {
    const d = new Date();
    const week = ['周日','周一','周二','周三','周四','周五','周六'][d.getDay()];
    return `${d.getFullYear()} 年 ${d.getMonth() + 1} 月 ${d.getDate()} 日 · ${week}`;
  }

  function initGates() {
    C.$$('[data-gate]').forEach(el => {
      const perm = el.dataset.gate;
      if (C.can(perm)) return;
      el.classList.add('is-gated');
      el.setAttribute('aria-disabled', 'true');
      if (el.tagName === 'BUTTON' || el.tagName === 'A') {
        el.addEventListener('click', (e) => {
          e.preventDefault();
          e.stopImmediatePropagation();
          const label = el.dataset.gateLabel || (el.textContent || '').trim() || '执行该操作';
          C.requirePerm(perm, label);
        }, true);
      }
    });
  }

  function openSearch() {
    const role = C.getRole();
    const pages = ALL_PAGES.filter(p => !p.perm || C.can(p.perm, role));
    const close = C.openModal({
      title: '快速前往',
      subtitle: '搜索页面与功能；按 Esc 关闭。',
      className: 'command-dialog',
      body: `<div class="command-search">${C.icon('search')}<input class="input" id="command-input" placeholder="输入页面名称，例如「知识库」" autofocus></div>
        <div class="command-list" id="command-list">${commandRows(pages, '')}</div>`,
      onMount(dialog) {
        const input = dialog.querySelector('#command-input');
        const list = dialog.querySelector('#command-list');
        input.addEventListener('input', () => { list.innerHTML = commandRows(pages, input.value.trim()); bind(); });
        function bind() {
          C.$$('[data-command-href]', list).forEach(a => {
            a.addEventListener('click', () => { location.href = a.dataset.commandHref; });
          });
        }
        input.addEventListener('keydown', (e) => {
          if (e.key === 'Enter') {
            const first = list.querySelector('[data-command-href]');
            if (first) location.href = first.dataset.commandHref;
          }
        });
        bind();
        setTimeout(() => input.focus(), 40);
      }
    });
  }

  function commandRows(pages, query) {
    const q = query.toLowerCase();
    const filtered = pages.filter(p => !q || p.label.toLowerCase().includes(q) || p.group.toLowerCase().includes(q));
    if (!filtered.length) return `<div class="command-empty">没有匹配的页面</div>`;
    let last = '';
    return filtered.map(p => {
      const groupLabel = p.group !== last ? `<div class="command-group">${p.group}</div>` : '';
      last = p.group;
      return `${groupLabel}<a class="command-row" href="${p.href}" data-command-href="${p.href}">
        <span>${p.label}</span>${C.icon('chevron-right', 'i-sm')}
      </a>`;
    }).join('');
  }

  function openNotifications() {
    const items = [
      { icon: 'alert', tone: 'rose', title: '知识索引异常', text: 'KB #308「服务工单的处理时效与进度查询」索引失败，检索时已跳过。', href: 'admin-kb.html', action: '去处理' },
      { icon: 'cpu', tone: 'gold', title: '模型降级 23 次', text: '今日主模型超时后切换至降级模型，未影响会话完成率。', href: 'admin-models.html', action: '查看配置' },
      { icon: 'shield', tone: 'rose', title: '权限拒绝 1 次', text: '运营账号苏叶尝试发布 FAQ #802，已写入审计日志。', href: 'admin-audit.html', action: '查看审计' }
    ];
    const close = C.openDrawer({
      title: '通知',
      subtitle: '系统与运营提醒 · 全部已读',
      body: `<div class="notif-list">${items.map(item => `
        <a class="notif-item" href="${item.href}">
          <span class="notif-icon notif-${item.tone}">${C.icon(item.icon)}</span>
          <div class="notif-text">
            <div class="notif-title"><strong>${item.title}</strong><span class="tag">刚刚</span></div>
            <p>${item.text}</p>
            <span class="notif-action">${item.action} ${C.icon('chevron-right', 'i-sm')}</span>
          </div>
        </a>`).join('')}</div>`,
      footer: `<button class="btn btn-quiet" data-close>关闭</button>`
    });
  }

  // 键盘快捷键：/ 打开搜索，N 新建知识文章
  document.addEventListener('keydown', (e) => {
    const typing = /INPUT|TEXTAREA|SELECT/.test(document.activeElement.tagName) || document.activeElement.isContentEditable;
    if (e.key === '/' && !typing && !document.querySelector('.overlay')) {
      e.preventDefault();
      openSearch();
    }
    if ((e.key === 'n' || e.key === 'N') && !typing && !document.querySelector('.overlay') && !e.metaKey && !e.ctrlKey && !e.altKey) {
      e.preventDefault();
      location.href = 'admin-kb-edit.html?new=1';
    }
  });

  document.addEventListener('DOMContentLoaded', renderShell);
  if (document.readyState !== 'loading') renderShell();
})();
