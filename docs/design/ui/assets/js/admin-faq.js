/* 问津 · FAQ 管理 */
(async function () {
  'use strict';
  const C = window.CS;
  const M = window.MOCK;
  if (window.CSApi) await CSApi.bootAdmin('faq');
  const { $ } = C;

  let query = '';
  let category = 'all';
  let status = 'all';
  let nextId = 900;

  function initFilters() {
    $('#faq-category').innerHTML = M.faqCategories.map(c => `<option value="${c}">${c === '全部' ? '全部分类' : c}</option>`).join('');
  }

  function filtered() {
    return M.faqs.filter(f => {
      if (status !== 'all' && f.status !== status) return false;
      if (category !== 'all' && !String(f.category || '').startsWith(category)) return false;
      if (query) {
        const hay = `${f.question} ${f.variants.join(' ')} ${f.answer}`.toLowerCase();
        if (!hay.includes(query.toLowerCase())) return false;
      }
      return true;
    });
  }

  function renderTable() {
    const list = filtered();
    $('#faq-filter-note').textContent = `${list.length} 条数据`;
    const total = M.faqs.length;
    $('#faq-count').textContent = list.length ? `显示 1–${list.length} 条，共 ${category === 'all' && status === 'all' && !query ? total : list.length} 条` : '没有匹配的 FAQ';
    $('#faq-body').innerHTML = list.map(f => `
      <tr class="is-clickable" data-faq-id="${f.id}" tabindex="0">
        <td>
          <div class="faq-question">
            <span class="q-mark">问</span>
            <div>
              <div class="cell-title">${C.escapeHtml(f.question)}</div>
              ${f.variants.length ? `<div class="variant-chips">${f.variants.slice(0, 3).map(v => `<span class="tag">${C.escapeHtml(v)}</span>`).join('')}${f.variants.length > 3 ? `<span class="tag">+${f.variants.length - 3}</span>` : ''}</div>` : ''}
            </div>
          </div>
        </td>
        <td>${f.category}</td>
        <td>${C.statusBadge(f.status)}</td>
        <td><span class="tag ${f.priority >= 8 ? 'tag-gold' : ''}">P${f.priority}</span></td>
        <td class="num">${C.fmtNum(f.hits)}</td>
        <td><div class="tiny" style="color:var(--text-3)">${f.updatedAt}</div></td>
      </tr>`).join('');
    if (!list.length) {
      $('#faq-body').innerHTML = `<tr><td colspan="6"><div class="empty">
        <div class="empty-mark">${C.icon('search')}</div><h4>没有匹配的 FAQ</h4>
        <p>尝试更换关键词或分类，也可以新建一条 FAQ。</p>
      </div></td></tr>`;
    }
  }

  function renderRetrieval(results, q, low = false) {
    const box = $('#retrieval-results');
    if (!results.length) {
      box.innerHTML = `<div class="retrieval-empty">没有召回结果。<br>建议补充 FAQ 或知识库条目，或将该问题转为人工。</div>`;
      return;
    }
    box.innerHTML = `<div class="retrieval-query">「${C.escapeHtml(q)}」· Top ${results.length}</div>` +
      results.map(r => {
        const below = r.score < 0.5;
        return `<div class="retrieval-item" style="${below ? 'opacity:.62' : ''}">
          <div class="retrieval-top">
            <span class="retrieval-title">${C.escapeHtml(r.title)}</span>
            <span class="retrieval-score">${r.score.toFixed(2)}</span>
          </div>
          <div class="retrieval-snippet">${C.escapeHtml(r.snippet)}</div>
          <div class="retrieval-meta">
            <span class="tag ${r.sourceType === 'faq' ? 'tag-gold' : 'tag-sky'}">${r.sourceType === 'faq' ? 'FAQ' : 'KB'}</span>
            <span>${r.status === 'offline' ? '已下架' : r.status === 'published' ? '已发布' : '草稿'}</span>
            <span class="score-track"><span class="score-fill" style="width:${r.score * 100}%"></span></span>
            <span>${below ? '低于阈值' : '可回答'}</span>
          </div>
        </div>`;
      }).join('') +
      (low ? `<div class="notice notice-gold" style="margin-top:2px">${C.icon('info')}<div><strong>未达到回答阈值</strong><p>系统不会用低分结果强行回答；将提示未找到，并给出工单或人工入口。</p></div></div>` : '');
  }

  async function runRetrieval() {
    const q = $('#retrieval-input').value.trim() || '课程可以退费吗';
    const btn = $('#retrieval-btn');
    btn.disabled = true;
    btn.innerHTML = '<span class="spinner"></span>';
    $('#retrieval-results').innerHTML = `<div class="retrieval-empty"><span class="spinner" style="margin:0 auto 10px"></span>正在检索 FAQ 与知识库…</div>`;
    try {
      const data = await CSApi.admin.retrievalTest(q, 5);
      const hits = (data.hits || []).map(hit => ({
        title: hit.title, snippet: hit.snippet, score: hit.score,
        sourceType: hit.sourceType, status: 'published',
      }));
      renderRetrieval(hits, q, hits.some(h => h.score < 0.5));
      C.toast('检索完成', { icon: 'search' });
    } catch (err) {
      CSApi.toastError(err);
      $('#retrieval-results').innerHTML = '<div class="retrieval-empty">检索失败，请确认后端已启动。</div>';
    } finally {
      btn.disabled = false;
      btn.textContent = '测试';
    }
  }

  function faqCategoryOptions(selected) {
    const cats = M.kbAllCategories || [];
    const paths = window.CSApi ? CSApi.categoryPathMap(cats) : {};
    return cats.map(c => {
      const path = paths[c.id] || c.name;
      const isSel = String(c.id) === String(selected) || path === selected || c.name === selected;
      return `<option value="${c.id}" ${isSel ? 'selected' : ''}>${C.escapeHtml(path)}</option>`;
    }).join('');
  }

  function faqCategoryId(selected) {
    return Number(selected) || (M.kbAllCategories && M.kbAllCategories[0] ? M.kbAllCategories[0].id : 12);
  }

  function openFaqDrawer(faq = null) {
    const isNew = !faq;
    const data = faq || {
      id: ++nextId, question: '', variants: [], category: '退款与售后', status: 'draft', priority: 5, hits: 0, updatedAt: '2026-12-06 20:55', answer: ''
    };
    const close = C.openDrawer({
      title: isNew ? '新建 FAQ' : `编辑 FAQ · #${data.id}`,
      subtitle: isNew ? '保存后为草稿；发布需要平台管理员权限。' : '相似问法用于补充召回，去重后参与检索。',
      width: '640px',
      body: `<div class="faq-edit-grid">
        <div class="field">
          <label class="field-label" for="faq-edit-question">标准问题 <span class="req">*</span></label>
          <input class="input" id="faq-edit-question" value="${C.escapeHtml(data.question)}" placeholder="例如：课程可以退款吗？">
        </div>
        <div class="field">
          <label class="field-label" for="faq-edit-variants">相似问法</label>
          <input class="input" id="faq-edit-variants" value="${C.escapeHtml(data.variants.join('，'))}" placeholder="用逗号分隔，例如：不想学了能退吗，买错了可以退款吗">
          <span class="field-help">保存时去重；命中相似问法与命中标准问题同等处理。</span>
        </div>
        <div class="grid-12" style="gap:12px">
          <div class="col-6"><div class="field"><label class="field-label" for="faq-edit-category">分类</label>
            <select class="select" id="faq-edit-category">${faqCategoryOptions(data.categoryId || data.category)}</select>
          </div></div>
          <div class="col-3"><div class="field"><label class="field-label" for="faq-edit-status">状态</label>
            <select class="select" id="faq-edit-status">
              <option value="draft" ${data.status === 'draft' ? 'selected' : ''}>草稿</option>
              <option value="published" ${data.status === 'published' ? 'selected' : ''}>已发布</option>
              <option value="offline" ${data.status === 'offline' ? 'selected' : ''}>已下架</option>
            </select>
          </div></div>
          <div class="col-3"><div class="field"><label class="field-label" for="faq-edit-priority">优先级</label>
            <select class="select" id="faq-edit-priority">${[10, 9, 8, 7, 6, 5, 4, 3, 2, 1].map(p => `<option value="${p}" ${p === data.priority ? 'selected' : ''}>P${p}</option>`).join('')}</select>
          </div></div>
        </div>
        <div class="field">
          <label class="field-label" for="faq-edit-answer">答案 <span class="req">*</span></label>
          <textarea class="textarea" id="faq-edit-answer" style="min-height:150px" placeholder="面向学员的回答，避免内部错误码与未经确认的承诺。">${C.escapeHtml(data.answer)}</textarea>
          <span class="field-help">发布后编辑会直接生效并记录审计；如需预发布，请先下架为草稿。</span>
        </div>
        <div class="notice notice-gold">${C.icon('shield')}<div><strong>回答边界</strong><p>FAQ 只回答已确认的平台规则；金额、状态、时效以 edu-data 实时数据为准，不在这里承诺审批结果。</p></div></div>
      </div>`,
      footer: `<div class="row" style="margin-right:auto">
          ${!isNew ? `<button class="btn btn-danger btn-sm" id="faq-delete">删除</button>` : ''}
        </div>
        <button class="btn btn-quiet" data-close>取消</button>
        ${!isNew ? `<button class="btn btn-sm" id="faq-offline" data-gate="faq.publish">下架</button>` : ''}
        <button class="btn btn-sm" id="faq-save" data-gate="faq.edit">保存</button>
        <button class="btn btn-primary btn-sm" id="faq-publish" data-gate="faq.publish">发布</button>`,
      onMount(drawer, closeFn) {
        const saveBtn = drawer.querySelector('#faq-save');
        const pubBtn = drawer.querySelector('#faq-publish');
        const offBtn = drawer.querySelector('#faq-offline');
        const delBtn = drawer.querySelector('#faq-delete');

        function collect() {
          const question = drawer.querySelector('#faq-edit-question').value.trim();
          const answer = drawer.querySelector('#faq-edit-answer').value.trim();
          if (!question || !answer) { C.toast('问题与答案不能为空', { tone: 'rose', icon: 'alert' }); return null; }
          const variants = [...new Set(drawer.querySelector('#faq-edit-variants').value.split(/[,，、]/).map(s => s.trim()).filter(Boolean))];
          return {
            id: data.id,
            question,
            answer,
            variants,
            categoryId: faqCategoryId(drawer.querySelector('#faq-edit-category').value),
            status: drawer.querySelector('#faq-edit-status').value,
            priority: Number(drawer.querySelector('#faq-edit-priority').value),
            hits: data.hits || 0,
            updatedAt: '刚刚'
          };
        }

        saveBtn?.addEventListener('click', async () => {
          if (!C.requirePerm('faq.edit', '保存 FAQ')) return;
          const next = collect();
          if (!next) return;
          if (next.status === 'published' && !C.requirePerm('faq.publish', '直接发布已发布的 FAQ')) return;
          try {
            const payload = { categoryId: next.categoryId, question: next.question, answer: next.answer,
              variants: next.variants, priority: next.priority, status: 'draft' };
            let id = data.id;
            if (isNew) id = (await CSApi.admin.createFaq(payload)).id;
            else await CSApi.admin.updateFaq(id, payload);
            if (next.status === 'published') await CSApi.admin.publishFaq(id);
            closeFn();
            await CSApi.bootAdmin('faq');
            renderTable();
            C.toast(next.status === 'published' ? 'FAQ 已保存并直接生效' : 'FAQ 草稿已保存', { tone: 'jade' });
          } catch (err) { CSApi.toastError(err); }
        });

        pubBtn?.addEventListener('click', async () => {
          if (!C.requirePerm('faq.publish', '发布 FAQ')) return;
          const next = collect();
          if (!next) return;
          try {
            const payload = { categoryId: next.categoryId, question: next.question, answer: next.answer,
              variants: next.variants, priority: next.priority, status: 'draft' };
            let id = data.id;
            if (isNew) id = (await CSApi.admin.createFaq(payload)).id;
            else await CSApi.admin.updateFaq(id, payload);
            await CSApi.admin.publishFaq(id);
            closeFn();
            await CSApi.bootAdmin('faq');
            renderTable();
            C.toast('FAQ 已发布', { tone: 'jade' });
          } catch (err) { CSApi.toastError(err); }
        });

        offBtn?.addEventListener('click', async () => {
          if (!C.requirePerm('faq.publish', '下架 FAQ')) return;
          try {
            await CSApi.admin.offlineFaq(data.id);
            closeFn();
            await CSApi.bootAdmin('faq');
            renderTable();
            C.toast('FAQ 已下架', { tone: 'jade' });
          } catch (err) { CSApi.toastError(err); }
        });

        delBtn?.addEventListener('click', () => {
          if (!C.requirePerm('faq.edit', '删除 FAQ')) return;
          C.confirmDialog({
            title: '删除这条 FAQ？',
            subtitle: '逻辑删除后不参与检索与统计，审计记录仍保留。',
            confirmText: '确认删除',
            tone: 'danger'
          }).then(async ok => {
            if (!ok) return;
            try {
              await CSApi.admin.deleteFaq(data.id);
              await CSApi.bootAdmin('faq');
              renderTable();
              closeFn();
              C.toast('FAQ 已删除（逻辑删除）');
            } catch (err) { CSApi.toastError(err); }
          });
        });
      }
    });
  }

  function openFromSession() {
    C.openModal({
      title: '从会话生成 FAQ 草稿',
      subtitle: '会话内容已脱敏；生成后仍需运营编辑与人工确认，不会自动发布。',
      wide: true,
      body: `<div class="stack-16">
        <div class="grid-12" style="gap:12px">
          <div class="col-7">
            <div class="panel" style="padding:14px;border-radius:8px">
              <div class="tiny text-4" style="margin-bottom:8px">会话 CS202612060006 · 2026-12-06 18:52</div>
              <div class="drawer-message"><div class="drawer-message-top"><span>学员</span><span>18:52</span></div><p>直播课错过了还能看回放吗？回放可以下载吗？</p></div>
              <div class="drawer-message"><div class="drawer-message-top"><span>问津</span><span>18:52</span></div><p>回放在课后 2 小时内生成，可在「学习中心 — 我的班次」观看。回放目前支持在线观看，暂不提供下载。</p></div>
            </div>
          </div>
          <div class="col-5">
            <div class="field"><label class="field-label" for="session-q">标准问题</label><input class="input" id="session-q" value="直播回放可以下载吗？"></div>
            <div class="field" style="margin-top:12px"><label class="field-label" for="session-cat">分类</label><select class="select" id="session-cat"><option>学习平台</option><option>退款与售后</option><option>课程与班次</option></select></div>
          </div>
        </div>
        <div class="field"><label class="field-label" for="session-a">参考答案</label><textarea class="textarea" id="session-a" style="min-height:96px">回放目前支持在线观看，暂不提供下载。回放有效期与课程有效期一致，班次结束后仍可观看 180 天。</textarea></div>
        <div class="notice notice-gold">${C.icon('shield')}<div><strong>请确认脱敏</strong><p>对话中的姓名、手机号、订单号已替换为占位符；提交前请检查答案是否包含未经确认的承诺。</p></div></div>
      </div>`,
      footer: `<button class="btn btn-quiet" data-close>取消</button><button class="btn btn-primary" id="session-draft">生成 FAQ 草稿</button>`,
      onMount(dialog, close) {
        dialog.querySelector('#session-draft').addEventListener('click', async () => {
          if (!C.requirePerm('faq.edit', '生成 FAQ 草稿')) return;
          const question = dialog.querySelector('#session-q').value.trim();
          const answer = dialog.querySelector('#session-a').value.trim();
          if (!question || !answer) { C.toast('问题与答案不能为空', { tone: 'rose', icon: 'alert' }); return; }
          try {
            const catName = dialog.querySelector('#session-cat').value;
            const cat = (M.kbAllCategories || []).find(c => c.name === catName) || (M.kbAllCategories || [])[0];
            await CSApi.admin.createFaq({ categoryId: cat ? cat.id : 12, question, answer,
              variants: ['回放能下载吗'], priority: 4, status: 'draft' });
            close();
            await CSApi.bootAdmin('faq');
            renderTable();
            C.toast('FAQ 草稿已生成，等待人工确认', { tone: 'jade' });
          } catch (err) { CSApi.toastError(err); }
        });
      }
    });
  }

  function openImport() {
    C.openModal({
      title: '导入 FAQ（CSV）',
      subtitle: '逐行校验，失败行会给出原因，不会静默丢弃，也不会产生半套数据。',
      wide: true,
      body: `<div class="stack-16">
        <div class="dropzone" data-dropzone>
          ${C.icon('upload', 'i-lg')}
          <strong>点击选择 CSV，或拖拽到这里</strong>
          <span class="tiny text-3">支持 UTF-8 · 表头：question,variants,answer,category,status</span>
          <span class="dropzone-name tiny text-4">尚未选择文件</span>
          <input type="file" accept=".csv,text/csv" hidden>
        </div>
        <div class="row" style="justify-content:space-between">
          <button class="btn-link" id="download-template">下载导入模板</button>
          <span class="tiny text-4">上次导入：2026-12-06 12:05 · 许川</span>
        </div>
        <div class="panel" style="border-radius:8px">
          <div class="panel-head" style="padding-bottom:8px"><div><h3 class="panel-title">校验结果</h3><p class="panel-sub">共 10 行 · 8 行可导入 · 2 行失败</p></div></div>
          <table class="table table-compact">
            <thead><tr><th>行</th><th>问题</th><th>结果</th><th>原因</th></tr></thead>
            <tbody>
              <tr><td>2</td><td>退款多久到账？</td><td><span class="result-pill result-success"><span class="dot" style="background:var(--jade)"></span>通过</span></td><td>—</td></tr>
              <tr><td>4</td><td>如何申请发票？</td><td><span class="result-pill result-success"><span class="dot" style="background:var(--jade)"></span>通过</span></td><td>—</td></tr>
              <tr><td>7</td><td>课程可以换班吗？</td><td><span class="result-pill result-denied"><span class="dot" style="background:var(--rose)"></span>失败</span></td><td>标准问题在「课程与班次」下已存在</td></tr>
              <tr><td>9</td><td>未成年人报名</td><td><span class="result-pill result-denied"><span class="dot" style="background:var(--rose)"></span>失败</span></td><td>status 枚举值非法：drafting</td></tr>
            </tbody>
          </table>
        </div>
        <div class="notice notice-gold">${C.icon('alert')}<div><strong>导入为草稿</strong><p>通过校验的行会以草稿状态写入，需人工检查后再发布。失败行不会写入。</p></div></div>
      </div>`,
      footer: `<button class="btn btn-quiet" data-close>取消</button><button class="btn btn-primary" id="import-start">开始导入</button>`,
      onMount(dialog, close) {
        C.initFileDrop(dialog);
        dialog.querySelector('#download-template').addEventListener('click', () => C.toast('演示原型不生成模板文件', { icon: 'info' }));
        dialog.querySelector('#import-start').addEventListener('click', async (e) => {
          if (!C.requirePerm('faq.edit', '导入 FAQ')) return;
          const input = dialog.querySelector('input[type=file]');
          const file = input && input.files ? input.files[0] : null;
          if (!file) { C.toast('请先选择 CSV 文件', { tone: 'rose', icon: 'alert' }); return; }
          const btn = e.currentTarget;
          btn.disabled = true;
          btn.innerHTML = '<span class="spinner"></span> 导入中';
          try {
            const result = await CSApi.admin.importFaqs(file);
            close();
            await CSApi.bootAdmin('faq');
            renderTable();
            C.toast(`导入完成：${result.success} 条成功，${result.failed.length} 条失败`, { tone: 'jade' });
          } catch (err) {
            CSApi.toastError(err);
            btn.disabled = false;
            btn.textContent = '开始导入';
          }
        });
      }
    });
  }

  function bind() {
    $('#faq-search').addEventListener('input', C.debounce((e) => { query = e.target.value.trim(); renderTable(); }, 140));
    $('#faq-category').addEventListener('change', (e) => { category = e.target.value === '全部' ? 'all' : e.target.value; renderTable(); });
    $('#faq-status').addEventListener('change', (e) => { status = e.target.value; renderTable(); });
    $('#faq-body').addEventListener('click', (e) => {
      const row = e.target.closest('[data-faq-id]');
      if (!row) return;
      const faq = M.faqs.find(f => f.id === Number(row.dataset.faqId));
      if (faq) openFaqDrawer(faq);
    });
    $('#faq-body').addEventListener('keydown', (e) => {
      if (e.key !== 'Enter') return;
      const row = e.target.closest('[data-faq-id]');
      if (!row) return;
      const faq = M.faqs.find(f => f.id === Number(row.dataset.faqId));
      if (faq) openFaqDrawer(faq);
    });
    $('#retrieval-btn').addEventListener('click', runRetrieval);
    $('#retrieval-input').addEventListener('keydown', (e) => { if (e.key === 'Enter') runRetrieval(); });
    $('#new-faq').addEventListener('click', () => {
      if (!C.requirePerm('faq.edit', '新建 FAQ')) return;
      openFaqDrawer(null);
    });
    $('#from-session').addEventListener('click', openFromSession);
    $('#import-btn').addEventListener('click', openImport);
    $('#export-btn').addEventListener('click', async () => {
      try {
        const blob = await CSApi.admin.exportFaqs();
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url; a.download = 'faqs.csv'; a.click();
        setTimeout(() => URL.revokeObjectURL(url), 1000);
        C.toast('FAQ CSV 已导出', { tone: 'jade' });
      } catch (err) { CSApi.toastError(err); }
    });
  }

  initFilters();
  bind();
  renderTable();
  renderRetrieval(M.retrievalResults, '课程可以退费吗');
})();
