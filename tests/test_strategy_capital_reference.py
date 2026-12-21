import unittest
from contextlib import ExitStack
from unittest.mock import patch

from units.u02_second_leader import U02SecondLeader
from units.u03_old_leader import U03OldLeader
from units.u04_ambush import U04Ambush
from units.u06_demon_radar import U06DemonRadar
from units.u07_omission_scan import U07OmissionScan


FACT = {
    "kind": "market_all",
    "data_date": "2026-12-22",
    "collected_at": "2026-12-22T10:00:00+08:00",
    "payload": [],
}
BOARD = {
    "payload": [{
        "board_code": "BK001", "name": "测试主线", "chg_pct": 5.0,
        "lead_name": "测试龙头",
    }]
}
STOCK = {
    "symbol": "sh600000", "code": "600000", "name": "测试标的",
    "change_pct": 3.0, "amount": 3e9, "turnover": 20.0,
    "nmc": 1e6, "price": 10.0, "ticktime": "10:00:00",
    "high": 11.0, "low": 9.0, "prev_close": 10.0,
}
KLINE = [{"close": 100.0} for _ in range(59)] + [{"close": 50.0}]
FEATURES = {
    "missing": False, "ret5": 5.0, "ret20": 0.0, "ret60": 10.0,
    "from_high60_pct": -2.0, "from_low60_pct": 20.0,
    "vol_ratio5_20": 1.8, "above_ma20": True, "above_ma60": True,
    "ma5_gt_ma10": True, "breakout20": True, "consec_limit_up": 1,
    "zt_count_10": 1, "range20_pct": 0.0, "volatility20": 0.0,
    "up_days_20": 0.7, "smoothness": 1.0,
}


class StrategyCapitalReferenceTests(unittest.TestCase):
    def _run(self, module, cls, stock=None, observation=True):
        unit = object.__new__(cls)
        unit.mode = "test"
        stock = dict(stock or STOCK)
        obs = [{
            "symbol": stock["symbol"], "price_vs_vwap_pct": 2.0,
            "moneyflow": {"net_amount": 999999},
        }] if observation else []

        def read_fact(kind, mode="test"):
            if kind == "market_all":
                return {**FACT, "payload": [dict(stock)]}
            if kind in ("boards_concept", "boards_industry"):
                return BOARD
            return {"payload": []}

        with ExitStack() as stack:
            stack.enter_context(patch(f"{module}.facts.read_fact", side_effect=read_fact))
            stack.enter_context(patch(f"{module}.shared_pool.read_output",
                                      return_value={"payload": {"fact_ref": {"data_date": FACT["data_date"], "collected_at": FACT["collected_at"]}, "observations": obs}}))
            if module == "units.u02_second_leader":
                stack.enter_context(patch(f"{module}.sources.board_members", return_value=[dict(stock)]))
            if module in (
                "units.u02_second_leader", "units.u03_old_leader",
                "units.u04_ambush", "units.u07_omission_scan",
            ):
                stack.enter_context(patch(f"{module}.sources.sina_kline", return_value=KLINE))
                stack.enter_context(patch(f"{module}.kline_features", return_value=dict(FEATURES)))
            if module == "units.u07_omission_scan":
                stack.enter_context(patch("core.pool.read_all_outputs", return_value={}))
            result = unit.analyze({"params": dict(cls.default_params)})
        return result

    def _assert_capital_reference(self, result):
        self.assertEqual(result["status"], "success")
        item = result["boxes"]["raw"][0]
        fund = item["evidence"]["fund_behavior"]
        self.assertEqual(fund["score"], round(sum(fund["components"].values()), 2))
        self.assertGreater(fund["score"], 0)
        self.assertEqual(fund["max_score"], 50)
        self.assertEqual(item["evidence"]["capital_first_reference_score"],
                         round(fund["score"] + item["score"] * 0.5, 1))
        self.assertIn("pool:u13_fund_flow", item["source_ids"])

    def test_u02_second_leader_uses_optional_capital_reference(self):
        self._assert_capital_reference(self._run(
            "units.u02_second_leader", U02SecondLeader,
            stock={**STOCK, "change_pct": 3.0, "amount": 3e9},
        ))

    def test_u03_old_leader_uses_optional_capital_reference(self):
        self._assert_capital_reference(self._run(
            "units.u03_old_leader", U03OldLeader,
            stock={**STOCK, "change_pct": 3.0, "amount": 3e9},
        ))

    def test_u04_ambush_uses_optional_capital_reference(self):
        self._assert_capital_reference(self._run(
            "units.u04_ambush", U04Ambush,
            stock={**STOCK, "change_pct": 1.0, "amount": 5e8, "nmc": 1e6, "turnover": 8.0},
        ))

    def test_u06_demon_radar_runs_without_u13_observation(self):
        result = self._run(
            "units.u06_demon_radar", U06DemonRadar,
            stock={**STOCK, "change_pct": 10.0, "amount": 3e9, "turnover": 25.0},
            observation=False,
        )
        self.assertEqual(result["status"], "success")
        item = result["boxes"]["raw"][0]
        self.assertEqual(item["evidence"]["fund_behavior"]["score"], 35.0)
        self.assertEqual(item["evidence"]["capital_first_reference_score"],
                         round(35.0 + item["score"] * 0.5, 1))
        self.assertNotIn("pool:u13_fund_flow", item["source_ids"])

    def test_u07_omission_scan_uses_optional_capital_reference(self):
        self._assert_capital_reference(self._run(
            "units.u07_omission_scan", U07OmissionScan,
            stock={**STOCK, "change_pct": 3.0, "amount": 1e9, "nmc": 1e6},
        ))


if __name__ == "__main__":
    unittest.main()
