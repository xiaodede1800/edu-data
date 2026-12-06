/* 问津 · 运营后台登录（演示） */
(function () {
  'use strict';
  const C = window.CS;
  const { $ } = C;

  const roles = [
    { key: 'admin', name: '平台管理员', desc: '全部权限 · 发布 / 下架 / 回滚 / 模型与账号', account: 'jiangwan', avatar: '姜' },
    { key: 'operator', name: '运营人员', desc: '编辑草稿、提交发布、流程测试与指标查看', account: 'suye', avatar: '苏' },
    { key: 'auditor', name: '审计 / 只读', desc: '查看指标、脱敏会话与审计日志，不可编辑', account: 'guqing', avatar: '顾' }
  ];

  let selected = C.getRole();

  function render() {
    $('#role-cards').innerHTML = roles.map(r => `
      <button type="button" class="role-choice ${r.key === selected ? 'is-selected' : ''}" data-role="${r.key}" aria-pressed="${r.key === selected}">
        <span class="avatar avatar-sm">${r.avatar}</span>
        <span class="role-choice-info"><strong>${r.name}</strong><span>${r.desc}</span></span>
        <span class="check-mark">${C.icon('check', 'i-sm')}</span>
      </button>`).join('');
    const current = roles.find(r => r.key === selected);
    if (current) $('#admin-username').value = current.account;
  }

  $('#role-cards').addEventListener('click', (e) => {
    const btn = e.target.closest('[data-role]');
    if (!btn) return;
    selected = btn.dataset.role;
    render();
    $('#admin-login-error').hidden = true;
  });

  $('#admin-login-submit').addEventListener('click', async () => {
    const username = $('#admin-username').value.trim();
    const password = $('#admin-password').value;
    const error = $('#admin-login-error');
    const btn = $('#admin-login-submit');
    if (!username || !password) {
      error.hidden = false;
      error.querySelector('span').textContent = '请填写用户名与密码';
      return;
    }
    if (!window.CSApi) {
      error.hidden = false;
      error.querySelector('span').textContent = 'API 客户端未加载';
      return;
    }
    btn.disabled = true;
    const original = btn.innerHTML;
    btn.innerHTML = '<span class="spinner"></span> 正在登录';
    try {
      const data = await CSApi.admin.login(username, password);
      CSApi.setAdminSession(data);
      C.setRole(data.admin.role);
      const next = C.parseQuery().next;
      location.href = next ? decodeURIComponent(next) : 'admin-dashboard.html';
    } catch (err) {
      error.hidden = false;
      error.querySelector('span').textContent = err && err.message ? err.message : '登录失败，请稍后再试';
      btn.disabled = false;
      btn.innerHTML = original;
    }
  });

  $('#admin-password').addEventListener('keydown', (e) => {
    if (e.key === 'Enter') { e.preventDefault(); $('#admin-login-submit').click(); }
  });
  $('#admin-login-form')?.addEventListener('submit', (e) => {
    e.preventDefault();
    $('#admin-login-submit').click();
  });

  render();
})();
