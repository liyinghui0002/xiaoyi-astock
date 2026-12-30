"""U30 isolated UnitBase mode=test lifecycle smoke; all state stays under temp paths."""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from core import pool
from units.u30_cross_board import U30CrossBoard


def _board_fact(kind: str, day: str, name: str, code: str):
    return {
        "kind": f"boards_{kind}",
        "data_date": day,
        "collected_at": f"{day}T16:00:00+08:00",
        "source_timestamp": "missing",
        "quality": {"status": "ok", "source": f"fixture_{kind}"},
        "payload": [{
            "board_code": code,
            "name": name,
            "chg_pct": 1.8,
            "amount": 100.0,
            "count": 20,
        }],
    }


def _u13_payload(day: str):
    active = {"symbol": "sh600000", "flow_windows": {}}
    for horizon in (3, 5, 10, 20):
        active["flow_windows"][str(horizon)] = {
            "status": "complete",
            "required_trading_days": horizon,
            "available_trading_days": horizon,
            "net_amount": float(horizon * 100),
            "turnover_amount": float(horizon * 1000),
            "turnover_available_days": horizon,
            "turnover_missing_days": 0,
            "net_pct_of_turnover": 10.0,
            "provider_contract": {
                "vendor": "fixture",
                "source": "fixture_fund_flow",
                "amount_unit": "CNY",
                "flow_definition": "fixture_descriptive_estimate",
            },
            "positive_days": horizon,
            "negative_days": 0,
            "flat_days": 0,
            "continuity": {
                "positive_day_ratio": 1.0,
                "negative_day_ratio": 0.0,
                "flat_day_ratio": 0.0,
                "longest_positive_streak": horizon,
                "longest_negative_streak": 0,
                "trailing_positive_streak": horizon,
                "trailing_negative_streak": 0,
                "net_direction_trailing_streak": horizon,
                "daily_direction_sequence": [
                    {"data_date": day, "sign": 1, "direction": "positive"}
                    for _ in range(horizon)
                ],
            },
            "direction": "net_inflow",
        }
    return {"kind": "fund_flow", "target_date": day, "active": [active]}


class U30IsolatedModeTests(unittest.TestCase):
    def test_unitbase_mode_test_lifecycle_uses_temp_state_and_public_pool_history(self):
        day = "2026-12-29"
        market = {
            "data_date": day,
            "collected_at": f"{day}T16:00:00+08:00",
            "source_timestamp": "missing",
            "payload": [{
                "symbol": "sh600000",
                "name": "测试股票",
                "price": 10.0,
                "change_pct": 2.0,
                "amount": 1000.0,
            }],
        }
        flow = {
            "data_date": day,
            "collected_at": f"{day}T16:00:00+08:00",
            "payload": [],
        }
        industry = _board_fact("industry", day, "行业甲", "new_blhy")
        concept = _board_fact("concept", day, "概念乙", "new_concept")

        with tempfile.TemporaryDirectory(prefix="u30-mode-test-") as tmp:
            root = Path(tmp)
            unit_dir = root / "units" / "u30_cross_board"
            test_pool = root / "shared_pool-test"
            normal_pool = root / "shared_pool"

            def isolated_unit_dir(unit_id: str):
                path = root / "units" / unit_id
                path.mkdir(parents=True, exist_ok=True)
                return path

            def read_fact(kind: str, mode: str = "normal"):
                if kind == "market_all":
                    return market
                if kind == "fund_flow_daily":
                    return flow
                if kind == "boards_industry":
                    return industry
                if kind == "boards_concept":
                    return concept
                return None

            def recent_boards(kind: str, as_of: str, *, mode: str, lookback_calendar_days: int):
                if kind == "boards_industry":
                    return [industry]
                if kind == "boards_concept":
                    return [concept]
                return []

            with patch("core.unit.unit_dir", side_effect=isolated_unit_dir), \
                 patch("core.pool.POOL_TEST", test_pool), \
                 patch("core.pool.POOL", normal_pool), \
                 patch("units.u30_cross_board.facts.read_fact", side_effect=read_fact), \
                 patch("units.u30_cross_board.read_recent_board_facts", side_effect=recent_boards):
                self.assertTrue(pool.publish(
                    "u13_fund_flow", _u13_payload(day), mode="test",
                    rule_version="fixture", run_id="u13-fixture-1",
                ))
                self.assertTrue(pool.publish(
                    "u01_leader",
                    {
                        "kind": "leader",
                        "fact_ref": {"data_date": day},
                        "recommend": [{
                            "symbol": "sh600000", "name": "测试股票",
                            "score": 88.0, "reason": "fixture U01",
                        }],
                    },
                    mode="test", rule_version="fixture", run_id="u01-fixture-1",
                ))
                self.assertTrue(pool.publish(
                    "u02_second_leader",
                    {
                        "kind": "second_leader",
                        "fact_ref": {"data_date": day},
                        "candidate": [],
                    },
                    mode="test", rule_version="fixture", run_id="u02-fixture-1",
                ))
                self.assertTrue(pool.publish(
                    "u03_old_leader",
                    {
                        "kind": "old_leader",
                        "fact_ref": {"data_date": day},
                        "candidate": [],
                        "watch": [],
                    },
                    mode="test", rule_version="fixture", run_id="u03-fixture-1",
                ))

                unit = U30CrossBoard(mode="test")
                try:
                    first = unit.run()
                    self.assertEqual(first["mode"], "test")
                    self.assertNotEqual(first["status"], "failed")
                    self.assertTrue(first["published_to_pool"])
                    self.assertEqual(first["outputs_published"], 1)
                    self.assertTrue(any(
                        ref.get("unit_id") == "u13_fund_flow"
                        for ref in first.get("consumed_output_refs", [])
                    ))
                    first_output = pool.read_output("u30_cross_board", mode="test")
                    self.assertIsNotNone(first_output)
                    first_watch = first_output["payload"]["watchlist"]
                    self.assertEqual(len(first_watch), 1)
                    self.assertEqual(first_watch[0]["status"], "newly_observed")

                    self.assertTrue(pool.publish(
                        "u02_second_leader",
                        {
                            "kind": "second_leader",
                            "fact_ref": {"data_date": day},
                            "candidate": [{
                                "symbol": "sh600000", "name": "测试股票",
                                "score": 12.0, "reason": "fixture U02",
                            }],
                        },
                        mode="test", rule_version="fixture", run_id="u02-fixture-2",
                    ))
                    second = unit.run()
                    self.assertEqual(second["mode"], "test")
                    self.assertNotEqual(second["status"], "failed")
                    self.assertTrue(second["published_to_pool"])
                    self.assertTrue(any(
                        ref.get("unit_id") == "u30_cross_board"
                        for ref in second.get("consumed_output_refs", [])
                    ))
                    second_output = pool.read_output("u30_cross_board", mode="test")
                    self.assertEqual(
                        second_output["payload"]["watchlist"][0]["status"],
                        "role_expanded",
                    )
                    history = pool.read_output_history("u30_cross_board", mode="test", limit=5)
                    self.assertEqual(len(history), 2)
                finally:
                    unit.close()

            self.assertTrue((unit_dir / "state.test.sqlite").exists())
            self.assertFalse((unit_dir / "state.sqlite").exists())
            self.assertTrue(test_pool.exists())
            self.assertFalse(normal_pool.exists())


if __name__ == "__main__":
    unittest.main()
