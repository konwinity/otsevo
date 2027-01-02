"""Otsevo prerender: static HTML for crawlers and visitors without JavaScript.

Standard library only. Run in CI right after collect.py:  python -I collector/prerender.py [--public public]

* Fills the markers in public/index.html in place (index.html is both the RU page and the template):
    <!--seo:start-->...<!--seo:end-->            title, description, Open Graph, canonical, hreflang
    <!--pre-main:start-->...<!--pre-main:end-->  first cards of «Важное» (score >= MAIN_SCORE)
    <!--pre-feed:start-->...<!--pre-feed:end-->  newest cards of «Всё подряд» (no Form 4)
* Writes public/pl/index.html and public/en/index.html: the same page in Polish and English
  (static texts from the I18N strings of app.js, cards in that language, root-relative asset paths).
* Sets <lastmod> of /, /pl/, /en/ in public/sitemap.xml to the newest prerendered entry.

Idempotent: only the text between markers is replaced, so a second run gives the same files.
app.js clears these containers on its first render, so visitors with JavaScript see the live feed.
The local collector (collect.py, run_local.py) never calls this script: the committed index.html keeps
only the skeleton between the markers.
"""
from __future__ import annotations

import argparse
import html
import json
import os
import re
import sys
from datetime import datetime, timezone

SITE = "https://otsevo.com"
LANGS = ("ru", "pl", "en")
PATHS = {"ru": "/", "pl": "/pl/", "en": "/en/"}
OG_LOCALE = {"ru": "ru_RU", "pl": "pl_PL", "en": "en_GB"}
SITE_NAME = {"ru": "Отсево", "pl": "Otsevo", "en": "Otsevo"}

# must match app.js: MAIN_SCORE, HOT, SHORT
MAIN_SCORE = 90
MAIN_MAX = 20
FEED_MAX = 30
HOT = {"delisting", "hack", "halt", "enforcement", "warning"}
SHORT = {
    "binance": "Binance", "bybit": "Bybit", "okx": "OKX", "kraken": "Kraken", "upbit": "Upbit", "coinbase_pairs": "Coinbase",
    "defillama": "DefiLlama", "sec_edgar": "SEC EDGAR", "sec_market": "SEC EDGAR", "nasdaq_halts": "Nasdaq Trader",
    "sec_press": "SEC", "cftc": "CFTC", "fca": "FCA", "esma": "ESMA", "fed": "Fed", "ecb": "ECB",
    "kucoin": "KuCoin", "bitget": "Bitget", "nyse_halts": "NYSE", "cb_status": "Coinbase Status", "kraken_status": "Kraken Status",
    "stables": "DefiLlama", "fed_enf": "Fed", "eba": "EBA", "boe": "Bank of England", "boj": "Bank of Japan", "bea": "BEA",
    "deribit": "Deribit", "sec_susp": "SEC", "finma": "FINMA", "doj": "US DOJ", "knf": "KNF",
    "sfc_hk": "SFC Hong Kong", "hkma": "HKMA", "fsa_jp": "FSA Japan", "boc": "Bank of Canada", "snb": "SNB", "rbnz": "RBNZ",
    "fsb": "FSB", "bis": "BIS",
}
# language of the original titles (for the lang attribute); everything else is English
TITLE_LANG = {"upbit": "ko", "knf": "pl"}

SEO = {
    "ru": ("Листинги, делистинги, взломы крипты, SEC — Отсево",
           "Листинги и делистинги, взломы бирж и DeFi, остановки торгов, SEC, центробанки — из официальных источников, "
           "со ссылкой на оригинал. Бесплатно."),
    "pl": ("Listingi i delistingi krypto, włamania, SEC — Otsevo",
           "Listingi i delistingi, włamania na giełdy i DeFi, wstrzymania obrotu, SEC i banki centralne. "
           "Oficjalne źródła z linkiem do oryginału. Za darmo."),
    "en": ("Crypto Listings, Delistings, Hacks & SEC Events — Otsevo",
           "Crypto listings, delistings and exchange hacks, US trading halts, SEC filings and central bank decisions "
           "from official sources, linked to the original."),
}
JSON_LD = ('{"@context":"https://schema.org","@type":"WebSite","name":"Отсево",'
           '"alternateName":["Otsevo","otsevo.com"],"url":"https://otsevo.com/"}')

