/* JobShield AI - shared behaviour: sidebar, toasts, API helper, small DOM utilities. */
'use strict';

const JS = (() => {
  const body = document.body;

  /* ---- storage (never throws) ---- */
  const store = {
    get(k) { try { return localStorage.getItem(k); } catch (e) { return null; } },
    set(k, v) { try { localStorage.setItem(k, v); } catch (e) { /* ignore */ } }
  };

  /* ---- sidebar ---- */
  if (store.get('js-sidebar') === 'collapsed') body.classList.add('sidebar-collapsed');
  const collapseBtn = document.getElementById('collapse-btn');
  if (collapseBtn) collapseBtn.addEventListener('click', () => {
    body.classList.toggle('sidebar-collapsed');
    store.set('js-sidebar', body.classList.contains('sidebar-collapsed') ? 'collapsed' : 'expanded');
  });
  const menuBtn = document.getElementById('menu-btn');
  const closeMenu = () => body.classList.remove('sidebar-open');
  if (menuBtn) menuBtn.addEventListener('click', () => body.classList.add('sidebar-open'));
  const overlay = document.getElementById('sidebar-overlay');
  if (overlay) overlay.addEventListener('click', closeMenu);
  document.addEventListener('keydown', e => { if (e.key === 'Escape') closeMenu(); });

  /* ---- DOM helper: h('div', {class:'x'}, 'text', childNode) - text is always inserted safely ---- */
  function h(tag, attrs, ...kids) {
    const el = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs || {})) {
      if (v === null || v === undefined || v === false) continue;
      if (k === 'class') el.className = v;
      else if (k === 'style' && typeof v === 'object') Object.assign(el.style, v);
      else if (k.startsWith('on') && typeof v === 'function') el.addEventListener(k.slice(2), v);
      else el.setAttribute(k, v === true ? '' : v);
    }
    for (const kid of kids.flat()) {
      if (kid === null || kid === undefined || kid === false) continue;
      el.append(kid.nodeType ? kid : document.createTextNode(String(kid)));
    }
    return el;
  }
  const NS = 'http://www.w3.org/2000/svg';
  function icon(name, size = 18) {
    const svg = document.createElementNS(NS, 'svg');
    svg.setAttribute('class', 'icon'); svg.setAttribute('width', size); svg.setAttribute('height', size);
    svg.setAttribute('aria-hidden', 'true');
    const use = document.createElementNS(NS, 'use'); use.setAttribute('href', '#i-' + name);
    svg.append(use); return svg;
  }

  /* ---- toasts ---- */
  function toast(message, type = 'info', ms = 5000) {
    const host = document.getElementById('toasts');
    if (!host) return;
    const iconName = { success: 'check', error: 'alert', warn: 'alert', info: 'info' }[type] || 'info';
    const el = h('div', { class: 'toast ' + type, role: type === 'error' ? 'alert' : 'status' },
      icon(iconName), h('div', null, message),
      h('button', { 'aria-label': 'Dismiss', onclick: () => el.remove() }, icon('x', 14)));
    host.append(el);
    if (ms) setTimeout(() => el.remove(), ms);
  }
  document.querySelectorAll('[data-flash]').forEach(n => toast(n.textContent, n.dataset.flash === 'error' ? 'error' : 'info', 7000));

  /* ---- API ---- */
  async function api(url, options) {
    let res;
    try { res = await fetch(url, { headers: { Accept: 'application/json' }, ...options }); }
    catch (e) { throw new Error('Cannot reach the server. Is the Flask app running?'); }
    let data = null;
    try { data = await res.json(); } catch (e) { /* non-JSON */ }
    if (!res.ok) {
      const err = new Error((data && data.error) || res.statusText || 'Request failed');
      err.status = res.status; err.details = data && data.details;
      throw err;
    }
    return data;
  }

  /* ---- formatting ---- */
  const pct = (v, d = 1) => (v === null || v === undefined || isNaN(v)) ? '-' : (v * 100).toFixed(d) + '%';
  const fmtDate = iso => {
    const d = new Date(iso);
    return isNaN(d) ? iso : d.toLocaleString(undefined, { day: '2-digit', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit' });
  };
  const shortDay = iso => { const d = new Date(iso + 'T00:00:00'); return isNaN(d) ? iso : d.toLocaleDateString(undefined, { day: '2-digit', month: 'short' }); };

  const verdictBadge = p => h('span', { class: 'badge ' + (p.is_fake ? 'badge-bad' : 'badge-good') },
    icon(p.is_fake ? 'alert' : 'check'), p.label);
  const riskBadge = level => h('span', { class: 'badge ' + ({ High: 'badge-bad', Medium: 'badge-warn', Low: 'badge-good' }[level] || 'badge-muted') }, level + ' risk');

  function emptyState(iconName, title, text, action) {
    return h('div', { class: 'empty' }, h('div', { class: 'empty-icon' }, icon(iconName)), h('h3', null, title), h('p', null, text), action || null);
  }
  const errorState = msg => h('div', { class: 'error-state', role: 'alert' }, msg);

  /* ---- engine status pill (sidebar) from /health ---- */
  (async () => {
    const dot = document.getElementById('engine-dot'); if (!dot) return;
    try {
      const d = await api('/health');
      const n = (d.models_available || []).length;
      dot.className = 'dot ' + (n ? 'ok' : 'err');
      document.getElementById('engine-title').textContent = n ? 'Detection engine online' : 'No trained model';
      document.getElementById('engine-detail').textContent = n ? n + ' of 4 models loaded' : 'Run python train_model.py';
    } catch (e) {
      dot.className = 'dot err';
      document.getElementById('engine-title').textContent = 'Engine unreachable';
      document.getElementById('engine-detail').textContent = e.message;
    }
  })();

  return { h, icon, toast, api, pct, fmtDate, shortDay, verdictBadge, riskBadge, emptyState, errorState, store };
})();
