import math
import unittest
from pathlib import Path

from core import pool


class PublicPoolBoxesTests(unittest.TestCase):
    def test_non_finite_scores_are_dropped(self):
        published = pool.public_boxes({"recommend": [
            {"symbol": "sh600000", "score": float("nan")},
            {"symbol": "sz000001", "score": 70.0},
        ]})
        self.assertNotIn("score", published["recommend"][0])
        self.assertEqual(published["recommend"][1]["score"], 70.0)

    def test_strategy_and_research_publishers_opt_in_to_sanitized_boxes(self):
        root = Path(__file__).resolve().parents[1]
        for unit in (
            "u01_leader", "u02_second_leader", "u03_old_leader",
            "u04_ambush", "u06_demon_radar", "u07_omission_scan",
            "u28_pre_layout",
        ):
            source = (root / "units" / f"{unit}.py").read_text(encoding="utf-8")
            self.assertIn("pool.public_boxes(", source, unit)

    def test_only_explicit_public_fields_and_boxes_are_published(self):
        item = {
            "symbol": "sh600000", "name": "fixture", "score": 70,
            "reason": "public reason",
            "evidence": {
                "fact_ref": {"kind": "market_all", "data_date": "2026-12-25",
                             "private_position": {"shares": 1000}},
                "kline": {"ret5": 3.2, "above_ma20": True,
                          "account": {"id": "secret"}},
                "boards": ["AI", "算力"],
                "market_stage": "risk_on", "sector_index_symbol": "sh000300",
                "private_position": {"shares": 1000},
                "account": {"balance": 100000},
                "token": "secret-token", "secret": "secret",
                "password": "secret", "cost_basis": 12.3,
                "unknown_nested": {"leak": "must not pass"},
                "raw_ticks": [1, 2, 3],
            },
            "source_ids": ["fact:market_all"], "source_timestamp": "2026-12-25",
            "pick_date": "2026-12-25",
            "risks": ["risk"], "invalid_conditions": ["invalidation"],
            "private_position": {"shares": 1000}, "raw_ticks": [1, 2, 3],
        }
        published = pool.public_boxes({
            "recommend": [item], "raw": [item], "internal": [item],
        })
        self.assertEqual(set(published), {"recommend"})
        safe = published["recommend"][0]
        self.assertNotIn("private_position", safe)
        self.assertNotIn("raw_ticks", safe)
        self.assertEqual(safe["evidence"]["fact_ref"],
                         {"kind": "market_all", "data_date": "2026-12-25"})
        self.assertEqual(safe["evidence"]["kline"], {"ret5": 3.2, "above_ma20": True})
        self.assertEqual(safe["evidence"]["boards"], ["AI", "算力"])
        self.assertEqual(safe["evidence"]["market_stage"], "risk_on")
        self.assertEqual(safe["evidence"]["sector_index_symbol"], "sh000300")
        self.assertEqual(safe["pick_date"], "2026-12-25")
        for key in ("private_position", "account", "token", "secret", "password",
                    "cost_basis", "unknown_nested", "raw_ticks"):
            self.assertNotIn(key, safe["evidence"])

    def test_skips_items_without_symbol_and_normalizes_optional_fields(self):
        published = pool.public_boxes({"watch": [{"name": "no symbol"}, {
            "symbol": "sz000001", "name": "fixture",
        }]})
        self.assertEqual(len(published["watch"]), 1)
        self.assertEqual(published["watch"][0]["source_timestamp"], "missing")
        self.assertEqual(published["watch"][0]["source_ids"], [])
        self.assertEqual(published["watch"][0]["risks"], [])
        self.assertEqual(published["watch"][0]["invalid_conditions"], [])

    def test_unknown_nested_objects_are_dropped_but_known_scalar_evidence_survives(self):
        published = pool.public_boxes({"candidate": [{
            "symbol": "sz000001",
            "evidence": {
                "change_pct": 5.2, "fact_ref": {"data_date": "2026-12-25"},
                "mystery": {"private": True}, "kline": {"ret20": 8.1, "raw": [1, 2]},
            },
        }]})
        evidence = published["candidate"][0]["evidence"]
        self.assertEqual(evidence["change_pct"], 5.2)
        self.assertEqual(evidence["fact_ref"], {"data_date": "2026-12-25"})
        self.assertEqual(evidence["kline"], {"ret20": 8.1})
        self.assertNotIn("mystery", evidence)


if __name__ == "__main__":
    unittest.main()
