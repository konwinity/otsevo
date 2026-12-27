"""«Обсуждают» (buzz): news that several INDEPENDENT unofficial outlets report at the same time.

Unofficial sources (media RSS, public Telegram channels, optional Reddit) never go into the main feed.
A story is shown only when at least MIN_PUBLISHERS different publishers wrote about it within WINDOW_H
hours. It is marked "confirmed" when a matching entry from the official feed (feed.json) exists.

Only headline + link + time are kept. Called from collect.run(); any failure here must not break the feed.
"""
from __future__ import annotations

import base64
import hashlib
import html
import json
import math
import os
import re
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

import collect as c

MIN_PUBLISHERS = 2
WINDOW_H = 36
KEEP_H = 72
SIM = 0.38          # idf-weighted cosine between two headlines (tuned on real data 2026-12-25)
OFFICIAL_SIM = 0.30
MAX_CLUSTERS = 60

# the same publisher in two channels (RSS + Telegram) counts once
MEDIA_RSS = {
    "theblock": ("The Block", "https://www.theblock.co/rss.xml"),
    "cointelegraph": ("Cointelegraph", "https://cointelegraph.com/rss"),
    "decrypt": ("Decrypt", "https://decrypt.co/feed"),
    "btcmag": ("Bitcoin Magazine", "https://bitcoinmagazine.com/feed"),
    "cnbc": ("CNBC", "https://www.cnbc.com/id/20910258/device/rss/rss.html"),
    "marketwatch": ("MarketWatch", "https://feeds.content.dowjones.io/public/rss/mw_topstories"),
    "wsj": ("WSJ", "https://feeds.a.dj.com/rss/RSSMarketsMain.xml"),
    "ft": ("Financial Times", "https://www.ft.com/markets?format=rss"),
    "investing": ("Investing.com", "https://www.investing.com/rss/news_25.rss"),
}
TELEGRAM = {  # public channels read through the t.me/s/<channel> web preview, no account needed
    "cointelegraph": "cointelegraph",
    "theblock": "the_block_crypto",
    "wublockchain": "wublockchainenglish",
    "watcherguru": "WatcherGuru",
    "unfolded": "unfolded",
}
PUBLISHER_NAMES = {k: v[0] for k, v in MEDIA_RSS.items()}
PUBLISHER_NAMES.update({"wublockchain": "Wu Blockchain", "watcherguru": "Watcher.Guru", "unfolded": "Unfolded",
                        "reddit": "Reddit"})
SUBREDDITS = ["CryptoCurrency", "stocks", "wallstreetbets"]
REDDIT_MIN_SCORE = 300

SOURCES = (
    [(f"rss:{k}", PUBLISHER_NAMES[k], v[1]) for k, v in MEDIA_RSS.items()]
    + [(f"tg:{k}", PUBLISHER_NAMES[k] + " (Telegram)", f"https://t.me/s/{ch}") for k, ch in TELEGRAM.items()]
    + ([("reddit", "Reddit (r/" + ", r/".join(SUBREDDITS) + ")", "https://www.reddit.com/")]
       if os.environ.get("REDDIT_CLIENT_ID") else [])  # shown only once the OAuth key is configured
)

STOP = set("""a an the and or of to in on for at by with from as is are was were be been it its this that these those
after before over under into about amid against new news says said say report reports reportedly could would will may
might can up down out more less than vs per via just now how why what who when where which while week today year
first last top big has have had not no yes his her their our your you we they he she them us here
price prices market markets stock stocks crypto cryptocurrency live update updates daily breaking watch analysis
""".split())
SYNONYMS = {"bitcoin": "btc", "ether": "eth", "ethereum": "eth", "solana": "sol", "ripple": "xrp",
            "dogecoin": "doge", "tether": "usdt", "federal": "fed", "reserve": "fed", "etfs": "etf",
            "billion": "bn", "million": "mn", "bln": "bn"}
WORD = re.compile(r"\$?[a-z0-9][a-z0-9'.&-]*", re.I)


def tokens(title: str) -> set[str]:
    out = set()
    for w in WORD.findall(title.lower()):
        w = w.strip(".'-&").lstrip("$")
        if w.endswith("'s"):
            w = w[:-2]
        w = SYNONYMS.get(w, w)
        if len(w) < 2 or w in STOP:
            continue
        out.add(w)
    return out


def cosine(a: set[str], b: set[str], idf: dict[str, float]) -> float:
    shared = a & b
    if len(shared) < 2:
        return 0.0
    num = sum(idf.get(t, 1.0) ** 2 for t in shared)
    da = math.sqrt(sum(idf.get(t, 1.0) ** 2 for t in a))
    db = math.sqrt(sum(idf.get(t, 1.0) ** 2 for t in b))
    return num / (da * db)


# ------------------------------------------------------------------ fetching
HYPE = re.compile(r"^\W*(?:just in|breaking|update|new|report|alert)\s*[:\-—|]\s*", re.I)
FLAGS = re.compile("[\U0001F1E6-\U0001F1FF\U0001F300-\U0001FAFF\u2600-\u27BF\uFE0F]+")


