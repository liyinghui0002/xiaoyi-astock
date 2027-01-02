"""U02 publishes its own explicit mainline-expansion reason metadata."""
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from core.u31_public_output_schema import qualify_public_ticket_row
from units.u02_second_leader import U02SecondLeader


class U02SecondLeaderReasonMetadataTests(unittest.TestCase):
    def setUp(self):
        self.unit = U02SecondLeader(mode="test")
        self.market = {
            "kind": "market_all", "data_date": "2024-08-23",
            "payload": [{
                "symbol": "sh600000", "name": "样例补涨股", "code": "600000",
                "change_pct": 5.0, "amount": 1_500_000_000, "turnover": 15.0,
                "nmc": 2_000_000, "price": 10.5, "prev_close": 10.0,
                "ticktime": "2024-08-23 15:00:00",
            }],
        }
        self.boards = {
            "data_date": "2024-08-23",
            "payload": [{"name": "通信", "board_code": "BK001", "chg_pct": 5.0,
                         "lead_name": "主线龙头"}],
        }
        self.member = {
            "symbol": "sh600000", "name": "样例补涨股", "code": "600000",
            "change_pct": 5.0, "amount": 1_500_000_000, "turnover": 15.0,
            "nmc": 2_000_000, "price": 10.5, "prev_close": 10.0,
            "ticktime": "2024-08-23 15:00:00",
        }
        self.features = {
            "missing": False, "ret5": 5.0, "ret20": 5.0,
            "from_high60_pct": -10.0, "vol_ratio5_20": 1.8,
            "above_ma20": True, "breakout20": True, "range20_pct": 12.0,
        }

    def tearDown(self):
        self.unit.store.conn.close()

    def _run(self, recommend_min=68.0, candidate_min=55.0):
        self.unit.params.update({
            "main_line_n": 3, "board_min_chg": 1.0, "pre_top": 16,
            "watch_symbols": [], "lag_lo": 0.5, "lag_hi": 7.0,
            "min_amount": 30_000_000, "recommend_max": 4, "candidate_max": 8,
            "recommend_min": recommend_min, "candidate_min": candidate_min,
            "watch_min": 40.0,
        })

        def read_fact(kind, mode="test"):
            if kind == "market_all":
                return self.market
            if kind == "boards_concept":
                return self.boards
            return None

        with patch("units.u02_second_leader.facts.read_fact", side_effect=read_fact), \
             patch("units.u02_second_leader.facts.public_ref", return_value="fact:market_all:2024-08-23"), \
             patch("units.u02_second_leader.sources.board_members", return_value=[dict(self.member)]), \
             patch("units.u02_second_leader.sources.sina_kline", return_value=[{"close": 10.5}] * 60), \
             patch("units.u02_second_leader.kline_features", return_value=self.features), \
             patch("units.u02_second_leader.risk_annotation.build_u29_flags", return_value={}), \
             patch("units.u02_second_leader.risk_annotation.annotate_u29_risk", return_value=0), \
             patch("units.u02_second_leader.fund_attitude.build_symbol_attitudes", return_value={}), \
             patch("units.u02_second_leader.fund_attitude.annotate_fund_attitude", return_value=0):
            return self.unit.analyze({
                "params": self.unit.params,
                "replay": SimpleNamespace(as_of="2024-08-23T15:00:00+08:00"),
            })

    def test_recommend_ticket_publishes_explicit_second_leader_reason(self):
        result = self._run()
        self.assertEqual(result["status"], "success")
        self.assertEqual(len(result["publish"]["recommend"]), 1)
        ticket = result["publish"]["recommend"][0]
        self.assertEqual(ticket["reason_type"], "mainline_member_laggard_candidate")
        self.assertEqual(ticket["reason_id"], "u02.mainline_member_laggard_candidate.v1")
        self.assertNotIn("reason", ticket)
        qualification = qualify_public_ticket_row(ticket["symbol"], "recommend", ticket, reason_required=True)
        self.assertFalse(qualification["public_output_qualified"])
        self.assertEqual(ticket["score"], 100.0)

    def test_candidate_ticket_adds_metadata_without_formal_reason(self):
        result = self._run(recommend_min=110.0, candidate_min=90.0)
        self.assertEqual(len(result["publish"]["candidate"]), 1)
        ticket = result["publish"]["candidate"][0]
        self.assertEqual(ticket["reason_type"], "mainline_member_laggard_candidate")
        self.assertEqual(ticket["reason_id"], "u02.mainline_member_laggard_candidate.v1")
        self.assertNotIn("reason", ticket)
        qualification = qualify_public_ticket_row(ticket["symbol"], "candidate", ticket, reason_required=True)
        self.assertFalse(qualification["public_output_qualified"])
        self.assertEqual(ticket["score"], 100.0)


if __name__ == "__main__":
    unittest.main()
