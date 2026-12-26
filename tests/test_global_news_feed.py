import unittest
from unittest.mock import patch

from core import sources
from core.httputil import FetchError
from core.pool import safe_public_payload
from units.u27_display import _news_markdown_line


class GlobalNewsFeedTests(unittest.TestCase):
    def test_parses_rss_and_atom_source_metadata(self):
        feeds = [
            ("fed", "monetary_policy", "Federal Reserve", "https://example.test/fed.xml"),
            ("ecb", "liquidity", "European Central Bank", "https://example.test/ecb.xml"),
        ]
        rss = """<?xml version="1.0"?><rss><channel><item><title>Fed policy update</title><link>https://example.test/fed/1</link><description>&lt;p&gt;Rate policy&lt;/p&gt;</description><pubDate>Fri, 25 Dec 2026 14:00:00 GMT</pubDate><guid>fed-1</guid></item></channel></rss>"""
        atom = """<?xml version="1.0"?><feed xmlns="http://www.w3.org/2005/Atom"><entry><title>ECB liquidity operation</title><link href="https://example.test/ecb/1" rel="alternate"/><summary>Open market operation</summary><updated>2026-12-25T15:00:00Z</updated><id>ecb-1</id></entry></feed>"""
        with patch.object(sources, "GLOBAL_NEWS_FEEDS", feeds), \
             patch.object(sources, "fetch", side_effect=[rss, atom]):
            items, statuses = sources.global_news(limit_per_feed=4)
        self.assertEqual(len(items), 2)
        self.assertEqual(items[0]["published_at"], "Fri, 25 Dec 2026 14:00:00 GMT")
        self.assertEqual(items[0]["summary"], "Rate policy")
        self.assertEqual(items[1]["link"], "https://example.test/ecb/1")
        self.assertEqual(items[1]["source_id"], "ecb")
        self.assertEqual([x["status"] for x in statuses], ["ok", "ok"])

    def test_rejects_non_https_or_credentialed_rss_links(self):
        feeds = [("unsafe", "macro", "Untrusted Link Feed", "https://example.test/feed.xml")]
        rss = """<rss><channel>
        <item><title>Script link</title><link>javascript:alert(1)</link></item>
        <item><title>Data link</title><link>data:text/html,unsafe</link></item>
        <item><title>Credentialed link</title><link>https://user:pass@example.test/story</link></item>
        <item><title>Safe link</title><link>https://example.test/safe</link><pubDate>Fri, 25 Dec 2026 14:00:00 GMT</pubDate></item>
        </channel></rss>"""
        with patch.object(sources, "GLOBAL_NEWS_FEEDS", feeds), \
             patch.object(sources, "fetch", return_value=rss):
            items, statuses = sources.global_news()
        self.assertEqual([item["title"] for item in items], ["Safe link"])
        self.assertEqual(items[0]["link"], "https://example.test/safe")
        self.assertEqual(statuses[0]["item_count"], 1)

    def test_one_feed_failure_does_not_discard_other_sources(self):
        feeds = [
            ("down", "macro", "Unavailable Source", "https://example.test/down.xml"),
            ("ok", "energy", "EIA", "https://example.test/eia.xml"),
        ]
        rss = """<rss><channel><item><title>Energy outlook</title><link>https://example.test/eia/1</link><description>Supply update</description><pubDate>2026-12-25</pubDate></item></channel></rss>"""
        with patch.object(sources, "GLOBAL_NEWS_FEEDS", feeds), \
             patch.object(sources, "fetch", side_effect=[FetchError("offline"), rss]):
            items, statuses = sources.global_news()
        self.assertEqual(len(items), 1)
        self.assertEqual(statuses[0]["status"], "failed")
        self.assertEqual(statuses[1]["status"], "ok")


    def test_public_pool_allowlist_keeps_global_news_but_drops_unknown_fields(self):
        payload = safe_public_payload({
            "kind": "global_review",
            "global_news": [{
                "title": "Fed policy update", "link": "https://example.test/fed",
                "summary": "Official summary", "published_at": "2026-12-25",
                "source_id": "fed_monetary", "source_name": "Federal Reserve",
                "category": "monetary_policy", "unknown_secret": "must not pass",
            }],
            "feed_statuses": [{"source_id": "fed_monetary", "status": "temporal_filtered",
                               "item_count": 0, "future_item_count": 2, "unknown_time_item_count": 1,
                               "feed_error_type": "TimeoutError", "feed_url": "https://private.example/?token=secret", "error": "must not pass"}],
            "offhours_context": [{"collected_at": "2026-12-27 08:00:00",
                                  "market_trade_day": False, "global_news": []}],
            "unknown_secret": "must not pass", "note": {"link": "https://private.example", "url": "https://private.example", "error": "must not pass", "summary": "must not pass"},
        })
        self.assertEqual(payload["global_news"][0]["link"], "https://example.test/fed")
        self.assertEqual(payload["global_news"][0]["summary"], "Official summary")
        self.assertNotIn("unknown_secret", payload["global_news"][0])
        self.assertNotIn("unknown_secret", payload)
        self.assertNotIn("error", payload["feed_statuses"][0])
        self.assertNotIn("feed_url", payload["feed_statuses"][0])
        self.assertEqual(payload["feed_statuses"][0]["feed_error_type"], "TimeoutError")
        self.assertEqual(payload["feed_statuses"][0]["future_item_count"], 2)
        self.assertEqual(payload["feed_statuses"][0]["unknown_time_item_count"], 1)
        self.assertEqual(payload["note"], {})
        self.assertIs(payload["offhours_context"][0]["market_trade_day"], False)

    def test_replay_blocks_live_rss_and_future_source_fixtures(self):
        from core.replay import ReplayContext

        future_url = "https://www.federalreserve.gov/feeds/press_all.xml"
        future_feed = """<rss><channel><item><title>Future policy release</title>
        <link>https://example.test/future</link></item></channel></rss>"""
        replay = ReplayContext(
            unit_id="u15_global_review",
            as_of="2026-12-27T09:00:00+08:00",
            source_fixtures={
                future_url: {
                    "body": future_feed,
                    "source_available_at": "2026-12-28T08:00:00+08:00",
                    "collected_at": "2026-12-28T08:00:00+08:00",
                }
            },
        )
        with patch.object(sources, "GLOBAL_NEWS_FEEDS", [
            ("fed_press", "monetary_policy", "Federal Reserve", future_url)
        ]), patch("urllib.request.urlopen") as live_urlopen:
            with replay.activate("u15_global_review"):
                items, statuses = sources.global_news(as_of=replay.as_of)
        live_urlopen.assert_not_called()
        self.assertEqual(items, [])
        self.assertEqual(statuses[0]["status"], "failed")
        receipt = replay.receipt()
        self.assertFalse(receipt["live_network_allowed"])
        self.assertEqual(receipt["source_requests"], [future_url])
        self.assertIn(f"future_or_unknown_source:{future_url}", receipt["missing_or_blocked"])

    def test_future_and_unknown_item_publication_times_are_filtered(self):
        feeds = [("mixed", "macro", "Mixed Feed", "https://example.test/mixed.xml")]
        rss = """<rss><channel>
        <item><title>Already published</title><link>https://example.test/past</link><pubDate>Sat, 26 Dec 2026 08:00:00 +0800</pubDate></item>
        <item><title>Future release</title><link>https://example.test/future</link><pubDate>Sat, 26 Dec 2026 10:00:00 +0800</pubDate></item>
        <item><title>Unknown release</title><link>https://example.test/unknown</link><pubDate>not-a-date</pubDate></item>
        <item><title>Timezone-less release</title><link>https://example.test/no-timezone</link><pubDate>2026-12-26T08:30:00</pubDate></item>
        <item><title>Missing release</title><link>https://example.test/missing</link></item>
        </channel></rss>"""
        with patch.object(sources, "GLOBAL_NEWS_FEEDS", feeds), \
             patch.object(sources, "fetch", return_value=rss):
            items, statuses = sources.global_news(as_of="2026-12-26T09:00:00+08:00")
        self.assertEqual([item["title"] for item in items], ["Already published"])
        self.assertEqual(statuses[0]["status"], "ok")
        self.assertEqual(statuses[0]["item_count"], 1)
        self.assertEqual(statuses[0]["future_item_count"], 1)
        self.assertEqual(statuses[0]["unknown_time_item_count"], 3)

    def test_future_rss_item_is_filtered_even_when_replay_feed_was_available(self):
        from core.replay import ReplayContext
        feed_url = "https://example.test/available-feed.xml"
        rss = """<rss><channel><item><title>Future release</title>
        <link>https://example.test/future-item</link>
        <pubDate>Sat, 26 Dec 2026 10:00:00 +0800</pubDate></item></channel></rss>"""
        replay = ReplayContext(
            unit_id="u15_global_review",
            as_of="2026-12-26T09:00:00+08:00",
            source_fixtures={feed_url: {
                "body": rss,
                "source_available_at": "2026-12-26T08:00:00+08:00",
                "collected_at": "2026-12-26T08:01:00+08:00",
            }},
        )
        with patch.object(sources, "GLOBAL_NEWS_FEEDS", [
            ("fixture", "macro", "Fixture Feed", feed_url)
        ]):
            with replay.activate("u15_global_review"):
                items, statuses = sources.global_news(as_of=replay.as_of)
        self.assertEqual(items, [])
        self.assertEqual(statuses[0]["status"], "temporal_filtered")
        self.assertEqual(statuses[0]["future_item_count"], 1)

    def test_u27_rss_markdown_escapes_untrusted_text_and_link_punctuation(self):
        item = {
            "title": "Break ](javascript:alert(1)) <img src=x> `inline`",
            "link": "https://example.test/a) [inject](javascript:alert(1))",
            "source_name": "Feed ](https://evil.test)",
            "published_at": "2026-12-26\\n](javascript:evil)",
        }
        rendered = _news_markdown_line(item)
        self.assertNotIn("](javascript:", rendered)
        self.assertIn("\\]", rendered)
        self.assertIn("%5Binject%5D", rendered)
        self.assertIn("<https://example.test/", rendered)
        self.assertIn("\\<img", rendered)

    def test_u27_rss_markdown_does_not_link_non_https_destinations(self):
        rendered = _news_markdown_line({
            "title": "Unsafe link ](javascript:alert(1))",
            "link": "javascript:alert(1)",
            "source_name": "Feed",
            "published_at": "missing",
        })
        self.assertNotIn("](javascript:", rendered)
        self.assertNotIn("]( <", rendered)
        self.assertIn("javascript:", rendered)  # retained only as escaped title text

    def test_deduplicates_same_link_across_feeds(self):
        feeds = [
            ("a", "macro", "Source A", "https://example.test/a.xml"),
            ("b", "macro", "Source B", "https://example.test/b.xml"),
        ]
        rss = """<rss><channel><item><title>Same story</title><link>https://example.test/story</link><pubDate>Fri, 25 Dec 2026 14:00:00 GMT</pubDate></item></channel></rss>"""
        with patch.object(sources, "GLOBAL_NEWS_FEEDS", feeds), \
             patch.object(sources, "fetch", side_effect=[rss, rss]):
            items, statuses = sources.global_news()
        self.assertEqual(len(items), 1)
        self.assertEqual(statuses[0]["item_count"], 1)
        self.assertEqual(statuses[1]["item_count"], 0)


if __name__ == "__main__":
    unittest.main()
