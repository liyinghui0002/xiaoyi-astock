"""U11 must preserve public narrative claim labels and enforce point-in-time timestamps."""
import unittest
from unittest.mock import patch

from units.u11_theme_sentiment import U11ThemeSentiment


class ReplayStub:
    as_of = "2024-08-23T10:00:00+08:00"


class U11ThemeSentimentTests(unittest.TestCase):
    def setUp(self):
        self.unit = U11ThemeSentiment(mode="test")
        self.market = {"data_date": "2024-08-23", "payload": []}
        self.concept = {"data_date": "2024-08-23", "payload": [
            {"board_code": "BK001", "name": "通信", "chg_pct": 4.0,
             "amount": 10000000000, "count": 20, "lead_name": "样例龙头", "kind": "concept"}
        ]}
        self.industry = {"data_date": "2024-08-23", "payload": []}
        self.event = {
            "event_id": "evt-1", "symbol": "sh600000", "platform": "public_forum",
            "topic": "名字谐音梗", "title": "公开讨论", "summary": "市场讨论摘要",
            "claim_status": "rumor", "narrative_type": "meme",
            "published_at": "2024-08-23T09:00:00+08:00",
            "source_available_at": "2024-08-23T09:01:00+08:00",
            "collected_at": "2024-08-23T09:02:00+08:00",
            "first_seen_at": "2024-08-23T09:02:00+08:00",
            "url": "https://example.test/event", "spread_score": 65,
        }

    def tearDown(self):
        self.unit.store.conn.close()

    def _run(self, event):
        def read_fact(kind, date=None, mode="normal"):
            if kind == "market_all":
                return self.market
            if kind == "boards_concept":
                return self.concept
            if kind == "boards_industry":
                return self.industry
            if kind == "public_narratives":
                return {"data_date": "2024-08-23", "payload": [event]} if event else None
            return None
        with patch("units.u11_theme_sentiment.facts.read_fact", side_effect=read_fact):
            return self.unit.analyze({"params": self.unit.params, "replay": ReplayStub()})

    def test_verified_time_chain_keeps_rumor_label_without_promoting_to_fact(self):
        result = self._run(self.event)
        narrative = next(x for x in result["boxes"]["watch"] if x["symbol"] == "sh600000")
        self.assertEqual(narrative["evidence"]["claim_status"], "rumor")
        self.assertEqual(narrative["evidence"]["narrative_type"], "meme")
        self.assertTrue(narrative["evidence"]["historical_as_of_eligible"])
        self.assertEqual(result["coverage"]["social_events"], 1)

    def test_future_collection_time_is_pending_in_historical_replay(self):
        event = {**self.event, "collected_at": "2024-08-23T10:01:00+08:00"}
        result = self._run(event)
        self.assertFalse(any(x["symbol"] == "sh600000" for x in result["boxes"]["watch"]))
        pending = next(x for x in result["boxes"]["pending"] if x["symbol"] == "sh600000")
        self.assertFalse(pending["evidence"]["historical_as_of_eligible"])


if __name__ == "__main__":
    unittest.main()
