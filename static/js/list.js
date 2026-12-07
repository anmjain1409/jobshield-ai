/* History / Reports: submit the search form shortly after typing stops. */
(function () {
  const input = document.querySelector('[data-live-search]');
  if (!input) return;
  let t;
  input.addEventListener('input', () => { clearTimeout(t); t = setTimeout(() => input.form.submit(), 450); });
  if (input.value) { input.focus(); input.setSelectionRange(input.value.length, input.value.length); }
})();
