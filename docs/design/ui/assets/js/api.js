/* =========================================================================
   问津 · 后端 API 客户端与联调适配层
   - 统一 fetch 封装：baseURL、Bearer token、envelope、错误码
   - 学生端 / 管理端 API
   - 后台页面启动引导与 MOCK → 真实数据映射
   ========================================================================= */
(function () {
  'use strict';

  const C = window.CS;
  const M = window.MOCK || {};
  if (!C) throw new Error('common.js must load before api.js');

  const TOKEN_KEY = 'cs.sessionToken';
  const SESSION_KEY = 'cs.session';
  const STUDENT_USER_KEY = 'cs.studentUser';
  const ADMIN_TOKEN_KEY = 'cs.adminToken';
  const ADMIN_USER_KEY = 'cs.adminUser';
  const API_BASE_KEY = 'cs.apiBase';

  const query = C.parseQuery();
  const storedBase = C.read(API_BASE_KEY, '');
  const isHttp = /^https?:$/.test(location.protocol);
  const DEFAULT_BASE = query.apiBase
    || storedBase
    || (location.protocol === 'file:' ? 'http://127.0.0.1:8000' : (isHttp && location.port !== '8000' ? 'http://127.0.0.1:8000' : location.origin));
  const BASE = String(DEFAULT_BASE).replace(/\/+$/, '');
  if (query.apiBase) C.store(API_BASE_KEY, BASE);

  const INTENT_LABEL = {
    course_consult: '课程咨询', order_query: '订单查询', learning_progress: '学习进度',
    refund_request: '退款申请', ticket_create: '工单提交', policy_faq: '政策 / FAQ',
    kb_query: '知识库', human_handoff: '转人工', chitchat: '闲聊', clarify: '澄清',
  };
  const ROLE_LABEL = { admin: '平台管理员', operator: '运营人员', auditor: '审计 / 只读' };
  const TASK_TITLE = {
    order_query: '订单查询', learning_progress: '学习进度', course_consult: '课程咨询',
    refund_request: '退款申请', ticket_create: '工单提交',
  };

  class ApiError extends Error {
    constructor(code, message, status, body) {
      super(message || '请求失败');
      this.name = 'ApiError';
      this.code = code || 'NETWORK_ERROR';
      this.status = status || 0;
      this.body = body || null;
    }
  }

  function token(kind) {
    return kind === 'admin' ? C.read(ADMIN_TOKEN_KEY, '') : C.read(TOKEN_KEY, '');
  }

  function authHeaders(kind) {
    const t = token(kind);
    return t ? { Authorization: `Bearer ${t}` } : {};
  }

  async function request(path, opts = {}) {
    const {
      method = 'GET', body = null, auth = 'none', headers = {}, timeout = 15000,
      raw = false, signal = null,
    } = opts;
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), timeout);
    if (signal) signal.addEventListener('abort', () => controller.abort(), { once: true });
    const finalHeaders = { ...headers, ...(auth === 'admin' || auth === 'student' ? authHeaders(auth) : {}) };
    if (body !== null && !(body instanceof FormData)) finalHeaders['Content-Type'] = 'application/json';
    let response;
    try {
      response = await fetch(`${BASE}${path}`, {
        method,
        headers: finalHeaders,
        body: body === null ? undefined : (body instanceof FormData ? body : JSON.stringify(body)),
        signal: controller.signal,
        credentials: 'omit',
      });
    } catch (err) {
      clearTimeout(timer);
      if (err.name === 'AbortError') throw new ApiError('CS_TIMEOUT', '请求超时，请稍后再试', 0);
      throw new ApiError('CS_NETWORK', '无法连接后端服务，请确认服务已启动', 0);
    }
    clearTimeout(timer);
    if (raw) {
      if (!response.ok) throw new ApiError('CS_HTTP_ERROR', `请求失败（${response.status}）`, response.status);
      return response;
    }
    let payload = null;
    try { payload = await response.json(); } catch (e) { /* non-JSON */ }
    if (!response.ok || !payload || payload.code !== 0) {
      const code = payload?.code || `CS_HTTP_${response.status}`;
      const message = payload?.message || `请求失败（${response.status}）`;
      throw new ApiError(code, message, response.status, payload);
    }
    return payload.data;
  }

  function toastError(err) {
    if (err instanceof ApiError) {
      C.toast(err.message || err.code, { tone: 'rose', icon: 'alert' });
    } else {
      C.toast('发生未知错误，请稍后再试', { tone: 'rose', icon: 'alert' });
    }
  }

  function offlineBanner(message = '后端服务暂不可用，当前展示本地演示数据。') {
    if (document.getElementById('cs-api-offline')) return;
    const page = document.querySelector('.page') || document.body;
    const el = document.createElement('div');
    el.id = 'cs-api-offline';
    el.className = 'notice notice-rose';
    el.style.marginBottom = '14px';
    el.innerHTML = `${C.icon('alert')}<div><strong>联调提示</strong><p>${C.escapeHtml(message)}</p></div>`;
    page.insertBefore(el, page.firstChild);
  }

  function fmt(value) {
    if (!value) return '—';
    return String(value).replace('T', ' ').slice(0, 16);
  }

  function pct(value) {
    return Math.round((Number(value) || 0) * 1000) / 10;
  }

  const student = {
    createSession(payload) {
      return request('/api/v1/cs/sessions', { method: 'POST', body: payload, headers: { 'X-Demo-Access-Code': 'DEMO-2026' } });
    },
    listSessions(params = {}) { return request(`/api/v1/cs/sessions${qs(params)}`, { auth: 'student' }); },
    getSession(id) { return request(`/api/v1/cs/sessions/${id}`, { auth: 'student' }); },
    refresh(id) { return request(`/api/v1/cs/sessions/${id}/token/refresh`, { method: 'POST', auth: 'student' }); },
    listMessages(id, params = {}) { return request(`/api/v1/cs/sessions/${id}/messages${qs(params)}`, { auth: 'student' }); },
    sendMessage(id, payload) { return request(`/api/v1/cs/sessions/${id}/messages`, { method: 'POST', body: payload, auth: 'student', timeout: 30000 }); },
    getState(id) { return request(`/api/v1/cs/sessions/${id}/state`, { auth: 'student' }); },
    cancelTask(id, taskId) { return request(`/api/v1/cs/sessions/${id}/tasks/${taskId}/cancel`, { method: 'POST', auth: 'student' }); },
    handoff(id, reason) { return request(`/api/v1/cs/sessions/${id}/handoff`, { method: 'POST', body: { reason }, auth: 'student', timeout: 30000 }); },
    feedback(id, score, comment) { return request(`/api/v1/cs/sessions/${id}/feedback`, { method: 'POST', body: { score, comment }, auth: 'student' }); },
    close(id) { return request(`/api/v1/cs/sessions/${id}/close`, { method: 'POST', auth: 'student' }); },
    async streamMessage(id, payload, handlers = {}) {
      const response = await request(`/api/v1/cs/sessions/${id}/messages/stream`, {
        method: 'POST', body: payload, auth: 'student', raw: true, timeout: 120000,
      });
      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = '';
      let event = 'message';
      let data = [];
      const dispatch = () => {
        if (!data.length) return;
        const parsed = JSON.parse(data.join('\n'));
        handlers.onEvent?.(event, parsed);
        event = 'message'; data = [];
      };
      while (true) {
        const { value, done } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        let idx;
        while ((idx = buffer.indexOf('\n')) >= 0) {
          const line = buffer.slice(0, idx).trimEnd();
          buffer = buffer.slice(idx + 1);
          if (!line) { dispatch(); continue; }
          if (line.startsWith('event:')) event = line.slice(6).trim();
          else if (line.startsWith('data:')) data.push(line.slice(5).trim());
        }
      }
      dispatch();
    },
  };

  const admin = {
    login(username, password) {
      return request('/api/v1/cs/admin/auth/login', { method: 'POST', body: { username, password } });
    },
    logout() { return request('/api/v1/cs/admin/auth/logout', { method: 'POST', auth: 'admin' }); },
    me() { return request('/api/v1/cs/admin/me', { auth: 'admin' }); },

    categories() { return request('/api/v1/cs/admin/kb/categories', { auth: 'admin' }); },
    createCategory(payload) { return request('/api/v1/cs/admin/kb/categories', { method: 'POST', body: payload, auth: 'admin' }); },
    updateCategory(id, payload) { return request(`/api/v1/cs/admin/kb/categories/${id}`, { method: 'PUT', body: payload, auth: 'admin' }); },
    deleteCategory(id) { return request(`/api/v1/cs/admin/kb/categories/${id}`, { method: 'DELETE', auth: 'admin' }); },

    articles(params = {}) { return request(`/api/v1/cs/admin/kb/articles${qs(params)}`, { auth: 'admin' }); },
    article(id) { return request(`/api/v1/cs/admin/kb/articles/${id}`, { auth: 'admin' }); },
    createArticle(payload) { return request('/api/v1/cs/admin/kb/articles', { method: 'POST', body: payload, auth: 'admin' }); },
    updateArticle(id, payload) { return request(`/api/v1/cs/admin/kb/articles/${id}`, { method: 'PUT', body: payload, auth: 'admin' }); },
    submitArticle(id) { return request(`/api/v1/cs/admin/kb/articles/${id}/submit`, { method: 'POST', auth: 'admin' }); },
    publishArticle(id) { return request(`/api/v1/cs/admin/kb/articles/${id}/publish`, { method: 'POST', auth: 'admin' }); },
    offlineArticle(id) { return request(`/api/v1/cs/admin/kb/articles/${id}/offline`, { method: 'POST', auth: 'admin' }); },
    articleVersions(id) { return request(`/api/v1/cs/admin/kb/articles/${id}/versions`, { auth: 'admin' }); },
    rollbackArticle(id, versionId) { return request(`/api/v1/cs/admin/kb/articles/${id}/rollback`, { method: 'POST', body: { versionId }, auth: 'admin' }); },
    copyArticle(id) { return request(`/api/v1/cs/admin/kb/articles/${id}/copy`, { method: 'POST', auth: 'admin' }); },

    faqs(params = {}) { return request(`/api/v1/cs/admin/faqs${qs(params)}`, { auth: 'admin' }); },
    faq(id) { return request(`/api/v1/cs/admin/faqs/${id}`, { auth: 'admin' }); },
    createFaq(payload) { return request('/api/v1/cs/admin/faqs', { method: 'POST', body: payload, auth: 'admin' }); },
    updateFaq(id, payload) { return request(`/api/v1/cs/admin/faqs/${id}`, { method: 'PUT', body: payload, auth: 'admin' }); },
    deleteFaq(id) { return request(`/api/v1/cs/admin/faqs/${id}`, { method: 'DELETE', auth: 'admin' }); },
    publishFaq(id) { return request(`/api/v1/cs/admin/faqs/${id}/publish`, { method: 'POST', auth: 'admin' }); },
    offlineFaq(id) { return request(`/api/v1/cs/admin/faqs/${id}/offline`, { method: 'POST', auth: 'admin' }); },
    importFaqs(file) {
      const data = new FormData();
      data.append('file', file);
      return request('/api/v1/cs/admin/faqs/import', { method: 'POST', body: data, auth: 'admin', timeout: 30000 });
    },
    async exportFaqs() {
      const response = await request('/api/v1/cs/admin/faqs/export', { auth: 'admin', raw: true });
      return response.blob();
    },
    retrievalTest(query, topK = 5) {
      return request('/api/v1/cs/admin/retrieval/test', { method: 'POST', body: { query, topK }, auth: 'admin' });
    },

    flows() { return request('/api/v1/cs/admin/flows', { auth: 'admin' }); },
    flow(id) { return request(`/api/v1/cs/admin/flows/${id}`, { auth: 'admin' }); },
    createFlow(payload) { return request('/api/v1/cs/admin/flows', { method: 'POST', body: payload, auth: 'admin' }); },
    updateFlow(id, payload) { return request(`/api/v1/cs/admin/flows/${id}`, { method: 'PUT', body: payload, auth: 'admin' }); },
    publishFlow(id) { return request(`/api/v1/cs/admin/flows/${id}/publish`, { method: 'POST', auth: 'admin' }); },
    rollbackFlow(id, versionId) { return request(`/api/v1/cs/admin/flows/${id}/rollback`, { method: 'POST', body: { versionId }, auth: 'admin' }); },
    testFlow(id, input) { return request(`/api/v1/cs/admin/flows/${id}/test`, { method: 'POST', body: { input }, auth: 'admin' }); },

    modelConfigs() { return request('/api/v1/cs/admin/model-configs', { auth: 'admin' }); },
    updateModelConfig(payload) { return request('/api/v1/cs/admin/model-configs', { method: 'PUT', body: payload, auth: 'admin' }); },
    testModelConfig(configKey) { return request('/api/v1/cs/admin/model-configs/test', { method: 'POST', body: { configKey }, auth: 'admin' }); },

    metrics(days = 7) { return request(`/api/v1/cs/admin/metrics/overview${qs({ days })}`, { auth: 'admin' }); },
    sessions(params = {}) { return request(`/api/v1/cs/admin/sessions${qs(params)}`, { auth: 'admin' }); },
    traces(id) { return request(`/api/v1/cs/admin/sessions/${id}/traces`, { auth: 'admin' }); },
    deleteSession(id) { return request(`/api/v1/cs/admin/sessions/${id}`, { method: 'DELETE', auth: 'admin' }); },
    handoffs(params = {}) { return request(`/api/v1/cs/admin/handoffs${qs(params)}`, { auth: 'admin' }); },
    auditLogs(params = {}) { return request(`/api/v1/cs/admin/audit-logs${qs(params)}`, { auth: 'admin' }); },
    users() { return request('/api/v1/cs/admin/users', { auth: 'admin' }); },
    createUser(payload) { return request('/api/v1/cs/admin/users', { method: 'POST', body: payload, auth: 'admin' }); },
    updateUser(id, payload) { return request(`/api/v1/cs/admin/users/${id}`, { method: 'PUT', body: payload, auth: 'admin' }); },
  };

  function qs(params) {
    const p = new URLSearchParams();
    Object.entries(params || {}).forEach(([k, v]) => {
      if (v !== undefined && v !== null && v !== '') p.set(k, v);
    });
    const s = p.toString();
    return s ? `?${s}` : '';
  }

  /* ---------------------------------------------------------------------
     登录态
     --------------------------------------------------------------------- */
  function setStudentSession(session, user) {
    C.store(TOKEN_KEY, session.sessionToken);
    C.store(SESSION_KEY, session);
    if (user) C.store(STUDENT_USER_KEY, user);
  }
  function studentSession() { return C.read(SESSION_KEY, null); }
  function studentUser() { return C.read(STUDENT_USER_KEY, null); }
  function clearStudentSession() {
    C.remove(TOKEN_KEY); C.remove(SESSION_KEY); C.remove(STUDENT_USER_KEY);
  }
  function setAdminSession(data) {
    C.store(ADMIN_TOKEN_KEY, data.token);
    C.store(ADMIN_USER_KEY, data.admin);
    C.setRole(data.admin?.role || 'operator');
  }
  function adminUser() { return C.read(ADMIN_USER_KEY, null); }
  function clearAdminSession() {
    C.remove(ADMIN_TOKEN_KEY); C.remove(ADMIN_USER_KEY);
  }
  function isAdminLoggedIn() { return Boolean(token('admin')); }
  function isStudentLoggedIn() { return Boolean(token('student')); }

  function requireStudent() {
    if (isStudentLoggedIn()) return true;
    location.replace('student-login.html');
    return false;
  }

  /* ---------------------------------------------------------------------
     管理端数据映射
     --------------------------------------------------------------------- */
  function mapCategoryTree(categories) {
    const byId = {};
    categories.forEach(c => {
      byId[c.id] = { id: c.id, name: c.name, code: c.code, count: c.count || 0, children: [] };
    });
    const roots = [];
    categories.forEach(c => {
      if (c.parentId && byId[c.parentId]) byId[c.parentId].children.push(byId[c.id]);
      else roots.push(byId[c.id]);
    });
    roots.forEach(r => {
      const own = r.count || 0;
      const childTotal = r.children.reduce((sum, c) => sum + (c.count || 0), 0);
      r.count = own + childTotal;
    });
    return roots;
  }

  function categoryPathMap(categories) {
    const byId = {};
    categories.forEach(c => { byId[c.id] = c; });
    const paths = {};
    categories.forEach(c => {
      const names = [c.name];
      let parent = c.parentId;
      let guard = 0;
      while (parent && byId[parent] && guard++ < 10) {
        names.unshift(byId[parent].name);
        parent = byId[parent].parentId;
      }
      paths[c.id] = names.join(' / ');
    });
    return paths;
  }

  function uiArticle(a, paths) {
    return {
      id: a.id, title: a.title, category: paths[a.categoryId] || a.category || '未分类',
      status: a.status, version: a.currentVersionId ? '线上' : '—',
      indexStatus: a.indexStatus, updatedAt: fmt(a.updatedAt),
      author: a.author || '—', scope: a.scope,
      effectiveFrom: a.effectiveFrom || '—', effectiveTo: a.effectiveTo || '长期',
      tags: a.tags || [], contentMd: a.contentMd, currentVersionId: a.currentVersionId,
      categoryId: a.categoryId,
    };
  }

  function uiFaq(f, paths) {
    return {
      id: f.id, question: f.question, answer: f.answer,
      variants: f.variants || [], category: paths[f.categoryId] || '未分类',
      categoryId: f.categoryId, status: f.status, priority: f.priority || 0,
      hits: 0, updatedAt: fmt(f.updatedAt),
    };
  }

  function uiFlow(f) {
    const def = f.definition || {};
    return {
      id: f.id, code: f.flowCode, name: f.flowName, intents: f.intents || def.intents || [],
      status: f.status, version: f.version || '—', updatedAt: fmt(f.updatedAt),
      author: '—', write: Boolean(f.writeOperation),
      slotCount: (def.slots || []).length, stepCount: (def.steps || []).length,
      definition: def,
    };
  }

  function uiSession(s) {
    const created = s.createdAt ? new Date(String(s.createdAt).replace(' ', 'T')) : null;
    const last = s.lastMessageAt ? new Date(String(s.lastMessageAt).replace(' ', 'T')) : null;
    let duration = '—';
    if (created && last && !Number.isNaN(created.getTime()) && !Number.isNaN(last.getTime())) {
      const sec = Math.max(0, Math.round((last - created) / 1000));
      duration = `${Math.floor(sec / 60)} 分 ${String(sec % 60).padStart(2, '0')} 秒`;
    }
    const intent = INTENT_LABEL[s.intent] || s.intent || '—';
    return {
      id: s.sessionId, no: s.sessionNo, user: s.user || '—', userId: String(s.userId || ''),
      channel: s.channel, intent, task: intent, status: s.status,
      handoff: s.handoffStatus || 'none', duration,
      messages: s.messageCount || 0, createdAt: fmt(s.createdAt),
      traceId: '—', csat: null,
    };
  }

  function uiMetric(m, days) {
    const trend = (m.trend || []).map(x => ({ date: x.date, sessions: x.sessions }));
    const firstToken = (Number(m.firstTokenP95) || 0) / 1000;
    return {
      range: `${m.range?.start || ''} 至 ${m.range?.end || ''}`,
      days,
      sessions: m.sessions || 0, messages: m.messages || 0, activeUsers: m.activeUsers || 0,
      containment: pct(m.containment), containmentDelta: 0,
      taskCompletion: pct(m.taskCompletion), taskDelta: 0,
      handoffRate: pct(m.handoffRate), handoffDelta: 0,
      firstTokenP95: firstToken, firstTokenDelta: 0,
      e2eP95: (Number(m.e2eP95) || 0) / 1000,
      csat: m.csat || 0, csatResponses: 0,
      trend,
      latency: trend.map(x => ({ date: x.date, v: firstToken })),
    };
  }

  async function hydrateDashboard() {
    const [d7, d30] = await Promise.all([admin.metrics(7), admin.metrics(30)]);
    M.metrics = M.metrics || {};
    M.metrics.d7 = uiMetric(d7, 7);
    M.metrics.d30 = uiMetric(d30, 30);
    const total = (d7.intentDistribution || []).reduce((sum, x) => sum + x.count, 0) || 1;
    M.metrics.intentDistribution = (d7.intentDistribution || []).map(x => ({
      name: INTENT_LABEL[x.name] || x.name, count: x.count,
      pct: Math.round(x.count / total * 1000) / 10,
    }));
    M.metrics.taskCompletion = (d7.taskCompletionByType || []).map(x => ({
      name: TASK_TITLE[x.name] || x.name, pct: x.pct, count: x.count,
    }));
    const reasons = d7.handoffReasons || [];
    const reasonTotal = reasons.reduce((sum, x) => sum + x.count, 0) || 1;
    M.metrics.handoffReasons = reasons.map(x => ({
      name: x.name, count: x.count, pct: Math.round(x.count / reasonTotal * 1000) / 10,
    }));
    M.metrics.recentHandoffs = (d7.recentHandoffs || []).map(x => ({
      time: fmt(x.createdAt).slice(11, 16), user: `会话 ${x.sessionId}`,
      reason: x.reason || '转人工', ticketNo: x.ticketNo || '—', status: x.status,
    }));
    M.metrics.faqTop = [];
    M.metrics.unmatched = [];
  }

  async function hydrateKb() {
    const [categories, articles] = await Promise.all([
      admin.categories(), admin.articles({ pageSize: 100 }),
    ]);
    M.kbCategories = mapCategoryTree(categories);
    const paths = categoryPathMap(categories);
    M.kbArticles = (articles.list || []).map(a => uiArticle(a, paths));
    M.kbAllCategories = categories;
  }

  async function hydrateKbEdit() {
    const categories = await admin.categories();
    M.kbAllCategories = categories;
    const paths = categoryPathMap(categories);
    const params = C.parseQuery();
    const id = Number(params.id || (params.new === '1' ? 0 : 301));
    if (id && params.new !== '1') {
      const [article, versions] = await Promise.all([admin.article(id), admin.articleVersions(id)]);
      M.kbArticles = [uiArticle(article, paths)];
      M.kbVersions = (versions || []).map(v => ({
        version: `v${v.versionNo}`, versionId: v.id, note: v.changeNote || '',
        author: v.createdBy ? `#${v.createdBy}` : '—', at: fmt(v.createdAt),
        current: v.id === article.currentVersionId,
      }));
    } else {
      M.kbArticles = [];
      M.kbVersions = [];
    }
  }

  async function hydrateFaq() {
    const [categories, faqs] = await Promise.all([
      admin.categories(), admin.faqs({ pageSize: 100 }),
    ]);
    const paths = categoryPathMap(categories);
    M.faqs = (faqs.list || []).map(f => uiFaq(f, paths));
    M.faqCategories = ['全部', ...mapCategoryTree(categories).map(c => c.name)];
    M.kbAllCategories = categories;
  }

  async function hydrateFlows() {
    const flows = await admin.flows();
    M.flows = (flows || []).map(uiFlow);
    M.flowDetails = {};
    (flows || []).forEach(f => {
      M.flowDetails[f.flowCode] = f.definition || {
        flowCode: f.flowCode, flowName: f.flowName, intents: f.intents || [],
        slots: [], steps: [], confirmPolicy: 'none',
        handoffPolicy: { onFailure: 'offer_ticket', maxRetries: 3 },
      };
    });
    M.flowDefinitions = flows || [];
  }

  async function hydrateModels() {
    const configs = await admin.modelConfigs();
    const byType = { chat: 'chat', embedding: 'embedding', rerank: 'rerank' };
    const next = { ...(M.modelConfigs || {}) };
    (configs || []).forEach(c => {
      const key = byType[c.configType] || c.configType;
      next[key] = {
        configKey: c.configKey, provider: c.provider, baseUrl: c.baseUrl,
        model: c.modelName, apiKey: c.apiKeyMasked,
        timeout: c.timeoutMs, status: c.status === 'active' ? 'connected' : 'disabled',
        temperature: c.params?.temperature, maxTokens: c.params?.maxOutputTokens,
        contextTokens: c.params?.maxContextTokens, dimension: c.params?.dimension,
        batchSize: c.params?.batchSize, topN: c.params?.topN,
        fallback: c.params?.fallbackModel, note: c.params?.note || '',
        raw: c,
      };
    });
    M.modelConfigs = next;
  }

  async function hydrateSessions() {
    const [sessions, handoffs] = await Promise.all([
      admin.sessions({ pageSize: 100 }), admin.handoffs({ pageSize: 50 }),
    ]);
    M.adminSessions = (sessions.list || []).map(uiSession);
    M.handoffRecords = (handoffs || []).map(h => ({
      id: h.handoffNo, time: fmt(h.createdAt), sessionNo: `会话 ${h.sessionId}`,
      user: `会话 ${h.sessionId}`, reason: h.reason || '—', ticketNo: h.ticketNo || '—',
      ticketType: h.ticketNo ? '售后' : '—', status: h.status, summary: h.summary || '',
    }));
  }

  async function hydrateAudit() {
    const data = await admin.auditLogs({ pageSize: 100 });
    M.auditLogs = (data.list || []).map(l => ({
      id: l.auditNo, time: fmt(l.createdAt),
      operator: l.adminUserId ? `管理员 #${l.adminUserId}` : '系统',
      role: l.adminUserId ? '后台账号' : '系统', action: l.action,
      target: `${l.targetType || '—'} ${l.targetId || ''}`.trim(),
      targetType: l.targetType || '—', result: l.result, ip: l.ip || '—',
      before: l.before, after: l.after, error: l.errorMessage || '',
    }));
  }

  async function hydrateUsers() {
    const users = await admin.users();
    M.adminUsers = (users || []).map(u => ({
      id: u.id, username: u.username, name: u.displayName || u.username,
      role: u.role, roleName: ROLE_LABEL[u.role] || u.role, staffId: u.eduStaffId || '',
      status: u.status, lastLogin: fmt(u.lastLoginAt), createdAt: '—', raw: u,
    }));
  }

  async function hydrate(page) {
    switch (page) {
      case 'dashboard': return hydrateDashboard();
      case 'kb': return hydrateKb();
      case 'kb-edit': return hydrateKbEdit();
      case 'faq': return hydrateFaq();
      case 'flows': return hydrateFlows();
      case 'models': return hydrateModels();
      case 'sessions': return hydrateSessions();
      case 'audit': return hydrateAudit();
      case 'users': return hydrateUsers();
      default: return undefined;
    }
  }

  const live = { admin: false, student: false };

  async function bootAdmin(page) {
    if (!isAdminLoggedIn()) {
      const target = encodeURIComponent(location.pathname.split('/').pop() + location.search);
      location.replace(`admin-login.html?next=${target}`);
      return false;
    }
    const cached = adminUser();
    if (cached?.role) C.setRole(cached.role);
    try {
      const me = await admin.me();
      C.store(ADMIN_USER_KEY, me);
      C.setRole(me.role);
      await hydrate(page);
      live.admin = true;
      return true;
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) {
        clearAdminSession();
        location.replace('admin-login.html');
        return false;
      }
      if (err instanceof ApiError && err.status === 403) {
        C.toast('当前角色无权访问该页面', { tone: 'rose', icon: 'shield' });
        setTimeout(() => location.replace('admin-dashboard.html'), 700);
        return false;
      }
      offlineBanner();
      live.admin = false;
      return false;
    }
  }

  async function bootStudent() {
    if (!isStudentLoggedIn()) {
      location.replace('student-login.html');
      return false;
    }
    try {
      const session = studentSession();
      if (!session?.sessionId) throw new ApiError('CS_SESSION_NOT_FOUND', '会话不存在', 404);
      const [detail, sessions, messages, state] = await Promise.all([
        student.getSession(session.sessionId),
        student.listSessions({ pageSize: 50 }),
        student.listMessages(session.sessionId, { pageSize: 100 }),
        student.getState(session.sessionId),
      ]);
      live.student = true;
      return { session, detail, sessions, messages, state };
    } catch (err) {
      if (err instanceof ApiError && (err.status === 401 || err.status === 404)) {
        clearStudentSession();
        location.replace('student-login.html');
        return false;
      }
      offlineBanner();
      live.student = false;
      return false;
    }
  }

  function adminName() {
    const u = adminUser();
    return u?.displayName || u?.username || '管理员';
  }

  async function logoutAdmin() {
    try { if (isAdminLoggedIn()) await admin.logout(); } catch (e) { /* ignore */ }
    clearAdminSession();
    location.href = 'admin-login.html';
  }

  const cachedAdmin = adminUser();
  if (cachedAdmin && cachedAdmin.role) C.setRole(cachedAdmin.role);

  window.CSApi = {
    BASE, ApiError, request, toastError, offlineBanner, qs,
    student, admin,
    setStudentSession, studentSession, studentUser, clearStudentSession,
    setAdminSession, adminUser, adminName, clearAdminSession, logoutAdmin,
    isAdminLoggedIn, isStudentLoggedIn, requireStudent,
    bootAdmin, bootStudent,
    live,
    mapCategoryTree, categoryPathMap, uiArticle, uiFaq, uiFlow, uiSession, uiMetric,
    INTENT_LABEL, ROLE_LABEL, TASK_TITLE, fmt,
  };
})();
