/* Otsevo — short first-visit tour. Shown once (localStorage otsevo.tour), replay with the "?" button.
   Non-modal: the page stays visible, the current part is highlighted. */
(function () {
  'use strict';
  var DONE = 'otsevo.tour';
  var TXT = {
    ru: { help: 'Как пользоваться', next: 'Далее', back: 'Назад', skip: 'Пропустить', end: 'Понятно', of: ' из ',
      steps: [
        ['Добро пожаловать в Отсево', 'Здесь события рынка только из официальных источников: биржи, SEC, центробанки, регуляторы. Несколько коротких шагов — и всё понятно.'],
        ['«Главное»', 'Самые важные события за 14 дней (важность 90+). Начинайте отсюда, если времени мало.'],
        ['Карточка события', 'Сверху тип события и оценка важности. Ниже оригинальный заголовок и блок «К чему может привести» — общее пояснение для такого типа событий.'],
        ['Стрелка — это ещё и ссылка', '↑ обычно вверх, ↓ обычно вниз, ↕ возможен резкий ход: типичная реакция рынка, не прогноз. Нажмите на стрелку — откроется страница актива на бирже, откуда пришла новость (для акций — котировка).'],
        ['Фильтры по направлению', 'Оставьте только события, после которых цена обычно растёт, падает или резко двигается.'],
        ['Вся лента и «Мой список»', 'Во вкладке «Лента событий» — всё подряд, поиск и фильтры. Добавьте свои тикеры (BTC, NVDA…) в «Мой список», и их события будут подсвечены.'],
        ['Язык, тема и перевод', 'Язык и тема — вверху справа. «Перевод заголовков» переводит корейские и английские заголовки прямо в браузере. Обучение можно открыть снова кнопкой «?».']
      ] },
    pl: { help: 'Jak korzystać', next: 'Dalej', back: 'Wstecz', skip: 'Pomiń', end: 'Rozumiem', of: ' z ',
      steps: [
        ['Witaj w Otsevo', 'Tu są zdarzenia rynkowe wyłącznie z oficjalnych źródeł: giełdy, SEC, banki centralne, regulatorzy. Kilka krótkich kroków.'],
        ['„Najważniejsze”', 'Najważniejsze zdarzenia z 14 dni (ważność 90+). Zacznij tutaj, jeśli masz mało czasu.'],
        ['Karta zdarzenia', 'U góry typ zdarzenia i ocena ważności. Niżej oryginalny tytuł i blok „Do czego może prowadzić” — ogólne wyjaśnienie dla tego typu zdarzeń.'],
        ['Strzałka to też link', '↑ zwykle w górę, ↓ zwykle w dół, ↕ możliwy gwałtowny ruch: typowa reakcja rynku, nie prognoza. Kliknij strzałkę — otworzy się strona aktywa na giełdzie, z której pochodzi wiadomość (dla akcji — notowania).'],
        ['Filtry kierunku', 'Zostaw tylko zdarzenia, po których cena zwykle rośnie, spada lub gwałtownie się porusza.'],
        ['Cały kanał i „Moja lista”', 'W zakładce „Kanał zdarzeń” jest wszystko, wyszukiwarka i filtry. Dodaj swoje tickery (BTC, NVDA…) do „Mojej listy”, a ich zdarzenia będą podświetlone.'],
        ['Język, motyw i tłumaczenie', 'Język i motyw — w prawym górnym rogu. „Tłumaczenie tytułów” tłumaczy tytuły w przeglądarce. Samouczek otworzysz ponownie przyciskiem „?”.']
      ] },
    en: { help: 'How to use', next: 'Next', back: 'Back', skip: 'Skip', end: 'Got it', of: ' of ',
      steps: [
        ['Welcome to Otsevo', 'Market events from official sources only: exchanges, the SEC, central banks, regulators. A few short steps.'],
        ['“Top”', 'The most important events of the last 14 days (importance 90+). Start here if you are short on time.'],
        ['An event card', 'On top: event type and importance score. Below: the original title and “What it may lead to” — a general note for this type of event.'],
        ['The arrow is also a link', '↑ usually up, ↓ usually down, ↕ sharp move possible: the typical market reaction, not a forecast. Click the arrow to open the asset page on the exchange the news came from (for stocks, the quote page).'],
        ['Direction filters', 'Keep only events after which the price usually rises, falls or moves sharply.'],
        ['Full feed and “My list”', 'The “Event feed” tab has everything, with search and filters. Add your tickers (BTC, NVDA…) to “My list” to highlight their events.'],
        ['Language, theme, translation', 'Language and theme are top right. “Translate titles” translates titles inside your browser. Reopen this tour with the “?” button.']
      ] }
  };
  // what each step highlights (first visible match wins); null = no highlight
  var TARGETS = [null, ['#tab-main'], ['#main-list .card'], ['#main-list .trade-dir', '#main-list .score'], ['#dirs-main'],
    ['#tab-feed'], ['#lang']];
  var NEEDS_MAIN = { 2: 1, 3: 1, 4: 1 };

  function read(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
  function write(k, v) { try { localStorage.setItem(k, v); } catch (e) { /* private mode */ } }
  function lang() { var l = read('otsevo.lang'); return TXT[l] ? l : 'ru'; }
  function $(id) { return document.getElementById(id); }
  function el(tag, cls, text) { var n = document.createElement(tag); if (cls) n.className = cls; if (text != null) n.textContent = text; return n; }

  var box, step = 0, lit = null;
  function unlight() { if (lit) { lit.classList.remove('tour-lit'); lit = null; } }
  function light() {
    unlight();
    var sels = TARGETS[step];
    if (!sels) return;
    for (var i = 0; i < sels.length; i++) {
      var n = document.querySelector(sels[i]);
      if (n && n.offsetParent !== null) {
        lit = n; n.classList.add('tour-lit');
        n.scrollIntoView({ block: 'center', behavior: 'smooth' });
        return;
      }
    }
  }
  function button(text, cls, fn) { var b = el('button', 'btn' + (cls ? ' ' + cls : ''), text); b.type = 'button'; b.addEventListener('click', fn); return b; }
  function render() {
    var T = TXT[lang()], s = T.steps[step], last = step === T.steps.length - 1;
    while (box.firstChild) box.removeChild(box.firstChild);
    box.appendChild(el('div', 'tour-n', (step + 1) + T.of + T.steps.length));
    var h = el('h2', null, s[0]); h.id = 'tour-h'; box.appendChild(h);
    box.appendChild(el('p', null, s[1]));
    var row = el('div', 'tour-row');
    if (!last) row.appendChild(button(T.skip, 'tour-skip', close));
    if (step > 0) row.appendChild(button(T.back, '', function () { go(step - 1); }));
    var n = button(last ? T.end : T.next, 'primary', function () { if (last) close(); else go(step + 1); });
    row.appendChild(n);
    box.appendChild(row);
    n.focus({ preventScroll: true });
  }
  function go(i) {
    step = i;
    var tab = $('tab-main');
    if (NEEDS_MAIN[i] && tab && tab.getAttribute('aria-selected') !== 'true') tab.click();
    render(); light();
  }
  function close() {
    write(DONE, '1'); unlight();
    if (box && box.open) box.close();
    document.removeEventListener('keydown', onKey);
  }
  function onKey(e) { if (e.key === 'Escape' && box && box.open) close(); }
  function start() {
    if (!box) {
      box = document.createElement('dialog'); box.className = 'tour'; box.setAttribute('aria-labelledby', 'tour-h');
      document.body.appendChild(box);
    }
    document.addEventListener('keydown', onKey);
    if (!box.open) box.show();
    go(0);
  }

  document.addEventListener('DOMContentLoaded', function () {
    var help = $('tour-open');
    if (help) {
      help.title = TXT[lang()].help; help.setAttribute('aria-label', TXT[lang()].help);
      help.addEventListener('click', start);
      $('lang').addEventListener('change', function () {
        setTimeout(function () { help.title = TXT[lang()].help; help.setAttribute('aria-label', TXT[lang()].help); if (box && box.open) render(); }, 0);
      });
    }
    if (read(DONE) || location.hash.indexOf('e=') !== -1) return;  // once; not on shared deep links
    var tries = 0;
    (function wait() {  // start once the feed has rendered
      if (document.querySelector('#main-list .card') || ++tries > 40) start();
      else setTimeout(wait, 150);
    })();
  });
})();