MONTHS = {
    "ru": ("января", "февраля", "марта", "апреля", "мая", "июня", "июля", "августа", "сентября", "октября", "ноября", "декабря"),
    "pl": ("stycznia", "lutego", "marca", "kwietnia", "maja", "czerwca", "lipca", "sierpnia", "września", "października",
           "listopada", "grudnia"),
    "en": ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November",
           "December"),
}

# Strings of app.js I18N used by the static page (tests/test_prerender.py checks they are identical to app.js).
I18N = {
    "ru": {
        'main_empty': 'За 14 дней особо крупных событий не было. Остальное — во вкладке «Всё подряд».',
        'src': 'Источник: ',
    },
    "pl": {
        'gate_btn': 'Otwórz kanał za darmo',
        'gate_p': 'Kod e-mailem, bez hasła. Bez newslettera. Konto usuniesz w każdej chwili.',
        'gate_more': '+{n} zdarzeń z 7 dni — zobaczysz je po zalogowaniu',
        'land_live': 'Zaktualizowano {ago}',
        'land_src': 'działa {ok} z {n} źródeł',
        'land_orig': 'Oryginał ↗',
        'land_stat_24': 'zdarzeń w 24 h',
        'land_stat_7': 'zdarzeń w 7 dni',
        'land_stat_src': 'sprawdzanych źródeł',
        'land_what_h': 'Co jest w kanale',
        'land_f1_h': 'Notowania i wycofania',
        'land_f1': 'Binance, Coinbase, Upbit, OKX, Kraken i inne giełdy.',
        'land_f2_h': 'Włamania i depegi',
        'land_f2': 'Włamania DeFi i depegi stablecoinów — według DefiLlama.',
        'land_f3_h': 'Akcje USA',
        'land_f3': 'Wstrzymania obrotu na Nasdaq i NYSE, raporty SEC 8-K.',
        'land_f4_h': 'Nadzorcy i banki centralne',
        'land_f4': 'USA, UE, Wielka Brytania, Szwajcaria, Japonia, Hongkong, Kanada i inni.',
        'land_f5_h': 'Twoje tickery',
        'land_f5': 'Własna lista tickerów na wszystkich urządzeniach.',
        'land_f6_h': 'Kontekst bez prognoz',
        'land_f6': 'Do czego zwykle prowadzą takie zdarzenia. Bez porad.',
        'land_faq_h': 'Pytania',
        'land_q1': 'Czy to darmowe?',
        'land_a1': 'Tak. Wsparcie jest dobrowolne i niczego dodatkowo nie odblokowuje.',
        'land_q2': 'Po co logowanie?',
        'land_a2': 'Logowanie otwiera kanał, filtry i synchronizację listy. RSS i kalendarz działają bez konta.',
        'land_q3': 'Skąd dane?',
        'land_a3': 'Ze stron i API giełd, SEC, Nasdaq, NYSE, nadzorców i banków centralnych; włamania i depegi — z DefiLlama. Każdy wpis ma link do źródła.',
        'land_q4': 'Czy to porada inwestycyjna?',
        'land_a4': 'Nie. To nie jest rekomendacja inwestycyjna: decyzje podejmujesz sam.',
        'land_open': 'Bez logowania dostępne:',
        'land_rss': 'kanał RSS',
        'land_ics': 'kalendarz posiedzeń banków centralnych (.ics)',
        'land_contact_h': 'Kontakt',
        'land_contact': 'Pytania, błędy i propozycje:',
        'add': 'Dodaj',
        'add_label': 'Dodaj ticker do listy',
        'cal_h': 'Najbliższe posiedzenia Fed i EBC',
        'cal_note': 'Daty z oficjalnych kalendarzy Fed i EBC. Podano dzień ogłoszenia decyzji. Godziny: Fed zwykle 20:00 czasu polskiego (zimą), EBC 14:15.',
        'dir_label': 'Typowa reakcja ceny na takie zdarzenia',
        'disclaimer': 'Otsevo to bezpłatny serwis informacyjny. Treści nie stanowią rekomendacji inwestycyjnej ani oferty kupna lub sprzedaży. Decyzje podejmujesz samodzielnie i na własne ryzyko. Ważne informacje sprawdzaj w źródle.',
        'f_about': 'Jak to działa',
        'f_contact': 'Kontakt',
        'f_legal': 'Zasady i prywatność',
        'f_rss': 'RSS',
        'f_sources': 'Lista źródeł',
        'filters': 'Filtry',
        'free': 'za darmo',
        'h1': 'Odsiewamy szum — zostawiamy fakty',
        'kind_label': 'Typ zdarzenia',
        'lead': 'Krypto i akcje USA: notowania, wycofania, włamania, wstrzymania obrotu, SEC i banki centralne. Każdy wpis prowadzi do oryginału.',
        'load_error': 'Nie udało się załadować danych. Sprawdź połączenie. Strona spróbuje ponownie za 5 minut.',
        'loading': 'Ładowanie danych…',
        'main_empty': 'W ciągu 14 dni nie było zdarzeń o ważności 90+.',
        'main_note': 'Najważniejsze zdarzenia z 14 dni: ocena ważności 90 i więcej. Ocena i strzałka to reguła według typu zdarzenia (np. upadłość dużej spółki lub decyzja Fed o stopach), a nie prognoza ani porada inwestycyjna.',
        'more': 'Pokaż więcej',
        'my_list': 'Moja lista:',
        'nav_about': 'Jak to działa',
        'nav_feed': 'Kanał',
        'nav_legal': 'Zasady',
        'only_new': 'Tylko nowe',
        'only_watch': 'Tylko moja lista',
        'reset': 'Wyczyść',
        'retry': 'Ponów',
        'search_label': 'Szukaj w kanale',
        'search_ph': 'Szukaj: ticker ($BTC — dokładnie), spółka, giełda, słowa…',
        'show_insider': 'Pokaż Formularz 4 (transakcje insiderów)',
        'skip': 'Przejdź do treści',
        'spikes_h': 'Skoki wolumenu w ostatniej godzinie',
        'spikes_note': 'Wolumen z ostatniej pełnej godziny na Coinbase Exchange porównany z medianą 7 dni. Odchylenie (z) — ile „typowych rozrzutów” od normy; od 3 — wyraźny skok. „6 godz.” — to samo odchylenie dla każdej z ostatnich 6 godzin. To sygnał „sprawdź”, a nie „kupuj”: wolumen rośnie też przy spadkach.',
        'src': 'Źródło: ',
        'src_h': 'Skąd dane i czy wszystko działa',
        'src_note': 'Jeśli źródło nie odpowiada, w kanale zostają jego ostatnie zapisane wpisy, a tutaj widać błąd. Nie dopisujemy faktów od siebie: podpis i blok „Co to może oznaczać” to szablony według typu zdarzenia, pod nimi zawsze oryginalny tytuł i link.',
        'tab_buzz': 'Media piszą',
        'tab_calendar': 'Posiedzenia banków',
        'tab_feed': 'Wszystko',
        'tab_main': 'Najważniejsze',
        'tab_market': 'Wolumeny i ceny',
        'tab_sources': 'Źródła',
        'top': '↑ Do góry',
        'top25': 'Top 25 tokenów wg kapitalizacji',
        'watch_only': 'Pokaż tylko moją listę',
        'tr_toggle': 'Tłumacz tytuły',
        'watch_note': 'Lista tickerów jest zapisana na Twoim koncie i jest taka sama na wszystkich urządzeniach. Znacznik „nowe” znika po kliknięciu „Oznacz jako przeczytane” albo sam, gdy spędzisz na stronie kilka minut. Wpisy z listy są podświetlane i zawsze widoczne, również Formularz 4. Blok „Co to może oznaczać” to ogólny, typowy scenariusz dla tego rodzaju zdarzeń, a nie prognoza ani porada inwestycyjna.',
    },
    "en": {
        'gate_btn': 'Open the free feed',
        'gate_p': 'Email code, no password. No newsletters. Delete your account anytime.',
        'gate_more': '+{n} more events from the last 7 days — sign in to see them',
        'land_live': 'Updated {ago}',
        'land_src': '{ok} of {n} sources online',
        'land_orig': 'Original ↗',
        'land_stat_24': 'events in 24 h',
        'land_stat_7': 'events in 7 days',
        'land_stat_src': 'sources checked',
        'land_what_h': 'What’s in the feed',
        'land_f1_h': 'Listings and delistings',
        'land_f1': 'Binance, Coinbase, Upbit, OKX, Kraken and more.',
        'land_f2_h': 'Hacks and depegs',
        'land_f2': 'DeFi hacks and stablecoin depegs, via DefiLlama.',
        'land_f3_h': 'US stocks',
        'land_f3': 'Nasdaq and NYSE trading halts, SEC 8-K filings.',
        'land_f4_h': 'Regulators, central banks',
        'land_f4': 'US, EU, UK, Switzerland, Japan, Hong Kong, Canada and more.',
        'land_f5_h': 'Your tickers',
        'land_f5': 'Your own ticker list on all your devices.',
        'land_f6_h': 'Context, not forecasts',
        'land_f6': 'What such events typically lead to. No advice.',
        'land_faq_h': 'Questions',
        'land_q1': 'Is it free?',
        'land_a1': 'Yes. Support is voluntary and unlocks nothing extra.',
        'land_q2': 'Why sign in?',
        'land_a2': 'Signing in opens the feed, filters and list sync. RSS and the calendar need no account.',
        'land_q3': 'Where is the data from?',
        'land_a3': 'Websites and APIs of exchanges, the SEC, Nasdaq, NYSE, regulators and central banks; hacks and depegs from DefiLlama. Every entry links to its source.',
        'land_q4': 'Is this investment advice?',
        'land_a4': 'No. This is not investment advice: decisions are yours.',
        'land_open': 'Available without an account:',
        'land_rss': 'RSS feed',
        'land_ics': 'central bank meeting calendar (.ics)',
        'land_contact_h': 'Contact',
        'land_contact': 'Questions, mistakes and suggestions:',
        'add': 'Add',
        'add_label': 'Add a ticker to the list',
        'cal_h': 'Upcoming Fed and ECB meetings',
        'cal_note': 'Dates come from the official Fed and ECB calendars; the day shown is the decision day. Fed decisions are usually at 14:00 New York time, ECB at 14:15 CET.',
        'dir_label': 'Typical price reaction to such events',
        'disclaimer': 'Otsevo is a free information service. Not investment advice and not an offer to buy or sell any asset. You make your own decisions at your own risk. Check important facts at the original source.',
        'f_about': 'How it works',
        'f_contact': 'Contact',
        'f_legal': 'Terms and privacy',
        'f_rss': 'RSS',
        'f_sources': 'Source list',
        'filters': 'Filters',
        'free': 'free',
        'h1': 'We sift out the noise and keep the facts',
        'kind_label': 'Event type',
        'lead': 'Crypto and US stocks: listings, delistings, hacks, trading halts, the SEC and central banks. Every entry links to the original.',
        'load_error': 'Could not load data. Check your connection. The page will retry in 5 minutes.',
        'loading': 'Loading data…',
        'main_empty': 'No events with importance 90+ in the last 14 days.',
        'main_note': 'The most important events of the last 14 days: importance 90 or higher. The score and arrow are a rule per event type (e.g. a large company bankruptcy or a Fed rate decision), not a forecast or investment advice.',
        'more': 'Show more',
        'my_list': 'My list:',
        'nav_about': 'How it works',
        'nav_feed': 'Feed',
        'nav_legal': 'Terms',
        'only_new': 'Only new',
        'only_watch': 'Only my list',
        'reset': 'Reset',
        'retry': 'Retry',
        'search_label': 'Search the feed',
        'search_ph': 'Search: ticker ($BTC — exact), company, exchange, words…',
        'show_insider': 'Show Form 4 (insider trades)',
        'skip': 'Skip to content',
        'spikes_h': 'Volume spikes in the last hour',
        'spikes_note': 'Volume of the last completed hour on Coinbase Exchange vs the 7-day median. Deviation (z) is how many “typical spreads” away from normal; 3+ is a notable spike. “6 h” shows the same deviation for each of the last 6 hours, so you can see whether a spike persists. A signal to look, not to buy: volume also rises on sell-offs.',
        'src': 'Source: ',
        'src_h': 'Where the data comes from and whether it works',
        'src_note': 'If a source does not answer, its last saved entries stay in the feed and the error is shown here. We add no facts of our own: the label and the “What it may lead to” block are templates per event type, followed by the original title and link.',
        'tab_buzz': 'In the media',
        'tab_calendar': 'Central bank meetings',
        'tab_feed': 'Everything',
        'tab_main': 'Top',
        'tab_market': 'Volumes & prices',
        'tab_sources': 'Sources',
        'top': '↑ Top',
        'top25': 'Top 25 coins by market cap',
        'watch_only': 'Show only my list',
        'tr_toggle': 'Translate titles',
        'watch_note': 'Your ticker list is stored in your account and is the same on all your devices. The “new” marker clears when you press “Mark all as read”, or by itself after you have spent a couple of minutes on the site. Entries from the list are highlighted and always shown, Form 4 included. The “What it may lead to” block is a general, typical scenario for this kind of event, not a forecast or investment advice.',
    },
}

