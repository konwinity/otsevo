"""Offline tests for the collector: parsers and classifiers on small synthetic samples.

Run:  python -m unittest discover -s tests -v      (from the site folder)
"""
import os
import sys
import unittest
from unittest import mock
from datetime import datetime, timezone

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "collector"))
import collect  # noqa: E402
import texts  # noqa: E402
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
import re  # noqa: E402


class Classification(unittest.TestCase):
    CASES = [
        ("Binance Will Delist GLMR, GNS, HEI, MOVR on 2026-12-22", "delisting"),
        ("Notice of Removal of Spot Trading Pairs - 2026-12-18", "delisting"),
        ("Delisting of AIOZUSDT Perpetual Contract", "delisting"),
        ("Binance Futures Will Launch Multiple USDⓈ-Margined TradFi Perpetual Contracts", "deriv_new"),
        ("New listing: XPDUSDT TradFi Perpetual Contract, with up to 100x leverage", "deriv_new"),
        ("Binance Will Add 3 bStocks Tokenized Securities as Collateral Assets", "deriv_change"),
        ("Bybit to Support DYDX (DYDX) v9.11.1 Network Upgrade", "network"),
        ("OKX to support ZIL crypto migration", "network"),
        ("OKX to Perform Scheduled Maintenance on Nitro Spreads", "maintenance"),
        ("VERONA is available for trading!", "listing"),
        ("Binance Exchange Adds New BYD Company Limited Trading Pairs", "listing"),
        ("Update to Bybit's Restricted Counterparty List Following the EU's 22nd Sanctions", "exchange"),
        ("Kraken goes live in the UAE", "exchange"),
    ]

    def test_exchange_titles(self):
        for title, key in self.CASES:
            with self.subTest(title=title):
                self.assertEqual(collect.classify_exchange(title)[1], key)

    def test_promo_filter(self):
        for t in ["RLUSD Hold & Earn Phase 6: Up to 3.75% APR", "How to use Spot Grid Bots on OKX",
                  "The Great Holiday Unwrap: Your Way to Share the 80,000 USDT Reward Pool",
                  "Become an OKX P2P merchant. Earn up to 100 USDT."]:
            self.assertTrue(collect.is_promo(t), t)
        for t in ["Notice of PNUT Delisting", "Binance Will Delist PNUT on 2026-12-16", "STRN is available for trading!"]:
            self.assertFalse(collect.is_promo(t), t)

    def test_upbit(self):
        self.assertEqual(collect.classify_upbit("아하토큰(AHT) 거래지원 종료 안내 (1/18 15:00)")[0], "delisting")
        self.assertEqual(collect.classify_upbit("카바(KAVA) 거래 유의 종목 지정 기간 연장 안내")[0], "warning")
        self.assertEqual(collect.classify_upbit("카바(KAVA) 유의 종목 지정 해제 안내")[1], "warning_off")
        self.assertEqual(collect.tickers_in("아하토큰(AHT) 거래지원 종료"), ["AHT"])


class Time(unittest.TestCase):
    def test_us_dst(self):
        # winter: EST (UTC-5); summer: EDT (UTC-4); switch dates 2027: Mar 14, Nov 7
        self.assertEqual(collect.ny_to_utc(datetime(2026, 12, 18, 9, 30)).hour, 14)
        self.assertEqual(collect.ny_to_utc(datetime(2027, 7, 1, 9, 30)).hour, 13)
        self.assertEqual(collect.us_eastern_offset(datetime(2027, 3, 14, 1, 59)), 5)
        self.assertEqual(collect.us_eastern_offset(datetime(2027, 3, 14, 2, 0)), 4)
        self.assertEqual(collect.us_eastern_offset(datetime(2027, 11, 7, 1, 0)), 4)
        self.assertEqual(collect.us_eastern_offset(datetime(2027, 11, 7, 2, 0)), 5)

    def test_parse_dates(self):
        self.assertEqual(collect.iso(collect.parse_date("Fri, 18 Dec 2026 16:12:39 -0500")), "2026-12-18T21:12:39Z")
        self.assertEqual(collect.parse_date("Friday, December 18, 2026 - 16:19").day, 18)
        self.assertEqual(collect.iso(collect.parse_date("2026-12-18T16:00:22+09:00")), "2026-12-18T07:00:22Z")


HALTS = b"""<?xml version="1.0"?>
<rss xmlns:ndaq="http://www.nasdaqtrader.com/"><channel>
<item><title>ABCD</title><pubDate>Mon, 13 Jul 2027 15:00:00 GMT</pubDate>
<ndaq:HaltDate>07/13/2027</ndaq:HaltDate><ndaq:HaltTime>10:15:00</ndaq:HaltTime>
<ndaq:IssueSymbol>ABCD</ndaq:IssueSymbol><ndaq:IssueName>Abcd Corp</ndaq:IssueName>
<ndaq:Market>NASDAQ</ndaq:Market><ndaq:ReasonCode>LUDP</ndaq:ReasonCode>
<ndaq:ResumptionDate>07/13/2027</ndaq:ResumptionDate><ndaq:ResumptionTradeTime>10:20:00</ndaq:ResumptionTradeTime>
</item></channel></rss>"""


