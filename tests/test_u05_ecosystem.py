"""U05 must not mix stale index/board snapshots with current market breadth."""
import unittest
from unittest.mock import patch

from units.u05_ecosystem import U05Ecosystem


class U05EcosystemTests(unittest.TestCase):
    def setUp(self):
        self.unit = U05Ecosystem(mode="test")
        self.fact = {
            "kind": "market_all", "data_date": "2024-08-23",
            "collected_at": "2024-08-23T15:00:00+08:00",
            "source_timestamp": "2024-08-23 15:00:00",
            "payload": [{
                "symbol": "sh600000", "code": "600000", "name": "样例股票",
                "change_pct": 2.0, "amount": 100000000,
            }],
        }

    def tearDown(self):
        self.unit.store.conn.close()

    def test_stale_indexes_and_boards_are_excluded_and_mark_partial(self):
        def read_fact(kind, mode="normal"):
            if kind == "market_all":
                return self.fact
            return {"data_date": "2024-08-22", "payload": [
                {"name": "旧板块", "chg_pct": 5.0, "amount": 100000000,
                 "count": 10, "lead_name": "旧领涨"}
            ]}
        with patch("units.u05_ecosystem.facts.read_fact", side_effect=read_fact):
            result = self.unit.analyze({"params": self.unit.params})
        self.assertEqual(result["status"], "partial")
        self.assertFalse(result["coverage"]["indexes_current"])
        self.assertEqual(result["coverage"]["stale_board_sources"], ["concept", "industry"])
        self.assertEqual(result["coverage"]["boards"], 0)
        self.assertEqual(result["evidence"] if "evidence" in result else result["boxes"]["watch"][0]["evidence"]["top_boards"], [])


if __name__ == "__main__":
    unittest.main()
