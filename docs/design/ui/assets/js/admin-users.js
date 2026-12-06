/* 问津 · 后台账号 */
(async function () {
  'use strict';
  const C = window.CS;
  const M = window.MOCK;
  if (window.CSApi) await CSApi.bootAdmin('users');
  const { $ } = C;

  let nextId = 20;

  function render() {
    $('#admin-user-body').innerHTML = M.adminUsers.map(u => `
      <tr class="is-clickable" data-user-row="${u.id}" tabindex="0">
        <td>
          <span class="user-cell"><span class="avatar avatar-sm">${u.name.slice(0, 1)}</span>
            <span><span class="cell-title">${u.name}</span><span class="cell-sub">${u.username}</span></span>
          </span>
        </td>
        <td>${u.role === 'admin' ? '<span class="badge badge-gold"><span class="dot"></span>平台管理员</span>' : u.role === 'operator' ? '<span class="badge badge-sky"><span class="dot"></span>运营人员</span>' : '<span class="badge badge-muted"><span class="dot"></span>审计 / 只读</span>'}</td>
        <td><span class="mono" style="font-size:10px">${u.staffId || '—'}</span></td>
        <td>${u.status === 'active' ? '<span class="badge badge-jade"><span class="dot"></span>正常</span>' : '<span class="badge badge-rose"><span class="dot"></span>已停用</span>'}</td>
        <td class="num" style="font-size:10.5px;color:var(--text-3)">${u.lastLogin}</td>
        <td class="cell-actions">
          <button class="icon-btn" data-edit-user="${u.id}" title="编辑账号" aria-label="编辑 ${u.name}">${C.icon('edit', 'i-sm')}</button>
          <button class="icon-btn" data-toggle-user="${u.id}" title="${u.status === 'active' ? '停用账号' : '启用账号'}" aria-label="${u.status === 'active' ? '停用' : '启用'} ${u.name}">${C.icon(u.status === 'active' ? 'lock' : 'check', 'i-sm')}</button>
          <button class="icon-btn" data-reset-user="${u.id}" title="重置密码" aria-label="重置 ${u.name} 的密码">${C.icon('refresh', 'i-sm')}</button>
        </td>
      </tr>`).join('');
  }

  function openEditor(user = null) {
    if (!C.requirePerm('users.manage', user ? '编辑账号' : '新建账号')) return;
    const isNew = !user;
    const data = user || { id: ++nextId, username: '', name: '', role: 'operator', staffId: '', status: 'active', lastLogin: '—' };
    let close;
    close = C.openModal({
      title: isNew ? '新建后台账号' : `编辑账号 · ${data.name}`,
      subtitle: '账号角色决定后台菜单与操作权限；绑定职员 ID 后可用于 edu-data 写操作审计。',
      body: `<div class="grid-12" style="gap:12px">
        <div class="col-6"><div class="field"><label class="field-label" for="u-username">用户名 <span class="req">*</span></label><input class="input" id="u-username" value="${C.escapeHtml(data.username)}" ${isNew ? '' : 'readonly'}></div></div>
        <div class="col-6"><div class="field"><label class="field-label" for="u-name">显示名 <span class="req">*</span></label><input class="input" id="u-name" value="${C.escapeHtml(data.name)}"></div></div>
        <div class="col-6"><div class="field"><label class="field-label" for="u-role">角色</label>
          <select class="select" id="u-role">
            <option value="admin" ${data.role === 'admin' ? 'selected' : ''}>平台管理员</option>
            <option value="operator" ${data.role === 'operator' ? 'selected' : ''}>运营人员</option>
            <option value="auditor" ${data.role === 'auditor' ? 'selected' : ''}>审计 / 只读</option>
          </select>
        </div></div>
        <div class="col-6"><div class="field"><label class="field-label" for="u-staff">绑定 edu-data 职员 ID</label><input class="input" id="u-staff" value="${C.escapeHtml(String(data.staffId || ''))}" placeholder="例如 8815"></div></div>
        <div class="col-12"><div class="notice notice-gold">${C.icon('shield')}<div><strong>权限边界</strong><p>运营人员只能编辑草稿与提交发布；发布、下架、回滚、模型配置与账号管理需要平台管理员权限。所有变更写入审计日志。</p></div></div></div>
        <div class="login-error" id="u-error" hidden>${C.icon('alert', 'i-sm')}<span>用户名与显示名不能为空；用户名不能重复</span></div>
      </div>`,
      footer: `<button class="btn btn-quiet" data-close>取消</button><button class="btn btn-primary" id="u-save">${isNew ? '创建账号' : '保存修改'}</button>`,
      onMount(dialog) {
        dialog.querySelector('#u-save').addEventListener('click', async () => {
          const username = dialog.querySelector('#u-username').value.trim();
          const name = dialog.querySelector('#u-name').value.trim();
          const role = dialog.querySelector('#u-role').value;
          const staff = dialog.querySelector('#u-staff').value.trim();
          if (!username || !name || (isNew && M.adminUsers.some(u => u.username === username))) {
            dialog.querySelector('#u-error').hidden = false;
            return;
          }
          try {
            if (isNew) {
              await CSApi.admin.createUser({ username, displayName: name, role, password: 'demo2026', eduStaffId: staff ? Number(staff) : null });
            } else {
              await CSApi.admin.updateUser(data.id, { displayName: name, role, eduStaffId: staff ? Number(staff) : null });
            }
            await CSApi.bootAdmin('users');
            render();
            close();
            C.toast(isNew ? '账号已创建' : '账号已更新', { tone: 'jade' });
          } catch (err) { CSApi.toastError(err); }
        });
      }
    });
  }

  function toggle(user) {
    if (!C.requirePerm('users.manage', '停用或启用账号')) return;
    const disabling = user.status === 'active';
    C.confirmDialog({
      title: `${disabling ? '停用' : '启用'}账号「${user.name}」？`,
      subtitle: disabling ? '停用后该账号不能登录后台，已登录的 JWT 在过期前仍可能有效，建议同时通知对方退出。' : '启用后该账号可以重新登录，权限按当前角色生效。',
      confirmText: disabling ? '确认停用' : '确认启用',
      tone: disabling ? 'danger' : 'primary'
    }).then(async ok => {
      if (!ok) return;
      try {
        await CSApi.admin.updateUser(user.id, { status: disabling ? 'disabled' : 'active' });
        await CSApi.bootAdmin('users');
        render();
        C.toast(`账号已${disabling ? '停用' : '启用'}`, { tone: 'jade' });
      } catch (err) { CSApi.toastError(err); }
    });
  }

  function bind() {
    $('#admin-user-body').addEventListener('click', (e) => {
      const editBtn = e.target.closest('[data-edit-user]');
      if (editBtn) {
        const user = M.adminUsers.find(u => u.id === Number(editBtn.dataset.editUser));
        if (user) openEditor(user);
        return;
      }
      const toggleBtn = e.target.closest('[data-toggle-user]');
      if (toggleBtn) {
        const user = M.adminUsers.find(u => u.id === Number(toggleBtn.dataset.toggleUser));
        if (user) toggle(user);
        return;
      }
      const resetBtn = e.target.closest('[data-reset-user]');
      if (resetBtn) {
        if (!C.requirePerm('users.manage', '重置密码')) return;
        const user = M.adminUsers.find(u => u.id === Number(resetBtn.dataset.resetUser));
        if (!user) return;
        C.confirmDialog({
          title: `重置「${user.name}」的密码？`,
          subtitle: '密码将重置为演示初始密码 demo2026，建议登录后立即修改。',
          confirmText: '确认重置', tone: 'danger',
        }).then(async ok => {
          if (!ok) return;
          try {
            await CSApi.admin.updateUser(user.id, { password: 'demo2026' });
            C.toast('密码已重置为 demo2026', { tone: 'jade' });
          } catch (err) { CSApi.toastError(err); }
        });
        return;
      }
      const row = e.target.closest('[data-user-row]');
      if (row) {
        const user = M.adminUsers.find(u => u.id === Number(row.dataset.userRow));
        if (user) openEditor(user);
      }
    });
    $('#new-admin').addEventListener('click', () => openEditor(null));

    if (!C.can('users.manage')) {
      const banner = document.createElement('div');
      banner.className = 'notice notice-rose role-gate-banner';
      banner.innerHTML = `${C.icon('lock')}<div><strong>当前身份为${C.roleName()}，账号管理只读</strong><p>新建、编辑、停用与重置密码需要平台管理员权限。</p></div>`;
      document.querySelector('.page').insertBefore(banner, document.querySelector('.stat-strip'));
    }
  }

  bind();
  render();
})();