class Halts(unittest.TestCase):
    def test_parse(self):
        items = collect.parse_halts(collect.parse_xml(HALTS))
        self.assertEqual(len(items), 1)
        it = items[0]
        self.assertEqual(it["ts"], "2027-07-13T14:15:00Z")  # EDT => +4
        self.assertIn("LULD", it["label"]["ru"])
        self.assertIn("10:20:00", it["extra"]["en"])
        self.assertEqual(it["tickers"], ["ABCD"])


class Sec(unittest.TestCase):
    def test_8k_items(self):
        label, extra = collect.items_8k(["5.02", "4.02", "9.01"])
        self.assertIn("нельзя доверять", label["ru"])  # 4.02 outranks 5.02
        self.assertIn("5.02", extra["pl"])

    def test_efts(self):
        d = {"hits": {"total": {"value": 2}, "hits": [
            {"_id": "0000000001-26-000001:abc-20261217.htm", "_source": {
                "ciks": ["0000000001"], "display_names": ["Abc Corp  (ABC)  (CIK 0000000001)"],
                "file_date": "2026-12-18", "items": ["3.01", "9.01"], "form": "8-K"}},
            {"_id": "0000000002-26-000002:x.htm", "_source": {
                "ciks": ["0000000002"], "display_names": ["Quiet Inc  (QQ)  (CIK 0000000002)"],
                "file_date": "2026-12-18", "items": ["7.01"], "form": "8-K"}},
            {"_id": "0000320193-26-000003:aapl.htm", "_source": {  # AAPL is covered by sec_edgar
                "ciks": ["0000320193"], "display_names": ["Apple Inc.  (AAPL)  (CIK 0000320193)"],
                "file_date": "2026-12-18", "items": ["1.05"], "form": "8-K"}},
        ]}}
        items = collect.parse_efts(d)
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["tickers"], ["ABC"])
        self.assertEqual(items[0]["url"], "https://www.sec.gov/Archives/edgar/data/1/000000000126000001/abc-20261217.htm")
        self.assertTrue(items[0]["date_only"])

    def test_form4(self):
        xml = b"""<ownershipDocument><issuer><issuerTradingSymbol>ABC</issuerTradingSymbol></issuer>
        <reportingOwner><reportingOwnerId><rptOwnerName>DOE JOHN</rptOwnerName></reportingOwnerId>
        <reportingOwnerRelationship><isOfficer>1</isOfficer><officerTitle>CFO</officerTitle></reportingOwnerRelationship></reportingOwner>
        <nonDerivativeTable>
          <nonDerivativeTransaction><transactionCoding><transactionCode>S</transactionCode></transactionCoding>
            <transactionAmounts><transactionShares><value>1000</value></transactionShares>
            <transactionPricePerShare><value>120.5</value></transactionPricePerShare></transactionAmounts></nonDerivativeTransaction>
          <nonDerivativeTransaction><transactionCoding><transactionCode>S</transactionCode></transactionCoding>
            <transactionAmounts><transactionShares><value>1000</value></transactionShares>
            <transactionPricePerShare><value>119.5</value></transactionPricePerShare></transactionAmounts></nonDerivativeTransaction>
          <nonDerivativeTransaction><transactionCoding><transactionCode>F</transactionCode></transactionCoding>
            <transactionAmounts><transactionShares><value>50</value></transactionShares>
            <transactionPricePerShare><value>120</value></transactionPricePerShare></transactionAmounts></nonDerivativeTransaction>
        </nonDerivativeTable></ownershipDocument>"""
        f4 = collect.parse_form4(xml)
        self.assertEqual(f4["key"], "f_4_sell")
        self.assertEqual(f4["shares"], 2000)
        self.assertAlmostEqual(f4["price"], 120.0)
        label, extra = collect.form4_item_texts(f4)
        self.assertIn("продал", label["ru"])
        self.assertIn("Doe John (CFO)", extra["en"])
        self.assertIn("2 000", extra["ru"])

    def test_form4_awards_only(self):
        xml = b"""<ownershipDocument><nonDerivativeTable><nonDerivativeTransaction>
        <transactionCoding><transactionCode>A</transactionCode></transactionCoding>
        <transactionAmounts><transactionShares><value>10</value></transactionShares></transactionAmounts>
        </nonDerivativeTransaction></nonDerivativeTable></ownershipDocument>"""
        self.assertEqual(collect.parse_form4(xml)["key"], "f_4_other")


