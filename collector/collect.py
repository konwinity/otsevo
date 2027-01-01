"""Otsevo collector: fetches official sources and writes JSON (+ RSS) for the static site.

Standard library only. Run:  python collector/collect.py [--out public/data]
Every source is independent: if one fails, its previous items are kept and the
failure is shown on the "Источники" tab. No LLM, no paraphrasing: labels come from
fixed templates in texts.py (ru/pl/en); original titles and links are always kept.

Environment (all optional):
  SEC_USER_AGENT  SEC asks automated tools to declare a contact, e.g. "Otsevo feed contact@example.com".
                  data.sec.gov and efts.sec.gov currently answer a generic name; www.sec.gov/Archives does not,
                  so Form 4 amounts are parsed only when this variable is set.
  PREV_URL        base URL of the deployed site (e.g. https://user.github.io/otsevo) to carry over
                  previous data and state when running in CI.
  SITE_URL        public address of the site, used for links in feed.xml.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import email.utils
import hashlib
import html
import http.client
import json
import math
import os
import re
import statistics
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
import zlib
from datetime import date, datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from texts import HALT_REASONS, ITEMS_8K, LANGS, SOURCE_NAMES, pick, tr  # noqa: E402

GENERIC_UA = "Mozilla/5.0 (compatible; market-feed-reader/1.0)"
SEC_UA = os.environ.get("SEC_USER_AGENT", "").strip()
TIMEOUT = 25
KEEP_DAYS = 14
MAX_ITEMS = 1200
MAX_PER_SOURCE = 300
MARKETS = {"crypto", "us", "reg", "macro"}
STALE_HOURS = 24
NOW = datetime.now(timezone.utc)
PREV: dict = {}  # previous outputs, filled in run()


# =========================================================================== http
def fetch(url: str, ua: str = GENERIC_UA, tries: int = 3) -> bytes:
    for attempt in range(tries):
        try:
            return _fetch(url, ua)
        except urllib.error.HTTPError as e:
            # 401/403: refused, do not hammer. 404: retried once (the Fed feed flaps). Others: retried.
            if e.code in (401, 403) or (e.code == 404 and attempt >= 1) or attempt == tries - 1:
                raise
        except (urllib.error.URLError, TimeoutError, OSError, http.client.HTTPException):
            if attempt == tries - 1:
                raise
        time.sleep(2 * (attempt + 1))
    raise RuntimeError("unreachable")


MAX_BYTES = 25_000_000


class _HttpsOnlyRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not newurl.lower().startswith("https://"):
            raise urllib.error.HTTPError(newurl, code, "redirect to non-https refused", headers, fp)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


_OPENER = urllib.request.build_opener(_HttpsOnlyRedirect)


def _inflate(data: bytes, wbits: int) -> bytes:
    d = zlib.decompressobj(wbits)
    out = d.decompress(data, MAX_BYTES + 1)
    if len(out) > MAX_BYTES or d.unconsumed_tail:
        raise ValueError("response too large after decompression")
    if not d.eof:
        raise ValueError("truncated compressed response")
    return out


def _fetch(url: str, ua: str) -> bytes:
    req = urllib.request.Request(url, headers={
        "User-Agent": ua,
        "Accept": "application/json, application/rss+xml, application/xml, text/xml, text/html, */*",
        "Accept-Encoding": "gzip, deflate",
    })
    deadline = time.monotonic() + 60  # whole response, not just one socket read
    with _OPENER.open(req, timeout=TIMEOUT) as r:
        enc = (r.headers.get("Content-Encoding") or "").lower()
        chunks, size = [], 0
        while True:
            chunk = r.read1(65536)  # returns after each receive, so a slow-drip server hits the deadline
            if not chunk:
                break
            chunks.append(chunk)
            size += len(chunk)
            if size > MAX_BYTES:
                break
            if time.monotonic() > deadline:
                raise TimeoutError("response too slow")
        data = b"".join(chunks)
    if len(data) > MAX_BYTES:
        raise ValueError("response too large")
    if enc == "gzip":
        data = _inflate(data, 16 + zlib.MAX_WBITS)
    elif enc == "deflate":
        data = _inflate(data, zlib.MAX_WBITS)
    return data


def fetch_json(url: str, ua: str = GENERIC_UA):
    return json.loads(fetch(url, ua).decode("utf-8-sig"))


def parse_xml(raw: bytes) -> ET.Element:
    if raw.startswith(b"\xef\xbb\xbf"):
        raw = raw[3:]
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff") or b"\x00" in raw[:100] or b"<!ENTITY" in raw or b"<!DOCTYPE" in raw[:20000]:
        raise ValueError("DTD / UTF-16 XML is not accepted")
    return ET.fromstring(raw.lstrip())


def fetch_xml(url: str, ua: str = GENERIC_UA) -> ET.Element:
    return parse_xml(fetch(url, ua))


def fetch_text(url: str) -> str:
    return fetch(url).decode("utf-8", errors="replace")


# =========================================================================== helpers
def iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def from_ms(ms) -> datetime:
    return datetime.fromtimestamp(int(ms) / 1000, tz=timezone.utc)


def parse_date(s: str | None) -> datetime | None:
    if not s:
        return None
    s = s.strip()
    try:
        d = email.utils.parsedate_to_datetime(s)
        return d if d.tzinfo else d.replace(tzinfo=timezone.utc)
    except (TypeError, ValueError, IndexError):
        pass
    try:
        d = datetime.fromisoformat(s.replace("Z", "+00:00"))
        return d if d.tzinfo else d.replace(tzinfo=timezone.utc)
    except ValueError:
        pass
    for fmt in ("%A, %B %d, %Y - %H:%M", "%Y-%m-%d"):
        try:
            return datetime.strptime(s, fmt).replace(tzinfo=timezone.utc)
        except ValueError:
            pass
    return None


def us_eastern_offset(local: datetime) -> int:
    """Hours to add to New York wall-clock time to get UTC (DST: 2nd Sun Mar 02:00 .. 1st Sun Nov 02:00)."""
    y = local.year
    mar1 = date(y, 3, 1)
    dst_start = datetime(y, 3, 1 + (6 - mar1.weekday()) % 7 + 7, 2)
    nov1 = date(y, 11, 1)
    dst_end = datetime(y, 11, 1 + (6 - nov1.weekday()) % 7, 2)
    return 4 if dst_start <= local.replace(tzinfo=None) < dst_end else 5


def ny_to_utc(local: datetime) -> datetime:
    return (local + timedelta(hours=us_eastern_offset(local))).replace(tzinfo=timezone.utc)


_ILLEGAL = re.compile("[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]")


def clean(s: str | None, limit: int = 400) -> str:
    """Untrusted text -> plain one-line text: no tags, no angle brackets, no XML-illegal characters."""
    s = html.unescape(str(s or "")[:20000])
    s = re.sub(r"<[^<>]*>", " ", s)
    s = _ILLEGAL.sub("", s.replace("<", " ").replace(">", " "))
    s = re.sub(r"\s+", " ", s).strip()
    return s if len(s) <= limit else s[: limit - 1].rstrip() + "…"


def safe_url(u: str | None) -> str:
    u = str(u or "").strip()
    if not u.startswith("https://") or len(u) > 2000 or re.search(r"[\s<>\"'`\\]", u) or _ILLEGAL.search(u):
        return ""
    return u


TICKER_RE = re.compile(r"\(([A-Z0-9]{2,10})\)")


LIST_AFTER = re.compile(r"\b(?:will delist|delisting of|will remove|removal of|will list|listing of|will suspend)\s+(.{1,160})",
                        re.I)
NOT_TICKERS = {"USDT", "USDC", "USD", "EUR", "BTC", "TRY", "FDUSD", "AND", "THE", "OF", "ON", "SPOT", "MARGIN",
               "FUTURES", "PERPETUAL", "PERP", "TRADING", "PAIRS", "PAIR", "BINANCE", "ALPHA", "NEW", "TOKENS", "TOKEN",
               "CONTRACTS", "CONTRACT", "LOANS", "SIMPLE", "EARN", "UPDATE", "USDⓈ", "M", "COIN"}


def tickers_in(title: str) -> list[str]:
    found = set(TICKER_RE.findall(title))
    m = LIST_AFTER.search(title)
    if m and not found:  # comma lists without parentheses, e.g. "Binance Will Delist ETC, ONT and XYZ on 2026-12-24"
        found |= {w for w in re.findall(r"(?<![\w-])([A-Z][A-Z0-9]{1,9})(?![\w-])", m.group(1).split(" on ")[0])
                  if w not in NOT_TICKERS}
    return sorted(found)[:15]


def money_str(v: float) -> str:
    if v >= 1e9:
        return f"{v / 1e9:.2f} млрд".replace(".", ",")
    if v >= 1e6:
        return f"{v / 1e6:.1f} млн".replace(".", ",")
    return f"{v:,.0f}".replace(",", " ")


def money_en(v: float) -> str:
    if v >= 1e9:
        return f"{v / 1e9:.2f}B"
    if v >= 1e6:
        return f"{v / 1e6:.1f}M"
    return f"{v:,.0f}"


def money_all(v: float) -> dict[str, str]:
    return {"ru": money_str(v), "pl": money_str(v).replace("млрд", "mld").replace("млн", "mln"), "en": money_en(v)}


def item(source: str, ts: datetime, market: str, kind: str, label: dict, title: str, url: str,
         tickers=None, extra: dict | None = None, desc: str = "", date_only: bool = False,
         impact: str | None = None, key: str = "") -> dict:
    url = safe_url(url)
    it = {
        "id": hashlib.sha1(f"{source}|{url}|{title}{key}".encode()).hexdigest()[:16],
        "ts": iso(ts),
        "source": source,
        "market": market,  # crypto | us | reg | macro
        "kind": kind,      # listing delisting derivatives exchange warning hack halt filing insider regulator enforcement macro
        "label": {k: clean(v, 200) for k, v in (label or {}).items()},    # {ru, pl, en}
        "title": clean(title, 300),
        "extra": {k: clean(v, 600) for k, v in (extra or {}).items()},
        "desc": "" if clean(desc, 300) == clean(title, 300) else clean(desc, 300),
        "url": url,
        "tickers": sorted({clean(t, 20) for t in (tickers or []) if clean(t, 20)})[:15],
        "impact": impact or kind,  # key of the "what it may lead to" template (public/impact.js)
    }
    if date_only:
        it["date_only"] = True
    return it


# =========================================================================== exchanges
PROMO_RE = re.compile(
    r"\b(rewards?|competition|bonus|giveaway|airdrop campaign|festive|referral|voucher|leaderboard|merchant|"
    r"how to|campaign|season of|win up to|earn up to|share a|prize pool|vip program)\b", re.I)
YIELD_RE = re.compile(r"\bAP[RY]\b|\d+(?:\.\d+)?%\s*(?:apr|apy)", re.I)  # "up to 12% APY", not "Apr 10"
NEVER_PROMO = re.compile(r"delist|will remove|removal|suspen|cease trading", re.I)


def is_promo(title: str) -> bool:
    title = title[:500]
    if NEVER_PROMO.search(title):
        return False
    return bool(PROMO_RE.search(title) or re.search(r"\bAP[RY]\b", title) or YIELD_RE.search(title)
                and not re.search(r"\bapr\.? \d", title, re.I))


def classify_exchange(title: str) -> tuple[str, str]:
    """-> (kind, label key)"""
    t = title.lower()
    if re.search(r"delist|will remove|removal of|cease trading|suspend trading|discontinu", t):
        return "delisting", "delisting"
    if re.search(r"network upgrade|hard fork|mainnet|migration|token swap|redenomination", t):
        return "exchange", "network"
    if re.search(r"suspen|maintenance", t):
        return "exchange", "maintenance"
    if re.search(r"as collateral|collateral asset|loanable|borrowable", t):
        return "derivatives", "deriv_change"
    if re.search(r"new listing|listing of|will list|\blists\b|available for trading|is now available|will add|\badds\b|\blaunch", t):
        if re.search(r"perpetual|futures|options|margin|leverage", t):
            return "derivatives", "deriv_new"
        return "listing", "listing"
    if re.search(r"perpetual|futures|options|margin|leverage|collateral", t):
        return "derivatives", "deriv_change"
    return "exchange", "exchange"


def ex_item(source, ts, title, url, kind_key, desc=""):
    kind, key = kind_key
    label_key = key
    if key == "deposit":  # say which one it is instead of "suspended or resumed"
        if re.search(r"resum|reopen|re-open|now available|restor", title, re.I):
            label_key = "deposit_on"
        elif re.search(r"suspen|halt|pause|close|disabl|temporar", title, re.I):
            label_key = "deposit_off"
    return item(source, ts, "crypto", kind, tr(label_key), title, url, tickers_in(title), desc=desc, impact=key)


def src_binance():
    out = []
    for cat, forced in ((48, None), (161, ("delisting", "delisting"))):
        d = fetch_json("https://www.binance.com/bapi/composite/v1/public/cms/article/list/query"
                       f"?type=1&pageNo=1&pageSize=20&catalogId={cat}")
        for c in d["data"]["catalogs"]:
            for a in c["articles"]:
                out.append(ex_item("binance", from_ms(a["releaseDate"]), a["title"],
                                   f"https://www.binance.com/en/support/announcement/detail/{a['code']}",
                                   forced or classify_exchange(a["title"])))
    return out


TG_MSG = re.compile(r'<div class="tgme_widget_message_wrap.*?(?=<div class="tgme_widget_message_wrap|\Z)', re.S)
TG_TEXT = re.compile(r'<div class="tgme_widget_message_text[^"]*"[^>]*>(.*?)</div>', re.S)
TG_DATE = re.compile(r'<a class="tgme_widget_message_date" href="(https://t\.me/[A-Za-z0-9_]+/\d+)">'
                     r'<time datetime="([^"]+)"')
TG_KEEP = {"listing", "delisting", "deriv_new", "deriv_change", "network", "maintenance", "deposit", "warning"}


def _title_key(t: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", t.lower())[:40]


def tg_exchange(source: str, channel: str) -> list[dict]:
    """Fallback when an exchange API refuses the runner's IP: the exchange's own verified Telegram channel
    (t.me/s web preview). Only clear listing/delisting/derivatives/network/deposit posts; ads are dropped."""
    page = fetch_text(f"https://t.me/s/{channel}")
    known = {_title_key(i.get("title", "")) for i in (PREV.get("feed.json") or {}).get("items", [])
             if isinstance(i, dict) and i.get("source") == source}
    out = []
    for block in TG_MSG.findall(page):
        m_text, m_date = TG_TEXT.search(block), TG_DATE.search(block)
        if not m_text or not m_date:
            continue
        text = html.unescape(re.sub(r"<[^>]+>", "", re.sub(r"<br\s*/?>", "\n", m_text.group(1))))
        title = next((ln.strip() for ln in text.split("\n") if len(ln.strip()) > 15), "")
        title = re.sub(r"^[^\w$(]+", "", title)[:220]
        ts = parse_date(m_date.group(2))
        if not title or not ts or is_promo(title) or _title_key(title) in known:
            continue
        kk = classify_exchange(title)
        if kk[1] == "exchange" and re.search(r"deposit|withdraw", title, re.I):
            kk = ("exchange", "deposit")
        if re.search(r"perpetual|futures", title, re.I) and re.search(r"\blist|\blaunch", title, re.I):
            kk = ("derivatives", "deriv_new")
        elif kk[1] == "listing" and not re.search(r"\blist", title, re.I):
            continue  # "we've launched a pool..." is an ad, not a listing
        if kk[1] in TG_KEEP:
            out.append(ex_item(source, ts, title, m_date.group(1), kk))
    return out


def with_tg_fallback(api, source: str, channel: str):
    def run():
        try:
            return api()
        except Exception as e:  # noqa: BLE001 - any API failure (HTTP, parse, schema) tries the channel
            try:
                return tg_exchange(source, channel)
            except Exception:  # noqa: BLE001 - report the original API error, not the fallback's
                raise e from None
    return run


def src_bybit():
    d = fetch_json("https://api.bybit.com/v5/announcements/index?locale=en-US&limit=30")
    out = []
    for a in d["result"]["list"]:
        if is_promo(a["title"]):
            continue
        key = (a.get("type") or {}).get("key", "")
        guess = classify_exchange(a["title"])
        kk = {"new_crypto": ("listing", "listing"), "delistings": ("delisting", "delisting")}.get(key) or guess
        if kk[0] == "listing" and guess[0] == "derivatives":
            kk = guess
        out.append(ex_item("bybit", from_ms(a.get("publishTime") or a["dateTimestamp"]), a["title"], a.get("url"),
                           kk, a.get("description", "")))
    return out


OKX_TYPES = {
    "announcements-new-listings": ("listing", "listing"),
    "announcements-delistings": ("delisting", "delisting"),
    "announcements-deposit-withdrawal-suspension-resumption": ("exchange", "deposit"),
    "announcements-trading-updates": None,  # classified by title
}


def src_okx():
    out = []
    for ann_type, forced in OKX_TYPES.items():
        d = fetch_json(f"https://www.okx.com/api/v5/support/announcements?annType={ann_type}&page=1")
        for block in d.get("data", []):
            for a in block.get("details", []):
                if is_promo(a["title"]):
                    continue
                guess = classify_exchange(a["title"])
                # category wins unless the title says something more specific (e.g. a migration filed under delistings)
                use_category = forced is not None and (forced[1] == "listing" or guess[1] == "exchange")
                out.append(ex_item("okx", from_ms(a["pTime"]), a["title"], a.get("url"), forced if use_category else guess))
    return out


def src_kraken():
    out = []
    for title, link, dt, desc in rss_items(fetch_xml("https://blog.kraken.com/feed")):
        if dt and not is_promo(title):
            out.append(ex_item("kraken", dt, title, link, classify_exchange(title), desc))
    return out


def classify_upbit(title: str) -> tuple[str, str]:
    if "거래지원 종료" in title:
        return "delisting", "delisting"
    if "유의" in title and "해제" in title:
        return "exchange", "warning_off"
    if "유의" in title:
        return "warning", "warning"
    if re.search(r"신규 거래지원|마켓 추가|디지털 자산 추가|거래지원 안내", title):
        return "listing", "listing"
    if "입출금" in title or "네트워크" in title or "업그레이드" in title:
        return "exchange", "network"
    return "exchange", "exchange"


def src_upbit():
    d = fetch_json("https://api-manager.upbit.com/api/v1/announcements?os=web&page=1&per_page=30&category=trade")
    out = []
    for a in d["data"]["notices"]:
        dt = parse_date(a.get("listed_at") or a.get("first_listed_at"))
        if dt:
            out.append(ex_item("upbit", dt, a["title"], f"https://upbit.com/service_center/notice?id={int(a['id'])}",
                               classify_upbit(a["title"])))
    return out


def src_coinbase_pairs():
    """Diff the official product list against the previous snapshot (kept in data/coinbase_products.json)."""
    products = fetch_json("https://api.exchange.coinbase.com/products")
    snap = {p["id"]: {"status": p.get("status"), "disabled": bool(p.get("trading_disabled"))} for p in products}
    prev = PREV.get("coinbase_products.json") or {}
    out = []
    if prev:  # first run only stores the snapshot
        for pid, s in snap.items():
            p = prev.get(pid)
            url = f"https://exchange.coinbase.com/trade/{pid}"
            base = pid.split("-")[0]
            day = iso(NOW)[:10]
            if s["status"] == "online" and (p is None or p.get("status") not in ("online", "delisted")):
                out.append(item("coinbase_pairs", NOW, "crypto", "listing", tr("cb_new_pair", pair=pid), pid, url,
                                [base], tr("cb_note"), key=f"|listing|{day}"))
            elif p and s["status"] == "delisted" and p.get("status") != "delisted":
                out.append(item("coinbase_pairs", NOW, "crypto", "delisting", tr("cb_delisted", pair=pid), pid, url,
                                [base], tr("cb_note"), key=f"|delisting|{day}"))
            elif p and s["disabled"] and not p.get("disabled"):
                out.append(item("coinbase_pairs", NOW, "crypto", "exchange", tr("cb_disabled", pair=pid), pid, url,
                                [base], tr("cb_note"), impact="cb_disabled", key=f"|disabled|{day}"))
    return out, snap


HACK_HOSTS = re.compile(r"(^|\.)(x\.com|twitter\.com|medium\.com|mirror\.xyz|github\.com|rekt\.news|defillama\.com|"
                        r"etherscan\.io|bscscan\.com|arbiscan\.io|polygonscan\.com|solscan\.io|substack\.com|"
                        r"peckshield\.com|certik\.com|slowmist\.com|cyvers\.ai|t\.me)$", re.I)


def src_hacks():
    d = fetch_json("https://api.llama.fi/hacks")
    out = []
    for h in d:
        dt = datetime.fromtimestamp(int(h["date"]), tz=timezone.utc)
        if dt < NOW - timedelta(days=KEEP_DAYS):
            continue
        amt = h.get("amount") or 0
        chain = ", ".join(h.get("chain") or [])
        url = h.get("source") or ""
        # third-party link from a crowd-edited record: only well-known report hosts, else the DefiLlama page
        host = urllib.parse.urlsplit(url).hostname or ""
        if not url.startswith("https://") or not HACK_HOSTS.search(host):
            url = "https://defillama.com/hacks"
        label = tr("hack_amt", amount=money_all(amt)) if amt else tr("hack")
        out.append(item("defillama", dt, "crypto", "hack", label, h["name"] + (f" ({chain})" if chain else ""),
                        url, [], desc=h.get("description", ""), date_only=True))
        out[-1]["amount"] = amt
    return out


# =========================================================================== RSS sources
def rss_items(root: ET.Element):
    """Yield (title, link, date, description) for RSS 2.0, RSS 1.0 (RDF) and Atom."""
    atom, dc = "{http://www.w3.org/2005/Atom}", "{http://purl.org/dc/elements/1.1/}"
    for it in root.iter("item"):
        yield (it.findtext("title") or "", it.findtext("link") or it.findtext("guid") or "",
               parse_date(it.findtext("pubDate") or it.findtext(dc + "date")),
               it.findtext("description") or "")
    r1 = "{http://purl.org/rss/1.0/}"  # RSS 1.0: some central banks (Bank of Canada, BIS) still publish RDF feeds
    for it in root.iter(r1 + "item"):
        yield (it.findtext(r1 + "title") or "", it.findtext(r1 + "link") or "",
               parse_date(it.findtext(dc + "date")), it.findtext(r1 + "description") or "")
    for e in root.iter(atom + "entry"):
        link = ""
        for ln in e.findall(atom + "link"):
            link = ln.get("href") or link
            if ln.get("rel") in (None, "alternate"):
                break
        yield (e.findtext(atom + "title") or "", link,
               parse_date(e.findtext(atom + "updated") or e.findtext(atom + "published")),
               e.findtext(atom + "summary") or "")


def rss_source(source, urls, market, kind, key, limit=25):
    urls = [urls] if isinstance(urls, str) else urls

    def run():
        last = None
        for url in urls:  # first URL that works
            try:
                root = fetch_xml(url)
                break
            except Exception as e:  # noqa: BLE001
                last = e
        else:
            raise last
        out = []
        for title, link, dt, desc in list(rss_items(root))[:limit]:
            if dt and title.strip():
                out.append(item(source, dt, market, kind, tr(key), title, link, [], desc=desc))
        return out
    return run


def src_cftc():
    out = rss_source("cftc", "https://www.cftc.gov/RSS/RSSGP/rssgp.xml", "reg", "regulator", "cftc_press")()
    out += rss_source("cftc", "https://www.cftc.gov/RSS/RSSENF/rssenf.xml", "reg", "enforcement", "cftc_enf")()
    return out


def src_deribit():
    d = fetch_json("https://www.deribit.com/api/v2/public/get_announcements?count=30")
    out = []
    for a in d["result"]:
        title = re.sub(r"^[^\w(]+", "", a.get("title") or "").strip()  # drop leading emoji like "🚨 "
        if not title or is_promo(title):
            continue
        out.append(ex_item("deribit", from_ms(a["publication_timestamp"]), title,
                           "https://www.deribit.com/kb/announcements", classify_exchange(title)))
    return out


def src_sec_susp():
    """SEC trading suspensions: the SEC stops trading in a stock for up to 10 days (usually suspected fraud)."""
    root = fetch_xml("https://www.sec.gov/enforcement-litigation/trading-suspensions/rss", SEC_UA or GENERIC_UA)
    out = []
    for title, link, dt, _ in list(rss_items(root))[:25]:
        if dt and title.strip():
            out.append(item("sec_susp", dt, "us", "halt", tr("sec_susp"), title, link, tickers_in(title), impact="halt"))
    return out


DOJ_MARKET = (r"crypto|virtual currenc|digital asset|bitcoin|stablecoin|securities fraud|insider trading|"
              r"market manipulation|pump.and.dump|ponzi|investment fraud|money transmitting|exchange founder")
FINMA_KEEP = r"crypto|stablecoin|token|enforcement|proceedings|licen[cs]e|bank|insurance|ubs|warning"
# regulators and central banks outside the US/EU: keep only market-relevant press releases
CRYPTO_RX = r"crypto|virtual asset|digital asset|stablecoin|tokeni[sz]|bitcoin|\bcbdc\b"
HKMA_KEEP = r"^(?!statistics|.*tender results)(?=.*(" + CRYPTO_RX + r"|disciplinary|licen[cs]|base rate|e-hkd))"
FSA_JP_KEEP = CRYPTO_RX + r"|administrative action|business improvement order|insider trading|market manipulation|registration"
FSB_KEEP = r"^(?!.*(remarks|speech|meets in|regional consultative|methodological note))"
BIS_KEEP = r"^(?!.*(appointment|statement from|welcomes))"
SFC_KEEP = r"^(?!new speech|sfc shares latest data)"
BOC_KEEP = r"policy rate|monetary policy report|financial system review"
SNB_KEEP = r"monetary policy assessment|policy rate|sight deposits|financial stability report"
RBNZ_KEEP = r"\bocr\b|official cash rate|monetary policy|financial stability report|enforcement|charge against|registers"
SNB_DATE = re.compile(r"^\d{4}-\d\d-\d\d\s*-\s*")


def src_snb():
    """Swiss National Bank: every title starts with its own date ("2026-12-10 - Monetary policy ..."): drop it."""
    out = filtered_rss("snb", "https://www.snb.ch/public/en/rss/pressrel", "macro", "macro", "snb", SNB_KEEP, 20)()
    for i in out:
        i["title"] = SNB_DATE.sub("", i["title"])
    return out


# =========================================================================== more exchanges
def src_kucoin():
    out = []
    for ann_type, forced in (("new-listings", ("listing", "listing")), ("delistings", ("delisting", "delisting")),
                             ("maintenance-updates", None)):
        d = fetch_json(f"https://api.kucoin.com/api/v3/announcements?pageSize=20&annType={ann_type}&lang=en_US")
        for a in d["data"]["items"]:
            title = a["annTitle"]
            if is_promo(title):
                continue
            guess = classify_exchange(title)
            kk = guess if forced is None or (forced[0] == "listing" and guess[0] == "derivatives") else forced
            if forced is None and kk[1] == "exchange" and re.search(r"deposit|withdraw", title, re.I):
                kk = ("exchange", "deposit")
            out.append(ex_item("kucoin", from_ms(a["cTime"]), title, a.get("annUrl"), kk, a.get("annDesc", "")))
    return out


def src_bitget():
    out = []
    for ann_type in ("coin_listings", "symbol_delisting", "maintenance_system_updates"):
        d = fetch_json(f"https://api.bitget.com/api/v2/public/annoucements?language=en_US&annType={ann_type}")
        data = d.get("data") or []
        if isinstance(data, dict):  # since 2026-12: {"data": {"list": [...]}}
            data = data.get("list") or []
        for a in data:
            title = re.sub(r"^【[^】]*】\s*", "", a["annTitle"])
            if is_promo(title) or re.search(r"copy trad|[\u4e00-\u9fff]", title, re.I):  # copy trading; Chinese-only notices
                continue
            guess = classify_exchange(title)
            if ann_type == "coin_listings":
                kk = guess if guess[0] == "derivatives" else ("listing", "listing")
            elif ann_type == "symbol_delisting":
                kk = ("derivatives", "deriv_change") if re.search(r"margin|loan|futures|perpetual", title, re.I) \
                    else ("delisting", "delisting")
            else:
                kk = ("exchange", "deposit") if re.search(r"deposit|withdraw", title, re.I) else guess
            out.append(ex_item("bitget", from_ms(int(a.get("cTime") or a["createdTime"])), title, a.get("annUrl"), kk))
    return out


STATUS_SKIP = re.compile(r"developer platform|\bcdp\b|commerce|prime|custody|wallet as a service|international exchange|"
                         r"derivatives exchange|staking rewards", re.I)


def status_source(source, url):
    """Statuspage.io history feed: outages, degraded service, maintenance."""
    def run():
        out = []
        for title, link, dt, desc in list(rss_items(fetch_xml(url)))[:25]:
            if not dt or not title.strip() or STATUS_SKIP.search(title):
                continue
            state = re.search(r"<strong>([^<]+)</strong>", desc or "")
            note = {"ru": "Статус: " + clean(state.group(1), 40), "pl": "Status: " + clean(state.group(1), 40),
                    "en": "Status: " + clean(state.group(1), 40)} if state else {}
            out.append(item(source, dt, "crypto", "exchange", tr("status"), title, link, tickers_in(title), note, impact="status"))
        return out
    return run


def src_stables():
    """Large USD stablecoins trading 2%+ away from $1 (DefiLlama prices). One entry per coin per day."""
    d = fetch_json("https://stablecoins.llama.fi/stablecoins?includePrices=true")
    prev = {i["id"]: i for i in (PREV.get("feed.json") or {}).get("items", []) if i.get("source") == "stables"}
    out = []
    for a in d.get("peggedAssets", []):
        mcap = (a.get("circulating") or {}).get("peggedUSD") or 0
        price = a.get("price")
        if a.get("pegType") != "peggedUSD" or mcap < 100e6 or not isinstance(price, (int, float)) or price <= 0:
            continue
        dev = price - 1
        if abs(dev) < 0.02:
            continue
        sym = clean(a.get("symbol"), 20)
        ps = f"${price:.3f}"
        it = item("stables", NOW, "crypto", "warning", tr("depeg", price=ps), f"{sym} — {clean(a.get('name'), 60)}",
                  f"https://defillama.com/stablecoin/{urllib.parse.quote(str(a.get('gecko_id') or a.get('name', '')).lower())}",
                  [sym], tr("depeg_extra", price=ps, dev=f"{dev:+.1%}", mcap=money_all(mcap)), impact="depeg")
        it["mcap"] = mcap
        if it["id"] in prev:  # keep the time of first detection
            it["ts"] = prev[it["id"]]["ts"]
        out.append(it)
    return out


NYSE_REASONS = {"news pending": "T1", "news released": "T2", "news and resumption times": "T2",
                "additional information requested": "T12", "luld pause": "LUDP", "volatility trading pause": "LUDP",
                "regulatory concern": "H11", "sec trading suspension": "H10", "not in compliance": "H4",
                "filings not current": "H9", "ipo not yet trading": "IPO1", "corporate action": "M1"}


def parse_nyse_halts(d: dict) -> list[dict]:
    out = []
    for h in (d.get("results") or {}).get("tradeHalts", []):
        if (h.get("sourceExchange") or "").lower() == "nasdaq":  # already covered by Nasdaq Trader
            continue
        sym = clean(h.get("symbol"), 12)
        try:
            dt = ny_to_utc(datetime.strptime(f"{h['formatedHaltDate']} {h['formatedHaltTime']}", "%Y-%m-%d %H:%M:%S"))
        except (KeyError, TypeError, ValueError):
            continue
        reason_txt = clean(h.get("reason"), 80)
        code = next((c for k, c in NYSE_REASONS.items() if k in reason_txt.lower()), "")
        reason = pick(HALT_REASONS, code, reason_txt) if code else {lang: reason_txt for lang in LANGS}
        mkt = clean(h.get("sourceExchange"), 30)
        when = " ".join(x for x in (h.get("formatedResumptionDate"), h.get("formatedResumptionTime")) if x)
        extra = (tr("halt_extra_res", code=code or reason_txt, market=mkt, when=when) if when
                 else tr("halt_extra", code=code or reason_txt, market=mkt))
        out.append(item("nyse_halts", dt, "us", "halt", tr("halt", reason=reason),
                        f"{sym} — {clean(h.get('issuerName'), 120)}", "https://www.nyse.com/trade-halt-current",
                        [sym], extra, impact=f"halt:{code}" if code else "halt", key=f"|{iso(dt)}|{code}"))
    return out


def src_nyse_halts():
    return parse_nyse_halts(fetch_json("https://www.nyse.com/api/trade-halts/current?offset=0&max=100"))


def filtered_rss(source, url, market, kind, key, pattern, limit=40):
    rx = re.compile(pattern, re.I)
    base = rss_source(source, url, market, kind, key, limit)

    def run():
        out = [i for i in base() if rx.search(i["title"])]
        if key == "bea":  # macro data releases have their own "what it may lead to" text
            for i in out:
                i["impact"] = "bea"
        return out
    return run


PL_MONTHS = {"stycznia": 1, "lutego": 2, "marca": 3, "kwietnia": 4, "maja": 5, "czerwca": 6, "lipca": 7,
             "sierpnia": 8, "września": 9, "października": 10, "listopada": 11, "grudnia": 12}
def parse_halts(root: ET.Element):
    out = []
    for it in root.iter("item"):
        def f(tag):
            for el in it:
                if el.tag == tag or el.tag.endswith("}" + tag):
                    return (el.text or "").strip()
            return ""
        sym, name, code = f("IssueSymbol"), f("IssueName"), f("ReasonCode")
        try:
            dt = ny_to_utc(datetime.strptime(f("HaltDate") + " " + f("HaltTime"), "%m/%d/%Y %H:%M:%S"))
        except ValueError:
            dt = parse_date(it.findtext("pubDate"))
        if not dt or not sym:
            continue
        reason = pick(HALT_REASONS, code) if code in HALT_REASONS else tr("halt_code", code=code)
        when = (f("ResumptionDate") + " " + f("ResumptionTradeTime")).strip()
        extra = (tr("halt_extra_res", code=code, market=f("Market"), when=when) if f("ResumptionTradeTime")
                 else tr("halt_extra", code=code, market=f("Market")))
        out.append(item("nasdaq_halts", dt, "us", "halt", tr("halt", reason=reason), f"{sym} — {name}",
                        "https://www.nasdaqtrader.com/trader.aspx?id=TradeHalts", [sym], extra,
                        impact=f"halt:{code}" if code else "halt", key=f"|{iso(dt)}|{code}"))
    return out


def src_halts():
    return parse_halts(fetch_xml("https://www.nasdaqtrader.com/rss.aspx?feed=tradehalts"))


SEC_COMPANIES = {
    "AAPL": 320193, "MSFT": 789019, "NVDA": 1045810, "AMZN": 1018724, "GOOGL": 1652044,
    "META": 1326801, "TSLA": 1318605, "AVGO": 1730168, "JPM": 19617, "V": 1403161,
    "MA": 1141391, "UNH": 731766, "XOM": 34088, "JNJ": 200406, "WMT": 104169,
    "PG": 80424, "COST": 909832, "HD": 354950, "NFLX": 1065280, "AMD": 2488,
    "INTC": 50863, "ORCL": 1341439, "CRM": 1108524, "ADBE": 796343, "PLTR": 1321655,
    "COIN": 1679788, "MSTR": 1050446, "HOOD": 1783879, "BAC": 70858, "GS": 886982,
    "MS": 895421, "KO": 21344, "PEP": 77476, "DIS": 1744489, "BA": 12927,
    "PFE": 78003, "LLY": 59478, "MRK": 310158, "CVX": 93410, "MU": 723125,
}
FORM_ALIASES = {"SCHEDULE 13D": "SC 13D", "SCHEDULE 13G": "SC 13G", "SCHEDULE 13D/A": "SC 13D", "SCHEDULE 13G/A": "SC 13G"}
FORMS = {"8-K": "filing", "10-Q": "filing", "10-K": "filing", "4": "insider", "SC 13D": "filing",
         "SC 13G": "filing", "S-1": "filing", "DEF 14A": "filing"}
CRITICAL_8K = ["1.03", "4.02", "1.05", "3.01", "5.01", "4.01", "2.06", "1.02", "2.04", "2.05"]  # priority order


def main_8k(codes: list[str]) -> str | None:
    return next((c for c in CRITICAL_8K if c in codes), None) or next((c for c in codes if c != "9.01"), None)


def items_8k(codes: list[str]) -> tuple[dict, dict]:
    """-> (label, extra) for a list of 8-K item codes."""
    main = main_8k(codes)
    label = tr("f_8-K_item", item=pick(ITEMS_8K, main, "пункт " + main)) if main else tr("f_8-K")
    shown = [c for c in codes if c != "9.01"][:5]  # exhibits list adds nothing; long lists become a wall of text
    extra = {lang: "; ".join(f"{c} — {pick(ITEMS_8K, c, c)[lang]}" for c in shown) for lang in LANGS}
    return label, extra


def parse_form4(xml_bytes: bytes) -> dict | None:
    """Summarise a Form 4: open-market purchases (P) and sales (S) of non-derivative shares."""
    root = parse_xml(xml_bytes)
    owner = root.findtext(".//reportingOwner/reportingOwnerId/rptOwnerName") or ""
    rel = root.find(".//reportingOwner/reportingOwnerRelationship")
    role = ""
    if rel is not None:
        title = (rel.findtext("officerTitle") or "").strip()
        if title:
            role = title
        elif (rel.findtext("isDirector") or "").strip() in ("1", "true"):
            role = "Director"
        elif (rel.findtext("isTenPercentOwner") or "").strip() in ("1", "true"):
            role = "10% owner"
    tot = {"P": [0.0, 0.0], "S": [0.0, 0.0]}
    for tx in root.iter("nonDerivativeTransaction"):
        code = (tx.findtext("transactionCoding/transactionCode") or "").strip()
        try:
            sh = float(tx.findtext("transactionAmounts/transactionShares/value") or 0)
            px = float(tx.findtext("transactionAmounts/transactionPricePerShare/value") or 0)
        except ValueError:
            continue
        if code in tot:
            tot[code][0] += sh
            tot[code][1] += sh * px
    side = "S" if tot["S"][1] >= tot["P"][1] and tot["S"][0] else ("P" if tot["P"][0] else None)
    if not side:  # only awards, option exercises, tax withholding, gifts...
        return {"key": "f_4_other"}
    shares, value = tot[side]
    return {"key": "f_4_sell" if side == "S" else "f_4_buy", "who": owner.title(), "role": role,
            "action": "f_4_sold" if side == "S" else "f_4_bought", "shares": shares, "total": value,
            "price": value / shares if shares else 0}


def form4_item_texts(f4: dict) -> tuple[dict, dict]:
    if "shares" not in f4:
        return tr(f4["key"]), {}
    act = tr(f4["action"])
    extra = tr("f_4_detail", who=f4["who"], role=f" ({f4['role']})" if f4["role"] else "", action=act,
               shares=f"{f4['shares']:,.0f}".replace(",", " "), price=f"{f4['price']:,.2f}",
               total=money_all(f4["total"]))
    return tr(f4["key"]), extra


def src_sec():
    out, errors, ok = [], [], 0
    prev_items = {i["id"]: i for i in (PREV.get("feed.json") or {}).get("items", []) if i.get("source") == "sec_edgar"}
    f4_budget = 60
    deadline = time.monotonic() + 240  # keep the whole run well under the CI timeout
    for ticker, cik in SEC_COMPANIES.items():
        if time.monotonic() > deadline:
            errors.append(f"{ticker}: skipped (time budget)")
            continue
        try:
            d = fetch_json(f"https://data.sec.gov/submissions/CIK{cik:010d}.json", SEC_UA or GENERIC_UA)
        except Exception as e:  # noqa: BLE001 - one company must not stop the rest
            errors.append(f"{ticker}: {e}")
            time.sleep(0.3)
            continue
        time.sleep(0.15)  # SEC fair access: <= 10 requests/second
        if d.get("tickers") and ticker not in d["tickers"]:  # some issuers (e.g. XOM) have an empty list
            errors.append(f"{ticker}: CIK {cik} -> {d.get('tickers')} ({d.get('name')})")
            continue
        ok += 1
        r = d["filings"]["recent"]
        name = d.get("name", ticker)
        for i in range(min(len(r["form"]), 100)):
            form = FORM_ALIASES.get(r["form"][i], r["form"][i])
            if form not in FORMS:
                continue
            dt = parse_date(r["acceptanceDateTime"][i]) or parse_date(r["filingDate"][i])
            if not dt or dt < NOW - timedelta(days=KEEP_DAYS):
                continue
            acc = r["accessionNumber"][i].replace("-", "")
            doc = r["primaryDocument"][i]
            url = f"https://www.sec.gov/Archives/edgar/data/{cik}/{acc}/{doc}"
            title = f"{ticker} — {name}"
            label, extra, impact = tr("f_" + form), {}, "form:" + form
            if form == "8-K" and r.get("items") and r["items"][i]:
                codes = [c.strip() for c in r["items"][i].split(",") if c.strip()]
                label, extra = items_8k(codes)
                impact = "8k:" + (main_8k(codes) or "")
            it = item("sec_edgar", dt, "us", FORMS[form], label, title, url, [ticker], extra, impact=impact)
            if form == "8-K" and r.get("items") and r["items"][i]:
                it["codes"] = codes
            if form == "4":
                old = prev_items.get(it["id"])
                if old and old.get("f4"):
                    it.update(label=old["label"], extra=old["extra"], f4=True, impact=old.get("impact", "insider"))
                elif SEC_UA and f4_budget > 0:
                    f4_budget -= 1
                    try:
                        raw_doc = doc.split("/")[-1]  # xslF345X05/form4.xml -> form4.xml (raw XML)
                        f4 = parse_form4(fetch(f"https://www.sec.gov/Archives/edgar/data/{cik}/{acc}/{raw_doc}", SEC_UA))
                        it["label"], it["extra"] = form4_item_texts(f4)
                        it["impact"] = f4["key"]
                        it["f4"] = True
                        time.sleep(0.15)
                    except Exception:  # noqa: BLE001 - keep the plain item
                        it["extra"] = tr("f_4_note")
                else:
                    it["extra"] = tr("f_4_note")
            out.append(it)
    if ok == 0:
        raise RuntimeError("SEC не ответил ни по одной компании: " + "; ".join(errors[:3]))
    return out, errors


EFTS_TICKER = re.compile(r"\(([A-Z][A-Z0-9.\-]{0,6})\)\s+\(CIK")


def parse_efts(d: dict, ceo: bool = False) -> list[dict]:
    """8-K hits -> items. Default: only critical items. ceo=True: hits of the CEO-departure phrase search."""
    own = {f"{c:010d}" for c in SEC_COMPANIES.values()}
    out, seen = [], set()
    for h in d.get("hits", {}).get("hits", []):
        if h["_id"].split(":")[0] in seen:
            continue
        seen.add(h["_id"].split(":")[0])
        s = h["_source"]
        codes = s.get("items") or []
        if ceo and "5.02" not in codes:  # the phrase may come from a bio in an exhibit, not from a departure
            continue
        if not ceo and not any(c in CRITICAL_8K for c in codes):
            continue
        cik = (s.get("ciks") or [""])[0]
        if cik in own:
            continue
        adsh, _, fname = h["_id"].partition(":")
        disp = (s.get("display_names") or [""])[0]
        m = EFTS_TICKER.search(disp)
        ticker = m.group(1) if m else ""
        name = re.sub(r"\s*\(.*$", "", disp).strip()
        dt = parse_date(s.get("file_date"))
        if not dt:
            continue
        label, extra = items_8k(codes)
        impact = "8k:" + (main_8k(codes) or "")
        if ceo:
            label, impact = tr("f_8-K_ceo"), "8k:ceo"
        url = f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{adsh.replace('-', '')}/{fname}"
        out.append(item("sec_market", dt, "us", "filing", label, f"{ticker} — {name}" if ticker else name, url,
                        [ticker] if ticker else [], extra, date_only=True, impact=impact, key="|" + adsh))
        out[-1]["codes"] = codes
        out[-1]["acc"] = adsh.replace("-", "")
    return out


# Exact phrases only: a broad "CEO AND resign" search also matches board changes that merely mention the CEO.
CEO_VERBS = ["resigned as", "resign as", "resignation as", "step down as", "stepping down as", "will retire as",
             "retirement as", "terminated as", "termination as", "departure as", "removed as"]
CEO_QUERY = " OR ".join(f'"{v} {r}"' for v in CEO_VERBS
                        for r in ("chief executive officer", "president and chief executive officer"))
CEO_ACC: set[str] = set()  # accession numbers (no dashes) of 8-Ks announcing a CEO departure


def ceo_exits() -> list[dict]:
    """8-Ks of the last KEEP_DAYS whose text says the CEO resigns / steps down / retires / is terminated."""
    start = (NOW - timedelta(days=KEEP_DAYS)).strftime("%Y-%m-%d")
    end = NOW.strftime("%Y-%m-%d")
    out, frm = [], 0
    for _ in range(5):
        q = urllib.parse.urlencode({"q": CEO_QUERY, "forms": "8-K", "startdt": start, "enddt": end, "from": frm})
        d = fetch_json("https://efts.sec.gov/LATEST/search-index?" + q, SEC_UA or GENERIC_UA)
        hits = d.get("hits", {}).get("hits", [])
        found = parse_efts(d, ceo=True)
        CEO_ACC.update(i["acc"] for i in found)
        out += found
        frm += len(hits)
        if not hits or frm >= d["hits"]["total"]["value"]:
            break
        time.sleep(0.2)
    return out


def src_sec_market():
    start = (NOW - timedelta(days=4)).strftime("%Y-%m-%d")
    end = NOW.strftime("%Y-%m-%d")
    out, frm = [], 0
    for _ in range(12):
        d = fetch_json(f"https://efts.sec.gov/LATEST/search-index?forms=8-K&startdt={start}&enddt={end}&from={frm}",
                       SEC_UA or GENERIC_UA)
        hits = d.get("hits", {}).get("hits", [])
        out += parse_efts(d)
        frm += len(hits)
        if not hits or frm >= d["hits"]["total"]["value"]:
            break
        time.sleep(0.2)
    try:
        ceo = ceo_exits()
    except Exception:  # noqa: BLE001 - the critical-items part still counts; keep earlier CEO flags
        ceo = []
        CEO_ACC.update(i["url"].split("/")[-2] for i in (PREV.get("feed.json") or {}).get("items", [])
                       if i.get("impact") == "8k:ceo" and i.get("url"))
    ceo_acc = {i["acc"] for i in ceo}
    return ceo + [i for i in out if i.get("acc") not in ceo_acc]  # older days are carried over by run()


# =========================================================================== calendar (Fed, ECB)
MONTHS_EN = {m: i for i, m in enumerate(["January", "February", "March", "April", "May", "June", "July", "August",
                                          "September", "October", "November", "December"], 1)}


def parse_fomc(page: str) -> list[dict]:
    page = page[:2_000_000]
    out = []
    years = [(m.start(), int(m.group(1))) for m in re.finditer(r"(\d{4}) FOMC Meetings", page)]
    for idx, (pos, year) in enumerate(years):
        nxt = min([p for p, _ in years if p > pos] + [len(page)])
        block = page[pos:nxt]
        for mon, days in re.findall(r'fomc-meeting__month[^>]*><strong>([^<]+)</strong></div>\s*'
                                    r'<div class="fomc-meeting__date[^>]*>([^<]+)<', block):
            if "notation" in days.lower() or "unscheduled" in days.lower():
                continue
            sep = "*" in days
            m2 = re.match(r"\s*(\d{1,2})(?:-(\d{1,2}))?", days)
            if not m2:
                continue
            mons = mon.split("/")
            last_mon = mons[-1].strip()
            last_mon = next((k for k in MONTHS_EN if k.startswith(last_mon[:3])), None)
            if not last_mon:
                continue
            day = int(m2.group(2) or m2.group(1))
            try:
                d = date(year, MONTHS_EN[last_mon], day)
            except ValueError:
                continue
            out.append({"date": d.isoformat(), "bank": "fed", "label": tr("fomc_sep" if sep else "fomc"),
                        "url": "https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm"})
    return out


def parse_ecb(page: str) -> list[dict]:
    page = page[:2_000_000]
    out = []
    for d, txt in re.findall(r"<dt>\s*(\d{2}/\d{2}/\d{4})\s*</dt>\s*<dd>([^<]{0,3000}(?:<(?!/dd>)[^<]{0,3000}){0,40})</dd>", page):
        t = clean(txt).lower()
        if "monetary policy meeting" in t and ("day 2" in t or "press conference" in t):
            dd, mm, yy = d.split("/")
            out.append({"date": f"{yy}-{mm}-{dd}", "bank": "ecb", "label": tr("ecb_mp"),
                        "url": "https://www.ecb.europa.eu/press/calendars/mgcgc/html/index.en.html"})
    return out


def src_calendar():
    cal = parse_fomc(fetch_text("https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm"))
    cal += parse_ecb(fetch_text("https://www.ecb.europa.eu/press/calendars/mgcgc/html/index.en.html"))
    today = (NOW - timedelta(days=1)).date().isoformat()
    cal = sorted({(c["date"], c["bank"]): c for c in cal if c["date"] >= today}.values(), key=lambda c: c["date"])
    if not cal:
        raise RuntimeError("calendar pages parsed to nothing")
    return cal[:16]


# =========================================================================== market data
COINBASE_PAIRS = ["BTC", "ETH", "SOL", "XRP", "DOGE", "ADA", "LINK", "AVAX", "LTC", "DOT", "SUI", "PEPE"]
HIST_HOURS = 6


def robust_z(last: float, base: list[float]) -> tuple[float | None, float]:
    med = statistics.median(base)
    mad = statistics.median([abs(v - med) for v in base]) or 1e-12
    return (round(last / med, 2) if med else None), round(0.6745 * (last - med) / mad, 1)


def robust_spike(volumes: list[float]) -> dict | None:
    """volumes: completed hours, newest first. Last hour vs previous 7 days (168 h) + short history."""
    if len(volumes) < 50:
        return None
    ratio, z = robust_z(volumes[0], volumes[1:169])
    hist = []
    for k in range(HIST_HOURS - 1, -1, -1):  # oldest -> newest
        if len(volumes) > k + 50:
            hist.append(robust_z(volumes[k], volumes[k + 1:k + 169])[1])
    streak = 0
    for v in reversed(hist):
        if v >= 3:
            streak += 1
        else:
            break
    return {"ratio": ratio, "z": z, "hist": hist, "streak": streak}


def src_spikes():
    rows = []
    deadline = time.monotonic() + 90  # a hanging Coinbase must not push the whole run past the CI timeout
    for sym in COINBASE_PAIRS:
        if time.monotonic() > deadline:
            break
        try:
            c = fetch_json(f"https://api.exchange.coinbase.com/products/{sym}-USD/candles?granularity=3600")
        except Exception:  # noqa: BLE001
            continue
        c.sort(key=lambda x: -x[0])
        done = c[1:]  # c[0] is the hour still in progress
        sp = robust_spike([float(x[5]) for x in done])
        if not sp:
            continue
        close, open24 = float(done[0][4]), float(done[min(23, len(done) - 1)][3])
        rows.append({"symbol": sym, "hour": iso(datetime.fromtimestamp(done[0][0], tz=timezone.utc)), **sp,
                     "close": close, "chg24": round((close / open24 - 1) * 100, 2) if open24 else None,
                     "url": f"https://exchange.coinbase.com/trade/{sym}-USD"})
        time.sleep(0.2)
    if not rows:
        raise RuntimeError("Coinbase не вернул свечи")
    rows.sort(key=lambda r: -(r["z"] or 0))
    return rows


def src_coingecko():
    d = fetch_json("https://api.coingecko.com/api/v3/coins/markets?vs_currency=usd&order=market_cap_desc"
                   "&per_page=25&page=1&price_change_percentage=24h")
    return [{"symbol": c["symbol"].upper(), "name": c["name"], "price": c["current_price"],
             "chg24": c.get("price_change_percentage_24h"), "vol24": c.get("total_volume"),
             "mcap": c.get("market_cap"), "url": f"https://www.coingecko.com/en/coins/{c['id']}"}
            for c in d]


# =========================================================================== registry
FEED_SOURCES = [
    ("binance", "https://www.binance.com/en/support/announcement", src_binance),
    ("bybit", "https://announcements.bybit.com/", with_tg_fallback(src_bybit, "bybit", "Bybit_Announcements")),
    ("okx", "https://www.okx.com/help/category/announcements", with_tg_fallback(src_okx, "okx", "OKXAnnouncements")),
    ("kraken", "https://blog.kraken.com/", src_kraken),
    ("upbit", "https://upbit.com/service_center/notice", src_upbit),
    ("coinbase_pairs", "https://exchange.coinbase.com/", src_coinbase_pairs),
    ("defillama", "https://defillama.com/hacks", src_hacks),
    ("sec_edgar", "https://www.sec.gov/edgar/search/", src_sec),
    ("sec_market", "https://efts.sec.gov/LATEST/search-index?forms=8-K", src_sec_market),
    ("nasdaq_halts", "https://www.nasdaqtrader.com/trader.aspx?id=TradeHalts", src_halts),
    ("sec_press", "https://www.sec.gov/newsroom/press-releases",
     rss_source("sec_press", "https://www.sec.gov/news/pressreleases.rss", "reg", "regulator", "sec_press")),
    ("cftc", "https://www.cftc.gov/PressRoom/PressReleases", src_cftc),
    ("fca", "https://www.fca.org.uk/news",
     rss_source("fca", "https://www.fca.org.uk/news/rss.xml", "reg", "regulator", "fca")),
    ("esma", "https://www.esma.europa.eu/press-news/esma-news",
     rss_source("esma", "https://www.esma.europa.eu/rss.xml", "reg", "regulator", "esma")),
    ("kucoin", "https://www.kucoin.com/announcement", src_kucoin),
    ("bitget", "https://www.bitget.com/support/categories/11865590960081", src_bitget),
    ("nyse_halts", "https://www.nyse.com/trade-halt-current", src_nyse_halts),
    ("cb_status", "https://status.coinbase.com/", status_source("cb_status", "https://status.coinbase.com/history.rss")),
    ("kraken_status", "https://status.kraken.com/", status_source("kraken_status", "https://status.kraken.com/history.rss")),
    ("stables", "https://defillama.com/stablecoins", src_stables),
    ("fed_enf", "https://www.federalreserve.gov/supervisionreg/enforcementactions.htm",
     rss_source("fed_enf", "https://www.federalreserve.gov/feeds/press_enforcement.xml", "reg", "enforcement", "fed_enf", 15)),
    ("eba", "https://www.eba.europa.eu/publications-and-media/press-releases",
     filtered_rss("eba", "https://www.eba.europa.eu/rss.xml", "reg", "regulator", "eba", r"^(?!eba e-mail alert)")),
    ("boe", "https://www.bankofengland.co.uk/news",
     filtered_rss("boe", "https://www.bankofengland.co.uk/rss/news", "macro", "macro", "boe",
                  r"bank rate|monetary policy|interest rate|financial stability|\bmpc\b|inflation")),
    ("boj", "https://www.boj.or.jp/en/mopo/index.htm",
     filtered_rss("boj", "https://www.boj.or.jp/en/rss/whatsnew.xml", "macro", "macro", "boj",
                  r"monetary policy|policy rate|statement on|outlook for economic|summary of opinions|minutes")),
    ("bea", "https://www.bea.gov/news/schedule",
     filtered_rss("bea", "https://apps.bea.gov/rss/rss.xml", "macro", "macro", "bea",
                  r"^(gdp|gross domestic product)|personal income and outlays|international trade in goods|corporate profits")),
    ("fed", "https://www.federalreserve.gov/newsevents/pressreleases.htm",
     filtered_rss("fed", ["https://www.federalreserve.gov/feeds/press_all.xml",
                          "https://www.federalreserve.gov/feeds/press_monetary.xml"], "macro", "macro", "fed",
                  r"^(?!.*enforcement action)")),
    ("ecb", "https://www.ecb.europa.eu/press/pr/html/index.en.html",
     rss_source("ecb", "https://www.ecb.europa.eu/rss/press.html", "macro", "macro", "ecb")),
    ("deribit", "https://www.deribit.com/kb/announcements", src_deribit),
    ("sec_susp", "https://www.sec.gov/enforcement-litigation/trading-suspensions", src_sec_susp),
    ("finma", "https://www.finma.ch/en/news/",
     filtered_rss("finma", "https://www.finma.ch/en/rss/news/", "reg", "regulator", "finma", FINMA_KEEP)),
    ("doj", "https://www.justice.gov/news",
     filtered_rss("doj", "https://www.justice.gov/news/rss?type=press_release&m=1", "reg", "enforcement", "doj", DOJ_MARKET)),
    # Asia-Pacific, Canada and international standard setters
    ("sfc_hk", "https://www.sfc.hk/en/News-and-announcements",
     filtered_rss("sfc_hk", "https://www.sfc.hk/en/RSS-Feeds/Press-releases", "reg", "regulator", "sfc_hk", SFC_KEEP)),
    ("hkma", "https://www.hkma.gov.hk/eng/news-and-media/press-releases/",
     filtered_rss("hkma", "https://www.hkma.gov.hk/eng/other-information/rss/rss_press-release.xml", "reg", "regulator", "hkma",
                  HKMA_KEEP, 60)),
    ("fsa_jp", "https://www.fsa.go.jp/en/",
     filtered_rss("fsa_jp", "https://www.fsa.go.jp/fsaEnNewsList_rss2.xml", "reg", "regulator", "fsa_jp", FSA_JP_KEEP)),
    ("boc", "https://www.bankofcanada.ca/press/press-releases/",
     filtered_rss("boc", "https://www.bankofcanada.ca/content_type/press-releases/feed/", "macro", "macro", "boc", BOC_KEEP)),
    ("snb", "https://www.snb.ch/en/publications/communication/press-releases", src_snb),
    ("rbnz", "https://www.rbnz.govt.nz/news-and-events/news",
     filtered_rss("rbnz", "https://www.rbnz.govt.nz/feeds/news", "macro", "macro", "rbnz", RBNZ_KEEP)),
    ("fsb", "https://www.fsb.org/press/",
     filtered_rss("fsb", "https://www.fsb.org/feed/", "reg", "regulator", "fsb", FSB_KEEP)),
    ("bis", "https://www.bis.org/media-releases/",
     filtered_rss("bis", "https://www.bis.org/doclist/all_pressrels.rss", "reg", "regulator", "bis", BIS_KEEP)),
]
MARKET_SOURCES = [
    ("coinbase", "https://exchange.coinbase.com/", src_spikes),
    ("coingecko", "https://www.coingecko.com/", src_coingecko),
    ("calendar", "https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm", src_calendar),
]
MARKET_KEYS = {"coinbase": "spikes", "coingecko": "coins", "calendar": "calendar"}


# =========================================================================== importance
# Rule-based importance 0-100 and the typical price reaction for this TYPE of event (not a forecast).
# The site's "Главное" tab shows score >= 90 (public/app.js MAIN_SCORE). dir: "up" | "down" | "move" | None.
MAJOR_COINS = {"BTC", "ETH", "SOL", "XRP", "BNB", "DOGE", "ADA", "TRX", "AVAX", "LINK", "TON", "DOT", "LTC", "BCH",
               "SHIB", "SUI", "XLM", "HBAR", "UNI", "NEAR", "APT", "PEPE", "AAVE", "ETC", "USDT", "USDC"}
BIG_FIRMS = re.compile(r"\b(binance|coinbase|kraken|tether|circle|okx|bybit|robinhood|blackrock|bitpanda|zonda|revolut|"
                       r"apple|microsoft|nvidia|amazon|alphabet|google|meta|tesla|jpmorgan|goldman|morgan stanley|"
                       r"bank of america|visa|mastercard|microstrategy|strategy inc)\b", re.I)
EU_PLATFORMS = re.compile(r"bitpanda|zonda|revolut|kraken|coinbase|binance|bybit|okx", re.I)
TOP_EXCHANGES = {"binance", "coinbase_pairs", "upbit"}
MEGA_CAPS = {"AAPL", "MSFT", "NVDA", "AMZN", "GOOGL", "META", "TSLA", "AVGO", "ORCL", "JPM", "LLY", "V", "MA",
             "WMT", "NFLX", "COST"}
NOT_SPOT = re.compile(r"perpetual|futures|margin|loan|\balpha\b|postpone|relist|trading pairs?\b|copy trad|\bbots?\b",
                      re.I)
CODES_RE = re.compile(r"(\d\.\d\d) —")


def _codes(i: dict) -> list[str]:
    return i.get("codes") or CODES_RE.findall((i.get("extra") or {}).get("en", ""))


def score_item(i: dict, majors: set[str]) -> tuple[int, str | None]:
    k = i.get("impact") or i["kind"]
    src, t = i["source"], (i.get("title") or "").lower()
    raw = i.get("title") or ""
    tick = set(i.get("tickers") or [])
    big = bool(tick & set(SEC_COMPANIES))
    mega = bool(tick & MEGA_CAPS)
    coin = bool(tick & majors)
    codes = _codes(i)

    # ---- US companies (8-K and other filings)
    if k == "8k:ceo":
        return (95 if big else 75), "down"
    if k == "8k:3.01" and ("2.01" in codes or "5.01" in codes):
        return 60, None  # delisting because the company is being acquired: holders get the buyout price
    rules = {  # key: (score for one of the 40 large companies, score otherwise, direction)
        "8k:1.03": (100, 90, "down"), "8k:4.02": (95, 80, "down"), "8k:1.05": (90, 70, "down"),
        "8k:3.01": (90, 65, "down"), "8k:5.01": (90, 75, "move"), "8k:2.04": (85, 70, "down"),
        "8k:2.06": (75, 55, "down"), "8k:2.05": (70, 50, "down"), "8k:5.02": (75, 40, None),
        "8k:2.02": (85, 50, "move"), "8k:1.02": (65, 50, "down"), "8k:3.02": (60, 50, "down"),
        "8k:2.01": (70, 55, "move"), "8k:2.03": (55, 45, None), "8k:4.01": (60, 50, None),
        "form:10-K": (60, 40, "move"), "form:10-Q": (60, 40, "move"), "form:S-1": (55, 50, "down"),
        "form:SC 13D": (65, 55, "up"),
    }
    if k == "8k:2.02" and mega:  # results of the largest companies move the whole index
        return 90, "move"
    if k in rules:
        hi, lo, d = rules[k]
        return (hi if big else lo), d
    if k == "f_4_buy":
        return (80 if big else 55), "up"
    if k == "f_4_sell":
        return (55 if big else 45), None

    # ---- US trading halts
    if k.startswith("halt:MWC"):
        return 100, "down"
    if k == "halt:H10":
        return (95 if big else 80), "down"
    if k in ("halt:T1", "halt:T12", "halt:LUDP", "halt:LUDS"):
        return (95 if big else 55), "move"
    if k in ("halt:H4", "halt:H9", "halt:H11", "halt:D"):
        return (85 if big else 60), "down"
    if k.startswith("halt"):
        return (60 if big else 45), "move"

    # ---- crypto
    if k == "hack":
        amt = i.get("amount") or 0
        if amt < 1e6:
            return 40, None  # tiny or unknown amount; many such protocols have no traded token
        if amt >= 100e6 or (amt >= 10e6 and EU_PLATFORMS.search(raw)):
            return 95, "down"
        return (85 if amt >= 20e6 else 65), "down"
    if k == "depeg":
        return (95 if (i.get("mcap") or 0) >= 1e9 else 80), "down"
    if k == "delisting":
        if NOT_SPOT.search(raw):
            return 55, None  # derivatives / margin / pairs / postponed: the coin itself keeps trading
        if src == "upbit" or (coin and src in TOP_EXCHANGES | {"okx", "bybit", "kucoin", "bitget"}):
            return 95, "down"
        return (85 if src in TOP_EXCHANGES else 65), "down"
    if k == "warning":  # a new Upbit warning, not an extension (연장) of an existing one
        if "연장" in raw:
            return 60, None
        return (90 if src == "upbit" else 70), "down"
    if k == "warning_off":
        return 60, "up"
    if k == "listing":
        if NOT_SPOT.search(raw) or re.search(r"stock|bstock|usdc/|/usdc|eurc|promotion|resume", t):
            return 50, None
        new_coin = ((src == "upbit" and "신규 거래지원" in raw and "변경" not in raw)
                    or src == "coinbase_pairs"
                    or (src == "binance" and re.search(r"\bwill list\b", t)))
        return (90 if new_coin else 65), "up"
    if k in ("deriv_new", "deriv_change", "derivatives"):
        return 45, None
    if k == "cb_disabled":
        return 60, "down"
    if k in ("status", "maintenance", "network", "deposit", "exchange"):
        return 40, None

    # ---- central banks and macro data
    if src == "fed" and "fomc statement" in t:
        return 100, "move"
    if src == "fed" and "economic projections" in t:
        return 95, "move"
    if src == "ecb" and t.startswith("monetary policy decision"):
        return 95, "move"
    if src == "ecb" and t.startswith("monetary policy statement"):
        return 90, "move"
    if (src == "boe" and "bank rate" in t) or (src == "boj" and "statement on monetary policy" in t):
        return 90, "move"
    if ((src == "boc" and "policy rate" in t) or (src == "snb" and "monetary policy assessment" in t)
            or (src == "rbnz" and re.search(r"\bocr\b|official cash rate", t))):
        return 80, "move"
    if src == "bea" and re.search(r"gdp|gross domestic|personal income and outlays", t):
        return 85, "move"

    # ---- regulators
    if k == "enforcement":
        if "termination of" in t or "terminates" in t:
            return 40, None
        return (90, "down") if BIG_FIRMS.search(raw) else (50, None)
    if src == "sec_press" and re.search(r"rescind|adopts|final rule|approves", t):
        return 70, None
    return 40, None


SEC_FILINGS = ("sec_edgar", "sec_market")  # EDGAR documents: one filing = one folder (sec_press / sec_susp are not)
RATE_LABEL = {"fomc statement": "fed_rate", "monetary policy decision": "ecb_rate"}


def apply_scores(items: list[dict], majors: set[str]) -> None:
    for i in items:
        sec = i["source"] in SEC_FILINGS
        if sec and any(a in i.get("url", "") for a in CEO_ACC):
            i["label"], i["impact"] = tr("f_8-K_ceo"), "8k:ceo"
        elif sec and (not i.get("impact") or i["impact"] == "8k:ceo"):
            # saved before impact keys existed, or an earlier CEO flag the stricter search no longer confirms
            codes = _codes(i)
            m = main_8k(codes)
            i["impact"] = "8k:" + m if m else i["kind"]
            if m:
                i["label"], i["extra"] = items_8k(codes)
        t = (i.get("title") or "").lower()
        for phrase, key in RATE_LABEL.items():
            if i["source"] in ("fed", "ecb") and phrase in t and not t.startswith("monetary policy statement"):
                i["label"] = tr(key)
        i["score"], i["dir"] = score_item(i, majors)


# =========================================================================== output
ISO_RE = re.compile(r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$")


def valid_prev_items(items) -> list[dict]:
    """Previous feed (local file or PREV_URL) is re-validated: a broken or poisoned file must not crash or inject."""
    known = {s[0] for s in FEED_SOURCES}
    out = []
    for i in items if isinstance(items, list) else []:
        try:
            if (not isinstance(i, dict) or i.get("source") not in known or not ISO_RE.match(str(i.get("ts")))
                    or not re.fullmatch(r"[a-z_]{2,20}", str(i.get("kind"))) or i.get("market") not in MARKETS
                    or not re.fullmatch(r"[0-9a-f]{16}", str(i.get("id")))):
                continue
            i["url"] = safe_url(i.get("url"))
            i["title"] = clean(i.get("title"), 300)
            i["desc"] = clean(i.get("desc"), 300)
            for f in ("label", "extra"):
                v = i.get(f) if isinstance(i.get(f), dict) else {}
                i[f] = {lang: clean(v.get(lang), 400) for lang in LANGS if v.get(lang)}
            i["tickers"] = [clean(t, 20) for t in (i.get("tickers") or []) if isinstance(t, str)][:15]
            for f in ("amount", "mcap", "score"):
                if f in i and not (isinstance(i[f], (int, float)) and not isinstance(i[f], bool) and math.isfinite(i[f])):
                    del i[f]
            if i.get("impact") is not None and not isinstance(i.get("impact"), str):
                i["impact"] = None
            if "first_seen" in i and not ISO_RE.match(str(i.get("first_seen"))):
                del i["first_seen"]
            if not i["label"] or (i["source"] == "stables" and re.search(r"\(\d{4}-\d\d-\d\d\)$", i["title"])):
                continue
            out.append(i)
        except (TypeError, AttributeError):
            continue
    return out


def prev_fail(name: str, e: Exception, required: bool = True) -> None:
    msg = f"previous {name} not loaded from PREV_URL: {type(e).__name__}"
    if required and os.environ.get("GITHUB_ACTIONS") == "true":  # publishing now would lose carried history for good
        raise SystemExit("ERROR " + msg + " (site not updated this run)")
    print("  WARN " + msg)


def load_prev(out_dir: str, name: str, required: bool = True):
    path = os.path.join(out_dir, name)
    if os.path.exists(path):
        try:
            with open(path, encoding="utf-8") as fh:
                return json.load(fh)
        except (OSError, ValueError):
            pass
    base = os.environ.get("PREV_URL", "").rstrip("/")
    if base.startswith("https://"):
        try:
            # cache-buster: the Pages CDN may otherwise hand back a copy one build old and lose history
            return fetch_json(f"{base}/data/{name}?t={int(time.time())}")
        except urllib.error.HTTPError as e:
            if e.code != 404:
                prev_fail(name, e, required)
        except Exception as e:  # noqa: BLE001
            prev_fail(name, e, required)
    return None


def write_file(out_dir: str, name: str, data: bytes) -> None:
    tmp = os.path.join(out_dir, name + ".tmp")
    with open(tmp, "wb") as fh:
        fh.write(data)
    for attempt in range(5):  # Windows: the local server may hold the file open for a moment
        try:
            os.replace(tmp, os.path.join(out_dir, name))
            return
        except PermissionError:
            if attempt == 4:
                raise
            time.sleep(0.3)


def _finite(o):
    if isinstance(o, float):
        return o if math.isfinite(o) else None
    if isinstance(o, dict):
        return {k: _finite(v) for k, v in o.items()}
    if isinstance(o, list):
        return [_finite(v) for v in o]
    return o


def write_json(out_dir: str, name: str, obj) -> None:
    # browsers reject NaN/Infinity in JSON and a lone surrogate cannot be encoded: neither may break the site
    data = json.dumps(_finite(obj), ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    write_file(out_dir, name, data.encode("utf-8", errors="replace"))


def label_ru(it) -> str:
    lab = it.get("label")
    return lab.get("ru", "") if isinstance(lab, dict) else str(lab or "")


def _ics_text(v: str) -> str:
    return re.sub(r"[\r\n]+", " ", str(v)).replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,")


def _ics_fold(line: str) -> str:
    out, cur = [], b""
    for ch in line:
        b = ch.encode("utf-8")
        if len(cur) + len(b) > (75 if not out else 74):
            out.append(cur.decode("utf-8"))
            cur = b""
        cur += b
    out.append(cur.decode("utf-8"))
    return "\r\n ".join(out)


ICS_TIME = {"fed": "Решение ФРС обычно в 14:00 по Нью-Йорку (20:00 по Варшаве зимой).",
            "ecb": "Решение ЕЦБ обычно в 14:15 по Франкфурту/Варшаве."}


def build_ics(cal: list[dict]) -> bytes:
    """Fed/ECB decision days as an all-day iCalendar feed (calendar.ics) for subscription or import."""
    stamp = NOW.strftime("%Y%m%dT%H%M%SZ")
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Otsevo//Central bank calendar//RU", "CALSCALE:GREGORIAN",
             "METHOD:PUBLISH", "X-WR-CALNAME:" + _ics_text("Отсево — заседания ФРС и ЕЦБ"), "X-PUBLISHED-TTL:PT12H"]
    for c in cal:
        try:
            d = date.fromisoformat(str(c.get("date")))
        except ValueError:
            continue
        bank = c.get("bank") if c.get("bank") in ICS_TIME else "fed"
        label = c.get("label") if isinstance(c.get("label"), dict) else {}
        url = safe_url(c.get("url"))
        desc = f"{ICS_TIME[bank]} Источник: {url} Не инвестиционная рекомендация. otsevo.com"
        lines += ["BEGIN:VEVENT", f"UID:{d.strftime('%Y%m%d')}-{bank}@otsevo.com", f"DTSTAMP:{stamp}",
                  f"DTSTART;VALUE=DATE:{d.strftime('%Y%m%d')}", f"DTEND;VALUE=DATE:{(d + timedelta(days=1)).strftime('%Y%m%d')}",
                  "SUMMARY:" + _ics_text(clean(label.get("ru") or label.get("en") or bank.upper(), 200)),
                  "DESCRIPTION:" + _ics_text(desc), "TRANSP:TRANSPARENT"]
        if url:
            lines.append("URL:" + url)
        lines.append("END:VEVENT")
    lines.append("END:VCALENDAR")
    return ("\r\n".join(_ics_fold(x) for x in lines) + "\r\n").encode("utf-8")


def build_rss(feed: list[dict], site_url: str) -> bytes:
    rss = ET.Element("rss", version="2.0")
    ch = ET.SubElement(rss, "channel")
    ET.SubElement(ch, "title").text = "Отсево — события рынка из официальных источников"
    ET.SubElement(ch, "link").text = site_url or "https://example.invalid/"
    ET.SubElement(ch, "description").text = ("Листинги, делистинги, взломы, отчёты SEC, остановки торгов, "
                                             "регуляторы. Не инвестиционная рекомендация.")
    ET.SubElement(ch, "language").text = "ru"
    ET.SubElement(ch, "lastBuildDate").text = email.utils.format_datetime(NOW)
    n = 0
    for it in feed:
        if it["kind"] == "insider" or not it.get("url"):
            continue
        e = ET.SubElement(ch, "item")
        ET.SubElement(e, "title").text = f"{label_ru(it)}: {it['title']}"
        ET.SubElement(e, "link").text = it["url"]
        g = ET.SubElement(e, "guid", isPermaLink="false")
        g.text = it["id"]
        ET.SubElement(e, "pubDate").text = email.utils.format_datetime(parse_date(it["ts"]))
        ex = it.get("extra") or {}
        desc = (ex.get("ru") if isinstance(ex, dict) else str(ex)) or it.get("desc") or ""
        ET.SubElement(e, "description").text = desc
        ET.SubElement(e, "category").text = it["kind"]
        n += 1
        if n >= 150:
            break
    return b'<?xml version="1.0" encoding="utf-8"?>\n' + ET.tostring(rss, encoding="utf-8")


def run(out_dir: str) -> int:
    os.makedirs(out_dir, exist_ok=True)
    for name in ("feed.json", "status.json", "market.json", "coinbase_products.json"):
        PREV[name] = load_prev(out_dir, name)
    for name in PREV:  # a corrupted earlier file must not break every later run
        if not isinstance(PREV[name], dict):
            PREV[name] = None
    prev_feed = {"items": valid_prev_items((PREV["feed.json"] or {}).get("items"))}
    PREV["feed.json"] = prev_feed
    prev_status = {s["id"]: s for s in (PREV["status.json"] or {}).get("sources", [])
                   if isinstance(s, dict) and isinstance(s.get("id"), str)}
    for s_ in prev_status.values():
        if not ISO_RE.match(str(s_.get("last_ok"))):
            s_["last_ok"] = None
        if not isinstance(s_.get("count"), int):
            s_["count"] = 0
    prev_market = PREV["market.json"] or {}
    if not isinstance(prev_market.get("coins"), list):
        prev_market = {}

    jobs = [(s, "feed") for s in FEED_SOURCES] + [(s, "market") for s in MARKET_SOURCES]
    try:
        import buzz  # unofficial "being discussed" layer; never allowed to break the official feed
        buzz_jobs = buzz.fetchers()
    except Exception as e:  # noqa: BLE001
        buzz, buzz_jobs = None, []
        print(f"  WARN buzz disabled: {e}")
    results, buzz_results = {}, {}
    with cf.ThreadPoolExecutor(max_workers=8) as ex:
        futs = {ex.submit(s[2]): s[0] for s, _ in jobs}
        bfuts = {ex.submit(fn): sid for sid, fn in buzz_jobs}
        for fut in cf.as_completed(bfuts):
            try:
                buzz_results[bfuts[fut]] = ("ok", fut.result(), None)
            except Exception as e:  # noqa: BLE001
                buzz_results[bfuts[fut]] = ("error", None, f"{type(e).__name__}: {e}"[:300])
        for fut in cf.as_completed(futs):
            sid = futs[fut]
            try:
                results[sid] = ("ok", fut.result(), None)
            except Exception as e:  # noqa: BLE001 - fail soft per source
                results[sid] = ("error", None, f"{type(e).__name__}: {e}"[:300])

    items, status = [], []
    for (sid, home, _), kind in jobs:
        state, data, err = results[sid]
        warn = None
        if state == "ok" and sid == "sec_edgar":
            data, errs = data
            warn = f"Не ответили {len(errs)} из {len(SEC_COMPANIES)} компаний: {'; '.join(errs)[:200]}" if errs else None
        if state == "ok" and sid == "coinbase_pairs":
            data, snap = data
            write_json(out_dir, "coinbase_products.json", snap)
            if not PREV["coinbase_products.json"]:
                warn = "Первый запуск: сохранён список пар, новые пары будут видны со следующего обновления"
        elif sid == "coinbase_pairs" and isinstance(PREV["coinbase_products.json"], dict):
            write_json(out_dir, "coinbase_products.json", PREV["coinbase_products.json"])  # do not lose the baseline
        p = prev_status.get(sid, {})
        old = [i for i in prev_feed["items"] if i.get("source") == sid] if kind == "feed" else []
        if state == "ok":
            count = len(data)
            if kind == "feed":  # fresh first (wins on equal id), then earlier items the source no longer lists
                fresh = {i["id"] for i in data}
                items += data + [i for i in old if i["id"] not in fresh]
        else:
            count = p.get("count", 0)
            items += old
        last_ok = iso(NOW) if state == "ok" else p.get("last_ok")
        stale = bool(last_ok) and (NOW - parse_date(last_ok)) > timedelta(hours=STALE_HOURS) or not last_ok
        status.append({
            "id": sid, "name": dict(zip(LANGS, SOURCE_NAMES[sid])), "url": home, "type": kind,
            "ok": state == "ok", "count": count, "last_ok": last_ok, "last_try": iso(NOW),
            "error": err, "warning": warn, "stale": state != "ok" and stale,
        })

    lo, hi = iso(NOW - timedelta(days=KEEP_DAYS)), iso(NOW + timedelta(hours=2))
    seen_id, seen_url, seen_same, feed, per_source = set(), set(), set(), [], {}
    for i in sorted(items, key=lambda x: x["ts"], reverse=True):
        key_url = i["url"].rsplit("/", 1)[0] if i["source"] in SEC_FILINGS and i["url"] else None
        same = (i["source"], i["title"], i["ts"])
        if i["id"] in seen_id or same in seen_same or (key_url and key_url in seen_url) or not (lo <= i["ts"] <= hi):
            continue
        per_source[i["source"]] = per_source.get(i["source"], 0) + 1
        if per_source[i["source"]] > MAX_PER_SOURCE:  # one flooding source must not push the others out
            continue
        seen_id.add(i["id"])
        seen_same.add(same)
        if key_url:
            seen_url.add(key_url)
        feed.append(i)
    feed = feed[:MAX_ITEMS]
    # first_seen: when this collector first saw the entry (shows the real detection delay). Entries already in the
    # previous feed without it stay unknown instead of pretending they were found now.
    prev_seen = {i["id"]: i.get("first_seen") for i in prev_feed["items"]}
    for i in feed:
        if i["id"] in prev_seen:
            if prev_seen[i["id"]]:
                i["first_seen"] = prev_seen[i["id"]]
            else:
                i.pop("first_seen", None)
        else:
            i["first_seen"] = iso(NOW)
    coins = results.get("coingecko", ("", None, None))[1] or prev_market.get("coins", [])
    apply_scores(feed, MAJOR_COINS | {c["symbol"] for c in coins})

    market = {"generated_at": iso(NOW)}
    for sid, key in MARKET_KEYS.items():
        state, data, _ = results[sid]
        market[key] = data if state == "ok" else prev_market.get(key, [])

    write_json(out_dir, "feed.json", {"generated_at": iso(NOW), "keep_days": KEEP_DAYS, "items": feed})
    write_json(out_dir, "market.json", market)
    write_json(out_dir, "status.json", {"generated_at": iso(NOW), "sources": status})
    write_file(os.path.dirname(out_dir), "feed.xml", build_rss(feed, os.environ.get("SITE_URL", "").strip()))
    write_file(os.path.dirname(out_dir), "calendar.ics", build_ics(market.get("calendar") or []))
    if buzz:
        try:
            bstat = buzz.run(out_dir, buzz_results, feed, NOW)
            print(f"  buzz: sources_ok={sum(1 for s in bstat if s['ok'])}/{len(bstat)}")
        except Exception as e:  # noqa: BLE001
            print(f"  WARN buzz failed: {type(e).__name__}: {e}"[:300])

    ok = sum(1 for s in status if s["ok"])
    gha = os.environ.get("GITHUB_ACTIONS") == "true"
    print(f"[{iso(NOW)}] items={len(feed)} sources_ok={ok}/{len(status)}")
    for s in status:
        if not s["ok"]:
            msg = f"DOWN {s['id']}: {s['error']}" + (" (молчит больше суток)" if s["stale"] else "")
            print(("::warning::" if gha else "  ") + re.sub(r"[\r\n]+", " ", msg))
        elif s["warning"]:
            print(f"  WARN {s['id']}: " + re.sub(r"[\r\n]+", " ", s["warning"]))
    return 0 if ok else 1


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "public", "data"))
    sys.exit(run(os.path.abspath(ap.parse_args().out)))