def art(pub: str, via: str, title: str, url: str, ts: datetime) -> dict:
    title = FLAGS.sub("", html.unescape(title))
    title = HYPE.sub("", re.sub(r"\s{2,}", " ", title).strip())
    title = c.clean(title, 300)
    url = c.safe_url(url)
    return {"id": hashlib.sha1(f"{via}|{url}|{title}".encode()).hexdigest()[:16], "pub": pub, "via": via,
            "title": title, "url": url, "ts": c.iso(ts)}


def fetch_rss(key: str) -> list[dict]:
    out = []
    for title, link, dt, _ in list(c.rss_items(c.fetch_xml(MEDIA_RSS[key][1])))[:40]:
        if dt and title.strip() and link:
            out.append(art(key, "rss", title, link.strip(), dt))
    return out


TG_MSG = re.compile(r'<div class="tgme_widget_message_wrap.*?(?=<div class="tgme_widget_message_wrap|\Z)', re.S)
TG_TEXT = re.compile(r'<div class="tgme_widget_message_text[^"]*"[^>]*>(.*?)</div>', re.S)
TG_DATE = re.compile(r'<a class="tgme_widget_message_date" href="(https://t\.me/[A-Za-z0-9_]+/\d+)">'
                     r'<time datetime="([^"]+)"')


def parse_telegram(page: str, key: str) -> list[dict]:
    out = []
    for block in TG_MSG.findall(page):
        m_text, m_date = TG_TEXT.search(block), TG_DATE.search(block)
        if not m_text or not m_date:
            continue
        text = re.sub(r"<br\s*/?>", "\n", m_text.group(1))
        text = html.unescape(re.sub(r"<[^>]+>", "", text))
        first = next((ln.strip() for ln in text.split("\n") if len(ln.strip()) > 15), "")
        first = re.sub(r"^[^\w$(]+", "", first)  # leading emoji / bullets
        ts = c.parse_date(m_date.group(2))
        if first and ts:
            out.append(art(key, "tg", first[:220], m_date.group(1), ts))
    return out


def fetch_telegram(key: str) -> list[dict]:
    return parse_telegram(c.fetch_text(f"https://t.me/s/{TELEGRAM[key]}"), key)


class _RefuseRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise urllib.error.HTTPError(newurl, code, "redirect refused (Authorization header)", headers, fp)


_NO_REDIRECT = urllib.request.build_opener(_RefuseRedirect)


def fetch_reddit() -> list[dict]:
    """Reddit gives data only via OAuth. Runs when REDDIT_CLIENT_ID / REDDIT_CLIENT_SECRET are set (GitHub secrets)."""
    cid, secret = os.environ.get("REDDIT_CLIENT_ID", "").strip(), os.environ.get("REDDIT_CLIENT_SECRET", "").strip()
    if not cid or not secret:
        raise RuntimeError("не подключён: Reddit отдаёт данные только по ключу OAuth (REDDIT_CLIENT_ID / SECRET)")
    ua = "web:otsevo-buzz:1.0 (+https://otsevo.com)"
    req = urllib.request.Request("https://www.reddit.com/api/v1/access_token",
                                 data=urllib.parse.urlencode({"grant_type": "client_credentials"}).encode(),
                                 headers={"User-Agent": ua, "Authorization": "Basic " +
                                          base64.b64encode(f"{cid}:{secret}".encode()).decode()})
    with _NO_REDIRECT.open(req, timeout=c.TIMEOUT) as r:  # fixed https URL; never follow a redirect with the key
        token = json.loads(r.read(100_000))["access_token"]
    out = []
    for sub in SUBREDDITS:
        req = urllib.request.Request(f"https://oauth.reddit.com/r/{sub}/top?t=day&limit=40",
                                     headers={"User-Agent": ua, "Authorization": "Bearer " + token})
        with _NO_REDIRECT.open(req, timeout=c.TIMEOUT) as r:  # fixed https URL; token never forwarded
            d = json.loads(r.read(5_000_000))
        for ch in d["data"]["children"]:
            p = ch["data"]
            if p.get("score", 0) < REDDIT_MIN_SCORE or p.get("stickied") or p.get("over_18"):
                continue
            out.append(art("reddit", "reddit", p["title"], "https://www.reddit.com" + p["permalink"],
                           datetime.fromtimestamp(p["created_utc"], tz=timezone.utc)))
    return out


def fetchers() -> list[tuple[str, object]]:
    jobs = [(f"rss:{k}", (lambda k=k: fetch_rss(k))) for k in MEDIA_RSS]
    jobs += [(f"tg:{k}", (lambda k=k: fetch_telegram(k))) for k in TELEGRAM]
    if os.environ.get("REDDIT_CLIENT_ID"):
        jobs.append(("reddit", fetch_reddit))
    return jobs


