"""U01 publishes its own explicit mainline-leader reason metadata without changing its vote."""
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from core.u31_public_output_schema import qualify_public_ticket_row
from units.u01_leader import U01Leader


class U01LeaderReasonMetadataTests(unittest.TestCase):
    def setUp(self):
        self.unit = U01Leader(mode="test")
        self.market = {
            "kind": "market_all", "data_date": "2024-08-23",
            "payload": [{
                "symbol": "sh600000", "name": "样例股票", "code": "600000",
                "change_pct": 9.8, "amount": 3_000_000_000, "turnover": 20.0,
                "nmc": 5_000_000, "price": 10.98, "prev_close": 10.0,
                "ticktime": "2024-08-23 15:00:00",
            }],
        }
        self.boards = {
            "data_date": "2024-08-23",
            "payload": [{"name": "通信", "board_code": "BK001", "chg_pct": 5.0}],
        }
        self.member = {
            "symbol": "sh600000", "name": "样例股票", "code": "600000",
            "change_pct": 9.8, "amount": 3_000_000_000, "turnover": 20.0,
            "nmc": 5_000_000, "price": 10.98, "prev_close": 10.0,
            "ticktime": "2024-08-23 15:00:00",
        }

    def tearDown(self):
        self.unit.store.conn.close()

    def _run(self, recommend_min=72.0, candidate_min=58.0):
        self.unit.params.update({
            "recommend_min": recommend_min, "candidate_min": candidate_min,
            "watch_min": 42.0, "main_line_n": 4, "board_min_chg": 1.0,
            "pre_top": 24, "recommend_max": 5, "candidate_max": 10,
        })

        def read_fact(kind, mode="test"):
            if kind == "market_all":
                return self.market
            if kind == "boards_concept":
                return self.boards
            return None

        with patch("units.u01_leader.facts.read_fact", side_effect=read_fact), \
             patch("units.u01_leader.facts.public_ref", return_value="fact:market_all:2024-08-23"), \
             patch("units.u01_leader.sources.board_members", return_value=[dict(self.member)]), \
             patch("units.u01_leader.sources.sina_kline", return_value=[]), \
             patch("units.u01_leader.kline_features", return_value={"missing": True}), \
             patch("units.u01_leader.risk_annotation.build_u29_flags", return_value={}), \
             patch("units.u01_leader.risk_annotation.annotate_u29_risk", return_value=0), \
             patch("units.u01_leader.fund_attitude.build_symbol_attitudes", return_value={}), \
             patch("units.u01_leader.fund_attitude.annotate_fund_attitude", return_value=0):
            return self.unit.analyze({
                "params": self.unit.params,
                "replay": SimpleNamespace(as_of="2024-08-23T15:00:00+08:00"),
            })

    def test_recommend_ticket_publishes_explicit_unit_owned_reason(self):
        result = self._run()
        self.assertEqual(result["status"], "partial")  # K-line fixture is intentionally unavailable
        self.assertEqual(len(result["publish"]["recommend"]), 1)
        ticket = result["publish"]["recommend"][0]
        self.assertEqual(ticket["reason_type"], "mainline_leader_evidence")
        self.assertEqual(ticket["reason_id"], "u01.mainline_leader_evidence.v1")
        self.assertIn("主线", ticket["reason"])
        self.assertEqual(ticket["score"], 87.5)

    def test_candidate_ticket_adds_metadata_without_qualifying_formal_vote(self):
        result = self._run(recommend_min=90.0, candidate_min=80.0)
        self.assertEqual(len(result["publish"]["candidate"]), 1)
        ticket = result["publish"]["candidate"][0]
        self.assertEqual(ticket["reason_type"], "mainline_leader_evidence")
        self.assertEqual(ticket["reason_id"], "u01.mainline_leader_evidence.v1")
        self.assertNotIn("reason", ticket)
        qualification = qualify_public_ticket_row(ticket["symbol"], "candidate", ticket, reason_required=True)
        self.assertFalse(qualification["public_output_qualified"])
        self.assertIn("formal_reason_missing_or_invalid", qualification["public_output_qualification_issues"])
        self.assertEqual(ticket["score"], 87.5)


if __name__ == "__main__":
    unittest.main()
