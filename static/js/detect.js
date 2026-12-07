/* AI Job Scanner: validation, file drop, progress states, POST /api/predict. */
(function () {
  const form = document.getElementById('detect-form');
  if (!form) return;
  const { toast, api } = JS;
  const FIELDS = ['title', 'company', 'company_profile', 'description', 'requirements', 'benefits'];
  const MAX_FILE = 200 * 1024;

  /* ---- counters ---- */
  function updateCounters() {
    form.querySelectorAll('[data-counter]').forEach(el => {
      const c = form.querySelector('.counter[data-for="' + el.id + '"]');
      if (c) c.textContent = el.value.length.toLocaleString() + ' / ' + Number(el.maxLength).toLocaleString();
    });
  }
  form.addEventListener('input', e => { clearError(e.target.name); updateCounters(); });
  updateCounters();

  function setError(name, msg) {
    const input = form.elements[name]; if (!input) return;
    input.closest('.field').classList.toggle('has-error', !!msg);
    const out = document.getElementById('err-' + name); if (out) out.textContent = msg || '';
    if (msg) input.setAttribute('aria-invalid', 'true'); else input.removeAttribute('aria-invalid');
  }
  const clearError = name => name && setError(name, '');

  function validate() {
    const v = n => form.elements[n].value.trim();
    let first = null;
    const fail = (n, m) => { setError(n, m); first = first || n; };
    if (!v('title')) fail('title', 'Job title is required.');
    if (!v('description')) fail('description', 'Job description is required.');
    else if (v('description').length < 20 || (v('description').match(/[A-Za-z]{2,}/g) || []).length < 3)
      fail('description', 'Description must be meaningful text (at least 20 characters and 3 words).');
    if (first) form.elements[first].focus();
    return !first;
  }

  /* ---- clear ---- */
  document.getElementById('clear-btn').addEventListener('click', () => {
    FIELDS.forEach(n => { form.elements[n].value = ''; setError(n, ''); });
    form.elements.model.value = '';
    updateCounters(); toast('Form cleared.', 'info', 2000);
  });

  /* ---- file drop / browse (text files only) ---- */
  const dz = document.getElementById('dropzone'), fileInput = document.getElementById('file-input');
  function loadFile(file) {
    if (!file) return;
    if (!(file.type === 'text/plain' || /\.txt$/i.test(file.name))) { toast('Only plain-text (.txt) files are supported.', 'error'); return; }
    if (file.size > MAX_FILE) { toast('File is too large (max 200 KB).', 'error'); return; }
    const reader = new FileReader();
    reader.onload = () => {
      const area = form.elements.description; let text = String(reader.result).replace(/\0/g, '');
      if (text.length > area.maxLength) { text = text.slice(0, area.maxLength); toast('File was longer than the field limit and has been truncated.', 'warn'); }
      area.value = text; clearError('description'); updateCounters();
      toast('Loaded "' + file.name + '" into Job Description.', 'success');
    };
    reader.onerror = () => toast('Could not read that file.', 'error');
    reader.readAsText(file);
  }
  dz.addEventListener('click', () => fileInput.click());
  dz.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); fileInput.click(); } });
  fileInput.addEventListener('change', () => { loadFile(fileInput.files[0]); fileInput.value = ''; });
  ['dragenter', 'dragover'].forEach(t => dz.addEventListener(t, e => { e.preventDefault(); dz.classList.add('drag'); }));
  ['dragleave', 'drop'].forEach(t => dz.addEventListener(t, e => { e.preventDefault(); dz.classList.remove('drag'); }));
  dz.addEventListener('drop', e => loadFile(e.dataTransfer.files[0]));
  // dropping a file anywhere else on the page must not navigate away
  ['dragover', 'drop'].forEach(t => window.addEventListener(t, e => { if (!dz.contains(e.target)) e.preventDefault(); }));

  /* ---- sample inputs (demo text only; results still come from the real model) ---- */
  const samples = {
    genuine: { title: 'Software Engineer', company: 'Acme Technologies',
      company_profile: 'Acme Technologies is a software company with 300 employees building logistics software for retail clients across Europe.',
      description: 'We are looking for a software engineer to design, build and maintain web services for our logistics platform. You will work in an agile team, review code, write automated tests and take part in on-call rotations.',
      requirements: 'Bachelor degree in computer science or equivalent experience. 3+ years of Python or Java. Experience with SQL databases and REST APIs.',
      benefits: 'Health insurance, 25 days paid leave, training budget, hybrid working.' },
    fake: { title: 'Work From Home Data Entry - Earn $500 Daily', company: 'Global Easy Jobs', company_profile: '',
      description: 'URGENT hiring! No experience needed, no interview. Earn $500 per day from home. Pay a refundable registration fee of $99 to receive your starter kit. Contact us on WhatsApp or at globaleasyjobs@gmail.com. Limited seats, apply now!',
      requirements: 'Only a phone and bank account number to receive payments.', benefits: 'Guaranteed income, instant joining.' }
  };
  function fill(kind) {
    FIELDS.forEach(n => { form.elements[n].value = samples[kind][n] || ''; setError(n, ''); });
    updateCounters(); toast('Sample loaded. Press "Analyze Job" to scan it.', 'info', 2500);
  }
  document.getElementById('sample-genuine').addEventListener('click', () => fill('genuine'));
  document.getElementById('sample-fake').addEventListener('click', () => fill('fake'));

  /* ---- progress states ---- */
  const steps = [...document.querySelectorAll('#pipeline li')];
  const pipeState = document.getElementById('pipe-state');
  function setProgress(active) {   // active: index of running step, steps.length = all done, -1 = reset
    steps.forEach((li, i) => { li.classList.toggle('done', i < active); li.classList.toggle('active', i === active); });
    pipeState.textContent = active < 0 ? 'Idle' : active >= steps.length ? 'Complete' : 'Running';
    pipeState.className = 'badge ' + (active >= steps.length ? 'badge-good' : active >= 0 ? 'badge-info' : 'badge-muted');
  }
  const sleep = ms => new Promise(r => setTimeout(r, ms));

  /* ---- submit ---- */
  const btn = document.getElementById('submit-btn'), label = document.getElementById('submit-label');
  let busy = false;
  form.addEventListener('submit', async e => {
    e.preventDefault();
    if (busy) return;
    FIELDS.forEach(n => setError(n, ''));
    if (!validate()) { toast('Please fix the highlighted fields.', 'error'); return; }

    busy = true; btn.disabled = true;
    btn.replaceChildren(Object.assign(document.createElement('span'), { className: 'spinner' }), Object.assign(document.createElement('span'), { textContent: 'Analyzing…' }));
    const payload = {}; FIELDS.forEach(n => { payload[n] = form.elements[n].value; });
    if (form.elements.model.value) payload.model = form.elements.model.value;

    setProgress(0);
    const request = api('/api/predict', { method: 'POST', headers: { 'Content-Type': 'application/json', Accept: 'application/json' }, body: JSON.stringify(payload) });
    request.catch(() => {});                       // handled below; avoids an unhandled-rejection warning
    try {
      // The stages advance while the request is in flight; the last one waits for the server.
      for (let i = 1; i < steps.length; i++) {
        await Promise.race([sleep(350), request.then(() => 0, () => 0)]);
        setProgress(i);
      }
      const result = await request;
      setProgress(steps.length);
      toast('Analysis complete. Opening report…', 'success', 2000);
      await sleep(450);
      window.location.href = result.result_url;
    } catch (err) {
      setProgress(-1);
      if (err.details) {
        Object.entries(err.details).forEach(([k, m]) => setError(k, m));
        toast('Please fix the highlighted fields.', 'error');
      } else {
        toast(err.status === 503 ? err.message : 'Analysis failed: ' + err.message, 'error', 8000);
      }
      busy = false; btn.disabled = false;
      btn.replaceChildren(JS.icon('zap'), Object.assign(document.createElement('span'), { textContent: 'Analyze Job' }));
    }
  });
})();
