"""U23 must anchor its review business date to an injected as_of context."""
import unittest
from unittest.mock import patch

from units.u23_daily_review import U23DailyReview


AS_OF = "2024-08-23T15:05:00+08:00"


def output(unit_id, day, payload):
    return {
        "unit_id": unit_id,
        "data_date": day,
        "published_at": f"{day}T15:00:00+08:00",
        "run_id": f"{unit_id}:{day}",
        "rule_version": "test",
        "payload": payload,
    }


class ReplayStub:
    as_of = AS_OF


class U23DailyReviewAsOfTests(unittest.TestCase):
    def test_review_uses_replay_as_of_instead_of_runner_today(self):
        histories = {
            "u01_leader": [
                output("u01_leader", "2024-08-22", {
                    "recommend": [{"symbol": "sh600000"}], "candidate": []
                }),
                output("u01_leader", "2024-08-23", {
                    "recommend": [{"symbol": "sh600611"}, {"symbol": "sz002261"}],
                    "candidate": [{"symbol": "sh600839"}],
                }),
            ],
            "u12_risk_profile": [
                output("u12_risk_profile", "2024-08-23", {
                    "high_risk": [{"symbol": "sh600611"}]
                })
            ],
            "u19_double_check": [
                output("u19_double_check", "2024-08-23", {
                    "confirmed": [{"symbol": "sh600611"}, {"symbol": "sz002261"}]
                })
            ],
        }
        unit = U23DailyReview(mode="test")
        try:
            with patch("units.u23_daily_review.today_str", return_value="2026-12-23"), \
                 patch("units.u23_daily_review.pool.read_output_history",
                       side_effect=lambda uid, mode="normal": histories.get(uid, [])):
                result = unit.analyze({"params": {}, "mode": "test", "replay": ReplayStub()})

            self.assertEqual(result["coverage"]["day"], "2024-08-23")
            self.assertEqual(result["coverage"]["total_recommend"], 2)
            self.assertEqual(result["coverage"]["total_candidate"], 1)
            self.assertEqual(result["coverage"]["confirmed_by_u19"], 2)
            self.assertEqual(result["coverage"]["risk_overlap_units"], 1)
            review = result["boxes"]["watch"][0]
            self.assertEqual(review["symbol"], "REVIEW:2024-08-23")
            u01 = next(x for x in review["evidence"]["stats"] if x["unit"] == "u01_leader")
            self.assertEqual(u01["delta_recommend"], 1)
        finally:
            unit.store.conn.close()


if __name__ == "__main__":
    unittest.main()
