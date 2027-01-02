"""Prerendered pages for crawlers (collector/prerender.py): idempotent, escaped, CSP-safe, hreflang/canonical."""
import json
import os
import re
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PUB = os.path.join(ROOT, "public")
sys.path.insert(0, os.path.join(ROOT, "collector"))
import prerender  # noqa: E402


def _read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def _item(i, **kw):
    it = {"id": "%016x" % (0xabc000 + i), "ts": "2026-12-28T14:%02d:00Z" % (i % 60), "source": "binance", "market": "crypto",
          "kind": "listing", "label": {"ru": "Листинг", "pl": "Notowanie", "en": "Listing"}, "title": "Title %d" % i,
          "extra": {}, "desc": "", "url": "https://www.binance.com/x/%d" % i, "tickers": ["BTC"], "score": 50}
    it.update(kw)
    return it


class Build(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        for name in ("index.html", "sitemap.xml"):
            shutil.copy(os.path.join(PUB, name), self.tmp)
        os.makedirs(os.path.join(self.tmp, "data"))
        items = [
            _item(1, score=95, kind="hack", title='He said "hi" \\ <b>x</b> & more', first_seen="2026-12-28T15:00:00Z"),
            _item(2, kind="insider", source="sec_edgar", score=20),
            _item(3, source="upbit", title="비트코인", url="http://not-https.example/"),
            _item(4, date_only=True, ts="2026-12-20T12:00:00Z", source="knf", kind="regulator", desc="Opis",
                  tickers=["A", "B", "C", "D", "E", "F", "G"]),
        ]
        self.write_feed(items)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def write_feed(self, items):
        with open(os.path.join(self.tmp, "data", "feed.json"), "w", encoding="utf-8") as fh:
            json.dump({"generated_at": "2026-12-28T15:00:00Z", "items": items}, fh)

    def pages(self):
        return {lang: _read(os.path.join(self.tmp, *([] if lang == "ru" else [lang]), "index.html")) for lang in ("ru", "pl", "en")}

    def test_idempotent(self):
        prerender.build(self.tmp)
        first = (self.pages(), _read(os.path.join(self.tmp, "sitemap.xml")))
        prerender.build(self.tmp)
        self.assertEqual(first, (self.pages(), _read(os.path.join(self.tmp, "sitemap.xml"))))

    def test_escaping_and_csp(self):
        prerender.build(self.tmp)
        for lang, page in self.pages().items():
            self.assertIn("He said &quot;hi&quot; \\ &lt;b&gt;x&lt;/b&gt; &amp; more", page, lang)
            self.assertNotIn("<b>x</b>", page)
            self.assertNotIn("style=", page, lang)
            self.assertNotRegex(page, r"\son[a-z]+=", lang)
            # the only inline script is the JSON-LD data block, on the root page only
            inline = re.findall(r"<script(?![^>]*\ssrc=)([^>]*)>", page)
            self.assertEqual(inline, [' type="application/ld+json"'] if lang == "ru" else [], lang)

    def test_selection_and_markup(self):
        prerender.build(self.tmp)
        p = self.pages()
        ru, pl = p["ru"], p["pl"]
        main = ru.split("<!--pre-main:start-->")[1].split("<!--pre-main:end-->")[0]
        feed = ru.split("<!--pre-feed:start-->")[1].split("<!--pre-feed:end-->")[0]
        self.assertEqual(main.count('<li class="card"'), 1)              # only score >= 90
        self.assertIn('<span class="k hot"></span>Листинг', main)          # hack is "hot"
        self.assertEqual(feed.count('<li class="card"'), 3)              # Form 4 left out
        self.assertNotIn("abc002", feed)
        self.assertIn('<h3 class="day">28 декабря 2026</h3>', feed)
        self.assertIn('<h3 class="day">20 grudnia 2026</h3>', pl)
        self.assertIn('<div class="title" lang="ko"><span>비트코인</span></div>', feed)  # not https: no link
        self.assertIn('<time datetime="2026-12-20">—</time>', feed)
        self.assertIn('<time datetime="2026-12-28T14:01:00Z">14:01<span class="rel">UTC</span></time>', feed)
        self.assertEqual(feed.split("abc004")[1].split("</li>")[0].count('class="tk"'), 6)
        self.assertIn('rel="noopener noreferrer nofollow"', feed)
        self.assertIn("Źródło: Binance", pl)
        for bad in ('class="score"', 'class="impact"', 'class="perm"', 'class="fb"', "<article"):
            self.assertNotIn(bad, ru)
        sm = _read(os.path.join(self.tmp, "sitemap.xml"))
        self.assertEqual(sm.count("<lastmod>2026-12-28T15:00:00Z</lastmod>"), 3)  # first_seen of the newest entry

    def test_empty_main(self):
        self.write_feed([_item(1)])
        prerender.build(self.tmp)
        self.assertIn('<div class="empty">W ciągu 14 dni nie było zdarzeń o ważności 90+.</div>', self.pages()["pl"])

    def test_canonical_hreflang_and_lang(self):
        prerender.build(self.tmp)
        for lang, page in self.pages().items():
            url = "https://otsevo.com" + prerender.PATHS[lang]
            self.assertEqual(re.findall(r'<link rel="canonical" href="([^"]+)">', page), [url], lang)
            self.assertEqual(len(re.findall(r'<link rel="alternate" hreflang=', page)), 4, lang)
            self.assertIn('<html lang="%s" data-page-lang="%s">' % (lang, lang), page)
            self.assertEqual(page.count("<title>"), 1)
            self.assertIn('<div class="lang-hint" id="lang-hint" hidden></div>', page)

    def test_landing_translated_in_copies(self):
        prerender.build(self.tmp)
        for lang in ("pl", "en"):
            copy = self.pages()[lang]
            for k in ("land_faq_h", "land_a3", "land_f4", "land_contact_h", "gate_btn"):
                self.assertIn(prerender.esc(prerender.I18N[lang][k]), copy, (lang, k))

    def test_copies_have_no_relative_refs_and_are_translated(self):
        prerender.build(self.tmp)
        for lang in ("pl", "en"):
            page = self.pages()[lang]
            for v in re.findall(r'\b(?:href|src)="([^"]*)"', page):
                self.assertTrue(v.startswith(("/", "#", "https:", "./", "mailto:")), (lang, v))
            self.assertIn('href="/style.css?v=', page)
            self.assertIn('title="Otsevo RSS (RU)"', page)
            self.assertIn(prerender.I18N[lang]["h1"], page)
            self.assertNotIn("Отсеиваем шум", page)
            self.assertIn('<option value="%s" selected>' % lang, page)
            self.assertIn('lang="pl">Rynek kryptoaktywów', page)  # second disclaimer stays
            self.assertIn('href="/about-%s.html"' % lang, page)  # info pages in the same language
            self.assertNotIn('href="/legal.html"', page)

    def test_copies_have_no_cyrillic(self):
        import html as h
        prerender.build(self.tmp)
        js = _read(os.path.join(PUB, "app.js"))
        allowed = {"Русский", "Язык / Język / Language"}
        for lang in ("pl", "en"):
            page = self.pages()[lang]
            body = re.sub(r"<script\b.*?</script>", "", page, flags=re.S)
            texts = [h.unescape(x).strip() for x in re.findall(r">([^<]+)<", body)]
            texts += [h.unescape(x) for x in re.findall(r'\s(?:aria-label|title|placeholder|content|alt)="([^"]*)"', body)]
            bad = [x for x in texts if re.search("[А-яЁё]", x) and x not in allowed]
            self.assertEqual(bad, [], lang)
            # the search box has both data-i18n-ph and data-i18n-label: both are translated
            app = dict(re.findall(r"(\w+): '((?:[^'\\]|\\.)*)'", re.search(r"\n    %s: \{\n(.*?)\n    \}" % lang, js, re.S).group(1)))
            q = re.search(r'<input type="search" id="q"[^>]*>', page).group(0)
            self.assertIn('placeholder="%s"' % h.escape(app["search_ph"]), q)
            self.assertIn('aria-label="%s"' % h.escape(app["search_label"]), q)

    def test_missing_marker_fails(self):
        path = os.path.join(self.tmp, "index.html")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(_read(os.path.join(PUB, "index.html")).replace("<!--pre-feed:end-->", ""))
        self.assertEqual(self._run_main(), 1)

    def _run_main(self):
        argv = sys.argv
        sys.argv = ["prerender.py", "--public", self.tmp]
        try:
            import contextlib
            import io
            with contextlib.redirect_stderr(io.StringIO()):
                return prerender.main()
        finally:
            sys.argv = argv


class Committed(unittest.TestCase):
    def test_template_keeps_only_skeleton(self):
        page = _read(os.path.join(PUB, "index.html"))
        for name in prerender.MARKERS:
            self.assertEqual(page.count("<!--%s:start-->" % name), 1, name)
            self.assertEqual(page.count("<!--%s:end-->" % name), 1, name)
        self.assertNotIn('<li class="card"', page)
        self.assertEqual(page.split("<!--pre-feed:start-->")[1].split("<!--pre-feed:end-->")[0], "")
        # the committed RU head block is exactly what prerender writes
        seo = page.split("<!--seo:start-->")[1].split("<!--seo:end-->")[0]
        self.assertEqual(seo, "\n" + prerender.seo_block("ru") + "\n")
        self.assertIn('data-page-lang="ru"', page)
        self.assertNotIn('class="gate"', page)

    def test_i18n_parity_with_app_js(self):
        js = _read(os.path.join(PUB, "app.js"))
        page = _read(os.path.join(PUB, "index.html"))
        used = set(re.findall(r'data-i18n(?:-ph|-label)?="([a-z0-9_]+)"', page))
        for lang in ("ru", "pl", "en"):
            block = re.search(r"\n    %s: \{\n(.*?)\n    \}" % lang, js, re.S).group(1)
            app = dict(re.findall(r"(\w+): '((?:[^'\\]|\\.)*)'", block))
            for k, v in prerender.I18N[lang].items():
                self.assertEqual(v, app[k], (lang, k))
            if lang != "ru":
                self.assertFalse(used - set(prerender.I18N[lang]), lang)

    def test_mirrors_app_js_constants(self):
        js = _read(os.path.join(PUB, "app.js"))
        self.assertIn("var MAIN_SCORE = %d;" % prerender.MAIN_SCORE, js)
        hot = re.search(r"var HOT = \{([^}]*)\}", js).group(1)
        self.assertEqual(set(re.findall(r"(\w+): 1", hot)), prerender.HOT)
        short = re.search(r"var SHORT = \{(.*?)\};", js, re.S).group(1)
        self.assertEqual(dict(re.findall(r"(\w+): '([^']*)'", short)), prerender.SHORT)

    def test_robots_and_sitemap(self):
        robots = _read(os.path.join(PUB, "robots.txt"))
        self.assertNotIn("Disallow", robots)
        self.assertIn("Sitemap: https://otsevo.com/sitemap.xml", robots)
        import xml.etree.ElementTree as ET
        sm = ET.parse(os.path.join(PUB, "sitemap.xml")).getroot()
        ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9", "x": "http://www.w3.org/1999/xhtml"}
        urls = sm.findall("s:url", ns)
        self.assertEqual([u.find("s:loc", ns).text for u in urls][:3],
                         ["https://otsevo.com/", "https://otsevo.com/pl/", "https://otsevo.com/en/"])
        for u in urls[:3]:
            self.assertEqual(len(u.findall("x:link", ns)), 4)

    def test_lang_hint(self):
        js = _read(os.path.join(PUB, "app.js"))
        self.assertIn("Polski? Przejdź do wersji polskiej →", js)
        self.assertIn("English version →", js)
        self.assertIn("otsevo.langhint", js)
        self.assertIn("PAGE_LANG !== 'ru'", js)
        self.assertNotIn("navigator.language || 'ru'", js)  # the page language no longer follows the browser
        self.assertIn('<div class="lang-hint" id="lang-hint" hidden></div>', _read(os.path.join(PUB, "index.html")))
        self.assertIn("подсказку о версии сайта на другом языке", _read(os.path.join(PUB, "legal.html")))

    def test_runtime_strings_match_scripts(self):
        files = {"theme": "theme.js", "help": "tour.js", "login": "account.js", "acc_title": "account.js",
                 "close": "account.js", "support": "support.js"}
        for lang, d in prerender.RUNTIME.items():
            for k, v in d.items():
                self.assertIn("'%s'" % v, _read(os.path.join(PUB, files[k])), (lang, k))

    def test_lang_hint_offers_stored_language(self):
        js = _read(os.path.join(PUB, "app.js"))
        fn = js.split("function renderLangHint()")[1].split("\n  }\n")[0]
        self.assertIn("saved === 'ru'", fn)
        self.assertIn("if (saved === 'pl' || saved === 'en') to = saved;", fn)
        self.assertNotIn("location.assign", fn)  # a hint, never a redirect

    def test_js_paths_absolute(self):
        js = _read(os.path.join(PUB, "app.js"))
        self.assertIn("fetch('/data/'", js)
        self.assertIn("'/calendar.ics'", js)
        self.assertIn("a.href = '/legal' + (lang() === 'ru' ? '' : '-' + lang()) + '.html'", _read(os.path.join(PUB, "account.js")))
        self.assertIn("more.href = '/support' + (lang() === 'ru' ? '' : '-' + lang()) + '.html'", _read(os.path.join(PUB, "support.js")))

    def test_guest_landing(self):
        """Guests (no saved session) see the landing; theme.js gates only the feed page."""
        theme = _read(os.path.join(PUB, "theme.js"))
        self.assertIn("hasAttribute('data-page-lang')", theme)
        self.assertIn("localStorage.getItem('otsevo.session')", theme)
        css = _read(os.path.join(PUB, "style.css"))
        self.assertIn(".gated .landing { display: block;", css)
        self.assertIn(".gated .tabs, .gated .panel", css)
        page = _read(os.path.join(PUB, "index.html"))
        self.assertIn('<section class="landing" id="landing"', page)
        self.assertEqual(page.count("data-login"), 2)
        self.assertIn('href="mailto:daniilstary@gmail.com"', page)
        # live teaser: 3 open + 2 blurred events, counters and the phone sticky button are filled by app.js
        for part in ('id="gate-preview" hidden', 'id="land-pulse" hidden', 'id="land-stats" hidden', 'id="land-sticky"'):
            self.assertIn(part, page)
        app = _read(os.path.join(PUB, "app.js"))
        self.assertIn("miniCard(x, i < 3)", app)
        self.assertIn("function renderLand()", app)

    def test_info_pages_exist_per_language(self):
        for doc in ("about", "legal", "support"):
            for lang in ("pl", "en"):
                page = _read(os.path.join(PUB, "%s-%s.html" % (doc, lang)))
                self.assertIn('<html lang="%s">' % lang, page)
                self.assertIn('hreflang="ru" href="https://otsevo.com/%s.html"' % doc, page)


if __name__ == "__main__":
    unittest.main()
