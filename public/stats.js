// Visit counter: one anonymous pixel request to our GoatCounter (otsevo.goatcounter.com).
// No cookies, no localStorage, no third-party script: the counter only gets the page path,
// the referring site, screen width and the browser's language/User-Agent. Disabled off otsevo.com
// and when the browser sends Do Not Track / Global Privacy Control.
(function () {
  if (location.hostname !== 'otsevo.com') return;
  if (navigator.doNotTrack === '1' || navigator.globalPrivacyControl === true) return;
  var ref = '';
  try {
    if (document.referrer && new URL(document.referrer).hostname !== location.hostname) ref = document.referrer;
  } catch (e) { /* bad referrer: send none */ }
  var q = 'p=' + encodeURIComponent(location.pathname) +
          '&r=' + encodeURIComponent(ref) +
          '&s=' + encodeURIComponent(String(screen.width || '')) +
          '&rnd=' + Math.random().toString(36).slice(2);
  var img = new Image();
  img.referrerPolicy = 'no-referrer';
  img.src = 'https://otsevo.goatcounter.com/count?' + q;
})();
