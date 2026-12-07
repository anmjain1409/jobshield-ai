/* Overview page - everything rendered from /api/stats, /api/models and /api/predictions. */
(async function () {
  const { h, icon, api, pct, fmtDate } = JS;
  const $ = id => document.getElementById(id);
  const put = (id, node) => { const el = $(id); el.replaceChildren(node); };
  const reportUrl = id => '/result/' + id;

  const [stats, models, recent] = await Promise.allSettled([
    api('/api/stats?days=14'), api('/api/models'), api('/api/predictions?limit=6')
  ]);

  /* ---- KPIs + charts ---- */
  if (stats.status === 'fulfilled') {
    const s = stats.value;
    $('kpi-total').textContent = s.total_analyzed;
    $('kpi-fake').textContent = s.fake;
    $('kpi-genuine').textContent = s.genuine;
    $('kpi-rate').textContent = s.total_analyzed ? s.fake_percentage + '%' : '-';
    $('kpi-total-sub').textContent = s.total_analyzed ? 'Avg. model confidence ' + pct(s.average_confidence) : 'No analyses yet';
    $('kpi-fake-sub').textContent = s.fake_percentage + '% of all analyzed';
    $('kpi-genuine-sub').textContent = s.genuine_percentage + '% of all analyzed';

    const emptyChart = JS.emptyState('trend', 'No data yet', 'Charts appear after the first job is analyzed.',
      h('a', { class: 'btn btn-secondary btn-sm', href: '/detect' }, 'Analyze a job'));
    if (!s.total_analyzed) {
      put('trend-wrap', emptyChart); put('split-wrap', emptyChart.cloneNode(true));
    } else {
      $('trend-wrap').replaceChildren(h('canvas', { id: 'chart-trend', role: 'img', 'aria-label': 'Daily detections, stacked by verdict' }));
      $('split-wrap').replaceChildren(h('canvas', { id: 'chart-split', role: 'img', 'aria-label': 'Share of genuine versus potentially fake jobs' }));
      drawTrendChart('chart-trend', s.daily);
      drawSplitChart('chart-split', s.genuine, s.fake);
    }
  } else {
    ['kpi-total', 'kpi-fake', 'kpi-genuine', 'kpi-rate'].forEach(id => { $(id).textContent = '-'; });
    put('trend-wrap', JS.errorState('Could not load statistics: ' + stats.reason.message));
    put('split-wrap', JS.errorState('Could not load statistics.'));
  }

  /* ---- model summary: real evaluation metrics ---- */
  if (models.status === 'fulfilled') {
    const m = models.value;
    const rows = [...m.models].sort((a, b) => b.f1 - a.f1);
    const best = rows.find(x => x.is_best) || rows[0];
    put('model-summary', h('div', null,
      h('p', { class: 'muted small' }, 'F1-score of the fake class on the hold-out test set (', m.test_samples, ' postings). Best model: ',
        h('strong', { style: { color: 'var(--text)' } }, best.name), '.'),
      h('div', { class: 'model-bars' }, rows.map(r => h('div', { class: 'model-bar-row' },
        h('span', { class: 'name', title: r.name }, r.is_best ? icon('star', 14) : null, r.name),
        h('div', { class: 'bar-track', role: 'img', 'aria-label': r.name + ' F1 ' + pct(r.f1) },
          h('div', { class: 'bar-fill' + (r.is_best ? ' best' : ''), style: { width: (r.f1 * 100).toFixed(1) + '%' } })),
        h('span', { class: 'val' }, pct(r.f1))))),
      h('p', { class: 'muted small', style: { marginTop: '14px', marginBottom: 0 } },
        'Precision ', pct(best.precision), ' · Recall ', pct(best.recall), ' · Accuracy ', pct(best.accuracy), ' (', best.name, ')')));
  } else {
    put('model-summary', models.reason.status === 404
      ? JS.emptyState('cpu', 'Models not trained', 'Run python train_model.py to train and evaluate the four models.')
      : JS.errorState('Could not load model metrics: ' + models.reason.message));
  }

  /* ---- recent reports + activity ---- */
  if (recent.status === 'fulfilled') {
    const items = recent.value.items;
    if (!items.length) {
      const e = JS.emptyState('file', 'No reports yet', 'Analyze your first job posting to generate a detection report.',
        h('a', { class: 'btn btn-primary btn-sm', href: '/detect' }, 'Open AI Job Scanner'));
      put('recent-table', e); put('activity', e.cloneNode(true));
    } else {
      put('recent-table', h('div', { class: 'table-wrap' }, h('table', { class: 'table' },
        h('thead', null, h('tr', null, ['Job title', 'Company', 'Verdict', 'Risk', 'Confidence', ''].map((t, i) => h('th', { class: [1, 3, 4].includes(i) ? 'hide-sm' : null }, t)))),
        h('tbody', null, items.slice(0, 5).map(r => h('tr', null,
          h('td', null, h('div', { class: 'cell-title' }, r.title)),
          h('td', { class: 'hide-sm' }, h('div', { class: 'cell-title', style: { maxWidth: '150px', fontWeight: 400, color: 'var(--text-2)' }, title: r.company || '' }, r.company || '—')),
          h('td', null, JS.verdictBadge(r)), h('td', { class: 'hide-sm' }, JS.riskBadge(r.risk)),
          h('td', { class: 'hide-sm' }, pct(r.confidence)),
          h('td', null, h('a', { href: reportUrl(r.id) }, 'View'))))))));
      put('activity', h('ul', { class: 'feed' }, items.map(r => h('li', null,
        h('div', { class: 'feed-dot ' + (r.is_fake ? 'bad' : 'good') }, icon(r.is_fake ? 'alert' : 'check')),
        h('div', { class: 'feed-main' }, h('strong', null, r.title), h('span', null, r.label + ' · ' + fmtDate(r.created_at))),
        h('a', { href: reportUrl(r.id), 'aria-label': 'Open report ' + r.id }, icon('arrow'))))));
    }
  } else {
    put('recent-table', JS.errorState('Could not load reports: ' + recent.reason.message));
    put('activity', JS.errorState('Could not load activity.'));
  }
})();
