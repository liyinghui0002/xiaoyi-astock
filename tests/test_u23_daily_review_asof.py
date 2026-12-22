"""U23 must anchor daily review to ReplayContext.as_of, never the runner's current date."""
import unittest

from core.replay import ReplayContext
from units.u23_daily_review import U23DailyReview


AS_OF = "2024-08-23T15:05:00+08:00"


def output(unit_id, day, payload, published_at=None):
    return {
        "unit_id": unit_id,
        "data_date": day,
        "published_at": published_at or f"{day}T15:00:00+08:00",
        "run_id": f"{unit_id}:{day}",
        "rule_version": "test",
        "payload": payload,
    }


class U23DailyReviewAsOfTests(unittest.TestCase):
    def test_review_uses_replay_as_of_and_excludes_future_outputs(self):
        outputs = {
            "u01_leader": [
                output("u01_leader", "2024-08-22", {
                    "recommend": [{"symbol": "sh600000"}], "candidate": []
                }),
                output("u01_leader", "2024-08-23", {
                    "recommend": [{"symbol": "sh600611"}, {"symbol": "sz002261"}],
                    "candidate": [{"symbol": "sh600839"}],
                }),
                output("u01_leader", "2024-08-24", {
                    "recommend": [{"symbol": "FUTURE"}], "candidate": []
                }),
            ],
            "u12_risk_profile": [
                output("u12_risk_profile", "2024-08-23", {
                    "high_risk": [{"symbol": "sh600611"}]
                }),
                output("u12_risk_profile", "2024-08-24", {
                    "high_risk": [{"symbol": "FUTURE"}]
                }),
            ],
            "u19_double_check": [
                output("u19_double_check", "2024-08-23", {
                    "confirmed": [{"symbol": "sh600611"}, {"symbol": "sz002261"}]
                })
            ],
        }
        ctx = ReplayContext(
            unit_id="u23_daily_review",
            as_of=AS_OF,
            outputs=outputs,
            case_id="u23-asof-date-anchor",
            code_version="test",
        )
        unit = U23DailyReview(mode="test")
        try:
            receipt = unit.run(replay_context=ctx)
            self.assertEqual(receipt["status"], "success", receipt)
            self.assertEqual(receipt["coverage"]["day"], "2024-08-23")
            self.assertEqual(receipt["coverage"]["total_recommend"], 2)
            self.assertEqual(receipt["coverage"]["total_candidate"], 1)
            self.assertEqual(receipt["coverage"]["confirmed_by_u19"], 2)
            self.assertEqual(receipt["coverage"]["risk_overlap_units"], 1)
            u01 = next(x for x in receipt["notes"].get("stats", []) if x["unit"] == "u01_leader") \
                if receipt["notes"].get("stats") else None
            self.assertIsNone(u01)  # detailed per-unit stats are persisted in the watch finding
            rows = unit.store.box_events("watch", run_id=receipt["run_id"], limit=1)
            self.assertEqual(rows[0]["symbol"], "REVIEW:2024-08-23")
            self.assertFalse(receipt["published_to_pool"])
            self.assertTrue(receipt.get("replay_publication_suppressed"))
        finally:
            unit.store.conn.close()


if __name__ == "__main__":
    unittest.main()
