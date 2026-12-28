/* Otsevo — public site config. Filled by tools/set_supabase.py (do not edit by hand).
   The Supabase "anon"/publishable key is public by design: access is limited by Row Level Security
   (supabase/schema.sql). Never put the service_role / secret key here. Empty values = accounts off. */
window.OTSEVO_CONFIG = Object.freeze({
  supabaseUrl: 'https://wggzxsxjokjauubuhrhi.supabase.co',
  supabaseAnonKey: 'sb_publishable_GGr21B-Wgu5_5eMryy_y5Q_X_oyyj4i',
  // «Ошибка» / «Шум» buttons: turn on only after the feedback table from supabase/schema.sql exists
  feedback: true,
  // Cloudflare Turnstile SITE key (public). Empty = no captcha. The SECRET key goes only into Supabase → Attack Protection.
  captchaSiteKey: '0x4AAAAAAHD1C5uwFeuxhFRq',
  // Voluntary support links (https only; ko-fi.com, buycoffee.to, liberapay.com, buy.stripe.com).
  // Empty = the «Поддержать» link, card and buttons stay hidden. Nothing is ever paywalled.
  support: Object.freeze({ kofi: 'https://ko-fi.com/otsevo', buycoffee: '' })
});
