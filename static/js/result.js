/* Detection report: gauge animation, copy link, print. */
(function () {
  const fill = document.getElementById('gauge-fill');
  if (fill) {
    const len = 282.74, score = Math.min(Math.max(parseFloat(fill.dataset.score) || 0, 0), 1);
    requestAnimationFrame(() => requestAnimationFrame(() => { fill.style.strokeDashoffset = String(len * (1 - score)); }));
  }
  document.getElementById('print-btn').addEventListener('click', () => window.print());
  document.getElementById('copy-link').addEventListener('click', async () => {
    try {
      await navigator.clipboard.writeText(window.location.href);
      JS.toast('Report link copied to clipboard.', 'success', 2500);
    } catch (e) {
      const t = document.createElement('input'); t.value = window.location.href; document.body.append(t); t.select();
      const ok = document.execCommand && document.execCommand('copy'); t.remove();
      JS.toast(ok ? 'Report link copied to clipboard.' : 'Could not copy automatically. Copy the address bar URL instead.', ok ? 'success' : 'warn', 3500);
    }
  });
})();
