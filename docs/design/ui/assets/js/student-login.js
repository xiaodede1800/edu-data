/* 问津 · 演示登录 */
(function () {
  'use strict';
  const C = window.CS;
  const M = window.MOCK;
  const { $ } = C;

  let selected = M.whitelist[0].id;
  const list = $('#login-users');

  list.innerHTML = M.whitelist.map(u => `
    <button class="login-user ${u.id === selected ? 'is-selected' : ''}" data-user-id="${u.id}" aria-pressed="${u.id === selected}">
      <span class="avatar avatar-sm">${u.avatar}</span>
      <span class="login-user-info">
        <strong>${u.name} <span class="tag" style="margin-left:4px">${u.tag}</span></strong>
        <span>${u.grade} · ${u.note}</span>
      </span>
      <span class="check-mark" aria-hidden="true">${C.icon('check', 'i-sm')}</span>
    </button>`).join('');

  list.addEventListener('click', (e) => {
    const btn = e.target.closest('[data-user-id]');
    if (!btn) return;
    selected = Number(btn.dataset.userId);
    C.$$('[data-user-id]', list).forEach(b => {
      const on = Number(b.dataset.userId) === selected;
      b.classList.toggle('is-selected', on);
      b.setAttribute('aria-pressed', String(on));
    });
    $('#login-error').hidden = true;
  });

  async function enter() {
    const code = $('#demo-code').value.trim();
    const error = $('#login-error');
    const btn = $('#enter-demo');
    if (code !== 'DEMO-2026') {
      error.hidden = false;
      error.querySelector('span').textContent = '演示访问码不正确，请使用 DEMO-2026';
      $('#demo-code').classList.add('is-invalid');
      $('#demo-code').focus();
      return;
    }
    if (!window.CSApi) {
      error.hidden = false;
      error.querySelector('span').textContent = 'API 客户端未加载';
      return;
    }
    const user = M.whitelist.find(u => u.id === selected) || M.whitelist[0];
    btn.disabled = true;
    const original = btn.innerHTML;
    btn.innerHTML = '<span class="spinner"></span> 正在创建会话';
    try {
      const session = await CSApi.student.createSession({ userId: selected, channel: 'web_demo' });
      CSApi.setStudentSession(session, user);
      C.store('cs.demoUserId', selected);
      location.href = 'student.html';
    } catch (err) {
      error.hidden = false;
      error.querySelector('span').textContent = err && err.message ? err.message : '无法连接客服服务，请确认后端已启动';
      btn.disabled = false;
      btn.innerHTML = original;
    }
  }

  $('#enter-demo').addEventListener('click', enter);
  $('#demo-code').addEventListener('keydown', (e) => {
    if (e.key === 'Enter') { e.preventDefault(); enter(); }
  });
  $('#demo-code').addEventListener('input', () => {
    $('#login-error').hidden = true;
    $('#demo-code').classList.remove('is-invalid');
  });
})();
