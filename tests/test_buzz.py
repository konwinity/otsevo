"""Offline tests for the «Обсуждают» layer (collector/buzz.py) on synthetic samples."""
import json
import os
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "collector"))
import buzz  # noqa: E402
import collect  # noqa: E402

NOW = datetime(2026, 12, 25, 12, 0, tzinfo=timezone.utc)
_n = [0]


def a(pub, title, hours_ago=1, via="rss"):
    _n[0] += 1
    return buzz.art(pub, via, title, f"https://example.com/{pub}/{_n[0]}", NOW - timedelta(hours=hours_ago))


NOISE = [a("decrypt", f"Unrelated story number {i} about gaming tokens and NFTs", 5) for i in range(5)] + \
        [a("cnbc", "Oil prices climb as OPEC weighs output cut", 3), a("ft", "European shares edge higher on bank results", 4)]


class Clustering(unittest.TestCase):
    def test_two_independent_publishers_make_a_story(self):
        arts = NOISE + [a("cointelegraph", "Russia's largest bank Sberbank rolls out crypto trading", 2),
                        a("wublockchain", "Sberbank, largest bank in Russia, officially launches crypto trading", 1, "tg")]
        out = buzz.cluster(arts, [])
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]["n"], 2)
        self.assertIn("Sberbank", out[0]["title"])
        self.assertIsNone(out[0]["official"])

    def test_one_publisher_twice_is_not_enough(self):
        arts = NOISE + [a("cointelegraph", "Sberbank rolls out crypto trading for clients", 2),
                        a("cointelegraph", "Sberbank officially launches crypto trading", 1, "tg")]
        self.assertEqual(buzz.cluster(arts, []), [])

    def test_far_apart_in_time_is_not_one_story(self):
        arts = NOISE + [a("cointelegraph", "Sberbank rolls out crypto trading for clients", 60),
                        a("theblock", "Sberbank launches crypto trading for clients", 1)]
        self.assertEqual(buzz.cluster(arts, []), [])

    def test_different_stories_stay_apart(self):
        arts = NOISE + [a("cointelegraph", "OCC weighs easing stablecoin rules ahead of GENIUS Act rollout", 2),
                        a("watcherguru", "US Treasury officially finalizes rules for state regulation of crypto", 1, "tg")]
        self.assertEqual(buzz.cluster(arts, []), [])

    def test_official_confirmation_is_attached(self):
        arts = NOISE + [a("theblock", "Binance to delist GLMR and MOVR next week", 3),
                        a("decrypt", "Binance will delist GLMR, MOVR tokens", 2)]
        off = [collect.item("binance", NOW - timedelta(hours=4), "crypto", "delisting", {"ru": "x"},
                            "Binance Will Delist GLMR, GNS, MOVR on 2026-12-29", "https://www.binance.com/en/support/x")]
        out = buzz.cluster(arts, off)
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]["official"]["source"], "binance")

    def test_hype_prefix_and_flags_removed(self):
        self.assertEqual(a("x", "JUST IN: 🇺🇸 Trump says the Fed is the problem")["title"], "Trump says the Fed is the problem")

    def test_unsafe_links_dropped(self):
        self.assertEqual(buzz.art("x", "rss", "t", "javascript:alert(1)", NOW)["url"], "")


class Telegram(unittest.TestCase):
    PAGE = ('<div class="tgme_widget_message_wrap js-widget_message_wrap"><div class="tgme_widget_message_text js-message_text" '
            'dir="auto">🚨 <b>JUST IN:</b> Sberbank launches crypto trading<br/><br/>more text <a href="x">link</a></div>'
            '<a class="tgme_widget_message_date" href="https://t.me/somechannel/123"><time datetime="2026-12-25T10:00:00+00:00" '
            'class="time">10:00</time></a></div>'
            '<div class="tgme_widget_message_wrap js-widget_message_wrap"><div class="tgme_widget_message_text" dir="auto">ok</div>'
            '</div>')

    def test_parse(self):
        out = buzz.parse_telegram(self.PAGE, "wublockchain")
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]["title"], "Sberbank launches crypto trading")
        self.assertEqual(out[0]["url"], "https://t.me/somechannel/123")
        self.assertEqual(out[0]["ts"], "2026-12-25T10:00:00Z")


class Run(unittest.TestCase):
    def test_run_survives_bad_previous_state_and_failed_sources(self):
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "buzz_raw.json"), "w", encoding="utf-8") as fh:
                json.dump({"articles": [1, {"ts": 5}, {"id": "x", "ts": "2026-12-25T11:00:00Z", "url": "javascript:x",
                                                       "pub": "p", "title": "t"}], "status": "bad"}, fh)
            res = {"rss:theblock": ("ok", [a("theblock", "Sberbank launches crypto trading for clients", 2)], None),
                   "rss:decrypt": ("ok", NOISE, None),
                   "tg:wublockchain": ("ok", [a("wublockchain", "Sberbank rolls out crypto trading", 1, "tg")], None),
                   "reddit": ("error", None, "no keys")}
            st = buzz.run(d, res, [], NOW)
            with open(os.path.join(d, "buzz.json"), encoding="utf-8") as fh:
                out = json.load(fh)
        self.assertEqual(len(out["items"]), 1)
        self.assertEqual(len(st), len(buzz.SOURCES))
        self.assertNotIn("reddit", {s["id"] for s in st})  # hidden until the OAuth key is configured

    def test_buzz_never_enters_main_feed(self):
        self.assertFalse({s[0] for s in collect.FEED_SOURCES} & {s[0] for s in buzz.SOURCES})


if __name__ == "__main__":
    unittest.main()
