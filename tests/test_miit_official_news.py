import unittest

from core.httputil import FetchError
from core.official_feeds import MIIT_NEWS_PAGE, miit_official_news


HTML = """<!doctype html><html><body><ul>
<li><a href="/xwfb/202612/t20261218_123456.html">工业和信息化部召开产业工作会议</a><span>2026-12-18</span></li>
<li><a href="https://www.miit.gov.cn/xwfb/202612/t20261217_123455.html">行业政策解读</a><span>2026-12-17</span></li>
<li><a href="https://example.com/fake">外站伪造消息</a><span>2026-12-18</span></li>
<li><a href="/future.html">未来消息</a><span>2026-12-23</span></li>
<li><a href="/no-date.html">无日期条目</a></li>
</ul></body></html>"""


class MIITOfficialNewsTests(unittest.TestCase):
    def test_extracts_official_items_and_filters_external_future(self):
        seen = {}
        def fake(url, **kwargs):
            seen["url"] = url
            return HTML
        rows = miit_official_news(as_of="2026-12-22", fetcher=fake)
        self.assertEqual(seen["url"], MIIT_NEWS_PAGE)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["title"], "工业和信息化部召开产业工作会议")
        self.assertEqual(rows[0]["source"], "miit_official_news")
        self.assertEqual(rows[0]["source_date"], "2026-12-18")
        self.assertEqual(rows[0]["published_precision"], "date")
        self.assertEqual(rows[0]["source_timestamp"], "missing")
        self.assertTrue(rows[1]["url"].startswith("https://www.miit.gov.cn/"))

    def test_month_day_rollover(self):
        rows = miit_official_news(as_of="2027-01-02",
            fetcher=lambda *a, **k: '<ul><li><a href="/a">旧年条目</a>12-31</li></ul>')
        self.assertEqual(rows[0]["source_date"], "2026-12-31")

    def test_near_future_month_day_is_filtered(self):
        rows = miit_official_news(as_of="2026-12-22",
            fetcher=lambda *a, **k: '<ul><li><a href="/a">未来条目</a>12-23</li></ul>')
        self.assertEqual(rows, [])

    def test_payload_limit(self):
        with self.assertRaisesRegex(FetchError, "payload_invalid_size"):
            miit_official_news(fetcher=lambda *a, **k: "x" * 3_000_001)

    def test_fetch_failure_isolated(self):
        def broken(*a, **k):
            raise TimeoutError()
        with self.assertRaisesRegex(FetchError, "request_failed"):
            miit_official_news(fetcher=broken)


if __name__ == "__main__":
    unittest.main()
