import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from core import sources
from units.u14_market_feed import U14MarketFeed


class U14SourceHealthIntegrationTests(unittest.TestCase):
    def _unit(self, root, mode="test"):
        unit = U14MarketFeed.__new__(U14MarketFeed)
        unit.dir = Path(root)
        unit.mode = mode
        return unit

    def test_records_each_public_feed_and_keeps_test_file_separate(self):
        with tempfile.TemporaryDirectory() as tmp:
            unit = self._unit(tmp)
            market_row = {"symbol": "sh600000"}
            quote = {"sh000001": {"prev_close": 100, "name": "上证指数", "price": 101,
                                  "amount": 1000, "source_timestamp": "09:30:00"}}
            with patch("units.u14_market_feed.sources.market_page", side_effect=[[market_row], []]), \
                 patch("units.u14_market_feed.sources.market_count", return_value=1), \
                 patch("units.u14_market_feed.sources.sina_quotes", return_value=quote), \
                 patch("units.u14_market_feed.sources.boards", side_effect=[[{"name": "行业"}], [{"name": "概念"}]]), \
                 patch("units.u14_market_feed.facts.write_fact", side_effect=lambda *a, **k: {"kind": a[0]}), \
                 patch("units.u14_market_feed.today_str", return_value="2026-12-22"):
                result = unit.analyze({"params": {"max_pages": 3}})

            path = Path(tmp) / "source_health.test.jsonl"
            rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
            self.assertEqual(result["status"], "success")
            self.assertEqual({row["source_id"] for row in rows},
                             {"sina_rank", "sina_market_count", "sina_quotes", "sina_industry", "sina_concept"})
            self.assertTrue(all(row["unit_id"] == "u14_market_feed" for row in rows))
            self.assertFalse((Path(tmp) / "source_health.jsonl").exists())

    def test_source_error_is_recorded_but_other_sources_continue(self):
        with tempfile.TemporaryDirectory() as tmp:
            unit = self._unit(tmp)
            quote = {}
            with patch("units.u14_market_feed.sources.market_page", side_effect=sources.FetchError("private detail")), \
                 patch("units.u14_market_feed.sources.market_count", return_value=0), \
                 patch("units.u14_market_feed.sources.sina_quotes", return_value=quote), \
                 patch("units.u14_market_feed.sources.boards", return_value=[]), \
                 patch("units.u14_market_feed.facts.write_fact", return_value={"kind": "market"}), \
                 patch("units.u14_market_feed.today_str", return_value="2026-12-22"):
                result = unit.analyze({"params": {"max_pages": 1}})

            rows = [json.loads(line) for line in (Path(tmp) / "source_health.test.jsonl").read_text(encoding="utf-8").splitlines()]
            market = next(row for row in rows if row["source_id"] == "sina_rank")
            self.assertEqual(market["status"], "error")
            self.assertEqual(market["error_type"], "FetchError")
            self.assertNotIn("private detail", json.dumps(rows))
            self.assertTrue(any(row["source_id"] == "sina_quotes" for row in rows))
            self.assertEqual(result["status"], "partial")


if __name__ == "__main__":
    unittest.main()
