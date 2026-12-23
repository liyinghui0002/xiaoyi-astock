"""U12 must separate verified company facts from market-association concepts."""
import unittest
from unittest.mock import patch

from units.u12_risk_profile import U12RiskProfile


class ReplayStub:
    as_of = "2024-08-23T15:05:00+08:00"


class U12RiskProfileTests(unittest.TestCase):
    def setUp(self):
        self.unit = U12RiskProfile(mode="test")
        self.profile = {
            "symbol": "sh600000", "company_name": "样例公司",
            "main_business": "通信服务与企业信息服务",
            "business_segments": [{"name": "通信服务", "revenue_share": 60}],
            "assets": [{"name": "数据中心资产", "relation": "owned"}],
            "subsidiaries": [{"name": "样例子公司", "ownership_pct": 100}],
            "equity_investments": [{"name": "参股企业", "ownership_pct": 20}],
            "customers_orders": [{"name": "客户订单", "status": "announced"}],
            "technology_reserves": [{"name": "技术储备", "status": "company_disclosed"}],
            "official_clarifications": [],
            "published_at": "2024-08-23T10:00:00+08:00",
            "source_available_at": "2024-08-23T10:01:00+08:00",
            "collected_at": "2024-08-23T10:02:00+08:00",
        }
        self.relation = {
            "symbol": "sh600000",
            "concept_relations": [{
                "concept": "量子科技", "relation_type": "market_association",
                "claim_status": "unverified", "company_revenue_confirmed": False,
            }],
            "published_at": "2024-08-23T10:00:00+08:00",
            "source_available_at": "2024-08-23T10:01:00+08:00",
            "collected_at": "2024-08-23T10:02:00+08:00",
        }

    def tearDown(self):
        self.unit.store.conn.close()

    def _run(self, profile, relation, market=True):
        def read_fact(kind, date=None, mode="normal"):
            if kind == "market_all":
                return ({"data_date": "2024-08-23", "payload": [{
                    "symbol": "sh600000", "name": "样例公司", "nmc": 100000000,
                    "pe": 20, "pb": 2, "change_pct": 1.0, "ticktime": "2024-08-23 15:00:00",
                }]} if market else None)
            if kind == "company_profiles":
                return {"data_date": "2024-08-23", "payload": [profile]} if profile else None
            if kind == "company_relations":
                return {"data_date": "2024-08-23", "payload": [relation]} if relation else None
            return None
        with patch("units.u12_risk_profile.facts.read_fact", side_effect=read_fact), \
             patch("units.u12_risk_profile.pool.read_output", return_value=None):
            return self.unit.analyze({"params": self.unit.params, "replay": ReplayStub()})

    def test_company_facts_and_market_concepts_remain_separate(self):
        result = self._run(self.profile, self.relation)
        item = next(x for x in result["boxes"]["watch"] if x["symbol"] == "sh600000")
        self.assertEqual(item["evidence"]["profile_status"], "available")
        self.assertEqual(item["evidence"]["company_profile"]["main_business"], "通信服务与企业信息服务")
        concept = item["evidence"]["concept_relations"][0]
        self.assertEqual(concept["relation_type"], "market_association")
        self.assertFalse(concept["company_revenue_confirmed"])

    def test_future_collected_profile_is_rejected_from_historical_as_of(self):
        future_profile = {**self.profile, "collected_at": "2024-08-23T15:06:00+08:00"}
        result = self._run(future_profile, self.relation)
        item = next(x for x in result["boxes"]["watch"] if x["symbol"] == "sh600000")
        self.assertIsNone(item["evidence"]["company_profile"])
        self.assertEqual(result["coverage"]["profile_records_rejected_for_time"], 1)
        self.assertEqual(result["status"], "partial")

    def test_profile_fact_can_seed_u12_without_market_all(self):
        result = self._run(self.profile, self.relation, market=False)
        self.assertEqual(result["coverage"]["market_rows"], 0)
        self.assertEqual(result["coverage"]["tracked_symbols"], 1)
        self.assertTrue(any(x["symbol"] == "sh600000" for x in result["boxes"]["watch"]))
        self.assertEqual(result["status"], "partial")


if __name__ == "__main__":
    unittest.main()
