/* Model Intelligence charts, fed by /api/models. */
(async function () {
  const { h } = JS;
  try {
    const m = await JS.api('/api/models');
    const a = document.getElementById('metrics-wrap'), b = document.getElementById('errors-wrap');
    a.replaceChildren(h('canvas', { id: 'chart-models', role: 'img', 'aria-label': 'Accuracy, precision, recall and F1 for each model' }));
    b.replaceChildren(h('canvas', { id: 'chart-errors', role: 'img', 'aria-label': 'False positives and false negatives per model' }));
    drawModelMetricsChart('chart-models', m.models);
    mount('chart-errors', {
      type: 'bar',
      data: { labels: m.models.map(x => x.name), datasets: [
        { label: 'False positives (genuine flagged fake)', data: m.models.map(x => x.confusion_matrix.fp), backgroundColor: COLORS.warn, borderRadius: 4, maxBarThickness: 34 },
        { label: 'False negatives (fake missed)', data: m.models.map(x => x.confusion_matrix.fn), backgroundColor: COLORS.bad, borderRadius: 4, maxBarThickness: 34 }] },
      options: { ...baseOpts, interaction: { mode: 'index', intersect: false },
        scales: { x: { grid: { display: false } }, y: { beginAtZero: true, ticks: { precision: 0 } } },
        plugins: { legend: { position: 'bottom' } } }
    });
  } catch (e) {
    ['metrics-wrap', 'errors-wrap'].forEach(id => document.getElementById(id).replaceChildren(JS.errorState('Could not load model metrics: ' + e.message)));
  }
})();
