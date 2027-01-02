"""U09 publishes its own nonholding intraday T-adaptability reason metadata."""
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from core.u31_public_output_schema import qualify_public_ticket_row
from units.u09_candidate_t import U09CandidateT


class U09CandidateTReasonMetadataTests(unittest.TestCase):
    def setUp(self):
        self.unit = U09CandidateT(mode="test")
        self.market = {
            "kind": "market_all", "data_date": "2024-08-23",
            "payload": [{
                "symbol": "sz000001", "name": "样例做T候选", "change_pct": 3.0,
                "amount": 500_000_000, "turnover": 15.0,
                "high": 10.5, "low": 9.5, "prev_close": 10.0, "price": 10.2,
                "ticktime": "2024-08-23 15:00:00",
            }],
        }

    def tearDown(self):
        self.unit.store.conn.close()

    def _run(self, recommend_min=70.0, candidate_min=55.0):
        self.unit.params.update({
            "subscribe_units": ["u01_leader"], "max_items": 10,
            "min_amount": 300_000_000, "min_amplitude": 3.0, "min_change_pct": 1.0,
            "recommend_min": recommend_min, "candidate_min": candidate_min,
        })
        with patch("units.u09_candidate_t.facts.read_fact",
                   side_effect=lambda kind, mode="test": self.market if kind == "market_all" else None), \
             patch("units.u09_candidate_t.facts.public_ref", return_value="fact:market_all:2024-08-23"), \
             patch("units.u09_candidate_t.pool.read_output",
                   return_value={"payload": {"recommend": [{"symbol": "sz000001"}]}}), \
             patch("units.u09_candidate_t._intraday",
                   return_value={"vwap": 10.0, "day_low": 9.5, "day_high": 10.5,
                                 "last_time": "2024-08-23 14:59:00"}):
            return self.unit.analyze({
                "params": self.unit.params,
                "replay": SimpleNamespace(as_of="2024-08-23T15:00:00+08:00"),
            })

    def test_recommend_ticket_publishes_explicit_t_adaptability_reason(self):
        result = self._run()
        self.assertEqual(result["status"], "success")
        self.assertEqual(len(result["publish"]["recommend"]), 1)
        ticket = result["publish"]["recommend"][0]
        self.assertEqual(ticket["reason_type"], "nonholding_intraday_t_adaptability")
        self.assertEqual(ticket["reason_id"], "u09.nonholding_intraday_t_adaptability.v1")
        self.assertNotIn("reason", ticket)
        qualification = qualify_public_ticket_row(ticket["symbol"], "recommend", ticket, reason_required=True)
        self.assertFalse(qualification["public_output_qualified"])
        self.assertEqual(ticket["score"], 77.5)

    def test_candidate_ticket_adds_metadata_without_formal_reason(self):
        result = self._run(recommend_min=90.0, candidate_min=70.0)
        self.assertEqual(len(result["publish"]["candidate"]), 1)
        ticket = result["publish"]["candidate"][0]
        self.assertEqual(ticket["reason_type"], "nonholding_intraday_t_adaptability")
        self.assertEqual(ticket["reason_id"], "u09.nonholding_intraday_t_adaptability.v1")
        self.assertNotIn("reason", ticket)
        qualification = qualify_public_ticket_row(ticket["symbol"], "candidate", ticket, reason_required=True)
        self.assertFalse(qualification["public_output_qualified"])
        self.assertEqual(ticket["score"], 77.5)


if __name__ == "__main__":
    unittest.main()