MARKERS = ("seo", "pre-main", "pre-feed")


def esc(v) -> str:
    return html.escape(str(v), quote=True)


# ---------------------------------------------------------------- time
def parse_ts(s) -> datetime | None:
    if not isinstance(s, str) or not s:
        return None
    try:
        d = datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError:
        return None
    if d.tzinfo is None:
        d = d.replace(tzinfo=timezone.utc)
    return d.astimezone(timezone.utc)


def iso_z(d: datetime) -> str:
    return d.strftime("%Y-%m-%dT%H:%M:%SZ")


def day_heading(d: datetime, lang: str) -> str:  # UTC date, e.g. "28 декабря 2026" / "28 grudnia 2026" / "28 December 2026"
    return f"{d.day} {MONTHS[lang][d.month - 1]} {d.year}"


# ---------------------------------------------------------------- selection
def select(items):
    """(main, feed): strict subsets of what app.js shows by default, newest first."""
    good = [it for it in items if isinstance(it, dict) and parse_ts(it.get("ts"))]
    good.sort(key=lambda it: parse_ts(it["ts"]), reverse=True)  # stable: equal times keep the feed order
    main = [it for it in good if isinstance(it.get("score"), (int, float)) and it["score"] >= MAIN_SCORE][:MAIN_MAX]
    feed = [it for it in good if it.get("kind") != "insider"][:FEED_MAX]
    return main, feed


