/* Otsevo — optional account: e-mail code login (Supabase Auth) + settings sync across devices.
   No third-party script: plain fetch() to the project's own Supabase URL, allowed by CSP connect-src.
   Synced: watch list, language, theme, translation toggle, "read up to" mark. The `plan` field is read-only for the user
   (groundwork for a paid tier; only the server/admin can change it). */
(function () {
  'use strict';
  var CFG = window.OTSEVO_CONFIG || {};
  var BASE = /^https:\/\/[a-z0-9-]+\.supabase\.co$/.test(CFG.supabaseUrl || '') ? CFG.supabaseUrl : '';
  var KEY = typeof CFG.supabaseAnonKey === 'string' ? CFG.supabaseAnonKey : '';
  var SYNC_KEYS = ['otsevo.watch', 'otsevo.lang', 'otsevo.theme', 'otsevo.tr', 'otsevo.seen', 'otsevo.accent'];
  var ISO_RE = /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(:\d{2}(\.\d+)?)?(Z|[+-]\d{2}:\d{2})$/;
  var SESSION = 'otsevo.session';
  // Note: tokens live in localStorage. Publish on a custom domain (not a shared *.github.io origin) once accounts are on.

  var TXT = {
    ru: { sent_to: 'Код отправлен на ', change: 'Изменить почту', resend: 'Отправить код ещё раз', resend_in: 'Отправить ещё раз через {s} с', sending: 'Отправляем…', checking: 'Проверяем…', spam: 'Проверьте и папку «Спам».', login: 'Войти', account: 'Аккаунт', title: 'Вход и синхронизация', intro: 'Вход открывает ленту. Это бесплатно, пароля нет: мы пришлём код на почту. Аккаунт также синхронизирует «Мой список» и настройки между вашими устройствами и включает кнопки «Ошибка» и «Шум» у записей.',
      email: 'Почта', send: 'Получить код', code: 'Код из письма', verify: 'Войти', consent: 'Я согласен(а) с правилами и политикой конфиденциальности',
      sent: 'Код отправлен. Проверьте почту (и папку «Спам»).', bad_email: 'Введите корректную почту', bad_code: 'Неверный или просроченный код',
      need_consent: 'Нужно согласие с правилами', need_captcha: 'Подождите, пока завершится проверка «я не робот»', captcha_fail: 'Не загрузилась проверка «я не робот». Отключите блокировщик для challenges.cloudflare.com или попробуйте позже.', fail: 'Не получилось. Попробуйте позже.', rate: 'Слишком много попыток. Подождите немного.',
      signed: 'Вы вошли как ', plan: 'Тариф: ', free: 'бесплатный', synced: 'Настройки синхронизированы', logout: 'Выйти',
      del: 'Удалить аккаунт', del_confirm: 'Удалить аккаунт и сохранённые настройки без возможности восстановления? Нажмите ещё раз для подтверждения.',
      deleted: 'Аккаунт удалён', close: 'Закрыть' },
    pl: { sent_to: 'Kod wysłany na ', change: 'Zmień e-mail', resend: 'Wyślij kod ponownie', resend_in: 'Wyślij ponownie za {s} s', sending: 'Wysyłamy…', checking: 'Sprawdzamy…', spam: 'Sprawdź też folder „Spam”.', login: 'Zaloguj', account: 'Konto', title: 'Logowanie i synchronizacja', intro: 'Logowanie otwiera kanał. To bezpłatne, bez hasła: wyślemy kod e-mailem. Konto synchronizuje też „Moją listę” i ustawienia między Twoimi urządzeniami oraz włącza przyciski „Błąd” i „Szum” przy wpisach.',
      email: 'E-mail', send: 'Wyślij kod', code: 'Kod z e-maila', verify: 'Zaloguj', consent: 'Akceptuję regulamin i politykę prywatności',
      sent: 'Kod wysłany. Sprawdź pocztę (i folder „Spam”).', bad_email: 'Podaj poprawny e-mail', bad_code: 'Błędny lub wygasły kod',
      need_consent: 'Wymagana zgoda na regulamin', need_captcha: 'Poczekaj, aż zakończy się weryfikacja „nie jestem robotem”', captcha_fail: 'Nie wczytała się weryfikacja „nie jestem robotem”. Wyłącz bloker dla challenges.cloudflare.com lub spróbuj później.', fail: 'Nie udało się. Spróbuj później.', rate: 'Zbyt wiele prób. Odczekaj chwilę.',
      signed: 'Zalogowano jako ', plan: 'Plan: ', free: 'darmowy', synced: 'Ustawienia zsynchronizowane', logout: 'Wyloguj',
      del: 'Usuń konto', del_confirm: 'Usunąć konto i zapisane ustawienia bez możliwości przywrócenia? Kliknij ponownie, aby potwierdzić.',
      deleted: 'Konto usunięte', close: 'Zamknij' },
    en: { sent_to: 'Code sent to ', change: 'Change e-mail', resend: 'Send the code again', resend_in: 'Resend in {s} s', sending: 'Sending…', checking: 'Checking…', spam: 'Check your spam folder too.', login: 'Sign in', account: 'Account', title: 'Sign in and sync', intro: 'Signing in opens the feed. It is free, no password: we e-mail you a code. The account also syncs “My list” and settings between your devices and enables the “Error” and “Noise” buttons on entries.',
      email: 'E-mail', send: 'Get code', code: 'Code from the e-mail', verify: 'Sign in', consent: 'I agree to the terms and privacy policy',
      sent: 'Code sent. Check your inbox (and spam).', bad_email: 'Enter a valid e-mail', bad_code: 'Wrong or expired code',
      need_consent: 'Please accept the terms', need_captcha: 'Please wait for the “I am not a robot” check to finish', captcha_fail: 'The “I am not a robot” check did not load. Allow challenges.cloudflare.com in your blocker or try later.', fail: 'Something went wrong. Try again later.', rate: 'Too many attempts. Please wait.',
      signed: 'Signed in as ', plan: 'Plan: ', free: 'free', synced: 'Settings synced', logout: 'Sign out',
      del: 'Delete account', del_confirm: 'Delete the account and saved settings permanently? Click again to confirm.',
      deleted: 'Account deleted', close: 'Close' }
  };
  function lang() { var l = document.getElementById('lang') ? document.documentElement.lang : (read('otsevo.lang') || document.documentElement.lang); return TXT[l] ? l : 'ru'; }  // same as the page (app.js sets <html lang>)
  function t(k) { return TXT[lang()][k]; }
  function read(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
  function write(k, v) { try { if (v === null) localStorage.removeItem(k); else localStorage.setItem(k, v); } catch (e) { /* private mode */ } }
  function $(id) { return document.getElementById(id); }
  function el(tag, cls, text) { var n = document.createElement(tag); if (cls) n.className = cls; if (text != null) n.textContent = text; return n; }

  // ------------------------------------------------------------------ API
  function api(path, opts, token) {
    opts = opts || {};
    var h = { apikey: KEY, 'Content-Type': 'application/json' };
    h.Authorization = 'Bearer ' + (token || KEY);
    if (opts.prefer) h.Prefer = opts.prefer;
    return fetch(BASE + path, { method: opts.method || 'GET', headers: h, body: opts.body ? JSON.stringify(opts.body) : undefined,
      credentials: 'omit', cache: 'no-store', referrerPolicy: 'no-referrer', keepalive: !!opts.keepalive })
      .then(function (r) {
        if (!r.ok) { var e = new Error(r.status === 429 ? 'rate' : 'http'); e.status = r.status; throw e; }
        return r.status === 204 ? null : r.text().then(function (s) { return s ? JSON.parse(s) : null; });
      });
  }
  // ------------------------------------------------------------------ captcha (Cloudflare Turnstile)
  // Loaded only when the sign-in form opens. The script URL goes through a Trusted Types policy that accepts
  // exactly this one URL (the page CSP allows no other script source or policy).
  var CAPTCHA_KEY = typeof CFG.captchaSiteKey === 'string' && /^[0-9A-Za-z_-]{10,64}$/.test(CFG.captchaSiteKey) ? CFG.captchaSiteKey : '';
  var TURNSTILE = 'https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit';
  var captcha = { token: '', widget: null, loading: null };
  function loadTurnstile() {
    if (window.turnstile) return Promise.resolve(window.turnstile);
    if (captcha.loading) return captcha.loading;
    captcha.loading = new Promise(function (resolve, reject) {
      var url = TURNSTILE;
      if (window.trustedTypes && window.trustedTypes.createPolicy) {
        url = window.trustedTypes.createPolicy('otsevo-captcha', {
          createScriptURL: function (u) { if (u !== TURNSTILE) throw new Error('blocked script url'); return u; }
        }).createScriptURL(TURNSTILE);
      }
      var sc = document.createElement('script');
      sc.async = true; sc.src = url;
      var timer = setTimeout(function () { reject(new Error('captcha timeout')); }, 15000);
      sc.onload = function () { clearTimeout(timer); window.turnstile ? resolve(window.turnstile) : reject(new Error('captcha')); };
      sc.onerror = function () { clearTimeout(timer); reject(new Error('captcha load')); };
      document.head.appendChild(sc);
    });
    captcha.loading.catch(function () { captcha.loading = null; });  // allow a retry on the next open
    return captcha.loading;
  }
  function unmountCaptcha() {
    if (captcha.widget !== null && window.turnstile) { try { window.turnstile.remove(captcha.widget); } catch (e) { /* gone */ } }
    captcha.widget = null; captcha.token = '';
  }
  function mountCaptcha() {
    var box = $('acc-captcha');
    if (!CAPTCHA_KEY || !box) return;
    loadTurnstile().then(function (ts) {
      if (!box.isConnected) return;  // the dialog was re-rendered meanwhile
      captcha.widget = ts.render(box, {
        sitekey: CAPTCHA_KEY, language: lang(), theme: document.documentElement.getAttribute('data-theme') === 'dark' ? 'dark' : 'auto',
        size: 'flexible', action: 'login',
        callback: function (tok) { captcha.token = String(tok || ''); },
        'expired-callback': function () { captcha.token = ''; },
        'error-callback': function () { captcha.token = ''; }
      });
    }, function () { say(t('captcha_fail'), true); });
  }
  function captchaBody(body) {  // Supabase checks the token server-side once CAPTCHA is on in Attack Protection
    if (CAPTCHA_KEY) body.gotrue_meta_security = { captcha_token: captcha.token };
    return body;
  }
  function captchaUsed() {  // a token is single-use: get a fresh one for the next request
    captcha.token = '';
    if (captcha.widget !== null && window.turnstile) { try { window.turnstile.reset(captcha.widget); } catch (e) { /* gone */ } }
  }
  function captchaMissing() { return CAPTCHA_KEY && !captcha.token; }

  function session() { try { return JSON.parse(read(SESSION) || 'null'); } catch (e) { return null; } }
  function saveSession(s) {
    if (!s || !s.access_token || !s.user) { write(SESSION, null); return null; }
    var v = { access_token: s.access_token, refresh_token: s.refresh_token, expires_at: s.expires_at || (Date.now() / 1000 + (s.expires_in || 3600)),
      user: { id: s.user.id, email: s.user.email } };
    write(SESSION, JSON.stringify(v));
    return v;
  }
  var refreshing = null;  // one shared refresh at a time (two refreshes with one token would sign the user out)
  function token() {
    var s = session();
    if (!s) return Promise.resolve(null);
    if (s.expires_at - 60 > Date.now() / 1000) return Promise.resolve(s);
    if (!refreshing) {
      var rt = s.refresh_token;
      refreshing = api('/auth/v1/token?grant_type=refresh_token', { method: 'POST', body: { refresh_token: rt } })
        .then(function (n) {
          var cur = session();
          if (!cur || cur.refresh_token !== rt) return cur;  // signed out (or refreshed in another tab) meanwhile
          return saveSession(n);
        }, function (e) {
          var cur = session();
          if ((e.status === 400 || e.status === 401) && cur && cur.refresh_token === rt) { write(SESSION, null); return null; }
          return cur && cur.expires_at - 60 > Date.now() / 1000 ? cur : null;  // offline / 429 / 5xx: keep the session
        })
        .then(function (v) { refreshing = null; return v; }, function () { refreshing = null; return null; });
    }
    return refreshing;
  }

  // ------------------------------------------------------------------ sync
  // otsevo.synced = settings as last agreed with the account, used to tell local changes from remote ones.
  var SYNCED = 'otsevo.synced';
  var OWNER = 'otsevo.owner';  // account id the local settings belong to
  function localSettings() {
    var o = {};
    SYNC_KEYS.forEach(function (k) { var v = read(k); if (v !== null) o[k] = String(v).slice(0, 2000); });
    return o;
  }
  function cleanRemote(r) {
    var o = {};
    if (!r || typeof r !== 'object') return o;
    try {
      var w = JSON.parse(r['otsevo.watch'] || '[]');
      if (Array.isArray(w)) o['otsevo.watch'] = JSON.stringify(w.filter(function (x) { return typeof x === 'string' && /^[A-Z0-9.]{1,12}$/.test(x); }).slice(0, 50));
    } catch (e) { /* ignore broken value */ }
    ['otsevo.lang', 'otsevo.theme', 'otsevo.tr', 'otsevo.accent'].forEach(function (k) {
      if (typeof r[k] === 'string' && /^[a-z0-9]{1,8}$/.test(r[k])) o[k] = r[k];
    });
    var sn = r['otsevo.seen'];
    if (typeof sn === 'string' && ISO_RE.test(sn) && Date.parse(sn) < Date.now() + 864e5) o['otsevo.seen'] = sn;
    return o;
  }
  function push(keepalive) {
    return token().then(function (s) {
      if (!s) return;
      var body = localSettings(), json = JSON.stringify(body);
      if (json === read(SYNCED)) return;
      return api('/rest/v1/profiles?id=eq.' + encodeURIComponent(s.user.id) + '&select=id',
        { method: 'PATCH', body: { settings: body }, prefer: 'return=representation', keepalive: keepalive }, s.access_token)
        .then(function (rows) {
          if (!rows || !rows.length) throw new Error('noprofile');
          write(SYNCED, json);
        });
    });
  }
  function pull() {
    return token().then(function (s) {
      if (!s) return [];
      return api('/rest/v1/profiles?select=settings,plan&id=eq.' + encodeURIComponent(s.user.id), {}, s.access_token).then(function (rows) {
        if (!rows || !rows.length) throw new Error('noprofile');
        var remote = cleanRemote(rows[0].settings), local = localSettings(), base = {};
        try { base = JSON.parse(read(SYNCED) || '{}') || {}; } catch (e) { base = {}; }
        state.plan = rows[0].plan === 'pro' ? 'pro' : 'free';
        var changed = [];
        SYNC_KEYS.forEach(function (k) {
          var r = remote[k], l = local[k], b = base[k], v = l;
          if (r === undefined || r === l) return;
          if (k === 'otsevo.seen') {                                  // "read up to": the later mark wins
            v = l && ISO_RE.test(l) && Date.parse(l) >= Date.parse(r) ? l : r;
          } else if (l === b || l === undefined) v = r;              // only the account changed: take it
          else if (r !== b && k === 'otsevo.watch') {                 // both changed: merge the lists
            var m = [];
            [l, r].forEach(function (raw) { try { JSON.parse(raw).forEach(function (x) { if (m.indexOf(x) === -1) m.push(x); }); } catch (e) { /* skip */ } });
            v = JSON.stringify(m.slice(0, 50));
          } else if (r !== b) v = r;                                   // both changed: the account wins
          if (v !== l) { write(k, v); changed.push(k); }
        });
        if (JSON.stringify(localSettings()) === JSON.stringify(remote)) write(SYNCED, JSON.stringify(remote));
        return changed;
      });
    });
  }
  function forgetLocal() {  // shared computer: the next person must not inherit this account's list
    write(SESSION, null); write(SYNCED, null); write(OWNER, null); write('otsevo.watch', null); write('otsevo.tr', null); write('otsevo.seen', null);
  }
  var syncTimer = null;
  function startSync() {
    if (syncTimer) return;
    syncTimer = setInterval(function () { if (!document.hidden && session()) push().catch(function () { /* retried next tick */ }); }, 15000);
  }

  // ------------------------------------------------------------------ UI
  var state = { step: 'email', email: '', plan: 'free', delArmed: false };
  var dlg, msg, body;
  function say(text, bad) { msg.textContent = text || ''; msg.className = 'acc-msg' + (bad ? ' bad' : ''); }
  function errText(e) { return e && e.message === 'rate' ? t('rate') : t('fail'); }
  function field(id, label, type, attrs) {
    var w = el('label', 'acc-field');
    w.appendChild(el('span', null, label));
    var i = el('input'); i.id = id; i.type = type;
    Object.keys(attrs || {}).forEach(function (k) { i.setAttribute(k, attrs[k]); });
    w.appendChild(i);
    return w;
  }
  function button(text, cls, fn) { var b = el('button', 'btn' + (cls ? ' ' + cls : ''), text); b.type = 'button'; b.addEventListener('click', fn); return b; }
  // a real <form>: Enter submits; nothing is sent anywhere by the browser (form-action 'none' + preventDefault)
  function form(fn) { var f = el('form', 'acc-form'); f.noValidate = true; f.addEventListener('submit', function (e) { e.preventDefault(); fn(); }); return f; }
  function submit(text) { var b = el('button', 'btn primary', text); b.type = 'submit'; return b; }
  function busy(on, text) {
    var b = body.querySelector('button[type="submit"]');
    if (!b) return;
    if (on) { b.setAttribute('data-label', b.textContent); b.textContent = text; b.disabled = true; }
    else { b.textContent = b.getAttribute('data-label') || b.textContent; b.disabled = false; }
  }
  var RESEND_S = 60, resendAt = 0, resendTimer = null;
  function resendTick() {
    var b = $('acc-resend');
    if (!b) { clearInterval(resendTimer); resendTimer = null; return; }
    var left = Math.ceil((resendAt - Date.now()) / 1000);
    b.disabled = left > 0;
    b.textContent = left > 0 ? t('resend_in').replace('{s}', left) : t('resend');
    if (left <= 0) { clearInterval(resendTimer); resendTimer = null; }
  }

  function render() {
    while (body.firstChild) body.removeChild(body.firstChild);
    unmountCaptcha();
    var s = session();
    $('acc-title').textContent = t('title');
    if (s) {
      body.appendChild(el('p', null, t('signed') + s.user.email));
      body.appendChild(el('p', 'muted', t('plan') + (state.plan === 'pro' ? 'Pro' : t('free'))));
      var row = el('div', 'acc-row');
      row.appendChild(button(t('logout'), '', logout));
      row.appendChild(button(t('del'), 'danger', del));
      body.appendChild(row);
    } else if (state.step === 'email') {
      body.appendChild(el('p', 'muted', t('intro')));
      var f1 = form(sendCode);
      f1.appendChild(field('acc-email', t('email'), 'email', { autocomplete: 'email', maxlength: '254', required: '' }));
      var c = el('label', 'acc-consent'); var cb = el('input'); cb.type = 'checkbox'; cb.id = 'acc-consent';
      c.appendChild(cb); c.appendChild(document.createTextNode(' ' + t('consent') + ' '));
      var a = el('a', null, '↗'); a.href = '/legal' + (lang() === 'ru' ? '' : '-' + lang()) + '.html'; a.target = '_blank'; a.rel = 'noopener'; c.appendChild(a);
      f1.appendChild(c);
      if (CAPTCHA_KEY) f1.appendChild(el('div', 'acc-captcha', null)).id = 'acc-captcha';
      f1.appendChild(submit(t('send')));
      body.appendChild(f1);
      if (state.email) $('acc-email').value = state.email;
    } else {
      var p = el('p', 'muted');
      p.appendChild(document.createTextNode(t('sent_to')));
      p.appendChild(el('b', null, state.email));
      p.appendChild(document.createTextNode('. ' + t('spam') + ' '));
      p.appendChild(button(t('change'), 'link', function () { state.step = 'email'; render(); say(''); var i = $('acc-email'); if (i) i.focus(); }));
      body.appendChild(p);
      var f2 = form(verify);
      f2.appendChild(field('acc-code', t('code'), 'text', { inputmode: 'numeric', autocomplete: 'one-time-code', maxlength: '10', pattern: '[0-9]{6,10}', spellcheck: 'false' }));
      var row2 = el('div', 'acc-row');
      row2.appendChild(submit(t('verify')));
      var rs = button(t('resend'), '', resend); rs.id = 'acc-resend';
      row2.appendChild(rs);
      f2.appendChild(row2);
      if (CAPTCHA_KEY) f2.appendChild(el('div', 'acc-captcha', null)).id = 'acc-captcha';  // for "send again"
      body.appendChild(f2);
      var ci = $('acc-code');
      // the code is 8 digits: send it as soon as it is complete (typed or pasted); shorter codes go with Enter
      ci.addEventListener('input', function () {
        var v = ci.value.replace(/\D/g, '').slice(0, 10);
        if (v !== ci.value) ci.value = v;
        if (v.length === 8 && !verifying) verify();
      });
      resendTick();
      if (!resendTimer && resendAt > Date.now()) resendTimer = setInterval(resendTick, 1000);
    }
    if (!s && dlg && dlg.open) mountCaptcha();  // only while the sign-in dialog is open (see legal.html)
    var b = $('acc-open');
    b.textContent = s ? t('account') : t('login');
    $('acc-close').textContent = t('close');
  }
  function sendCode() {
    var email = $('acc-email').value.trim().toLowerCase();
    if (!/^[^\s@]{1,64}@[^\s@]{1,190}\.[a-z]{2,}$/.test(email)) return say(t('bad_email'), true);
    if (!$('acc-consent').checked) return say(t('need_consent'), true);
    if (captchaMissing()) return say(t('need_captcha'), true);
    if (sending) return;
    sending = true; say(''); busy(true, t('sending'));
    api('/auth/v1/otp', { method: 'POST', body: captchaBody({ email: email, create_user: true }) })
      .then(function () {
        sending = false; state.email = email; state.step = 'code'; resendAt = Date.now() + RESEND_S * 1000;
        render(); say(''); var i = $('acc-code'); if (i) i.focus();
      }, function (e) { sending = false; busy(false); captchaUsed(); say(errText(e), true); });
  }
  var sending = false, verifying = false;
  function resend() {
    if (sending || resendAt > Date.now() || !state.email) return;
    if (captchaMissing()) return say(t('need_captcha'), true);
    sending = true; say(t('sending'));
    api('/auth/v1/otp', { method: 'POST', body: captchaBody({ email: state.email, create_user: true }) })
      .then(function () { captchaUsed(); sending = false; resendAt = Date.now() + RESEND_S * 1000; say(t('sent')); resendTick(); if (!resendTimer) resendTimer = setInterval(resendTick, 1000); },
        function (e) { captchaUsed(); sending = false; resendAt = Date.now() + RESEND_S * 1000; resendTick(); if (!resendTimer) resendTimer = setInterval(resendTick, 1000); say(errText(e), true); });
  }
  function verify() {
    var code = $('acc-code').value.replace(/\s/g, '');
    if (!/^[0-9]{6,10}$/.test(code)) return say(t('bad_code'), true);
    if (verifying) return;
    verifying = true; say(''); busy(true, t('checking'));
    api('/auth/v1/verify', { method: 'POST', body: { type: 'email', email: state.email, token: code } })
      .then(function (s) {
        if (!saveSession(s)) throw new Error('auth');
        var owner = read(OWNER), me = session().user.id;
        if (owner && owner !== me) { write(SYNCED, null); write('otsevo.watch', null); write('otsevo.tr', null); write('otsevo.seen', null); }
        write(OWNER, me);
        try { sessionStorage.setItem('otsevo.welcome', '1'); } catch (e) { /* storage blocked */ }
        // signed in: sync problems below are not "wrong code"
        return pull().then(function (changed) {
          return push().then(function () { location.reload(); });
        }).catch(function () { location.reload(); });  // signed in anyway: open the feed, sync retries later
      }, function (e) { verifying = false; busy(false); say(e && e.message === 'rate' ? t('rate') : t('bad_code'), true); })
      .catch(function () { verifying = false; busy(false); say(t('fail'), true); });  // e.g. a malformed session answer
  }
  function logout() {
    // refresh first so the server really revokes the refresh token, then forget everything locally
    token().then(function (s) {
      if (s) return api('/auth/v1/logout?scope=local', { method: 'POST' }, s.access_token);
    }).catch(function () { /* still sign out locally */ }).then(function () {
      forgetLocal(); state.step = 'email'; state.plan = 'free'; state.delArmed = false;
      location.reload();
    });
  }
  function del() {
    if (!state.delArmed) { state.delArmed = true; say(t('del_confirm'), true); setTimeout(function () { state.delArmed = false; }, 8000); return; }
    state.delArmed = false;
    token().then(function (s) {
      if (!s) throw new Error('nosession');
      return api('/rest/v1/rpc/delete_me', { method: 'POST', body: {} }, s.access_token).then(function () {
        forgetLocal(); state.step = 'email'; render(); say(t('deleted'));
        setTimeout(function () { location.reload(); }, 1500);
      });
    }).catch(function (e) { say(errText(e), true); });
  }

  // «Ошибка» / «Шум» on a card: insert-only row (item id + fixed kind), see supabase/schema.sql
  if (BASE && KEY && CFG.feedback === true) {
    window.OTSEVO_FEEDBACK = function (itemId, kind) {
      if (!/^[0-9a-f]{16}$/.test(itemId) || (kind !== 'error' && kind !== 'noise')) return Promise.reject(new Error('bad'));
      return token().then(function (s) {
        if (!s) throw new Error('nosession');
        return api('/rest/v1/feedback', { method: 'POST', body: { item_id: itemId, kind: kind }, prefer: 'return=minimal' }, s.access_token)
          .catch(function (e) { if (e.status === 409) return null; throw e; });  // already marked: fine
      });
    };
  }

  document.addEventListener('DOMContentLoaded', function () {
    var root = document.documentElement;
    function ungate() { root.classList.remove('gated'); }
    if (!BASE || !KEY || typeof fetch !== 'function') return ungate();  // accounts not configured: never lock the site
    var open = $('acc-open'); dlg = $('acc-dialog'); msg = $('acc-msg'); body = $('acc-body');
    if (!open || !dlg || typeof dlg.showModal !== 'function') return ungate();
    function openLogin() { render(); say(''); dlg.showModal(); if (!session()) mountCaptcha(); var i = $('acc-email'); if (i) i.focus(); }
    var gb = document.querySelectorAll('[data-login]');
    for (var g = 0; g < gb.length; g++) gb[g].addEventListener('click', openLogin);
    open.hidden = false;
    open.addEventListener('click', openLogin);
    $('acc-close').addEventListener('click', function () { dlg.close(); });
    $('lang').addEventListener('change', function () { setTimeout(render, 0); });
    render();
    if (!session()) root.classList.add('gated');  // session dropped (expired / signed out in another tab)
    if (session()) {
      pull().then(function (changed) {
        if (!session()) { root.classList.add('gated'); render(); return; }  // refresh token rejected meanwhile
        // only the "read" mark changed: tell the feed instead of reloading the page
        if (changed.some(function (k) { return k !== 'otsevo.seen'; })) location.reload();
        else { if (changed.length) document.dispatchEvent(new Event('otsevo:seen')); render(); }
      }).catch(function () { /* offline */ });
      startSync();
    }
    window.addEventListener('pagehide', function () { if (session()) push(true).catch(function () { /* best effort */ }); });
  });
})();
