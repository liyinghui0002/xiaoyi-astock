import json
import unittest
from pathlib import Path
from unittest.mock import patch

from units.u29_early_risk import U29EarlyRisk, build_observations
from units.u29_lifecycle import validate_lifecycle_event, validate_lifecycle_events
from units.u26_learning import RESEARCH_UNITS


class U29EarlyRiskTests(unittest.TestCase):
    def test_single_source_clue_stays_pending(self):
        records = {
            "u10_announcement": {
                "payload": {"symbols": [{"symbol": "600001", "name": "样本股份",
                                         "categories": ["监管", "股权"]}]}
            }
        }
        result = build_observations(records, {"kind": "market_all", "data_date": "2026-12-27",
                                              "collected_at": "2026-12-27T15:10:00+08:00",
                                              "payload": [{"symbol": "600001", "price": 8.8}]})
        self.assertEqual(len(result["pending"]), 1)
        self.assertEqual(result["pending"][0]["symbol"], "600001")
        self.assertEqual(result["watch"], [])
        self.assertIn("不构成造假", result["pending"][0]["reason"])

    def test_independent_public_sources_promote_only_to_watch(self):
        records = {
            "u10_announcement": {"data_date": "2026-12-27", "payload": {"symbols": [
                {"symbol": "600002", "categories": ["监管"]}
            ]}},
            "u12_risk_profile": {"data_date": "2026-12-27", "payload": {"high_risk": [
                {"symbol": "600002", "flags": ["股东质押", "风险提示"]}
            ]}},
        }
        result = build_observations(records, {"data_date": "2026-12-27", "payload": []})
        self.assertEqual(len(result["watch"]), 1)
        self.assertEqual(result["pending"], [])
        self.assertEqual(set(result["watch"][0]["source_ids"]),
                         {"u10_announcement", "u12_risk_profile"})

    def test_missing_sources_produce_empty_observation_boxes(self):
        result = build_observations({})
        self.assertEqual(result, {"watch": [], "pending": []})

    def test_stale_source_does_not_count_as_current_cross_unit_confirmation(self):
        records = {
            "u10_announcement": {"data_date": "2026-12-27", "payload": {"symbols": [
                {"symbol": "600004", "categories": ["监管"]}
            ]}},
            "u12_risk_profile": {"data_date": "2026-12-20", "payload": {"high_risk": [
                {"symbol": "600004", "flags": ["历史风险提示"]}
            ]}},
        }
        result = build_observations(records, {"data_date": "2026-12-27", "payload": []})
        self.assertEqual(len(result["pending"]), 1)
        self.assertEqual(result["watch"], [])
        self.assertIn("过期来源1个", result["pending"][0]["reason"])

    def test_missing_market_fact_keeps_unit_partial(self):
        unit = U29EarlyRisk(mode="test")
        try:
            with patch("units.u29_early_risk.facts.read_fact", return_value=None), \
                 patch("units.u29_early_risk.pool.read_output", side_effect=lambda uid, mode="normal": (
                     {"payload": {"symbols": [{"symbol": "600005", "categories": ["公告线索"]}]}}
                     if uid == "u10_announcement" else None
                 )):
                result = unit.analyze({"params": unit.params})
            self.assertEqual(result["status"], "partial")
            self.assertEqual(len(result["boxes"]["pending"]), 1)
        finally:
            unit.store.conn.close()

    def test_u29_is_registered_as_a_research_source_for_u26(self):
        self.assertIn("u29_early_risk", RESEARCH_UNITS)

    def test_lifecycle_schema_helper_is_part_of_u29_research_surface(self):
        value = {
            "case_id": "002822:2026-01-22:partial",
            "symbol": "002822",
            "event_type": "risk_warning_partially_removed",
            "event_date": "2026-01-22",
            "first_public_at": "2026-01-21T16:00:00+08:00",
            "collected_at": "2026-12-27T15:00:00+08:00",
            "warning_scope": "delisting",
            "decision_state": "partially_removed",
            "source_url": "https://static.cninfo.com.cn/finalpage/2026-01-21/1224942620.PDF",
            "source_type": "issuer_announcement",
            "evidence_grade": "official_company",
        }
        normalized = validate_lifecycle_event(value)
        self.assertEqual(normalized["symbol"], "002822")
        self.assertEqual(normalized["decision_state"], "partially_removed")

    def test_official_casebook_event_dataset_passes_schema(self):
        path = Path(__file__).resolve().parents[1] / "data" / "research" / "u29_st_lifecycle_events.json"
        dataset = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(dataset["status"], "research_only_not_pit_complete")
        self.assertEqual(dataset["collected_date"], "2026-12-28")
        result = validate_lifecycle_events(dataset["events"])
        self.assertEqual(result["status"], "valid", result["errors"])
        self.assertEqual(len(result["events"]), 19)
        self.assertTrue(all(item["system_discovered_at"] == "UNKNOWN" for item in result["events"]))
        self.assertTrue(all(item["system_consumed_at"] == "UNKNOWN" for item in result["events"]))
        accepted = next(
            item for item in dataset["events"]
            if item["case_id"] == "300125:2025-11-18:reorganization-accepted"
        )
        self.assertEqual(accepted["event_date"], "2025-11-18")
        self.assertEqual(accepted["source_publication_date"], "2025-11-19")
        self.assertEqual(
            accepted["source_url"],
            "https://disc.static.szse.cn/download/disc/disk03/finalpage/2025-11-19/e83e4774-7514-4137-977c-be09624f7446.PDF",
        )
        self.assertEqual(accepted["company_received_at"], "UNKNOWN")
        self.assertEqual(accepted["first_public_at"], "UNKNOWN")
        reimposed = next(
            item for item in dataset["events"]
            if item["case_id"] == "300010:2026-05-06:other-warning-reimposed"
        )
        self.assertEqual(reimposed["event_type"], "risk_warning_reimposed")
        self.assertEqual(reimposed["event_date"], "2026-05-06")
        self.assertEqual(reimposed["source_publication_date"], "2026-04-30")
        self.assertEqual(reimposed["warning_scope"], "other")
        self.assertEqual(reimposed["decision_state"], "reimposed")
        self.assertEqual(reimposed["effective_date"], "2026-05-06")
        self.assertEqual(reimposed["system_discovered_at"], "UNKNOWN")
        self.assertEqual(reimposed["system_consumed_at"], "UNKNOWN")
        self.assertEqual(
            reimposed["source_url"],
            "https://static.cninfo.com.cn/finalpage/2026-04-30/1225269274.PDF",
        )
        self.assertTrue(all(item["collected_at"] == "UNKNOWN" for item in result["events"]))

    def test_malformed_items_are_ignored_without_fabricating_symbols(self):
        records = {
            "u13_fund_flow": {"payload": {"signals": [
                None, {"name": "无代码公司", "signals": ["资金异常"]},
                {"symbol": "600003", "signals": ["资金持续性异常"]}
            ]}}
        }
        result = build_observations(records)
        self.assertEqual(len(result["pending"]), 1)
        self.assertEqual(result["pending"][0]["symbol"], "600003")


if __name__ == "__main__":
    unittest.main()