class Pages(unittest.TestCase):
    def test_fomc(self):
        page = ('<h4>2027 FOMC Meetings</h4>'
                '<div class="fomc-meeting__month col"><strong>January</strong></div> <div class="fomc-meeting__date col">26-27</div>'
                '<div class="fomc-meeting__month col"><strong>March</strong></div> <div class="fomc-meeting__date col">16-17*</div>'
                '<div class="fomc-meeting__month col"><strong>Apr/May</strong></div> <div class="fomc-meeting__date col">30-1</div>'
                '<div class="fomc-meeting__month col"><strong>August</strong></div> <div class="fomc-meeting__date col">22 (notation vote)</div>')
        cal = collect.parse_fomc(page)
        self.assertEqual([c["date"] for c in cal], ["2027-01-27", "2027-03-17", "2027-05-01"])
        self.assertIn("прогнозы", cal[1]["label"]["ru"])

    def test_ecb(self):
        page = ('<dl><dt> 03/02/2027 </dt><dd> Governing Council of the ECB: monetary policy meeting in Frankfurt (Day 1)<br> </dd>'
                '<dt> 04/02/2027 </dt><dd> Governing Council of the ECB: monetary policy meeting in Frankfurt (Day 2), followed by press conference </dd>'
                '<dt> 10/02/2027 </dt><dd> General Council meeting </dd></dl>')
        self.assertEqual([c["date"] for c in collect.parse_ecb(page)], ["2027-02-04"])


class Spikes(unittest.TestCase):
    def test_flat(self):
        vols = [100.0] * 200
        sp = collect.robust_spike(vols)
        self.assertEqual(sp["ratio"], 1.0)
        self.assertEqual(sp["streak"], 0)
        self.assertEqual(len(sp["hist"]), collect.HIST_HOURS)

    def test_streak(self):
        base = [100.0 + (i % 7) for i in range(200)]
        vols = [500.0, 480.0, 450.0] + base  # newest first: 3 hot hours
        sp = collect.robust_spike(vols)
        self.assertGreater(sp["z"], 3)
        self.assertEqual(sp["streak"], 3)

    def test_too_short(self):
        self.assertIsNone(collect.robust_spike([1.0] * 10))


class Texts(unittest.TestCase):
    def test_all_templates_have_three_languages(self):
        for table in (texts.T, texts.ITEMS_8K, texts.HALT_REASONS, texts.SOURCE_NAMES):
            for k, v in table.items():
                self.assertEqual(len(v), 3, k)
                self.assertTrue(all(s.strip() for s in v), k)

    def test_every_source_named(self):
        ids = [s[0] for s in collect.FEED_SOURCES + collect.MARKET_SOURCES]
        for sid in ids:
            self.assertIn(sid, texts.SOURCE_NAMES)

    def test_rss_is_valid_xml(self):
        it = collect.item("sec_press", datetime(2026, 12, 18, tzinfo=timezone.utc), "reg", "regulator",
                          texts.tr("sec_press"), "SEC <b>fines</b> & co", "https://www.sec.gov/x")
        raw = collect.build_rss([it], "https://example.org/")
        root = collect.parse_xml(raw)
        self.assertEqual(root.find("channel/item/title").text, "SEC (США): пресс-релиз: SEC fines & co")

    def test_unsafe_urls_dropped(self):
        it = collect.item("x", datetime(2026, 1, 1, tzinfo=timezone.utc), "crypto", "exchange", texts.tr("exchange"),
                          "t", "javascript:alert(1)")
        self.assertEqual(it["url"], "")


class Impact(unittest.TestCase):
    """Every impact key the collector can emit has a "what it may lead to" text in all 3 languages."""

    @staticmethod
    def tables():
        import re
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "public", "impact.js")
        with open(path, encoding="utf-8") as fh:
            src = fh.read()
        out = {}
        for lang in texts.LANGS:
            block = re.search(lang + r": \{(.*?)\n    \}", src, re.S).group(1)
            out[lang] = set(re.findall(r"^\s+'?([\w:. -]+?)'?: '", block, re.M))
        return out

    def test_same_keys_in_all_languages(self):
        t = self.tables()
        self.assertGreater(len(t["ru"]), 60)
        self.assertEqual(t["ru"], t["pl"])
        self.assertEqual(t["ru"], t["en"])

    def test_emitted_keys_resolve(self):
        keys = self.tables()["ru"]
        emitted = ["listing", "delisting", "warning", "warning_off", "deriv_new", "deriv_change", "network",
                   "maintenance", "deposit", "exchange", "cb_disabled", "hack", "halt", "filing", "insider",
                   "regulator", "enforcement", "macro", "f_4_buy", "f_4_sell", "f_4_other",
                   "status", "depeg", "bea"]
        emitted += ["halt:" + c for c in texts.HALT_REASONS]
        emitted += ["8k:" + c for c in collect.CRITICAL_8K]
        emitted += ["form:" + f for f in collect.FORMS if f != "8-K"]
        for k in emitted:
            self.assertTrue(k in keys or k.split(":")[0] in keys, k)
        for c in collect.CRITICAL_8K:  # critical 8-K items must have their own specific text
            self.assertIn("8k:" + c, keys)

    def test_short_one_or_two_sentences(self):
        import re
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "public", "impact.js")
        with open(path, encoding="utf-8") as fh:
            texts_ = re.findall(r": '([^']+)',?\n", fh.read())
        self.assertGreater(len(texts_), 200)
        for t in texts_:
            self.assertLessEqual(len(re.findall(r"[.!?](?:\s|$)", t)), 2, t)
            self.assertLessEqual(len(t), 160, t)

    def test_items_carry_impact(self):
        it = collect.item("bybit", datetime(2026, 1, 1, tzinfo=timezone.utc), "crypto", "delisting",
                          texts.tr("delisting"), "Delisting of X", "https://example.com")
        self.assertEqual(it["impact"], "delisting")
        codes = ["2.02", "4.02", "9.01"]
        self.assertEqual(collect.main_8k(codes), "4.02")


