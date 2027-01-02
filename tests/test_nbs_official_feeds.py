import unittest

from core.httputil import FetchError
from core.official_feeds import nbs_official_feed, NBS_FEEDS


RSS = """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0"><channel><item>
<title>2026年国民经济数据发布</title>
<link>https://www.stats.gov.cn/sj/zxfb/202612/t20261222_123.html</link>
<description><![CDATA[经济运行 <b>总体平稳</b>]]></description>
<pubDate>Tue, 22 Dec 2026 02:00:00 GMT</pubDate>
</item><item><title>未来消息</title>
<link>https://www.stats.gov.cn/future.html</link>
<pubDate>Wed, 23 Dec 2026 02:00:00 GMT</pubDate>
</item><item><title>外站链接</title>
<link>https://example.com/fake</link>
<pubDate>Tue, 22 Dec 2026 02:00:00 GMT</pubDate>
</item></channel></rss>"""

ATOM_XML = """<?xml version="1.0"?>
<feed xmlns="http://www.w3.org/2005/Atom"><entry>
<title>统计数据解读</title>
<link href="https://www.stats.gov.cn/sj/sjjd/item.html"/>
<updated>2026-12-22T09:00:00+08:00</updated>
<summary>数据解读摘要</summary>
</entry></feed>"""


class NBSOfficialFeedTests(unittest.TestCase):
    def test_rss_official_item_and_future_filter(self):
        seen = {}
        def fake(url, **kwargs):
            seen["url"] = url
            return RSS
        rows = nbs_official_feed("latest", as_of="2026-12-22", fetcher=fake)
        self.assertEqual(seen["url"], NBS_FEEDS["latest"])
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["source"], "nbs_official_rss")
        self.assertIn("总体平稳", rows[0]["summary"])

    def test_date_only_does_not_fabricate_source_timestamp(self):
        xml = '<rss><channel><item><title>统计公报</title><link>https://www.stats.gov.cn/a</link><pubDate>2026-12-22</pubDate></item></channel></rss>'
        rows = nbs_official_feed(as_of="2026-12-22", fetcher=lambda *a, **k: xml)
        self.assertEqual(rows[0]["published_at"], "2026-12-22")
        self.assertEqual(rows[0]["published_precision"], "date")
        self.assertEqual(rows[0]["source_timestamp"], "missing")

    def test_atom_feed(self):
        rows = nbs_official_feed("interpretation", as_of="2026-12-22",
                                 fetcher=lambda *a, **k: ATOM_XML)
        self.assertEqual(rows[0]["title"], "统计数据解读")
        self.assertEqual(rows[0]["feed_type"], "interpretation")

    def test_unknown_feed_rejected_before_network(self):
        with self.assertRaisesRegex(ValueError, "unsupported_nbs_feed_type"):
            nbs_official_feed("made_up", fetcher=lambda *a, **k: self.fail("network called"))

    def test_invalid_xml(self):
        with self.assertRaisesRegex(FetchError, "invalid_xml"):
            nbs_official_feed(fetcher=lambda *a, **k: "<rss><item>")

    def test_doctype_rejected(self):
        xml = '<!DOCTYPE rss [<!ENTITY x "bad">]><rss/>'
        with self.assertRaisesRegex(FetchError, "doctype_not_allowed"):
            nbs_official_feed(fetcher=lambda *a, **k: xml)

    def test_fetch_failure_isolated(self):
        def broken(*a, **k):
            raise TimeoutError()
        with self.assertRaisesRegex(FetchError, "request_failed"):
            nbs_official_feed(fetcher=broken)


if __name__ == "__main__":
    unittest.main()