def L(v, lang: str) -> str:  # same as app.js L(): {ru,pl,en} or a legacy string
    if not v:
        return ""
    if isinstance(v, str):
        return v
    if isinstance(v, dict):
        return str(v.get(lang) or v.get("ru") or "")
    return ""


# ---------------------------------------------------------------- markup (mirrors app.js card(), static parts only)
def card(it: dict, lang: str, prefix: str) -> str:
    d = parse_ts(it["ts"])
    src = str(it.get("source") or "")
    tl = TITLE_LANG.get(src, "en")
    cid = str(it.get("id") or "")
    out = ['<li class="card"' + (f' id="{prefix}{cid}"' if re.fullmatch(r"[0-9a-f]{16}", cid) else "") + ">"]
    if it.get("date_only"):
        out.append(f'<time datetime="{d.strftime("%Y-%m-%d")}">—</time>')
    else:
        out.append(f'<time datetime="{iso_z(d)}">{d.strftime("%H:%M")}<span class="rel">UTC</span></time>')
    hot = " hot" if it.get("kind") in HOT else ""
    out.append(f'<div class="label"><span class="k{hot}"></span>{esc(L(it.get("label"), lang))}</div>')
    title = str(it.get("title") or "")
    url = it.get("url")
    if isinstance(url, str) and url.startswith("https://"):
        t = f'<a href="{esc(url)}" target="_blank" rel="noopener noreferrer nofollow">{esc(title)}</a>'
    else:
        t = f"<span>{esc(title)}</span>"
    out.append(f'<div class="title" lang="{tl}">{t}</div>')
    ex = L(it.get("extra"), lang)
    if ex:
        if ex != title:
            out.append(f'<div class="extra">{esc(ex)}</div>')
    else:
        desc = str(it.get("desc") or "")
        if desc and desc != title:
            out.append(f'<div class="extra" lang="{tl}">{esc(desc)}</div>')
    meta = [f'<span>{esc(I18N[lang]["src"] + SHORT.get(src, src))}</span>']
    meta += [f'<span class="tk">{esc(tk)}</span>' for tk in (it.get("tickers") or [])[:6]]
    out.append(f'<div class="meta">{"".join(meta)}</div>')
    out.append("</li>")
    return "\n".join(out)