class NewSources(unittest.TestCase):
    def test_nyse_skips_nasdaq_and_maps_reason(self):
        d = {"results": {"tradeHalts": [
            {"formatedHaltDate": "2026-07-01", "formatedHaltTime": "10:00:00", "symbol": "AAA", "issuerName": "A Inc",
             "sourceExchange": "Nasdaq", "reason": "News Pending"},
            {"formatedHaltDate": "2026-07-01", "formatedHaltTime": "10:00:00", "symbol": "BBB", "issuerName": "B Corp",
             "sourceExchange": "NYSE", "reason": "News Pending", "formatedResumptionDate": None}]}}
        out = collect.parse_nyse_halts(d)
        self.assertEqual([i["tickers"] for i in out], [["BBB"]])
        self.assertEqual(out[0]["impact"], "halt:T1")
        self.assertEqual(out[0]["ts"], "2026-07-01T14:00:00Z")  # EDT = UTC-4



class Importance(unittest.TestCase):
    def mk(self, source, kind, impact, title="X", tickers=(), **kw):
        it = collect.item(source, datetime(2026, 7, 1, tzinfo=timezone.utc), "us", kind, texts.tr("f_8-K"), title,
                          "https://www.sec.gov/x", list(tickers), impact=impact)
        it.update(kw)
        return collect.score_item(it, collect.MAJOR_COINS)

    def test_ceo_exit_big_vs_small(self):
        self.assertEqual(self.mk("sec_edgar", "filing", "8k:ceo", tickers=["NVDA"]), (95, "down"))
        self.assertEqual(self.mk("sec_market", "filing", "8k:ceo", tickers=["ABCD"]), (75, "down"))

    def test_main_examples(self):
        self.assertGreaterEqual(self.mk("sec_edgar", "filing", "8k:1.03", tickers=["INTC"])[0], 90)
        self.assertGreaterEqual(self.mk("defillama", "hack", "hack", amount=150e6)[0], 90)
        self.assertLess(self.mk("defillama", "hack", "hack", amount=2e6)[0], 90)
        self.assertEqual(self.mk("fed", "macro", "macro", title="Federal Reserve issues FOMC statement")[0], 100)
        self.assertLess(self.mk("ecb", "macro", "macro", title="Philip R. Lane: The December monetary policy decision")[0], 90)
        self.assertGreaterEqual(self.mk("binance", "delisting", "delisting", tickers=["ETC"])[0], 90)
        self.assertLess(self.mk("binance", "listing", "listing", title="Binance Adds New JPY Spot Trading Pairs")[0], 90)
        self.assertLess(self.mk("upbit", "warning", "warning", title="카바(KAVA) 거래 유의 종목 지정 기간 연장 안내")[0], 90)
        self.assertLess(self.mk("nasdaq_halts", "halt", "halt:M1", tickers=["ZBAO"])[0], 90)

    def test_ceo_query_uses_exact_phrases(self):
        self.assertIn('"step down as chief executive officer"', collect.CEO_QUERY)
        self.assertNotIn(" AND ", collect.CEO_QUERY)


class Assets(unittest.TestCase):
    def test_pages_load_same_asset_version(self):
        """index/about/legal must reference style.css and scripts with one shared ?v= so browsers never mix old and new."""
        import re
        pub = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "public")
        versions = set()
        for page in ("index.html", "about.html", "legal.html", "support.html"):
            with open(os.path.join(pub, page), encoding="utf-8") as fh:
                html = fh.read()
            refs = re.findall(r'(?:src|href)="((?:style\.css|theme\.js|impact\.js|app\.js|support\.js|config\.js)[^"]*)"', html)
            self.assertTrue(refs, page)
            for r in refs:
                self.assertIn("?v=", r, page)
                versions.add(r.split("?v=")[1])
        self.assertEqual(len(versions), 1, versions)


