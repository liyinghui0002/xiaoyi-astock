"""Regression tests for the public U13 fund-flow window contract."""
from __future__ import annotations

import unittest

from core.pool import safe_public_payload


class PublicFundFlowWindowTests(unittest.TestCase):
    def test_u13_numeric_windows_and_scoped_nested_contract_survive(self):
        windows = {}
        for horizon in ("3", "5", "10", "20"):
            windows[horizon] = {
                "status": "complete",
                "knowledge_mode": "system_collected_by_asof",
                "required_trading_days": int(horizon),
                "available_trading_days": int(horizon),
                "net_amount": 123.45,
                "turnover_amount": 1000.0,
                "turnover_available_days": int(horizon),
                "turnover_missing_days": 0,
                "net_pct_of_turnover": 12.345,
                "provider_contract": {
                    "vendor": "vendor-a",
                    "source": "fund_flow_daily",
                    "amount_unit": "CNY",
                    "flow_definition": "provider_estimated_net_flow",
                    "secret_token": "must-not-publish",
                },
                "positive_days": int(horizon),
                "negative_days": 0,
                "flat_days": 0,
                "continuity": {
                    "positive_day_ratio": 1.0,
                    "negative_day_ratio": 0.0,
                    "flat_day_ratio": 0.0,
                    "longest_positive_streak": int(horizon),
                    "longest_negative_streak": 0,
                    "trailing_positive_streak": int(horizon),
                    "trailing_negative_streak": 0,
                    "net_direction_trailing_streak": int(horizon),
                    "daily_direction_sequence": [
                        {"data_date": "2026-12-29", "sign": 1, "direction": "positive",
                         "source_available_at": "2026-12-29T15:00:00+08:00",
                         "collected_at": "2026-12-29T15:01:00+08:00",
                         "unapproved": "drop-me"}
                    ],
                    "free_text": "drop-me",
                },
                "direction": "net_inflow",
                "unapproved_nested": {"private": "drop-me"},
            }

        sanitized = safe_public_payload({
            "active": [{
                "symbol": "600000",
                "flow_windows": {
                    **windows,
                    "1m": {"status": "complete"},
                    "30": {"status": "complete"},
                    "custom": {"status": "complete"},
                    "5m": {"inflow_yi": 2.0, "outflow_yi": 1.0, "private": "drop-me"},
                },
            }],
            "free_text": "drop-me",
        })

        active = sanitized["active"]
        self.assertEqual(len(active), 1)
        public_windows = active[0]["flow_windows"]
        self.assertEqual(set(public_windows), {"3", "5", "10", "20", "1m", "5m"})
        self.assertEqual(public_windows["5m"]["inflow_yi"], 2.0)
        self.assertNotIn("private", public_windows["5m"])
        for horizon, window in ((key, value) for key, value in public_windows.items() if key in {"3", "5", "10", "20"}):
            self.assertEqual(window["required_trading_days"], int(horizon))
            self.assertEqual(window["knowledge_mode"], "system_collected_by_asof")
            self.assertEqual(window["provider_contract"], {
                "vendor": "vendor-a",
                "source": "fund_flow_daily",
                "amount_unit": "CNY",
                "flow_definition": "provider_estimated_net_flow",
            })
            self.assertEqual(window["continuity"]["daily_direction_sequence"], [
                {"data_date": "2026-12-29", "sign": 1, "direction": "positive",
                 "source_available_at": "2026-12-29T15:00:00+08:00",
                 "collected_at": "2026-12-29T15:01:00+08:00"}
            ])
            self.assertNotIn("free_text", window["continuity"])
            self.assertNotIn("unapproved_nested", window)
            self.assertNotIn("secret_token", window["provider_contract"])
        self.assertNotIn("free_text", sanitized)


if __name__ == "__main__":
    unittest.main()
