import contextlib
import io
import runpy
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import URLError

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


    def test_direct_script_entrypoint_bootstraps_project_root(self):
        repo_root = Path(__file__).resolve().parents[1]
        script = repo_root / "ci" / "watch_market_calendar.py"
        # Simulate unavailable official sites: network failures are isolated per source,
        # while direct script startup must still import core successfully.
        with patch("urllib.request.urlopen", side_effect=URLError("offline")), \
             contextlib.redirect_stdout(io.StringIO()):
            namespace = runpy.run_path(str(script), run_name="__main__")
        self.assertTrue(callable(namespace["run_watch"]))

    def test_deduplicates_urls(self):
        html = """
        <a href="/notice/a.html">休市安排公告</a>
        <a href="/notice/a.html">交易日安排公告</a>
        """
        rows = parse_relevant_links(html, "https://www.sse.com.cn/")
        self.assertEqual(len(rows), 1)


if __name__ == "__main__":
    unittest.main()