class ReviewFixes(unittest.TestCase):
    """Regressions for bugs found in the code review (2026-12-22)."""

    def test_clean_strips_escaped_html_and_illegal_chars(self):
        out = collect.clean("&lt;img src=https://evil/p.gif&gt; ok\x01 \ud800 a < b")
        self.assertNotIn("<", out)
        self.assertNotIn(">", out)
        self.assertNotIn("\x01", out)
        self.assertIn("ok", out)

    def test_clean_is_fast_on_hostile_input(self):
        import time
        t0 = time.monotonic()
        collect.clean("<" * 200000)
        self.assertLess(time.monotonic() - t0, 1.0)

    def test_promo_filter_keeps_april_delistings(self):
        self.assertFalse(collect.is_promo("Delisting of XYZ on Apr 10"))
        self.assertFalse(collect.is_promo("Notice on APR changes and delisting of ABC"))
        self.assertTrue(collect.is_promo("Earn up to 12% APY on USDT"))

    def test_tickers_from_comma_lists(self):
        self.assertEqual(collect.tickers_in("Binance Will Delist ETC, ONT and ZIL on 2026-12-24"), ["ETC", "ONT", "ZIL"])
        self.assertEqual(collect.tickers_in("Power Protocol (POWER) Listed on KuCoin"), ["POWER"])

    def test_ceo_hits_need_item_502_and_dedupe_by_filing(self):
        hit = lambda doc, items: {"_id": "0000000000-26-000001:" + doc, "_source": {
            "items": items, "ciks": ["0000000001"], "display_names": ["X Corp  (XX)  (CIK 0000000001)"],
            "file_date": "2026-12-01"}}
        d = {"hits": {"hits": [hit("ex99.htm", ["1.01", "9.01"])]}}
        self.assertEqual(collect.parse_efts(d, ceo=True), [])
        d = {"hits": {"hits": [hit("ex99.htm", ["5.02"]), hit("form8k.htm", ["5.02"])]}}
        self.assertEqual(len(collect.parse_efts(d, ceo=True)), 1)

    def test_prev_items_are_validated(self):
        good = collect.item("bybit", datetime(2026, 12, 1, tzinfo=timezone.utc), "crypto", "listing",
                            texts.tr("listing"), "A (AAA)", "https://example.com/a")
        bad = dict(good, id="0123456789abcdef", url="javascript:alert(1)", title="<b>x</b>")
        junk = [{"source": "nope"}, "x", None, dict(good, ts="yesterday")]
        out = collect.valid_prev_items([good, bad] + junk)
        self.assertEqual(len(out), 2)
        self.assertEqual(out[1]["url"], "")
        self.assertNotIn("<", out[1]["title"])

    def test_scoring_no_false_signals(self):
        mk = Importance.mk
        self.assertEqual(mk(self, "fed_enf", "enforcement", "enforcement",
                            title="Federal Reserve Board announces termination of enforcement action with X Bank")[1], None)
        self.assertEqual(mk(self, "binance", "delisting", "delisting", title="Binance Futures Will Delist XUSDT Perpetual")[1], None)
        self.assertEqual(mk(self, "sec_market", "filing", "8k:3.01", codes=["2.01", "3.01", "5.01"]), (60, None))
        self.assertEqual(mk(self, "cb_status", "exchange", "status", title="Scheduled Maintenance - Pro Prop Trading")[1], None)
        self.assertEqual(mk(self, "defillama", "hack", "hack", amount=0), (40, None))
        self.assertEqual(mk(self, "upbit", "delisting", "delisting", title="아하토큰(AHT) 거래지원 종료 안내"), (95, "down"))

    def test_nyse_regulatory_concern_is_not_sec_suspension(self):
        self.assertEqual(collect.NYSE_REASONS["regulatory concern"], "H11")

    def test_bounded_decompression(self):
        import zlib
        bomb = zlib.compress(b"\0" * (collect.MAX_BYTES + 10))
        with self.assertRaises(ValueError):
            collect._inflate(bomb, zlib.MAX_WBITS)


class Accounts(unittest.TestCase):
    """Optional Supabase accounts: no secret key can reach the site, CSP stays consistent."""

    def setUp(self):
        sys.path.insert(0, os.path.join(ROOT, "tools"))
        import set_supabase
        self.mod = set_supabase

    def test_only_public_keys_accepted(self):
        import base64, json as js
        jwt = lambda role: "eyJhbGciOiJIUzI1NiJ9." + base64.urlsafe_b64encode(js.dumps({"role": role}).encode()).decode().rstrip("=") + ".sig"
        self.assertTrue(self.mod.is_public_key(jwt("anon")))
        self.assertFalse(self.mod.is_public_key(jwt("service_role")))
        self.assertFalse(self.mod.is_public_key("sb_secret_abcdefghijklmnop"))
        self.assertTrue(self.mod.is_public_key("sb_publishable_abcdefghijklmnop"))

    def test_config_has_no_secret(self):
        with open(os.path.join(ROOT, "public", "config.js"), encoding="utf-8") as fh:
            cfg = fh.read()
        self.assertNotIn("sb_secret_", cfg)
        self.assertNotIn("service_role", cfg.split("*/", 1)[1])

    def test_csp_connect_src_same_everywhere(self):
        found = set()
        for rel in self.mod.CSP_FILES:
            with open(os.path.join(ROOT, rel), encoding="utf-8") as fh:
                found |= set(self.mod.CONNECT.findall(fh.read()))
        self.assertEqual(len(found), 1, found)
        with open(os.path.join(ROOT, "public", "config.js"), encoding="utf-8") as fh:
            url = re.search(r"supabaseUrl: '([^']*)'", fh.read()).group(1)
        self.assertEqual(found.pop().strip(), ("connect-src 'self' " + url).strip())

    def test_schema_protects_plan(self):
        with open(os.path.join(ROOT, "supabase", "schema.sql"), encoding="utf-8") as fh:
            sql = fh.read()
        self.assertIn("enable row level security", sql)
        self.assertIn("grant update (settings)", sql)
        self.assertNotRegex(sql, r"grant update \([^)]*plan")


