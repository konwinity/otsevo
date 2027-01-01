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
  // colour accent: a thank-you for voluntary supporters (support.html), purely cosmetic
  var ac = null;
  try { ac = localStorage.getItem('otsevo.accent'); } catch (e) { /* storage blocked */ }
  if (ac === 'teal' || ac === 'blue' || ac === 'amber' || ac === 'violet') document.documentElement.setAttribute('data-accent', ac);
  // The feed opens after sign-in: without a saved session the home page shows the landing (what the site is and does).
  // account.js lifts the gate if accounts are not configured, so the site never locks everyone out.
  if (document.documentElement.hasAttribute('data-page-lang')) {  // only the feed page (index, /en/, /pl/) has a gate
    var signed = null;
    try { signed = localStorage.getItem('otsevo.session'); } catch (e) { /* storage blocked */ }
    if (!signed) document.documentElement.classList.add('gated');
  }
  // sun (switch to light) / moon (switch to dark), drawn with currentColor so it follows the theme
  function icon(sun) {
    var NS = 'http://www.w3.org/2000/svg';
    var s = document.createElementNS(NS, 'svg');
    s.setAttribute('viewBox', '0 0 24 24'); s.setAttribute('width', '18'); s.setAttribute('height', '18');
    s.setAttribute('aria-hidden', 'true'); s.setAttribute('focusable', 'false');
    s.setAttribute('fill', 'none'); s.setAttribute('stroke', 'currentColor');
    s.setAttribute('stroke-width', '2'); s.setAttribute('stroke-linecap', 'round'); s.setAttribute('stroke-linejoin', 'round');
    function add(tag, attrs) {
      var e = document.createElementNS(NS, tag);
      for (var k in attrs) e.setAttribute(k, attrs[k]);
      s.appendChild(e);
    }
    if (sun) {
      add('circle', { cx: '12', cy: '12', r: '4.5' });
      add('path', { d: 'M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4' });
    } else {
      add('path', { d: 'M20.5 14.5A8.5 8.5 0 0 1 9.5 3.5a8.5 8.5 0 1 0 11 11z' });
    }
    return s;
  }
  function paint() {
    var b = document.getElementById('theme');
    if (!b) return;
    var dark = document.documentElement.getAttribute('data-theme') === 'dark';
    var words = TEXT[document.documentElement.lang] || TEXT.ru;
    // icon button: the label says what a click does. SVG instead of ☀/☾ characters: phones draw ☀ as a colour emoji.
    while (b.firstChild) b.removeChild(b.firstChild);
    b.appendChild(icon(dark));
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
