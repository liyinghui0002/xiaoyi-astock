"""U06 must discover narrative-first and fund-first cases without weakening the legacy price path."""
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from units.u06_demon_radar import U06DemonRadar


SH = timezone(timedelta(hours=8))


class ReplayStub:
    as_of = "2024-08-23T10:00:00+08:00"


class U06DemonRadarTests(unittest.TestCase):
    def setUp(self):
        self.unit = U06DemonRadar(mode="test")
        self.base_row = {
            "symbol": "sh600000", "name": "样例股票", "change_pct": 1.0,
            "amount": 10000000, "turnover": 2.0, "nmc": 1000000,
            "price": 10.1, "prev_close": 10.0, "high": 10.2, "low": 9.9,
            "ticktime": "2024-08-23 15:00:00",
        }
        self.event = {
            "event_id": "story-1", "symbol": "sh600000", "platform": "public_forum",
            "topic": "谐音梗", "title": "市场讨论", "summary": "公开讨论摘要",
            "narrative_type": "meme", "claim_status": "rumor", "spread_score": 72,
            "published_at": "2024-08-23T09:00:00+08:00",
            "source_available_at": "2024-08-23T09:01:00+08:00",
            "collected_at": "2024-08-23T09:02:00+08:00",
            "url": "https://example.test/story",
        }

    def tearDown(self):
        self.unit.store.conn.close()

    def _run(self, market, narratives=None, flows=None, replay=None):
        def read_fact(kind, date=None, mode="normal"):
            if kind == "market_all":
                return market
            if kind == "public_narratives":
                return {"data_date": "2024-08-23", "payload": narratives or []} if narratives is not None else None
            if kind == "fund_flow_daily":
                return {"data_date": "2024-08-23", "payload": flows or []} if flows is not None else None
            return None
        with patch("units.u06_demon_radar.facts.read_fact", side_effect=read_fact), \
             patch("units.u06_demon_radar.today_str", return_value="2024-08-23"), \
             patch("units.u06_demon_radar.now_sh",
                   return_value=datetime(2024, 8, 23, 15, 5, tzinfo=SH)):
            return self.unit.analyze({"params": self.unit.params, "replay": replay})

    def test_narrative_first_enters_watch_without_fund_confirmation(self):
        market = {"data_date": "2024-08-23", "collected_at": "2024-08-23T15:00:00+08:00",
                  "payload": [self.base_row]}
        result = self._run(market, narratives=[self.event], flows=None)
        item = next(x for x in result["boxes"]["watch"] if x["symbol"] == "sh600000")
        self.assertIn("narrative_first", item["evidence"]["discovery_paths"])
        self.assertEqual(item["evidence"]["stage"], "spread_building")
        self.assertEqual(item["evidence"]["narrative_score"], 72)
        self.assertIsNone(item["evidence"]["fund_acceptance_score"])
        self.assertEqual(item["evidence"]["narrative_events"][0]["claim_status"], "rumor")
        self.assertEqual(len(result["boxes"]["recommend"]), 0)

    def test_fund_first_path_can_surface_without_narrative(self):
        market = {"data_date": "2024-08-23", "collected_at": "2024-08-23T15:00:00+08:00",
                  "payload": [self.base_row]}
        flows = []
        for day in ("2024-08-20", "2024-08-21", "2024-08-22"):
            flows.append({
                "symbol": "sh600000", "data_date": day,
                "source_available_at": f"{day}T15:00:00+08:00",
                "collected_at": f"{day}T15:01:00+08:00",
                "net_amount": 300, "turnover_amount": 1000,
            })
        result = self._run(market, narratives=None, flows=flows)
        item = next(x for x in result["boxes"]["candidate"] if x["symbol"] == "sh600000")
        self.assertIn("funds_first", item["evidence"]["discovery_paths"])
        self.assertEqual(item["evidence"]["stage"], "funds_first")
        self.assertGreaterEqual(item["evidence"]["fund_acceptance_score"], 60)
        self.assertEqual(result["coverage"]["flow_windows_complete_symbols"]["3"], 1)

    def test_future_narrative_is_pending_not_historical_watch(self):
        market = {"data_date": "2024-08-23", "collected_at": "2024-08-23T09:59:00+08:00",
                  "payload": []}
        future = {**self.event, "collected_at": "2024-08-23T10:01:00+08:00"}
        result = self._run(market, narratives=[future], flows=None, replay=ReplayStub())
        self.assertFalse(any(x["symbol"] == "sh600000" for x in result["boxes"]["watch"]))
        pending = next(x for x in result["boxes"]["pending"] if x["symbol"] == "sh600000")
        self.assertEqual(pending["evidence"]["historical_unverifiable_events"][0]["event_id"], "story-1")

    def test_original_market_price_volume_path_remains_active(self):
        hot = {**self.base_row, "change_pct": 15.0, "amount": 2000000000,
               "turnover": 25.0, "high": 12.0, "low": 8.0}
        market = {"data_date": "2024-08-23", "collected_at": "2024-08-23T15:00:00+08:00",
                  "payload": [hot]}
        result = self._run(market, narratives=None, flows=None)
        self.assertTrue(any(x["symbol"] == "sh600000" for x in result["boxes"]["recommend"]))


if __name__ == "__main__":
    unittest.main()