class HostileSources(unittest.TestCase):
    """Security review 2 (2026-12-22): a hostile or broken source must not break the site."""

    def test_nan_and_surrogates_do_not_break_json(self):
        import json as js
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            collect.write_json(d, "x.json", {"a": float("nan"), "b": [float("inf")], "c": "\ud800ok"})
            with open(os.path.join(d, "x.json"), encoding="utf-8") as fh:
                out = js.loads(fh.read())
        self.assertIsNone(out["a"])
        self.assertIsNone(out["b"][0])

    def test_item_cleans_every_string(self):
        it = collect.item("bybit", datetime(2026, 12, 1, tzinfo=timezone.utc), "crypto", "listing",
                          {"ru": "a\x01<b>", "pl": "x", "en": "y"}, "T", "https://e.com/a b",
                          ["AB\ud800"], {"en": "1.01 \x01 x"})
        self.assertEqual(it["url"], "")
        self.assertNotIn("\x01", it["label"]["ru"] + it["extra"]["en"])
        self.assertNotIn("<", it["label"]["ru"])

    def test_safe_url_rejects_tricks(self):
        for u in ("javascript:alert(1)", "http://x.com", 'https://x.com/"onmouseover=1', "https://x.com/<s>",
                  "https://x.com/\x01"):
            self.assertEqual(collect.safe_url(u), "", u)
        self.assertEqual(collect.safe_url(" https://x.com/a?b=1 "), "https://x.com/a?b=1")

    def test_utf16_xml_rejected(self):
        raw = '<?xml version="1.0"?><!DOCTYPE r [<!ENTITY a "x">]><r>&a;</r>'.encode("utf-16-le")
        with self.assertRaises(ValueError):
            collect.parse_xml(raw)

    def test_regexes_stay_fast(self):
        import time
        t0 = time.monotonic()
        collect.is_promo("1" * 20000)
        collect.parse_ecb("<dt>01/01/2026</dt><dd>" * 10000)
        self.assertLess(time.monotonic() - t0, 2.0)

    def test_broken_previous_items_are_dropped(self):
        good = collect.item("bybit", datetime(2026, 12, 1, tzinfo=timezone.utc), "crypto", "listing",
                            texts.tr("listing"), "A (AAA)", "https://example.com/a")
        out = collect.valid_prev_items([dict(good, kind=None), dict(good, amount="lots"), dict(good, market="x"),
                                        dict(good)])
        self.assertEqual(len(out), 2)
        self.assertNotIn("amount", out[0])

    def test_workflow_least_privilege(self):
        with open(os.path.join(ROOT, ".github", "workflows", "update.yml"), encoding="utf-8") as fh:
            wf = fh.read()
        self.assertIn("permissions: {}", wf)
        self.assertIn("persist-credentials: false", wf)
        self.assertEqual(re.findall(r"uses: [\w./-]+@v\d", wf), [])  # actions pinned to commit SHAs



class Calendar(unittest.TestCase):
    def test_ics_escapes_and_folds(self):
        cal = [{"date": "2027-01-27", "bank": "fed", "label": {"ru": "ФРС; решение, ставка", "en": "Fed"},
                "url": "https://www.federalreserve.gov/x"},
               {"date": "bad-date", "bank": "ecb", "label": {"ru": "x"}, "url": "javascript:alert(1)"}]
        out = collect.build_ics(cal).decode("utf-8")
        self.assertTrue(out.startswith("BEGIN:VCALENDAR\r\n") and out.endswith("END:VCALENDAR\r\n"))
        self.assertEqual(out.count("BEGIN:VEVENT"), 1)  # broken date skipped
        self.assertIn("DTSTART;VALUE=DATE:20270127", out)
        self.assertIn("ФРС\\; решение\\, ставка", out)
        self.assertNotIn("javascript", out)
        self.assertTrue(all(len(line.encode("utf-8")) <= 75 for line in out.split("\r\n")))

    def test_prev_first_seen_validated(self):
        item = {"id": "0123456789abcdef", "ts": "2026-12-20T10:00:00Z", "source": "binance", "kind": "listing",
                "market": "crypto", "title": "x", "url": "https://www.binance.com/", "label": {"ru": "Листинг"},
                "first_seen": "<script>"}
        out = collect.valid_prev_items([item])
        self.assertEqual(len(out), 1)
        self.assertNotIn("first_seen", out[0])


