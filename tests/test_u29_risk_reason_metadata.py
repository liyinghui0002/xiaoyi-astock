"""U29 publishes typed metadata as risk-only observation, not a strategy vote."""
import unittest

from units.u29_early_risk import build_observations


class U29RiskReasonMetadataTests(unittest.TestCase):
    def test_fresh_cross_unit_risk_observation_is_typed_and_stays_watch(self):
        records = {
            "u10_announcement": {
                "data_date": "2024-08-23",
                "payload": {"symbols": [{"symbol": "sz000001", "name": "样例公司",
                                         "flags": ["公告异常"], "category": "公告"}]},
            },
            "u12_risk_profile": {
                "data_date": "2024-08-23",
                "payload": {"high_risk": [{"symbol": "sz000001", "name": "样例公司",
                                           "categories": ["偿债压力"]}]},
            },
            "u13_fund_flow": {
                "data_date": "2024-08-22",
                "payload": {"watchlist": [{"symbol": "sz000001", "name": "样例公司",
                                           "signals": ["资金窗口缺口"]}]},
            },
        }
        market = {
            "kind": "market_all", "data_date": "2024-08-23",
            "payload": [{"symbol": "sz000001", "name": "样例公司", "price": 10.0}],
        }
        result = build_observations(records, market)
        item = result["watch"][0]
        self.assertEqual(item["reason_type"], "cross_unit_early_risk_observation")
        self.assertEqual(item["reason_id"], "u29.cross_unit_early_risk_observation.v1")
        self.assertIn("独立公开来源2个", item["reason"])
        self.assertIn("不构成造假或违法认定", item["reason"])
        self.assertEqual(item["evidence"]["catalyst"], "fresh:u10_announcement；u12_risk_profile|stale:u13_fund_flow|unknown:")

    def test_single_fresh_source_stays_pending_with_same_risk_only_type(self):
        records = {
            "u10_announcement": {
                "data_date": "2024-08-23",
                "payload": {"symbols": [{"symbol": "sz000001", "flags": ["公告异常"]}]},
            },
        }
        result = build_observations(records, {"data_date": "2024-08-23", "payload": []})
        item = result["pending"][0]
        self.assertEqual(item["reason_type"], "cross_unit_early_risk_observation")
        self.assertEqual(item["reason_id"], "u29.cross_unit_early_risk_observation.v1")


if __name__ == "__main__":
    unittest.main()
