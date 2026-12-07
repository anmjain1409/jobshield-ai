/* Chart.js theme + shared chart builders for JobShield AI.
   Metric series colors (accuracy / precision / recall / F1) were validated against the
   #111C30 surface for lightness band, CVD separation and 3:1 contrast. Genuine / fake use
   the reserved status colors and are always accompanied by a text label. */
'use strict';

const COLORS = {
  accuracy: '#2878F0', precision: '#12ADB7', recall: '#D98505', f1: '#8570EA',
  good: '#2ECC8F', bad: '#F0525B', warn: '#F5A524', blue: '#2878F0', cyan: '#18C9D2',
  text: '#B6C4D9', muted: '#8FA3BF', grid: 'rgba(143,163,191,.14)', surface: '#111C30'
};
const METRICS = [['accuracy', 'Accuracy'], ['precision', 'Precision'], ['recall', 'Recall'], ['f1', 'F1-score']];

if (window.Chart) {
  Chart.defaults.color = COLORS.muted;
  Chart.defaults.font.family = '"Inter","Segoe UI",system-ui,sans-serif';
  Chart.defaults.font.size = 12;
  Chart.defaults.borderColor = COLORS.grid;
  Chart.defaults.plugins.legend.labels.usePointStyle = true;
  Chart.defaults.plugins.legend.labels.pointStyle = 'rectRounded';
  Chart.defaults.plugins.legend.labels.boxWidth = 9;
  Chart.defaults.plugins.legend.labels.color = COLORS.text;
  Chart.defaults.plugins.tooltip.backgroundColor = '#1C2D49';
  Chart.defaults.plugins.tooltip.borderColor = 'rgba(143,163,191,.32)';
  Chart.defaults.plugins.tooltip.borderWidth = 1;
  Chart.defaults.plugins.tooltip.padding = 10;
  Chart.defaults.plugins.tooltip.titleColor = '#E6EDF7';
  Chart.defaults.plugins.tooltip.bodyColor = '#B6C4D9';
  Chart.defaults.animation.duration = 500;
}

const charts = {};
function mount(canvasId, config) {
  const el = document.getElementById(canvasId);
  if (!el) return null;
  if (charts[canvasId]) charts[canvasId].destroy();
  charts[canvasId] = new Chart(el, config);
  return charts[canvasId];
}
const baseOpts = { responsive: true, maintainAspectRatio: false };

/** Genuine vs potentially fake doughnut; the centre shows the total. */
function drawSplitChart(canvasId, genuine, fake) {
  const total = genuine + fake;
  return mount(canvasId, {
    type: 'doughnut',
    data: { labels: ['Likely Genuine', 'Potentially Fake'],
            datasets: [{ data: [genuine, fake], backgroundColor: [COLORS.good, COLORS.bad], borderColor: COLORS.surface, borderWidth: 3, hoverOffset: 4 }] },
    options: { ...baseOpts, cutout: '68%',
      plugins: { legend: { position: 'bottom' },
        tooltip: { callbacks: { label: c => ` ${c.label}: ${c.parsed} (${total ? (100 * c.parsed / total).toFixed(1) : 0}%)` } } } },
    plugins: [{ id: 'centre', afterDraw(chart) {
      const { ctx, chartArea: a } = chart; const x = (a.left + a.right) / 2, y = (a.top + a.bottom) / 2;
      ctx.save(); ctx.textAlign = 'center'; ctx.fillStyle = '#E6EDF7'; ctx.font = '700 26px "Segoe UI",sans-serif';
      ctx.fillText(total, x, y + 4); ctx.fillStyle = COLORS.muted; ctx.font = '12px "Segoe UI",sans-serif'; ctx.fillText('analyzed', x, y + 22); ctx.restore();
    } }]
  });
}

/** Daily detection trend, stacked genuine / fake bars (real zeros included). */
function drawTrendChart(canvasId, daily) {
  return mount(canvasId, {
    type: 'bar',
    data: { labels: daily.map(d => JS.shortDay(d.day)),
      datasets: [
        { label: 'Likely Genuine', data: daily.map(d => d.total - d.fake), backgroundColor: COLORS.good, borderRadius: 4, borderSkipped: 'bottom', maxBarThickness: 28 },
        { label: 'Potentially Fake', data: daily.map(d => d.fake), backgroundColor: COLORS.bad, borderRadius: 4, borderSkipped: 'bottom', maxBarThickness: 28 }] },
    options: { ...baseOpts, interaction: { mode: 'index', intersect: false },
      scales: { x: { stacked: true, grid: { display: false } }, y: { stacked: true, beginAtZero: true, ticks: { precision: 0 } } },
      plugins: { legend: { position: 'bottom' } } }
  });
}

/** Grouped bars: accuracy / precision / recall / F1 for each model. */
function drawModelMetricsChart(canvasId, models, horizontal = false) {
  return mount(canvasId, {
    type: 'bar',
    data: { labels: models.map(m => m.name),
      datasets: METRICS.map(([k, label]) => ({ label, data: models.map(m => +(m[k] * 100).toFixed(2)), backgroundColor: COLORS[k], borderRadius: 3, maxBarThickness: 22 })) },
    options: { ...baseOpts, indexAxis: horizontal ? 'y' : 'x',
      scales: { [horizontal ? 'x' : 'y']: { min: 0, max: 100, ticks: { callback: v => v + '%' } }, [horizontal ? 'y' : 'x']: { grid: { display: false } } },
      plugins: { legend: { position: 'bottom' }, tooltip: { callbacks: { label: c => ` ${c.dataset.label}: ${c.parsed[horizontal ? 'x' : 'y']}%` } } } }
  });
}