class ImpactMore(unittest.TestCase):
    """impact-more.js ("what to watch") covers every impact key in all 3 languages and adds no unknown keys."""

    @staticmethod
    def keys(lang):
        path = os.path.join(ROOT, "public", "impact-more.js")
        with open(path, encoding="utf-8") as fh:
            src = fh.read()
        block = re.search(r"var " + lang + r" = \{(.*?)\n  \};", src, re.S).group(1)
        out = set(re.findall(r"^\s+'?([\w:. -]+?)'?: '", block, re.M))
        out |= set(re.findall(lang + r"\['([^']+)'\] = ", src))
        return out

    def test_same_keys_and_coverage(self):
        main = Impact.tables()["ru"]
        ru = self.keys("ru")
        self.assertEqual(ru, self.keys("pl"))
        self.assertEqual(ru, self.keys("en"))
        self.assertTrue(ru <= main, ru - main)
        for k in main:  # every short text has a "what to watch" (exact key or its group)
            self.assertTrue(k in ru or k.split(":")[0] in ru, k)

    def test_no_advice_words(self):
        path = os.path.join(ROOT, "public", "impact-more.js")
        with open(path, encoding="utf-8") as fh:
            src = fh.read().lower()
        for w in ("покупайте", "продавайте", "гарантир", "buy now", "sell now", "kupuj", "sprzedawaj"):
            self.assertNotIn(w, src)


class TelegramFallback(unittest.TestCase):
    """Exchange API refused -> official Telegram channel: keep real notices, drop ads and known titles."""

    def post(self, n, text):
        return ('<div class="tgme_widget_message_wrap x"><div class="tgme_widget_message_text js" dir="auto">'
                f'{text}</div><a class="tgme_widget_message_date" href="https://t.me/Chan/{n}">'
                '<time datetime="2026-12-23T11:00:01+00:00"></time></a></div>')

    def test_filters(self):
        page = (self.post(1, "<b>New Perpetual Contract Listing: ABCUSDT, XYZUSDT</b>")
                + self.post(2, "We have launched a 438K USDC pool just for you on Hold-to-Earn")
                + self.post(3, "Bybit will delist the following spot trading pairs: FOO/USDT")
                + self.post(4, "Old already known delisting of BAR/USDT spot pair"))
        prev = collect.PREV.get("feed.json")
        collect.PREV["feed.json"] = {"items": [{"source": "bybit", "title": "Old already known delisting of BAR/USDT spot pair"}]}
        try:
            with mock.patch.object(collect, "fetch_text", return_value=page):
                out = collect.tg_exchange("bybit", "Chan")
        finally:
            collect.PREV["feed.json"] = prev
        self.assertEqual([i["impact"] for i in out], ["deriv_new", "delisting"])
        self.assertEqual(out[0]["url"], "https://t.me/Chan/1")


class CoinbasePairs(unittest.TestCase):
    """Pair that comes online after being offline is a listing; events of one pair never share an id."""

    def run_with(self, prev, now):
        old = collect.PREV.get("coinbase_products.json")
        collect.PREV["coinbase_products.json"] = prev
        try:
            with mock.patch.object(collect, "fetch_json", return_value=now):
                return collect.src_coinbase_pairs()[0]
        finally:
            collect.PREV["coinbase_products.json"] = old

    def test_transitions(self):
        out = self.run_with({"AAA-USD": {"status": "offline", "disabled": False},
                             "BBB-USD": {"status": "online", "disabled": False},
                             "CCC-USD": {"status": "online", "disabled": False}},
                            [{"id": "AAA-USD", "status": "online", "trading_disabled": False},
                             {"id": "BBB-USD", "status": "delisted", "trading_disabled": False},
                             {"id": "CCC-USD", "status": "online", "trading_disabled": True}])
        self.assertEqual(sorted(i["kind"] for i in out), ["delisting", "exchange", "listing"])
        self.assertEqual(len({i["id"] for i in out}), 3)

    def test_same_pair_events_differ(self):
        a = collect.item("coinbase_pairs", collect.NOW, "crypto", "listing", {}, "X-USD", "https://e.x/X", key="|listing|d")
        b = collect.item("coinbase_pairs", collect.NOW, "crypto", "delisting", {}, "X-USD", "https://e.x/X", key="|delisting|d")
        self.assertNotEqual(a["id"], b["id"])

    def test_press_releases_not_collapsed(self):
        self.assertNotIn("sec_press", collect.SEC_FILINGS)
        self.assertNotIn("sec_susp", collect.SEC_FILINGS)


