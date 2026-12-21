import unittest
from unittest.mock import patch

from units.u01_leader import U01Leader


FACT = {
    "kind": "market_all",
    "data_date": "2026-12-22",
    "collected_at": "2026-12-22T10:00:00+08:00",
    "payload": [{"symbol": "sh600000"}],
}
BOARD = {"payload": [{"board_code": "BK001", "name": "主线板块", "chg_pct": 5.0}]}
STOCK = {
    "symbol": "sh600000",
    "code": "600000",
    "name": "浦发银行",
    "change_pct": 5.0,
    "amount": 3e9,
    "turnover": 20.0,
    "nmc": 5e6,
    "price": 10.0,
    "ticktime": "10:00:00",
}
FEATURES = {
    "missing": False,
    "vol_ratio5_20": 2.0,
    "above_ma20": True,
    "consec_limit_up": 1,
    "ret5": 4.0,
    "ret20": 8.0,
    "from_high60_pct": -3.0,
    "zt_count_10": 1,
    "smoothness": 1.2,
    "from_low60_pct": 20.0,
    "ma5": 9.8,
}


class U01FundIntegrationTests(unittest.TestCase):
    def run_u01(self, observation):
        unit = object.__new__(U01Leader)
        unit.mode = "test"
        params = {
            "board_min_chg": 1.0,
            "main_line_n": 4,
            "pre_top": 24,
            "recommend_max": 5,
            "candidate_max": 10,
            "recommend_min": 72.0,
            "candidate_min": 58.0,
            "watch_min": 42.0,
        }

        def read_fact(kind, mode="test"):
            if kind == "market_all":
                return FACT
            if kind == "boards_concept":
                return BOARD
            return {"payload": []}

        observations = [observation] if observation else []
        with patch("units.u01_leader.facts.read_fact", side_effect=read_fact) as _facts:
            with patch("units.u01_leader.shared_pool.read_output",
                       return_value={"payload": {"fact_ref": {"data_date": FACT["data_date"], "collected_at": FACT["collected_at"]}, "observations": observations}}):
                with patch("units.u01_leader.sources.board_members", return_value=[dict(STOCK)]):
                    with patch("units.u01_leader.sources.sina_kline", return_value=[{"close": 10}]):
                        with patch("units.u01_leader.kline_features", return_value=dict(FEATURES)):
                            return unit.analyze({"params": params})

    def test_current_fund_observation_receives_full_capital_weight(self):
        result = self.run_u01({"symbol": "sh600000", "price_vs_vwap_pct": 2.0})
        item = result["boxes"]["raw"][0]
        self.assertEqual(item["evidence"]["score_breakdown"]["capital_score"], 50.0)
        self.assertEqual(item["score"], 96.5)
        self.assertEqual(item["evidence"]["score_breakdown"]["capital_first_reference_score"], 98.2)
        self.assertEqual(result["coverage"]["vwap_confirmation_count"], 1)

    def test_missing_u13_observation_does_not_block_u01(self):
        result = self.run_u01(None)
        item = result["boxes"]["raw"][0]
        self.assertEqual(result["status"], "success")
        self.assertEqual(item["evidence"]["score_breakdown"]["capital_score"], 35.0)
        self.assertEqual(item["score"], 96.5)
        self.assertEqual(item["evidence"]["score_breakdown"]["capital_first_reference_score"], 83.2)
        self.assertEqual(result["coverage"]["vwap_confirmation_missing"], 1)


if __name__ == "__main__":
    unittest.main()