def cards(items, lang: str, prefix: str) -> str:
    out, day = [], None
    for it in items:
        d = parse_ts(it["ts"])
        key = d.strftime("%Y-%m-%d")
        if key != day:
            if day is not None:
                out.append("</ul>")
            day = key
            out.append(f'<h3 class="day">{esc(day_heading(d, lang))}</h3>')
            out.append('<ul class="feed">')
        out.append(card(it, lang, prefix))
    if day is not None:
        out.append("</ul>")
    return "\n".join(out)


def main_block(items, lang: str) -> str:
    if not items:
        return f'<div class="empty">{esc(I18N[lang]["main_empty"])}</div>'
    return cards(items, lang, "m-")


def seo_block(lang: str) -> str:
    title, desc = SEO[lang]
    url = SITE + PATHS[lang]
    lines = [
        f"<title>{esc(title)}</title>",
        f'<meta name="description" content="{esc(desc)}">',
        '<meta property="og:type" content="website">',
        f'<meta property="og:site_name" content="{esc(SITE_NAME[lang])}">',
        f'<meta property="og:locale" content="{OG_LOCALE[lang]}">',
    ]
    lines += [f'<meta property="og:locale:alternate" content="{OG_LOCALE[x]}">' for x in LANGS if x != lang]
    lines += [
        f'<meta property="og:title" content="{esc(title)}">',
        f'<meta property="og:description" content="{esc(desc)}">',
        f'<meta property="og:url" content="{url}">',
        f'<meta property="og:image" content="{SITE}/og.png">',
        '<meta property="og:image:width" content="1200">',
        '<meta property="og:image:height" content="630">',
        '<meta name="twitter:card" content="summary_large_image">',
        f'<link rel="canonical" href="{url}">',
    ]
    lines += [f'<link rel="alternate" hreflang="{x}" href="{SITE + PATHS[x]}">' for x in LANGS]
    lines.append(f'<link rel="alternate" hreflang="x-default" href="{SITE}/en/">')
    if lang == "ru":  # a data block: never executed, so the strict CSP does not apply to it
        lines.append(f'<script type="application/ld+json">{JSON_LD}</script>')
    return "\n".join(lines)