# ------------------------------------------------------------------ clustering
def cluster(arts: list[dict], official: list[dict]) -> list[dict]:
    arts = sorted(arts, key=lambda a: a["ts"])
    toks = [tokens(a["title"]) for a in arts]
    off_toks = [tokens(o.get("title") or "") for o in official]
    df: dict[str, int] = {}
    for ts in toks + off_toks:
        for t in ts:
            df[t] = df.get(t, 0) + 1
    n = max(1, len(toks) + len(off_toks))
    idf = {t: math.log(1 + n / d) for t, d in df.items()}

    parent = list(range(len(arts)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    times = [c.parse_date(a["ts"]) for a in arts]
    for i in range(len(arts)):
        for j in range(i + 1, len(arts)):
            if times[j] - times[i] > timedelta(hours=WINDOW_H):
                break
            if arts[i]["pub"] != arts[j]["pub"] and cosine(toks[i], toks[j], idf) >= SIM:
                parent[find(j)] = find(i)

    groups: dict[int, list[int]] = {}
    for i in range(len(arts)):
        groups.setdefault(find(i), []).append(i)

    out = []
    for idx in groups.values():
        pubs = {arts[i]["pub"] for i in idx}
        if len(pubs) < MIN_PUBLISHERS:
            continue
        members = [arts[i] for i in idx]
        head = next((m for m in members if m["via"] == "rss"), members[0])  # a media headline reads best
        union = set().union(*(toks[i] for i in idx))
        tickers = sorted({t.upper() for t in union if t.upper() in c.MAJOR_COINS} |
                         set(c.tickers_in(" ".join(m["title"] for m in members))))[:8]
        conf, best = None, 0.0
        lo = times[idx[0]] - timedelta(hours=48)
        hi = times[idx[-1]] + timedelta(hours=72)
        for o, ot in zip(official, off_toks):
            ots = c.parse_date(o.get("ts"))
            if not ots or not (lo <= ots <= hi):
                continue
            s = max(cosine(toks[i], ot, idf) for i in idx)
            if s >= OFFICIAL_SIM and s > best:
                best = s
                conf = {"source": o["source"], "title": o["title"], "url": o["url"], "ts": o["ts"], "id": o["id"]}
        seen_pub, srcs = set(), []
        for m in members:  # one link per publisher, earliest first
            if m["pub"] not in seen_pub:
                seen_pub.add(m["pub"])
                srcs.append({"pub": m["pub"], "name": PUBLISHER_NAMES.get(m["pub"], m["pub"]), "via": m["via"],
                             "title": m["title"], "url": m["url"], "ts": m["ts"]})
        out.append({
            "id": members[0]["id"],  # earliest article: stays the same while the story grows
            "ts": members[0]["ts"], "last_ts": members[-1]["ts"], "title": head["title"], "tickers": tickers,
            "n": len(pubs), "sources": srcs, "official": conf,
        })
    out.sort(key=lambda x: x["last_ts"], reverse=True)
    return out[:MAX_CLUSTERS]


# ------------------------------------------------------------------ entry point
def run(out_dir: str, results: dict, official: list[dict], now: datetime) -> list[dict]:
    """results: {source_id: ("ok", articles, None) | ("error", None, message)} from collect.run's pool."""
    prev = c.load_prev(out_dir, "buzz_raw.json", required=False)  # optional: never blocks the official feed
    prev = prev if isinstance(prev, dict) else {}
    prev_status = {s.get("id"): s for s in prev.get("status") or [] if isinstance(s, dict)}
    lo, hi = c.iso(now - timedelta(hours=KEEP_H)), c.iso(now + timedelta(hours=2))
    arts, status = {}, []
    for a in prev.get("articles") or []:
        if (isinstance(a, dict) and isinstance(a.get("ts"), str) and lo <= a["ts"] <= hi and a.get("id")
                and str(a.get("url", "")).startswith("https://") and a.get("pub") and a.get("title")):
            arts[a["id"]] = a
    for sid, name, home in SOURCES:
        state, data, err = results.get(sid, ("error", None, "не запускался"))
        p = prev_status.get(sid, {})
        if state == "ok":
            for a in data:
                if lo <= a["ts"] <= hi and a["url"]:
                    arts[a["id"]] = a
        status.append({"id": sid, "name": name, "url": home, "ok": state == "ok",
                       "count": len(data) if state == "ok" else p.get("count", 0),
                       "last_ok": c.iso(now) if state == "ok" else p.get("last_ok"), "error": err})
    arts_list = sorted(arts.values(), key=lambda a: a["ts"])
    clusters = cluster(arts_list, official)
    c.write_json(out_dir, "buzz_raw.json", {"generated_at": c.iso(now), "articles": arts_list, "status": status})
    c.write_json(out_dir, "buzz.json", {"generated_at": c.iso(now), "min_publishers": MIN_PUBLISHERS,
                                        "window_h": WINDOW_H, "items": clusters, "sources": status})
    return status
