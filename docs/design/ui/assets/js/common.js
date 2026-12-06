/* =========================================================================
   问津 · 公共脚本：图标、弹窗、Toast、权限、格式化、Markdown
   ========================================================================= */
(function () {
  'use strict';

  /* ---------------------------------------------------------------------
     图标精灵
     --------------------------------------------------------------------- */
  const SPRITE = `
  <svg width="0" height="0" style="position:absolute" aria-hidden="true" focusable="false">
    <defs>
      <symbol id="i-spark" viewBox="0 0 24 24"><path d="M12 3.5c.6 4.2 2.8 6.4 7 7-4.2.6-6.4 2.8-7 7-.6-4.2-2.8-6.4-7-7 4.2-.6 6.4-2.8 7-7Z"/><path d="M19 16.5c.25 1.65 1.1 2.5 2.75 2.75-1.65.25-2.5 1.1-2.75 2.75-.25-1.65-1.1-2.5-2.75-2.75 1.65-.25 2.5-1.1 2.75-2.75Z"/></symbol>
      <symbol id="i-plus" viewBox="0 0 24 24"><path d="M12 5v14M5 12h14"/></symbol>
      <symbol id="i-search" viewBox="0 0 24 24"><circle cx="11" cy="11" r="6.5"/><path d="m16 16 4 4"/></symbol>
      <symbol id="i-send" viewBox="0 0 24 24"><path d="M4.5 11.5 20 4l-5.5 16-3.2-6.3-6.8-2.2Z"/><path d="m11.3 13.7 4.2-4.2"/></symbol>
      <symbol id="i-paperclip" viewBox="0 0 24 24"><path d="m9 12.5 5.7-5.7a3 3 0 0 1 4.3 4.3l-7.4 7.4a5 5 0 0 1-7.1-7.1l7-7"/></symbol>
      <symbol id="i-chevron-down" viewBox="0 0 24 24"><path d="m6 9 6 6 6-6"/></symbol>
      <symbol id="i-chevron-left" viewBox="0 0 24 24"><path d="m15 6-6 6 6 6"/></symbol>
      <symbol id="i-chevron-right" viewBox="0 0 24 24"><path d="m9 6 6 6-6 6"/></symbol>
      <symbol id="i-arrow-left" viewBox="0 0 24 24"><path d="M19 12H5"/><path d="m11 6-6 6 6 6"/></symbol>
      <symbol id="i-arrow-up-right" viewBox="0 0 24 24"><path d="M7 17 17 7"/><path d="M8 7h9v9"/></symbol>
      <symbol id="i-message" viewBox="0 0 24 24"><path d="M20 12a7.5 7.5 0 0 1-7.5 7.5H6l-3 2v-9.5A7.5 7.5 0 0 1 10.5 4h2A7.5 7.5 0 0 1 20 11.5Z"/></symbol>
      <symbol id="i-book" viewBox="0 0 24 24"><path d="M4.5 5.5A3 3 0 0 1 7.5 3H20v16H7.5a3 3 0 0 0-3 3V5.5Z"/><path d="M4.5 19A3 3 0 0 1 7.5 16H20"/><path d="M8.5 7.5h7"/></symbol>
      <symbol id="i-layout" viewBox="0 0 24 24"><rect x="3.5" y="4" width="17" height="16" rx="2"/><path d="M3.5 9.5h17M9.5 9.5V20"/></symbol>
      <symbol id="i-git" viewBox="0 0 24 24"><circle cx="6" cy="5" r="2.2"/><circle cx="18" cy="7" r="2.2"/><circle cx="9" cy="19" r="2.2"/><path d="M6 7.2v5.3A3.5 3.5 0 0 0 9.5 16H15a3 3 0 0 0 3-3V9.2"/><path d="M6 12.5h3.5"/></symbol>
      <symbol id="i-cpu" viewBox="0 0 24 24"><rect x="7" y="7" width="10" height="10" rx="2"/><path d="M9.5 3v4M14.5 3v4M9.5 17v4M14.5 17v4M3 9.5h4M3 14.5h4M17 9.5h4M17 14.5h4"/><rect x="10.5" y="10.5" width="3" height="3" rx=".5"/></symbol>
      <symbol id="i-shield" viewBox="0 0 24 24"><path d="M12 3 19 6v5.5c0 4.2-2.7 7.6-7 9.5-4.3-1.9-7-5.3-7-9.5V6l7-3Z"/><path d="m9 12 2.2 2.2L15.5 10"/></symbol>
      <symbol id="i-users" viewBox="0 0 24 24"><circle cx="9" cy="8" r="3"/><path d="M3.5 20a5.5 5.5 0 0 1 11 0"/><path d="M16 5.5a3 3 0 0 1 0 5.8"/><path d="M17.5 14.4a5.5 5.5 0 0 1 3 5.6"/></symbol>
      <symbol id="i-user" viewBox="0 0 24 24"><circle cx="12" cy="8" r="3.5"/><path d="M5 20a7 7 0 0 1 14 0"/></symbol>
      <symbol id="i-logout" viewBox="0 0 24 24"><path d="M14 4h4a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2h-4"/><path d="M10 8 6 12l4 4"/><path d="M6 12h10"/></symbol>
      <symbol id="i-close" viewBox="0 0 24 24"><path d="m6 6 12 12M18 6 6 18"/></symbol>
      <symbol id="i-check" viewBox="0 0 24 24"><path d="m5 12.5 4.5 4.5L19 7.5"/></symbol>
      <symbol id="i-check-circle" viewBox="0 0 24 24"><circle cx="12" cy="12" r="8.5"/><path d="m8.5 12 2.4 2.4 4.8-5"/></symbol>
      <symbol id="i-alert" viewBox="0 0 24 24"><path d="M12 4 21 20H3L12 4Z"/><path d="M12 9v5"/><path d="M12 17.2v.1"/></symbol>
      <symbol id="i-info" viewBox="0 0 24 24"><circle cx="12" cy="12" r="8.5"/><path d="M12 11v5"/><path d="M12 8v.1"/></symbol>
      <symbol id="i-clock" viewBox="0 0 24 24"><circle cx="12" cy="12" r="8.5"/><path d="M12 7.5V12l3 2"/></symbol>
      <symbol id="i-download" viewBox="0 0 24 24"><path d="M12 4v11"/><path d="m7.5 10.5 4.5 4.5 4.5-4.5"/><path d="M5 20h14"/></symbol>
      <symbol id="i-upload" viewBox="0 0 24 24"><path d="M12 16V5"/><path d="m7.5 9.5 4.5-4.5 4.5 4.5"/><path d="M5 20h14"/></symbol>
      <symbol id="i-filter" viewBox="0 0 24 24"><path d="M4 5h16l-6.2 7.2V19l-3.6 1v-7.8L4 5Z"/></symbol>
      <symbol id="i-copy" viewBox="0 0 24 24"><rect x="9" y="9" width="11" height="11" rx="2"/><path d="M15 5.5A1.5 1.5 0 0 0 13.5 4H6a2 2 0 0 0-2 2v7.5A1.5 1.5 0 0 0 5.5 15"/></symbol>
      <symbol id="i-refresh" viewBox="0 0 24 24"><path d="M20 11a8 8 0 1 0-2.3 6"/><path d="M20 5v6h-6"/></symbol>
      <symbol id="i-external" viewBox="0 0 24 24"><path d="M13 5h6v6"/><path d="M19 5 10 14"/><path d="M18 14v4a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h4"/></symbol>
      <symbol id="i-terminal" viewBox="0 0 24 24"><rect x="3" y="4.5" width="18" height="15" rx="2"/><path d="m7 9 3 3-3 3M12.5 15H17"/></symbol>
      <symbol id="i-more" viewBox="0 0 24 24"><circle cx="5" cy="12" r="1"/><circle cx="12" cy="12" r="1"/><circle cx="19" cy="12" r="1"/></symbol>
      <symbol id="i-edit" viewBox="0 0 24 24"><path d="M4 20h4.5L20 8.5 15.5 4 4 15.5V20Z"/><path d="m13.5 6 4.5 4.5"/></symbol>
      <symbol id="i-trash" viewBox="0 0 24 24"><path d="M4 7h16"/><path d="M9 7V4.5h6V7"/><path d="M6 7l1 13h10l1-13"/><path d="M10 11v5M14 11v5"/></symbol>
      <symbol id="i-eye" viewBox="0 0 24 24"><path d="M3 12s3.2-6 9-6 9 6 9 6-3.2 6-9 6-9-6-9-6Z"/><circle cx="12" cy="12" r="2.5"/></symbol>
      <symbol id="i-play" viewBox="0 0 24 24"><path d="M7 4.5 19 12 7 19.5v-15Z"/></symbol>
      <symbol id="i-pause" viewBox="0 0 24 24"><path d="M8 5v14M16 5v14"/></symbol>
      <symbol id="i-lock" viewBox="0 0 24 24"><rect x="5" y="10" width="14" height="10" rx="2"/><path d="M8 10V7a4 4 0 0 1 8 0v3"/><path d="M12 14v2.5"/></symbol>
      <symbol id="i-phone" viewBox="0 0 24 24"><path d="M7 4h3l1.5 4-2 1.5a12 12 0 0 0 5 5L16 12.5l4 1.5v3a2 2 0 0 1-2.2 2A16.5 16.5 0 0 1 5 6.2 2 2 0 0 1 7 4Z"/></symbol>
      <symbol id="i-calendar" viewBox="0 0 24 24"><rect x="4" y="5.5" width="16" height="15" rx="2"/><path d="M4 10h16M8 3.5v4M16 3.5v4"/></symbol>
      <symbol id="i-tag" viewBox="0 0 24 24"><path d="M4 4h7l9 9-7 7-9-9V4Z"/><circle cx="8" cy="8" r="1.2"/></symbol>
      <symbol id="i-file" viewBox="0 0 24 24"><path d="M6 3h8l4 4v14H6V3Z"/><path d="M14 3v5h4"/><path d="M9 12h6M9 16h6"/></symbol>
      <symbol id="i-history" viewBox="0 0 24 24"><path d="M4 12a8 8 0 1 0 2.3-5.7"/><path d="M4 4v5h5"/><path d="M12 8v4.5l3 1.8"/></symbol>
      <symbol id="i-star" viewBox="0 0 24 24"><path d="m12 3.8 2.5 5.1 5.6.8-4 3.9.9 5.6-5-2.7-5 2.7.9-5.6-4-3.9 5.6-.8L12 3.8Z"/></symbol>
      <symbol id="i-sliders" viewBox="0 0 24 24"><path d="M4 7h10M18 7h2M4 17h2M10 17h10"/><circle cx="16" cy="7" r="2"/><circle cx="8" cy="17" r="2"/></symbol>
      <symbol id="i-chart" viewBox="0 0 24 24"><path d="M4 20V4"/><path d="M4 20h16"/><path d="M8 16v-5M12 16V7M16 16v-3"/></symbol>
      <symbol id="i-card" viewBox="0 0 24 24"><rect x="4" y="5" width="16" height="14" rx="2"/><path d="M4 9h16"/><path d="M7 14h4"/></symbol>
      <symbol id="i-link" viewBox="0 0 24 24"><path d="M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1.2 1.2"/><path d="M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1.2-1.2"/></symbol>
      <symbol id="i-mail" viewBox="0 0 24 24"><rect x="3.5" y="5.5" width="17" height="13" rx="2"/><path d="m4.5 7 7.5 5.5L19.5 7"/></symbol>
      <symbol id="i-graduation" viewBox="0 0 24 24"><path d="m3 9 9-4.5L21 9l-9 4.5L3 9Z"/><path d="M7 11.2V16c2.8 1.8 7.2 1.8 10 0v-4.8"/><path d="M21 9v5"/></symbol>
      <symbol id="i-sun" viewBox="0 0 24 24"><circle cx="12" cy="12" r="4"/><path d="M12 3v2M12 19v2M3 12h2M19 12h2M5.6 5.6l1.4 1.4M17 17l1.4 1.4M18.4 5.6 17 7M7 17l-1.4 1.4"/></symbol>
      <symbol id="i-moon" viewBox="0 0 24 24"><path d="M20 14.5A8.5 8.5 0 0 1 9.5 4a8.5 8.5 0 1 0 10.5 10.5Z"/></symbol>
      <symbol id="i-globe" viewBox="0 0 24 24"><circle cx="12" cy="12" r="8.5"/><path d="M3.5 12h17"/><path d="M12 3.5c2.3 2.3 3.5 5.2 3.5 8.5S14.3 18.2 12 20.5C9.7 18.2 8.5 15.3 8.5 12S9.7 5.8 12 3.5Z"/></symbol>
      <symbol id="i-flag" viewBox="0 0 24 24"><path d="M5 21V4"/><path d="M5 5h11l-1.5 3L16 11H5"/></symbol>
      <symbol id="i-grid" viewBox="0 0 24 24"><rect x="4" y="4" width="6" height="6" rx="1"/><rect x="14" y="4" width="6" height="6" rx="1"/><rect x="4" y="14" width="6" height="6" rx="1"/><rect x="14" y="14" width="6" height="6" rx="1"/></symbol>
    </defs>
  </svg>`;
  document.body.insertAdjacentHTML('afterbegin', SPRITE);

  /* ---------------------------------------------------------------------
     基础工具
     --------------------------------------------------------------------- */
  const $ = (sel, root = document) => root.querySelector(sel);
  const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));

  function icon(name, cls = '') {
    return `<svg class="i ${cls}" aria-hidden="true"><use href="#i-${name}"></use></svg>`;
  }

  function escapeHtml(str) {
    return String(str ?? '')
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;');
  }

  function uid(prefix = 'id') {
    return `${prefix}-${Math.random().toString(36).slice(2, 9)}`;
  }

  function debounce(fn, wait = 180) {
    let t;
    return (...args) => {
      clearTimeout(t);
      t = setTimeout(() => fn(...args), wait);
    };
  }

  function fmtNum(n) {
    if (n === null || n === undefined) return '—';
    return Number(n).toLocaleString('zh-CN');
  }

  function fmtPct(n, digits = 1) {
    return `${Number(n).toFixed(digits)}%`;
  }

  function fmtMoney(n) {
    return `¥${Number(n).toLocaleString('zh-CN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
  }

  function fmtDate(iso) {
    if (!iso) return '—';
    const d = new Date(iso);
    if (Number.isNaN(d.getTime())) return iso;
    return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
  }

  function fmtTime(iso) {
    if (!iso) return '—';
    const d = new Date(iso);
    if (Number.isNaN(d.getTime())) return iso;
    return `${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`;
  }

  function fmtDateTime(iso) {
    if (!iso) return '—';
    if (typeof iso === 'string' && /^\d{4}-\d{2}-\d{2} \d{2}:\d{2}/.test(iso)) return iso.slice(0, 16);
    return `${fmtDate(iso)} ${fmtTime(iso)}`;
  }

  function parseQuery() {
    return Object.fromEntries(new URLSearchParams(location.search));
  }

  function store(key, value) {
    try { sessionStorage.setItem(key, JSON.stringify(value)); } catch (e) { /* noop */ }
  }
  function read(key, fallback = null) {
    try {
      const raw = sessionStorage.getItem(key);
      return raw === null ? fallback : JSON.parse(raw);
    } catch (e) { return fallback; }
  }
  function remove(key) {
    try { sessionStorage.removeItem(key); } catch (e) { /* noop */ }
  }

  function scrollToBottom(el, smooth = true) {
    if (!el) return;
    el.scrollTo({ top: el.scrollHeight, behavior: smooth ? 'smooth' : 'auto' });
  }

  function copyText(text) {
    const done = () => toast('已复制到剪贴板', { icon: 'check' });
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(done).catch(() => fallbackCopy(text, done));
    } else {
      fallbackCopy(text, done);
    }
  }
  function fallbackCopy(text, done) {
    const ta = document.createElement('textarea');
    ta.value = text;
    ta.style.position = 'fixed';
    ta.style.opacity = '0';
    document.body.appendChild(ta);
    ta.select();
    try { document.execCommand('copy'); done(); } catch (e) { toast('复制失败，请手动选中', { tone: 'rose', icon: 'alert' }); }
    ta.remove();
  }

  /* ---------------------------------------------------------------------
     权限（演示）
     --------------------------------------------------------------------- */
  const ROLE_KEY = 'cs.role';
  const ROLES = {
    admin: { name: '平台管理员', short: '管理员' },
    operator: { name: '运营人员', short: '运营' },
    auditor: { name: '审计 / 只读', short: '审计' }
  };
  const PERMS = {
    admin: ['kb.edit', 'kb.publish', 'faq.edit', 'faq.publish', 'flow.edit', 'flow.publish', 'model.edit', 'users.manage', 'audit.view', 'metrics.view', 'sessions.view', 'session.delete'],
    operator: ['kb.edit', 'faq.edit', 'flow.edit', 'metrics.view', 'sessions.view'],
    auditor: ['metrics.view', 'sessions.view', 'audit.view']
  };

  function getRole() {
    const r = read(ROLE_KEY, 'admin');
    return ROLES[r] ? r : 'admin';
  }
  function setRole(role) {
    if (!ROLES[role]) return;
    store(ROLE_KEY, role);
    document.dispatchEvent(new CustomEvent('cs:rolechange', { detail: { role } }));
  }
  function roleName(role = getRole()) { return ROLES[role]?.name || '平台管理员'; }
  function roleShort(role = getRole()) { return ROLES[role]?.short || '管理员'; }
  function can(perm, role = getRole()) { return (PERMS[role] || []).includes(perm); }
  function requirePerm(perm, actionText = '执行该操作') {
    if (can(perm)) return true;
    openModal({
      title: '权限不足',
      subtitle: `当前身份为「${roleName()}」，${actionText}需要平台管理员权限。本次尝试将写入审计日志。`,
      body: `<div class="notice notice-rose">${icon('shield')}<div><strong>已记录权限拒绝</strong><p>审计记录包含操作人、对象、时间和 IP。请联系平台管理员完成发布或下架。</p></div></div>`,
      footer: `<button class="btn btn-quiet" data-close>知道了</button>`
    });
    return false;
  }

  /* ---------------------------------------------------------------------
     Toast
     --------------------------------------------------------------------- */
  function toast(message, { tone = 'gold', iconName = 'check', duration = 3200 } = {}) {
    let stack = $('.toast-stack');
    if (!stack) {
      stack = document.createElement('div');
      stack.className = 'toast-stack';
      stack.setAttribute('aria-live', 'polite');
      document.body.appendChild(stack);
    }
    const t = document.createElement('div');
    t.className = `toast ${tone === 'jade' ? 'toast-jade' : tone === 'rose' ? 'toast-rose' : ''}`;
    t.setAttribute('role', 'status');
    t.innerHTML = `${icon(iconName)}<div>${escapeHtml(message)}</div>`;
    stack.appendChild(t);
    setTimeout(() => {
      t.classList.add('is-out');
      setTimeout(() => t.remove(), 260);
    }, duration);
  }

  /* ---------------------------------------------------------------------
     Modal / Drawer
     --------------------------------------------------------------------- */
  let openLayers = 0;

  function trapFocus(container, event) {
    if (event.key !== 'Tab') return;
    const focusables = $$('button:not([disabled]), [href], input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])', container)
      .filter(el => el.offsetParent !== null);
    if (!focusables.length) return;
    const first = focusables[0];
    const last = focusables[focusables.length - 1];
    if (event.shiftKey && document.activeElement === first) { event.preventDefault(); last.focus(); }
    else if (!event.shiftKey && document.activeElement === last) { event.preventDefault(); first.focus(); }
  }

  function openModal({
    title, subtitle = '', body = '', footer = '', wide = false, narrow = false,
    onMount = null, closeOnBackdrop = true, className = ''
  }) {
    const prevFocus = document.activeElement;
    const overlay = document.createElement('div');
    overlay.className = 'overlay';
    const titleId = uid('dialog-title');
    overlay.innerHTML = `
      <div class="dialog ${wide ? 'dialog-wide' : ''} ${narrow ? 'dialog-narrow' : ''} ${className}" role="dialog" aria-modal="true" aria-labelledby="${titleId}">
        <div class="dialog-head">
          <div>
            <h3 id="${titleId}">${title}</h3>
            ${subtitle ? `<p>${subtitle}</p>` : ''}
          </div>
          <button class="icon-btn" data-close aria-label="关闭">${icon('close')}</button>
        </div>
        <div class="dialog-body">${body}</div>
        ${footer ? `<div class="dialog-foot">${footer}</div>` : ''}
      </div>`;
    document.body.appendChild(overlay);
    document.body.style.overflow = 'hidden';
    openLayers++;
    requestAnimationFrame(() => overlay.classList.add('is-open'));

    const dialog = overlay.querySelector('.dialog');
    const close = (result) => {
      overlay.classList.remove('is-open');
      openLayers = Math.max(0, openLayers - 1);
      if (!openLayers) document.body.style.overflow = '';
      setTimeout(() => overlay.remove(), 260);
      document.removeEventListener('keydown', onKey);
      if (prevFocus && prevFocus.focus) prevFocus.focus({ preventScroll: true });
      if (typeof close.onClose === 'function') close.onClose(result);
    };
    function onKey(e) {
      if (e.key === 'Escape') close();
      trapFocus(dialog, e);
    }
    overlay.addEventListener('click', (e) => {
      if (e.target === overlay && closeOnBackdrop) close();
      const closer = e.target.closest('[data-close]');
      if (closer && overlay.contains(closer)) close();
    });
    document.addEventListener('keydown', onKey);
    setTimeout(() => {
      const priorities = ['[autofocus]', 'input:not([type="hidden"])', 'select', 'textarea', '.btn-primary', '.btn-danger', 'button'];
      let first = null;
      for (const sel of priorities) {
        first = dialog.querySelector(sel);
        if (first) break;
      }
      if (first) first.focus({ preventScroll: true });
    }, 60);
    if (onMount) onMount(dialog, close);
    return close;
  }

  function confirmDialog({
    title = '确认操作', subtitle = '', body = '', confirmText = '确认', cancelText = '取消',
    tone = 'primary', onConfirm = null
  }) {
    return new Promise((resolve) => {
      let close;
      let settled = false;
      const confirmClass = tone === 'danger' ? 'btn-danger' : 'btn-primary';
      close = openModal({
        title, subtitle, body, narrow: true,
        footer: `<button class="btn btn-quiet" data-close>${cancelText}</button>
                 <button class="btn ${confirmClass}" data-confirm>${confirmText}</button>`,
        onMount(dialog) {
          dialog.querySelector('[data-confirm]').addEventListener('click', () => {
            settled = true;
            if (onConfirm) onConfirm();
            close();
            resolve(true);
          });
        }
      });
      close.onClose = () => { if (!settled) resolve(false); };
    });
  }

  function openDrawer({
    title, subtitle = '', body = '', footer = '', onMount = null, width = ''
  }) {
    const prevFocus = document.activeElement;
    const wrap = document.createElement('div');
    wrap.innerHTML = `<div class="drawer-overlay" hidden></div>
      <aside class="drawer" role="dialog" aria-modal="true" aria-label="${escapeHtml(title)}" ${width ? `style="width:min(${width},92vw)"` : ''}>
        <div class="drawer-head">
          <div><h3>${title}</h3>${subtitle ? `<p>${subtitle}</p>` : ''}</div>
          <button class="icon-btn" data-close aria-label="关闭">${icon('close')}</button>
        </div>
        <div class="drawer-body">${body}</div>
        ${footer ? `<div class="drawer-foot">${footer}</div>` : ''}
      </aside>`;
    const overlay = wrap.querySelector('.drawer-overlay');
    const drawer = wrap.querySelector('.drawer');
    document.body.appendChild(wrap);
    document.body.style.overflow = 'hidden';
    openLayers++;
    requestAnimationFrame(() => {
      overlay.hidden = false;
      requestAnimationFrame(() => { overlay.classList.add('is-open'); drawer.classList.add('is-open'); });
    });
    const close = (result) => {
      overlay.classList.remove('is-open');
      drawer.classList.remove('is-open');
      openLayers = Math.max(0, openLayers - 1);
      if (!openLayers) document.body.style.overflow = '';
      setTimeout(() => wrap.remove(), 300);
      document.removeEventListener('keydown', onKey);
      if (prevFocus && prevFocus.focus) prevFocus.focus({ preventScroll: true });
      if (typeof close.onClose === 'function') close.onClose(result);
    };
    function onKey(e) {
      if (e.key === 'Escape') close();
      trapFocus(drawer, e);
    }
    wrap.addEventListener('click', (e) => {
      if (e.target === overlay || e.target.closest('[data-close]')) close();
    });
    document.addEventListener('keydown', onKey);
    setTimeout(() => {
      const first = drawer.querySelector('input, select, textarea, button');
      if (first) first.focus({ preventScroll: true });
    }, 120);
    if (onMount) onMount(drawer, close);
    return close;
  }

  /* ---------------------------------------------------------------------
     Markdown（轻量，仅用于演示预览）
     --------------------------------------------------------------------- */
  function inlineMd(text) {
    return escapeHtml(text)
      .replace(/`([^`]+)`/g, '<code>$1</code>')
      .replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>')
      .replace(/\[([^\]]+)\]\(([^)]+)\)/g, '<a href="$2" target="_blank" rel="noopener">$1</a>');
  }

  function renderMarkdown(md) {
    const lines = String(md || '').replace(/\r\n/g, '\n').split('\n');
    const out = [];
    let i = 0;
    const isTableRow = (l) => /^\s*\|.*\|\s*$/.test(l);
    while (i < lines.length) {
      const line = lines[i];
      if (!line.trim()) { i++; continue; }

      const heading = line.match(/^(#{1,3})\s+(.*)$/);
      if (heading) {
        const level = heading[1].length;
        out.push(`<h${level}>${inlineMd(heading[2])}</h${level}>`);
        i++; continue;
      }

      if (/^\s*>\s?/.test(line)) {
        const quote = [];
        while (i < lines.length && /^\s*>\s?/.test(lines[i])) {
          quote.push(lines[i].replace(/^\s*>\s?/, ''));
          i++;
        }
        out.push(`<blockquote>${quote.map(inlineMd).join('<br>')}</blockquote>`);
        continue;
      }

      if (/^\s*[-*]\s+/.test(line)) {
        const items = [];
        while (i < lines.length && /^\s*[-*]\s+/.test(lines[i])) {
          items.push(lines[i].replace(/^\s*[-*]\s+/, ''));
          i++;
        }
        out.push(`<ul>${items.map(x => `<li>${inlineMd(x)}</li>`).join('')}</ul>`);
        continue;
      }

      if (/^\s*\d+[.、]\s+/.test(line)) {
        const items = [];
        while (i < lines.length && /^\s*\d+[.、]\s+/.test(lines[i])) {
          items.push(lines[i].replace(/^\s*\d+[.、]\s+/, ''));
          i++;
        }
        out.push(`<ol>${items.map(x => `<li>${inlineMd(x)}</li>`).join('')}</ol>`);
        continue;
      }

      if (isTableRow(line) && isTableRow(lines[i + 1] || '') && /^\s*\|[\s:|-]+\|\s*$/.test(lines[i + 1])) {
        const parseRow = (l) => l.trim().replace(/^\||\|$/g, '').split('|').map(c => c.trim());
        const head = parseRow(line);
        i += 2;
        const rows = [];
        while (i < lines.length && isTableRow(lines[i])) {
          rows.push(parseRow(lines[i]));
          i++;
        }
        out.push(`<div class="md-table-wrap"><table class="md-table"><thead><tr>${head.map(h => `<th>${inlineMd(h)}</th>`).join('')}</tr></thead><tbody>${rows.map(r => `<tr>${r.map(c => `<td>${inlineMd(c)}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`);
        continue;
      }

      const para = [line];
      i++;
      while (i < lines.length && lines[i].trim() && !/^(#{1,3})\s/.test(lines[i]) && !/^\s*[-*]\s+/.test(lines[i]) && !/^\s*\d+[.、]\s+/.test(lines[i]) && !/^\s*>/.test(lines[i]) && !isTableRow(lines[i])) {
        para.push(lines[i]);
        i++;
      }
      out.push(`<p>${para.map(inlineMd).join('<br>')}</p>`);
    }
    return out.join('');
  }

  /* ---------------------------------------------------------------------
     JSON 高亮
     --------------------------------------------------------------------- */
  function highlightJSON(value) {
    const str = typeof value === 'string' ? value : JSON.stringify(value, null, 2);
    return escapeHtml(str).replace(
      /("(?:\\u[a-fA-F0-9]{4}|\\[^u]|[^\\"])*"(\s*:)?|\b(?:true|false|null)\b|-?\d+(?:\.\d*)?(?:[eE][+\-]?\d+)?)/g,
      (m) => {
        let cls = 'n';
        if (/^"/.test(m)) cls = /:$/.test(m) ? 'k' : 's';
        else if (/true|false|null/.test(m)) cls = 'b';
        return `<span class="${cls}">${m}</span>`;
      }
    );
  }

  /* ---------------------------------------------------------------------
     导航 / 共享组件
     --------------------------------------------------------------------- */
  function go(url) { location.href = url; }

  function setActiveNav(page) {
    $$('[data-nav]').forEach(link => {
      link.classList.toggle('is-active', link.dataset.nav === page);
      if (link.dataset.nav === page) link.setAttribute('aria-current', 'page');
      else link.removeAttribute('aria-current');
    });
  }

  function initTabs(root = document) {
    $$('[data-tabs]', root).forEach(group => {
      const buttons = $$('[role="tab"]', group);
      buttons.forEach(btn => {
        btn.addEventListener('click', () => {
          buttons.forEach(b => {
            b.setAttribute('aria-selected', String(b === btn));
            b.classList.toggle('is-active', b === btn);
          });
          const targetSel = btn.dataset.tabTarget;
          if (targetSel) {
            const scope = group.closest('[data-tab-scope]') || group.parentElement;
            $$('[data-tab-panel]', scope).forEach(panel => {
              panel.hidden = panel.dataset.tabPanel !== targetSel;
            });
          }
        });
      });
    });
  }

  function initCopyButtons(root = document) {
    $$('[data-copy]', root).forEach(btn => {
      btn.addEventListener('click', () => {
        const sel = btn.dataset.copy;
        let value = '';
        if (sel.startsWith('#')) {
          const target = document.querySelector(sel);
          value = target ? (target.value || target.textContent || '') : '';
        } else if (sel.startsWith('@')) {
          value = btn.dataset.copyValue || '';
        } else {
          value = sel;
        }
        copyText(value.trim());
      });
    });
  }

  function initSwitches(root = document) {
    $$('.switch', root).forEach(sw => {
      if (sw.dataset.bound) return;
      sw.dataset.bound = '1';
      sw.setAttribute('role', 'switch');
      sw.setAttribute('tabindex', '0');
      if (!sw.hasAttribute('aria-checked')) sw.setAttribute('aria-checked', 'false');
      const toggle = () => {
        sw.setAttribute('aria-checked', sw.getAttribute('aria-checked') === 'true' ? 'false' : 'true');
      };
      sw.addEventListener('click', toggle);
      sw.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); toggle(); } });
    });
  }

  function initFileDrop(root = document) {
    $$('[data-dropzone]', root).forEach(dz => {
      if (dz.dataset.bound) return;
      dz.dataset.bound = '1';
      dz.addEventListener('click', () => dz.querySelector('input[type=file]')?.click());
      dz.addEventListener('dragover', e => { e.preventDefault(); dz.classList.add('is-over'); });
      dz.addEventListener('dragleave', () => dz.classList.remove('is-over'));
      dz.addEventListener('drop', e => {
        e.preventDefault();
        dz.classList.remove('is-over');
        const file = e.dataTransfer.files?.[0];
        if (file) {
          dz.querySelector('.dropzone-name').textContent = file.name;
          dz.classList.add('has-file');
        }
      });
      dz.querySelector('input[type=file]')?.addEventListener('change', e => {
        const file = e.target.files?.[0];
        if (file) {
          dz.querySelector('.dropzone-name').textContent = file.name;
          dz.classList.add('has-file');
        }
      });
    });
  }

  function initAll(root = document) {
    initTabs(root);
    initCopyButtons(root);
    initSwitches(root);
    initFileDrop(root);
  }

  /* ---------------------------------------------------------------------
     演示数据中的通用展示映射
     --------------------------------------------------------------------- */
  const STATUS_MAP = {
    active: ['服务中', 'jade'],
    closed: ['已结束', 'muted'],
    expired: ['已过期', 'muted'],
    collecting: ['收集中', 'gold'],
    confirming: ['待确认', 'gold'],
    executing: ['执行中', 'sky'],
    completed: ['已完成', 'jade'],
    failed: ['失败', 'rose'],
    suspended: ['已暂存', 'violet'],
    cancelled: ['已取消', 'muted'],
    draft: ['草稿', 'muted'],
    published: ['已发布', 'jade'],
    offline: ['已下架', 'rose'],
    submitted: ['待发布', 'gold'],
    indexed: ['已索引', 'jade'],
    pending: ['待索引', 'gold'],
    error: ['索引异常', 'rose'],
    created: ['已创建工单', 'jade'],
    no_ticket: ['无工单', 'muted'],
    in_progress: ['处理中', 'sky'],
    approved: ['已审批', 'jade'],
    rejected: ['已驳回', 'rose'],
    refunded: ['已退款', 'jade'],
    high: ['高', 'rose'],
    medium: ['中', 'gold'],
    low: ['低', 'muted'],
    no: ['否', 'muted'],
    yes: ['是', 'gold']
  };

  function statusBadge(code, text = null) {
    const [label, tone] = STATUS_MAP[code] || [code || '—', 'muted'];
    return `<span class="badge badge-${tone}"><span class="dot"></span>${text || label}</span>`;
  }

  /* ---------------------------------------------------------------------
     暴露
     --------------------------------------------------------------------- */
  window.CS = {
    $, $$, icon, escapeHtml, uid, debounce,
    fmtNum, fmtPct, fmtMoney, fmtDate, fmtTime, fmtDateTime,
    parseQuery, store, read, remove, scrollToBottom, copyText,
    toast, openModal, confirmDialog, openDrawer,
    renderMarkdown, highlightJSON,
    go, setActiveNav, initTabs, initCopyButtons, initSwitches, initFileDrop, initAll,
    getRole, setRole, roleName, roleShort, can, requirePerm, ROLES, PERMS,
    statusBadge, STATUS_MAP
  };
})();