# ---------------------------------------------------------------- page assembly
def fill(page: str, name: str, content: str) -> str:
    """Replace the text between <!--name:start--> and <!--name:end-->; a missing or repeated marker is an error."""
    rx = re.compile(r"(<!--%s:start-->)(.*?)(<!--%s:end-->)" % (re.escape(name), re.escape(name)), re.S)
    if len(rx.findall(page)) != 1:
        raise ValueError(f"marker {name} missing or repeated")
    if name == "seo":
        content = "\n" + content + "\n"
    return rx.sub(lambda m: m.group(1) + content + m.group(3), page)


I18N_EL = re.compile(r'(<(\w+)\b[^>]*\sdata-i18n="([a-z0-9_]+)"[^>]*>)(.*?)(</\2>)', re.S)
I18N_TAG = re.compile(r'<[^>]*\sdata-i18n-(?:ph|label)="[a-z0-9_]+"[^>]*>')
I18N_ATTRS = (("ph", "placeholder"), ("label", "aria-label"))
REL_URL = re.compile(r'\b(href|src)="([^"]*)"')


def translate(page: str, lang: str) -> str:
    """Static texts of the copy: every data-i18n element and data-i18n-ph / data-i18n-label attribute."""
    d = I18N[lang]

    def text(m):
        if "<" in m.group(4):
            raise ValueError("data-i18n element with markup: " + m.group(3))
        return m.group(1) + esc(d[m.group(3)]) + m.group(5)

    def attrs(m):  # one tag can carry both data-i18n-ph and data-i18n-label (the search box)
        tag = m.group(0)
        for short, name in I18N_ATTRS:
            k = re.search(r'\sdata-i18n-%s="([a-z0-9_]+)"' % short, tag)
            if k:
                val = esc(d[k.group(1)])
                tag = re.sub(r'\s%s="[^"]*"' % name, lambda _: f' {name}="{val}"', tag, count=1)
        return tag

    page = I18N_TAG.sub(attrs, I18N_EL.sub(text, page))
    # elements whose text the scripts set at runtime (theme.js, tour.js, account.js, support.js, app.js)
    for a, b in static_texts(lang):
        if page.count(a) != 1:
            raise ValueError("template changed: " + a)
        page = page.replace(a, b)
    return page


# Runtime strings of the other scripts for the same elements (tests/test_prerender.py checks they still match).
RUNTIME = {
    "pl": {"theme": "Ciemny motyw", "help": "Jak korzystać", "login": "Zaloguj", "acc_title": "Logowanie i synchronizacja",
           "close": "Zamknij", "support": "Wesprzyj"},
    "en": {"theme": "Dark theme", "help": "How to use", "login": "Sign in", "acc_title": "Sign in and sync",
           "close": "Close", "support": "Support"},
}


