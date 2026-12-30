# Отсево — бесплатная лента событий рынка (официальные источники)

## English

Otsevo is a free feed of market events taken only from official sources: exchange listing,
delisting and maintenance notices (Binance, Bybit, OKX, Kraken, Upbit, Coinbase), DeFi hacks
(DefiLlama), SEC EDGAR filings (key 8-Ks of all US companies), Nasdaq trading halts,
regulators (SEC, CFTC, FCA, ESMA, EBA, FINMA) and central banks (Fed, ECB).
Every entry links to the original. The collector is Python 3.10+ standard library only
and runs every ~15 minutes in GitHub Actions. Site: https://otsevo.com/en/

Public feed (no key, no sign-up):

    curl -s https://otsevo.com/data/feed.json   # {generated_at, keep_days, items[]}
    curl -s https://otsevo.com/data/status.json # per-source health and last success
    # RSS: https://otsevo.com/feed.xml   Calendar (FOMC/ECB): https://otsevo.com/calendar.ics

Each item has `id`, `ts` (UTC), `source`, `market`, `kind`, `title`, a link to the original,
and template labels in EN/PL/RU. No LLM text: labels are fixed templates per event type.

Run locally: `python run_local.py` (site at http://127.0.0.1:8080/).
Tests: `python -m unittest discover -s tests` (offline).
Questions and bugs: GitHub Issues. Not investment advice. License: MIT.

## По-русски

Сайт + RSS. Листинги/делистинги/предупреждения бирж, взломы DeFi, отчёты SEC
(40 крупных компаний полностью + критичные 8-K всех компаний США), остановки торгов в США,
регуляторы (SEC, CFTC, FCA, ESMA, EBA, FINMA), ФРС и ЕЦБ (новости + календарь заседаний), всплески объёма
и топ-25 монет. Интерфейс RU / PL / EN. Без оплаты, регистрации, трекеров и нейросетей.
Нужен только Python 3.10+ (стандартная библиотека, ничего ставить не нужно).

## Запустить у себя
- Сайт: двойной клик по `start.bat` → http://127.0.0.1:8080/ (данные обновляются каждые 15 минут).
- Тесты: `python -m unittest discover -s tests` (49 тестов, без интернета).

## Опубликовать бесплатно (GitHub Pages)
1. Создать публичный репозиторий на GitHub и загрузить в него **содержимое папки `site`**.
2. Settings → Pages → Source: **GitHub Actions**.
3. Actions → `update-site` → Run workflow. Дальше сайт обновляется сам каждые 15 минут.
4. Settings → Secrets and variables → Actions → Variables: `PREV_URL` = адрес сайта.
5. (по желанию) Variable `SEC_USER_AGENT` = `Otsevo feed <почта>` — включает суммы сделок инсайдеров (Форма 4).
6. Хостинг в `public/legal.html` указан как GitHub Pages; при переезде на другой хостинг — поменять.

## Файлы
- `collector/collect.py` — сборщик: `public/data/feed.json`, `market.json`, `status.json`,
  `coinbase_products.json` и `public/feed.xml` (RSS). `collector/texts.py` — все подписи на 3 языках.
- `public/` — сайт. `assets/og-source.html` — исходник картинки-превью `public/og.png`.
- `tests/` — тесты сборщика. `.github/workflows/update.yml` — тесты + сбор + публикация.
- `public/_headers` — заголовки безопасности для Cloudflare Pages / Netlify.

## Аккаунты (необязательно, Supabase)

Без настройки кнопки «Войти» нет, сайт работает как раньше. Чтобы включить:

1. Создайте бесплатный проект на supabase.com, регион **EU Central (Frankfurt)**.
2. SQL Editor → вставьте и выполните `supabase/schema.sql`.
3. Authentication → Sign In / Providers → Email: включён, «Confirm email» включён.
   Authentication → Emails → в шаблонах **«Confirm signup» и «Magic Link»** добавьте в текст письма `{{ .Token }}`, чтобы приходил код.
   Authentication → Providers → Email: срок кода (OTP expiry) 600 секунд, длина 8 цифр (если доступно).
   Authentication → Rate Limits: ограничьте отправку писем и проверку кодов (защита от спама на чужие адреса и подбора кода).
4. Встроенная почта Supabase шлёт всего несколько писем в час. Для реальных пользователей подключите свой SMTP
   (Authentication → Emails → SMTP), например Resend или Brevo с бесплатным тарифом.
5. Project Settings → API: скопируйте URL проекта и **publishable (anon)** ключ. Затем у себя запустите:
   `python tools/set_supabase.py https://ВАШПРОЕКТ.supabase.co` и вставьте ключ, когда скрипт спросит.
   Секретный ключ (`service_role` / `sb_secret_…`) скрипт не примет; на сайт его класть нельзя.
6. `python -I -m unittest discover -s tests` и опубликуйте.

Тариф пользователя (`plan`: free/pro) меняется только из панели Supabase (Table Editor → profiles), пользователь сам его
изменить не может. Это задел под платную версию.
Выключить аккаунты: `python tools/set_supabase.py --off`.

С включёнными аккаунтами публикуйте сайт **на своём домене**, а не на `ЛОГИН.github.io/репо`: все сайты одного аккаунта GitHub Pages
делят один адрес-источник и могли бы читать токен входа друг друга.
