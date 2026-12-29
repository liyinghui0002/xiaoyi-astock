import unittest
from unittest.mock import patch

from units.u16_prewarm import U16Prewarm


class U16GlobalContextTests(unittest.TestCase):
    def test_premarket_prewarm_carries_global_news_from_u15(self):
        news = [{"title": "Fed policy update", "link": "https://example.test/fed",
                 "published_at": "2026-12-27T02:00:00Z", "source_id": "fed_monetary"}]
        unit = U16Prewarm.__new__(U16Prewarm)
        unit.mode = "test"

        def read_output(uid, mode="normal"):
            if uid == "u15_global_review":
                return {"data_date": "2026-12-28", "published_at": "2026-12-28T08:30:00+08:00", "payload": {"global_news": news, "offhours_context": [{"collected_at": "2026-12-27"}]}}
            return {"payload": {}}

        with patch("units.u16_prewarm.today_str", return_value="2026-12-28"), \
             patch("units.u16_prewarm.facts.read_fact",
                   return_value={"payload": [{"symbol": "sh600000", "name": "浦发银行", "prev_close": 10.0, "high": 10.5, "low": 9.8, "amount": 1000000, "ticktime": "2026-12-25 15:00:00"}], "data_date": "2026-12-28"}), \
             patch("units.u16_prewarm.pool.read_output", side_effect=read_output):
            result = unit.analyze({"params": {"strategy_units": []}})
        self.assertEqual(result["coverage"]["global_news_items"], 1)
        self.assertEqual(result["coverage"]["offhours_context_snapshots"], 1)
        self.assertEqual(result["publish"]["global_news"], news)



    def test_stale_u15_latest_is_not_republished_as_today_global_news(self):
        news = [{"title": "Old Fed release", "link": "https://example.test/old"}]
        unit = U16Prewarm.__new__(U16Prewarm)
        unit.mode = "test"

        def read_output(uid, mode="normal"):
            if uid == "u15_global_review":
                return {"data_date": "2026-12-27", "published_at": "2026-12-27T08:30:00+08:00",
                        "payload": {"global_news": news, "offhours_context": []}}
            return {"payload": {}}

        with patch("units.u16_prewarm.today_str", return_value="2026-12-28"), \
             patch("units.u16_prewarm.facts.read_fact", return_value=None), \
             patch("units.u16_prewarm.pool.read_output", side_effect=read_output):
            result = unit.analyze({"params": {"strategy_units": []}})
        self.assertFalse(result["coverage"]["global_review_fresh"])
        self.assertEqual(result["coverage"]["global_review_date"], "2026-12-27")
        self.assertEqual(result["coverage"]["global_news_items"], 0)
        self.assertEqual(result["publish"]["global_news"], [])

    def test_internal_shanghai_published_at_format_is_accepted(self):
        news = [{"title": "ECB operation", "link": "https://example.test/ecb"}]
        unit = U16Prewarm.__new__(U16Prewarm)
        unit.mode = "test"

        def read_output(uid, mode="normal"):
            if uid == "u15_global_review":
                return {"data_date": "2026-12-28", "published_at": "2026-12-28 08:30:00",
                        "payload": {"global_news": news, "offhours_context": []}}
            return {"payload": {}}

        with patch("units.u16_prewarm.today_str", return_value="2026-12-28"), \
             patch("units.u16_prewarm.facts.read_fact", return_value=None), \
             patch("units.u16_prewarm.pool.read_output", side_effect=read_output):
            result = unit.analyze({"params": {"strategy_units": []}})
        self.assertTrue(result["coverage"]["global_review_fresh"])
        self.assertEqual(result["coverage"]["global_news_items"], 1)
        self.assertEqual(result["publish"]["global_news"], news)

    def test_invalid_u15_published_at_does_not_make_global_news_fresh(self):
        news = [{"title": "Potentially stale Fed release", "link": "https://example.test/fed"}]
        invalid_timestamps = [
            "2026-12-28",
            "2026-12-28T08:30:00",
            "2026-12-28T08:30",
            "2026-12-28T08:30:00+0800",
            "2026-12-28T08:30:00.1234567+08:00",
            "2026-12-28T29:30:00+08:00",
        ]
        for published_at in invalid_timestamps:
            with self.subTest(published_at=published_at):
                unit = U16Prewarm.__new__(U16Prewarm)
                unit.mode = "test"

                def read_output(uid, mode="normal"):
                    if uid == "u15_global_review":
                        return {"data_date": "2026-12-28", "published_at": published_at,
                                "payload": {"global_news": news, "offhours_context": []}}
                    return {"payload": {}}

                with patch("units.u16_prewarm.today_str", return_value="2026-12-28"), \
                     patch("units.u16_prewarm.facts.read_fact", return_value=None), \
                     patch("units.u16_prewarm.pool.read_output", side_effect=read_output):
                    result = unit.analyze({"params": {"strategy_units": []}})
                self.assertFalse(result["coverage"]["global_review_fresh"])
                self.assertEqual(result["coverage"]["global_news_items"], 0)
                self.assertEqual(result["publish"]["global_news"], [])

    def test_missing_market_fact_does_not_block_global_news_publication(self):
        news = [{"title": "ECB open market operation", "link": "https://example.test/ecb",
                 "published_at": "2026-12-27T03:00:00Z", "source_id": "ecb_operations"}]
        unit = U16Prewarm.__new__(U16Prewarm)
        unit.mode = "test"

        def read_output(uid, mode="normal"):
            if uid == "u15_global_review":
                return {"data_date": "2026-12-28", "published_at": "2026-12-28T08:30:00+08:00", "payload": {"global_news": news, "offhours_context": []}}
            return {"payload": {}}

        with patch("units.u16_prewarm.today_str", return_value="2026-12-28"), \
             patch("units.u16_prewarm.facts.read_fact", return_value=None), \
             patch("units.u16_prewarm.pool.read_output", side_effect=read_output):
            result = unit.analyze({"params": {"strategy_units": []}})
        self.assertEqual(result["status"], "partial")
        self.assertFalse(result["coverage"]["market_fact_available"])
        self.assertEqual(result["publish"]["global_news"], news)
        self.assertNotIn("fact_ref", result["publish"])

    def test_legacy_announcement_symbol_without_categories_does_not_fail(self):
        unit = U16Prewarm.__new__(U16Prewarm)
        unit.mode = "test"
        market_row = {
            "symbol": "sh600000", "name": "浦发银行", "prev_close": 10.0,
            "high": 10.5, "low": 9.8, "amount": 1000000,
            "ticktime": "2026-12-29 09:00:00",
        }

        def read_output(uid, mode="normal"):
            if uid == "u10_announcement":
                return {"payload": {"symbols": [{"symbol": "sh600000"}]}}
            if uid == "u01_leader":
                return {"payload": {"candidate": [{"symbol": "sh600000", "score": 75}]}}
            if uid == "u15_global_review":
                return {"data_date": "2026-12-29", "published_at": "2026-12-29T08:30:00+08:00",
                        "payload": {"global_news": [], "offhours_context": []}}
            return {"payload": {}}

        with patch("units.u16_prewarm.today_str", return_value="2026-12-29"):
            with patch("units.u16_prewarm.facts.read_fact",
                       return_value={"payload": [market_row], "data_date": "2026-12-29"}):
                with patch("units.u16_prewarm.pool.read_output", side_effect=read_output):
                    result = unit.analyze({"params": {"strategy_units": ["u01_leader"]}})

        self.assertEqual(result["status"], "success")
        self.assertEqual(result["coverage"]["watchlist"], 1)
        self.assertEqual(result["boxes"]["watch"][0]["evidence"]["announcement_categories"], [])

if __name__ == "__main__":
    unittest.main()
