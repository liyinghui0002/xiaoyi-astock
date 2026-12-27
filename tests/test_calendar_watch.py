import contextlib
import json
import io
import runpy
import unittest
from datetime import datetime, timezone, timedelta
from tempfile import TemporaryDirectory
from pathlib import Path
from unittest.mock import patch
from urllib.error import URLError

from ci.watch_market_calendar import parse_relevant_links
from ci import watch_market_calendar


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


    def test_network_failure_is_partial_and_successful_exchange_notices_are_persisted(self):
        html = '<a href="/notice/holiday.html">关于2027年部分节假日休市安排的通知</a>'
        def fetch(url):
            if "szse.cn" in url:
                raise URLError("connection reset by peer")
            return html

        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            with patch.object(watch_market_calendar, "ROOT", root), \
                 patch.object(watch_market_calendar, "_fetch", side_effect=fetch), \
                 patch.object(watch_market_calendar, "now_sh",
                              return_value=datetime(2026, 12, 27, 7, 16,
                                                    tzinfo=timezone(timedelta(hours=8)))):
                result = watch_market_calendar.run_watch()

            self.assertEqual(result["status"], "partial")
            self.assertEqual(len(result["failures"]), 1)
            self.assertEqual(result["failures"][0]["category"], "source_unavailable")
            state_path = root / "data" / "calendar" / "announcement_watch.json"
            self.assertTrue(state_path.exists())
            state = json.loads(state_path.read_text(encoding="utf-8"))
            self.assertGreater(len(state["notices"]), 0)

    def test_non_network_processing_error_is_not_downgraded_to_partial(self):
        html = '<a href="/notice/holiday.html">交易日安排公告</a>'
        def fetch(url):
            if "sse.com.cn" in url:
                raise ValueError("invalid parser contract")
            return html

        with TemporaryDirectory() as tmp:
            with patch.object(watch_market_calendar, "ROOT", Path(tmp)), \
                 patch.object(watch_market_calendar, "_fetch", side_effect=fetch):
                result = watch_market_calendar.run_watch()

        self.assertEqual(result["status"], "failed")
        self.assertTrue(any(x["category"] == "source_processing_error"
                            for x in result["failures"]))
        self.assertGreater(len(result["added"]), 0)

    def test_workflow_force_adds_only_the_allowlisted_notice_index(self):
        repo_root = Path(__file__).resolve().parents[1]
        workflow = repo_root / ".github" / "workflows" / "market-calendar-watch.yml"
        text = workflow.read_text(encoding="utf-8")
        add_commands = [line.strip() for line in text.splitlines()
                        if line.strip().startswith("git add -f ")]
        self.assertEqual(add_commands, ["git add -f data/calendar/announcement_watch.json"])


if __name__ == "__main__":
    unittest.main()
