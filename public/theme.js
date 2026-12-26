// Theme: saved choice, else system preference. Loaded in <head> to avoid a flash.
(function () {
  // Clickjacking fallback for hosts that ignore _headers (GitHub Pages): never render inside a frame.
  if (window.self !== window.top) {
    document.documentElement.style.display = 'none';
    try { window.top.location = window.self.location.href; } catch (e) { /* cross-origin top: stay hidden */ }
    return;
  }
  var TEXT = {
    ru: ['Тёмная тема', 'Светлая тема'], pl: ['Ciemny motyw', 'Jasny motyw'], en: ['Dark theme', 'Light theme']
  };
  var t = null;
  try { t = localStorage.getItem('otsevo.theme'); } catch (e) { /* storage blocked */ }
  if (t !== 'light' && t !== 'dark') {
    t = window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
  }
  document.documentElement.setAttribute('data-theme', t);
  // The feed requires an account: without a saved session the page shows the sign-in screen
  // (account.js lifts the gate if accounts are not configured, so the site never locks everyone out).
  var signed = null;
  try { signed = localStorage.getItem('otsevo.session'); } catch (e) { /* storage blocked */ }
  if (!signed) document.documentElement.classList.add('gated');
  function paint() {
    var b = document.getElementById('theme');
    if (!b) return;
    var dark = document.documentElement.getAttribute('data-theme') === 'dark';
    var words = TEXT[document.documentElement.lang] || TEXT.ru;
    // icon button: the label says what a click does
    b.textContent = dark ? '\u2600' : '\u263E';
    b.setAttribute('aria-label', dark ? words[1] : words[0]);
    b.title = dark ? words[1] : words[0];
  }
  document.addEventListener('otsevo:lang', paint);
  document.addEventListener('DOMContentLoaded', function () {
    var b = document.getElementById('theme');
    if (!b) return;
    paint();
    b.addEventListener('click', function () {
      var next = document.documentElement.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
      document.documentElement.setAttribute('data-theme', next);
      try { localStorage.setItem('otsevo.theme', next); } catch (e) { /* ignore */ }
      paint();
    });
  });
})();
