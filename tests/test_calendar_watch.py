import unittest

from ci.watch_market_calendar import parse_relevant_links


class TestCalendarAnnouncementWatch(unittest.TestCase):
    def test_extracts_only_relevant_exchange_notices(self):
        html = """
        <a href="/notice/holiday.html">关于2027年部分节假日休市安排的通知</a>
        <a href="/notice/index.html">指数样本调整公告</a>
        <a href="https://example.com/stop.html">关于临时停市的公告</a>
        """
        rows = parse_relevant_links(html, "https://www.szse.cn/disclosure/notice/general/")
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["url"], "https://www.szse.cn/notice/holiday.html")
        self.assertIn("临时停市", rows[1]["title"])

    def test_deduplicates_urls(self):
        html = """
        <a href="/notice/a.html">休市安排公告</a>
        <a href="/notice/a.html">交易日安排公告</a>
        """
        rows = parse_relevant_links(html, "https://www.sse.com.cn/")
        self.assertEqual(len(rows), 1)


if __name__ == "__main__":
    unittest.main()
