// Voluntary support ("donation"), never a paywall: every event stays free for everyone.
// Links come from config.js (empty = the whole feature stays hidden). Only https links to known
// payment pages are accepted. No third-party script: plain links that open the provider's page.
(function () {
  'use strict';
  var HOSTS = { 'ko-fi.com': 'Ko-fi', 'buycoffee.to': 'buycoffee.to (BLIK)', 'liberapay.com': 'Liberapay', 'buy.stripe.com': 'Stripe' };
  var ACCENTS = ['', 'teal', 'blue', 'amber', 'violet'];
  var DAY = 864e5;
  var TXT = {
    ru: { link: 'Поддержать', card_h: 'Отсево бесплатно и без рекламы', card_p: 'Если лента вам пригодилась, можно поддержать проект любой суммой. Все события остаются одинаковыми для всех: поддержка не даёт ранних данных или сигналов.', more: 'Подробнее', later: 'Не сейчас', close: 'Скрыть',
      soon: 'Ссылка для поддержки появится здесь совсем скоро.', done: 'Я уже поддержал(а) — открыть цвета', thanks: 'Спасибо! Выберите цвет оформления — он сохранится в этом браузере (и в аккаунте, если вы вошли).',
      acc_h: 'Цвет оформления', acc: { '': 'Классический', teal: 'Бирюзовый', blue: 'Синий', amber: 'Янтарный', violet: 'Фиолетовый' } },
    pl: { link: 'Wesprzyj', card_h: 'Otsevo jest bezpłatne i bez reklam', card_p: 'Jeśli kanał się przydaje, możesz wesprzeć projekt dowolną kwotą. Wszyscy widzą te same zdarzenia: wsparcie nie daje wcześniejszych danych ani sygnałów.', more: 'Więcej', later: 'Nie teraz', close: 'Ukryj',
      soon: 'Link do wsparcia pojawi się tu wkrótce.', done: 'Już wsparłem/am — odblokuj kolory', thanks: 'Dziękuję! Wybierz kolor motywu — zapisze się w tej przeglądarce (i na koncie, jeśli jesteś zalogowany/a).',
      acc_h: 'Kolor motywu', acc: { '': 'Klasyczny', teal: 'Turkusowy', blue: 'Niebieski', amber: 'Bursztynowy', violet: 'Fioletowy' } },
    en: { link: 'Support', card_h: 'Otsevo is free and ad-free', card_p: 'If the feed has been useful, you can support the project with any amount. Everyone sees the same events: support buys no earlier data or signals.', more: 'Learn more', later: 'Not now', close: 'Hide',
      soon: 'A support link will appear here very soon.', done: 'I have supported — unlock colours', thanks: 'Thank you! Pick a colour theme — it is saved in this browser (and in your account if you are signed in).',
      acc_h: 'Colour theme', acc: { '': 'Classic', teal: 'Teal', blue: 'Blue', amber: 'Amber', violet: 'Violet' } }
  };
  function read(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
  function write(k, v) { try { if (v === null) localStorage.removeItem(k); else localStorage.setItem(k, v); } catch (e) { /* storage blocked */ } }
  function lang() { var l = read('otsevo.lang') || document.documentElement.lang; return TXT[l] ? l : 'ru'; }
  function t(k) { return TXT[lang()][k]; }
  function el(tag, cls, text) { var e = document.createElement(tag); if (cls) e.className = cls; if (text) e.textContent = text; return e; }
  function $(id) { return document.getElementById(id); }

  // configured links: [{url, name}] — https only, allow-listed hosts only
  function links() {
    var cfg = (window.OTSEVO_CONFIG && window.OTSEVO_CONFIG.support) || {}, out = [];
    Object.keys(cfg).forEach(function (k) {
      var raw = cfg[k];
      if (typeof raw !== 'string' || !raw) return;
      try {
        var u = new URL(raw);
        var host = u.hostname.replace(/^www\./, '');
        if (u.protocol === 'https:' && HOSTS[host] && !u.username && !u.password) out.push({ url: u.href, name: HOSTS[host], key: k });
      } catch (e) { /* bad url: skip */ }
    });
    return out;
  }
  // anonymous click count in our GoatCounter (same rules as stats.js)
  function count(name) {
    if (location.hostname !== 'otsevo.com' || navigator.doNotTrack === '1' || navigator.globalPrivacyControl === true) return;
    var img = new Image();
    img.referrerPolicy = 'no-referrer';
    img.src = 'https://otsevo.goatcounter.com/count?e=true&p=' + encodeURIComponent('support-' + name) + '&rnd=' + Math.random().toString(36).slice(2);
  }
  function payLink(l, cls) {
    var a = el('a', cls, t('link') + ': ' + l.name);
    a.href = l.url; a.target = '_blank'; a.rel = 'noopener noreferrer'; a.referrerPolicy = 'no-referrer';
    a.addEventListener('click', function () { snooze(180); count(l.key); });
    return a;
  }

  // ---- when to ask: never on the first visits, never blocking, rarely
  function days() {
    var d = [];
    try { d = JSON.parse(read('otsevo.days') || '[]'); } catch (e) { d = []; }
    if (!Array.isArray(d)) d = [];
    d = d.filter(function (x) { return typeof x === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(x); });
    var today = new Date().toISOString().slice(0, 10);
    if (d.indexOf(today) === -1) { d.push(today); d = d.slice(-10); write('otsevo.days', JSON.stringify(d)); }
    var since = Date.now() - 30 * DAY;
    return d.filter(function (x) { return Date.parse(x) >= since; }).length;
  }
  function snooze(nDays) { write('otsevo.support', String(Date.now() + nDays * DAY)); }
  function snoozed() { var u = Number(read('otsevo.support')); return u && u > Date.now(); }
  function watchCount() { try { var w = JSON.parse(read('otsevo.watch') || '[]'); return Array.isArray(w) ? w.length : 0; } catch (e) { return 0; } }

  function renderFooter(ls) {
    var a = $('support-link');
    if (!a) return;
    a.hidden = !ls.length;
    a.textContent = t('link');
  }
  function renderCard(ls, nDays) {
    var box = $('support-card');
    if (!box) return;
    while (box.firstChild) box.removeChild(box.firstChild);
    var show = ls.length && read('otsevo.supporter') !== '1' && !snoozed() &&
      (nDays >= 4 || (nDays >= 2 && watchCount() >= 2));
    box.hidden = !show;
    if (!show) return;
    var x = el('button', 'support-x', '×'); x.type = 'button'; x.setAttribute('aria-label', t('close'));
    x.addEventListener('click', function () { snooze(90); box.hidden = true; });
    box.appendChild(x);
    box.appendChild(el('h2', null, t('card_h')));
    box.appendChild(el('p', null, t('card_p')));
    var row = el('div', 'support-row');
    ls.forEach(function (l) { row.appendChild(payLink(l, 'btn support-btn')); });
    var more = el('a', 'support-more', t('more')); more.href = 'support.html';
    row.appendChild(more);
    var later = el('button', 'btn support-later', t('later')); later.type = 'button';
    later.addEventListener('click', function () { snooze(90); box.hidden = true; });
    row.appendChild(later);
    box.appendChild(row);
  }

  // ---- support.html: links + honour-based thank-you (colour themes)
  function renderPage(ls) {
    var box = $('support-links');
    if (!box) return;
    while (box.firstChild) box.removeChild(box.firstChild);
    if (!ls.length) box.appendChild(el('p', 'muted', t('soon')));
    ls.forEach(function (l) { box.appendChild(payLink(l, 'btn primary support-btn')); });
    var perk = $('support-perk');
    if (!perk) return;
    while (perk.firstChild) perk.removeChild(perk.firstChild);
    if (read('otsevo.supporter') !== '1') {
      var b = el('button', 'btn', t('done')); b.type = 'button';
      b.addEventListener('click', function () { write('otsevo.supporter', '1'); renderPage(links()); });
      perk.appendChild(b);
      return;
    }
    perk.appendChild(el('p', null, t('thanks')));
    perk.appendChild(el('h3', null, t('acc_h')));
    var row = el('div', 'support-row'), cur = read('otsevo.accent') || '';
    ACCENTS.forEach(function (a) {
      var c = el('button', 'chip accent-chip', t('acc')[a]); c.type = 'button';
      c.setAttribute('data-swatch', a || 'classic');
      c.setAttribute('aria-pressed', a === cur ? 'true' : 'false');
      c.addEventListener('click', function () {
        write('otsevo.accent', a || null);
        if (a) document.documentElement.setAttribute('data-accent', a); else document.documentElement.removeAttribute('data-accent');
        renderPage(links());
      });
      row.appendChild(c);
    });
    perk.appendChild(row);
  }

  function render() { var ls = links(); renderFooter(ls); renderPage(ls); renderCard(ls, nDays); }
  var nDays = 0;
  document.addEventListener('DOMContentLoaded', function () {
    nDays = days();
    render();
    document.addEventListener('otsevo:lang', render);
  });
})();