def static_texts(lang: str):
    r, d = RUNTIME[lang], I18N[lang]
    return (
        ('aria-label="Отсево"', 'aria-label="Otsevo"'),
        ("<b>отсево</b>", "<b>otsevo</b>"),
        ('id="theme" type="button">Тёмная тема<', f'id="theme" type="button">{esc(r["theme"])}<'),
        ('aria-label="Как пользоваться" title="Как пользоваться"', f'aria-label="{esc(r["help"])}" title="{esc(r["help"])}"'),
        ('id="acc-open" type="button" hidden>Войти<', f'id="acc-open" type="button" hidden>{esc(r["login"])}<'),
        ('id="acc-title">Вход и синхронизация<', f'id="acc-title">{esc(r["acc_title"])}<'),
        ('id="acc-close" type="button">Закрыть<', f'id="acc-close" type="button">{esc(r["close"])}<'),
        ('hidden>Показать только мой список<', f'hidden>{esc(d["watch_only"])}<'),
        ('id="support-link" hidden>Поддержать<', f'id="support-link" hidden>{esc(r["support"])}<'),
    )


def root_relative(page: str) -> str:
    """Copies live in /pl/ and /en/: page-relative asset and page links must point at the site root."""
    def fix(m):
        v = m.group(2)
        if not v or v.startswith(("#", "/", "./", "https:", "http:", "mailto:", "data:")):
            return m.group(0)
        return f'{m.group(1)}="/{v}"'
    return REL_URL.sub(fix, page)


def page_for(template: str, lang: str, main, feed) -> str:
    page = fill(template, "seo", seo_block(lang))
    page = fill(page, "pre-main", main_block(main, lang))
    page = fill(page, "pre-feed", cards(feed, lang, "e-"))
    if lang == "ru":
        return page
    for a, b in (('<html lang="ru" data-page-lang="ru">', f'<html lang="{lang}" data-page-lang="{lang}">'),
                 ('title="Отсево — RSS"', 'title="Otsevo RSS (RU)"'),
                 (f'<option value="{lang}">', f'<option value="{lang}" selected>')):
        if page.count(a) != 1:
            raise ValueError("template changed: " + a)
        page = page.replace(a, b)
    for doc in ("about", "legal", "support"):  # each info page has its own pl/en version
        page = page.replace(f'href="{doc}.html', f'href="{doc}-{lang}.html')
    return root_relative(translate(page, lang))


def lastmod(items) -> str | None:
    best = None
    for it in items:
        d = parse_ts(it.get("first_seen")) or parse_ts(it.get("ts"))
        if d and (best is None or d > best):
            best = d
    return iso_z(best) if best else None


def update_sitemap(xml: str, when: str | None) -> str:
    for lang in LANGS:
        loc = f"<loc>{SITE + PATHS[lang]}</loc>"
        if xml.count(loc) != 1:
            raise ValueError("sitemap: missing " + loc)
        rx = re.compile(re.escape(loc) + r"(\s*<lastmod>[^<]*</lastmod>)?")
        xml = rx.sub(lambda m: loc + (f"\n    <lastmod>{when}</lastmod>" if when else ""), xml, count=1)
    return xml


def read(path: str) -> str:
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def write(path: str, text: str) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)
    os.replace(tmp, path)


def build(public: str) -> None:
    feed = json.loads(read(os.path.join(public, "data", "feed.json")))
    items = feed.get("items") if isinstance(feed, dict) else None
    if not isinstance(items, list):
        raise ValueError("feed.json: no items")
    main, rest = select(items)
    template = read(os.path.join(public, "index.html"))
    pages = {lang: page_for(template, lang, main, rest) for lang in LANGS}  # all built before anything is written
    sm = os.path.join(public, "sitemap.xml")
    sitemap = update_sitemap(read(sm), lastmod(main + rest))
    write(os.path.join(public, "index.html"), pages["ru"])
    write(os.path.join(public, "pl", "index.html"), pages["pl"])
    write(os.path.join(public, "en", "index.html"), pages["en"])
    write(sm, sitemap)


def main() -> int:
    ap = argparse.ArgumentParser(description="Prerender Otsevo pages for crawlers (see module docstring).")
    ap.add_argument("--public", default=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "public"))
    args = ap.parse_args()
    try:
        build(args.public)
    except (OSError, ValueError, KeyError) as e:
        print("prerender failed:", repr(e), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
