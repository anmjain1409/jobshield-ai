/* Analytics - /api/stats (distribution, trend, risk, per-model usage) and /api/models (performance). */
(async function () {
  const { h, icon, api, pct } = JS;
  const $ = id => document.getElementById(id);
  const put = (id, node) => $(id).replaceChildren(node);
  const canvas = (id, label) => h('canvas', { id, role: 'img', 'aria-label': label });
  const empty = () => JS.emptyState('chart', 'No data yet', 'This chart fills in as job postings are analyzed.',
    h('a', { class: 'btn btn-secondary btn-sm', href: '/detect' }, 'Analyze a job'));

  /* ---- performance (independent of the trend range) ---- */
  api('/api/models').then(m => {
    put('w-models', canvas('chart-models', 'Accuracy, precision, recall and F1 for each model'));
    drawModelMetricsChart('chart-models', m.models, true);
    const by = k => m.models.reduce((a, b) => (b[k] > a[k] ? b : a));
    const best = m.models.find(x => x.is_best) || by('f1');
    const lowRecall = m.models.reduce((a, b) => (b.recall < a.recall ? b : a));
    const items = [
      ['star', h('span', null, h('strong', null, best.name), ' has the best F1-score (', pct(best.f1), ').')],
      ['check', h('span', null, h('strong', null, by('precision').name), ' is the most precise (', pct(by('precision').precision), '): fewest false alarms.')],
      ['alert', h('span', null, h('strong', null, by('recall').name), ' finds the most fake jobs (recall ', pct(by('recall').recall), ').')],
      ['info', h('span', null, h('strong', null, lowRecall.name), ' misses the most fake jobs: ', lowRecall.confusion_matrix.fn, ' of ',
        lowRecall.confusion_matrix.fn + lowRecall.confusion_matrix.tp, ' in the test set.')],
      ['layers', h('span', null, 'Evaluated on ', m.test_samples, ' held-out postings; trained on ', m.train_samples, '.')]
    ];
    put('w-insights', h('ul', { class: 'insights' }, items.map(([ic, body]) => h('li', null, icon(ic, 16), body))));
  }).catch(e => {
    const msg = e.status === 404 ? JS.emptyState('cpu', 'Models not trained', 'Run python train_model.py to generate evaluation results.') : JS.errorState('Could not load model metrics: ' + e.message);
    put('w-models', msg); put('w-insights', msg.cloneNode(true));
  });

  /* ---- prediction statistics ---- */
  let days = 30;
  async function loadStats() {
    try {
      const s = await api('/api/stats?days=' + days);
      $('a-total').textContent = s.total_analyzed;
      $('a-rate').textContent = s.total_analyzed ? s.fake_percentage + '%' : '-';
      $('a-rate-sub').textContent = s.fake + ' of ' + s.total_analyzed + ' analyzed';
      $('a-conf').textContent = s.total_analyzed ? pct(s.average_confidence) : '-';
      const top = s.by_model[0];
      $('a-model').textContent = top ? top.model : '-';
      $('a-model-sub').textContent = top ? top.count + ' prediction' + (top.count === 1 ? '' : 's') : 'No predictions yet';
      $('trend-sub').textContent = 'Last ' + days + ' days';

      if (!s.total_analyzed) { ['w-split', 'w-trend', 'w-risk', 'w-bymodel'].forEach(id => put(id, empty())); return; }
      put('w-split', canvas('chart-split', 'Genuine versus potentially fake distribution')); drawSplitChart('chart-split', s.genuine, s.fake);
      put('w-trend', canvas('chart-trend', 'Daily detections')); drawTrendChart('chart-trend', s.daily);

      put('w-risk', canvas('chart-risk', 'Predictions by risk level'));
      const r = s.risk_distribution;
      mount('chart-risk', { type: 'bar',
        data: { labels: ['Low risk', 'Medium risk', 'High risk'], datasets: [{ data: [r.Low, r.Medium, r.High],
          backgroundColor: [COLORS.good, COLORS.warn, COLORS.bad], borderRadius: 5, maxBarThickness: 56 }] },
        options: { ...baseOpts, plugins: { legend: { display: false } },
          scales: { x: { grid: { display: false } }, y: { beginAtZero: true, ticks: { precision: 0 } } } } });

      put('w-bymodel', canvas('chart-bymodel', 'Predictions per model, split by verdict'));
      mount('chart-bymodel', { type: 'bar',
        data: { labels: s.by_model.map(x => x.model), datasets: [
          { label: 'Likely Genuine', data: s.by_model.map(x => x.count - x.fake), backgroundColor: COLORS.good, borderRadius: 4, maxBarThickness: 26 },
          { label: 'Potentially Fake', data: s.by_model.map(x => x.fake), backgroundColor: COLORS.bad, borderRadius: 4, maxBarThickness: 26 }] },
        options: { ...baseOpts, indexAxis: 'y', plugins: { legend: { position: 'bottom' } },
          scales: { x: { stacked: true, beginAtZero: true, ticks: { precision: 0 } }, y: { stacked: true, grid: { display: false } } } } });
    } catch (e) {
      ['w-split', 'w-trend', 'w-risk', 'w-bymodel'].forEach(id => put(id, JS.errorState('Could not load statistics: ' + e.message)));
      JS.toast('Could not load statistics: ' + e.message, 'error');
    }
  }
  document.querySelectorAll('#range .chip').forEach(btn => btn.addEventListener('click', () => {
    document.querySelectorAll('#range .chip').forEach(b => b.classList.toggle('active', b === btn));
    days = +btn.dataset.days; loadStats();
  }));
  loadStats();
})();