class Support(unittest.TestCase):
    """Voluntary support: links allow-listed, never a paywall, strings in all three languages."""
    PUB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "public")

    def _read(self, name):
        with open(os.path.join(self.PUB, name), encoding="utf-8") as fh:
            return fh.read()

    def test_config_links_allowlisted(self):
        import re
        cfg = self._read("config.js")
        block = re.search(r"support:\s*Object\.freeze\(\{(.*?)\}\)", cfg, re.S)
        self.assertTrue(block)
        for url in re.findall(r"'([^']*)'", block.group(1)):
            if url:
                self.assertRegex(url, r"^https://(www\.)?(ko-fi\.com|buycoffee\.to|liberapay\.com|buy\.stripe\.com)/")

    def test_no_html_sinks_and_i18n_parity(self):
        import re
        js = self._read("support.js")
        for sink in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write", "eval("):
            self.assertNotIn(sink, js)
        langs = {}
        for lang in ("ru", "pl", "en"):
            m = re.search(r"\n    %s: \{(.*?) acc: \{" % lang, js, re.S)
            self.assertTrue(m, lang)
            langs[lang] = sorted(re.findall(r"(?:^|[{,])\s*(\w+): '", m.group(1)))
        self.assertEqual(langs["ru"], langs["pl"])
        self.assertEqual(langs["ru"], langs["en"])

    def test_pages_and_privacy(self):
        self.assertIn("support.html", self._read("sitemap.xml"))
        self.assertIn('id="support-card"', self._read("index.html"))
        legal = self._read("legal.html")
        self.assertIn("support.html", legal)
        self.assertIn("напоминание о поддержке", legal)
        page = self._read("support.html")
        self.assertIn("require-trusted-types-for 'script'", page)
        self.assertNotIn("style=", page)
        self.assertIn("Не инвестиционная рекомендация", page)



class WorldSources(unittest.TestCase):
    """RSS 1.0 (RDF) parsing and the keep-filters of the non-US/EU regulators and central banks."""
    RDF = (b'<?xml version="1.0"?><rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#" '
           b'xmlns="http://purl.org/rss/1.0/" xmlns:dc="http://purl.org/dc/elements/1.1/">'
           b'<channel rdf:about="https://example.org/"><title>Press</title></channel>'
           b'<item rdf:about="https://www.bankofcanada.ca/2026/12/fad/"><title>Bank of Canada raises the policy rate to 2%</title>'
           b'<link>https://www.bankofcanada.ca/2026/12/fad/</link><dc:date>2026-12-09T09:45:00-05:00</dc:date></item>'
           b'<item rdf:about="https://www.bankofcanada.ca/2026/12/x/"><title>Governor\'s Challenge finalists</title>'
           b'<link>https://www.bankofcanada.ca/2026/12/x/</link><dc:date>2026-12-01T10:00:00-05:00</dc:date></item>'
           b'</rdf:RDF>')

    def rss(self, *titles):
        items = "".join(f"<item><title>{t}</title><link>https://example.org/{n}</link>"
                        f"<pubDate>Tue, 29 Dec 2026 10:00:00 GMT</pubDate></item>" for n, t in enumerate(titles))
        return collect.parse_xml(f"<rss><channel>{items}</channel></rss>".encode())

    def run_src(self, sid, root):
        fn = {n: f for n, _, f in collect.FEED_SOURCES}[sid]
        with mock.patch.object(collect, "fetch_xml", return_value=root):
            return [i["title"] for i in fn()]

    def test_rdf_items(self):
        got = list(collect.rss_items(collect.parse_xml(self.RDF)))
        self.assertEqual(len(got), 2)
        self.assertEqual(got[0][1], "https://www.bankofcanada.ca/2026/12/fad/")
        self.assertEqual(got[0][2], datetime(2026, 12, 9, 14, 45, tzinfo=timezone.utc))
        with mock.patch.object(collect, "fetch_xml", return_value=collect.parse_xml(self.RDF)):
            out = {n: f for n, _, f in collect.FEED_SOURCES}["boc"]()
        self.assertEqual([i["title"] for i in out], ["Bank of Canada raises the policy rate to 2%"])
        self.assertEqual(collect.score_item(out[0], set()), (80, "move"))

    def test_keep_filters(self):
        self.assertEqual(self.run_src("hkma", self.rss(
            "Monetary Authority takes disciplinary action against RD Wallet Technologies Limited",
            "Statistics of Stored Value Facilities (SVF) Schemes Issued by SVF Licensees",
            "Exchange Fund Bills Tender Results", "Launch of CMU Digital Asset Platform", "HKMA Bulletin")),
            ["Monetary Authority takes disciplinary action against RD Wallet Technologies Limited",
             "Launch of CMU Digital Asset Platform"])
        self.assertEqual(self.run_src("sfc_hk", self.rss("SFC bans Xu Tao for 21 months", "New speech by Elisa Ng: Keynote")),
                         ["SFC bans Xu Tao for 21 months"])
        self.assertEqual(self.run_src("fsb", self.rss("FSB consults on stablecoin metrics",
                                                      "Introductory remarks by the Chair at the FSB event")),
                         ["FSB consults on stablecoin metrics"])
        self.assertEqual(self.run_src("rbnz", self.rss("OCR held at 2.75%", "RBNZ leaders visit Dunedin")), ["OCR held at 2.75%"])

    def test_snb_title_date_dropped(self):
        titles = self.run_src("snb", self.rss("2026-12-10 - Monetary policy assessment of 10 December 2026",
                                              "2026-12-14 - 2026 Carl Menger Award"))
        self.assertEqual(titles, ["Monetary policy assessment of 10 December 2026"])

    def test_names_everywhere(self):
        with open(os.path.join(ROOT, "public", "app.js"), encoding="utf-8") as fh:
            app = fh.read()
        for sid in ("sfc_hk", "hkma", "fsa_jp", "boc", "snb", "rbnz", "fsb", "bis"):
            with self.subTest(sid=sid):
                self.assertIn(sid, texts.SOURCE_NAMES)
                self.assertEqual(len(collect.tr(sid)), 3)
                self.assertIn(sid + ": '", app)

if __name__ == "__main__":
    unittest.main()
