import unittest
from unittest.mock import patch

from units.u23_daily_review import U23DailyReview


def record(day, payload, version="v1"):
    return {"data_date": day, "published_at": day + "T16:00:00+08:00",
            "rule_version": version, "payload": payload}


class U23DailyReviewTests(unittest.TestCase):
    def setUp(self):
        self.unit = U23DailyReview(mode="test")

    def tearDown(self):
        self.unit.store.conn.close()

    def test_includes_u26_learning_case_maturity_summary(self):
        history = {
            "u26_learning": [record("2026-12-24", {
                "library_total": 10, "matured_cases": 4, "pending_cases": 3,
                "insufficient_cases": 2, "unavailable_cases": 1,
                "missing_stock_fact": 2, "unchanged_cases": 5, "pending_revisited": 3,
                "case_summaries": [{"symbol": "sh600000"}],
            })],
        }
        with patch("units.u23_daily_review.today_str", return_value="2026-12-24"), \
             patch("units.u23_daily_review.pool.read_output_history",
                   side_effect=lambda uid, mode="normal": history.get(uid, [])):
            result = self.unit.analyze({"params": self.unit.params})
        summary = result["publish"]["learning_case_summary"]
        self.assertTrue(summary["available"])
        self.assertEqual(summary["matured_cases"], 4)
        self.assertEqual(summary["insufficient_cases"], 2)
        self.assertEqual(result["coverage"]["u26_learning_library_total"], 10)
        self.assertEqual(result["coverage"]["u26_learning_pending_cases"], 3)

    def test_latest_u19_verdict_uses_timestamp_not_file_order(self):
        history = {
            "u19_double_check": [
                record("2026-12-24", {"doubted": [{"symbol": "sh600000"}]}),
                {**record("2026-12-24", {"confirmed": [{"symbol": "sh600000"}]}),
                 "published_at": "2026-12-24T15:00:00+08:00"},
            ],
        }
        with patch("units.u23_daily_review.today_str", return_value="2026-12-24"), \
             patch("units.u23_daily_review.pool.read_output_history",
                   side_effect=lambda uid, mode="normal": history.get(uid, [])):
            result = self.unit.analyze({"params": self.unit.params})
        self.assertEqual(result["coverage"]["confirmed_by_u19"], 0)
        self.assertEqual(result["coverage"]["doubted_by_u19"], 1)

    def test_counts_all_lifecycle_boxes_and_latest_u19_verdicts(self):
        history = {
            "u01_leader": [
                record("2026-12-23", {"public_boxes": {
                    "recommend": [{"symbol": "sh600000"}],
                    "candidate": [{"symbol": "sz000001"}, {"symbol": "sz000002"}],
                    "watch": [{"symbol": "sz000003"}], "pending": [],
                }}),
                record("2026-12-24", {"public_boxes": {
                    "recommend": [{"symbol": "sh600000"}, {"symbol": "sh600001"}],
                    "candidate": [{"symbol": "sz000001"}, {"symbol": "sz000002"}, {"symbol": "sz000003"}],
                    "watch": [{"symbol": "sz000004"} for _ in range(4)],
                    "pending": [{"symbol": "sz000005"}],
                }}),
            ],
            "u12_risk_profile": [record("2026-12-24", {"high_risk": [{"symbol": "sh600000"}]})],
            "u19_double_check": [
                record("2026-12-24", {"confirmed": [{"symbol": "sh600000"}],
                                      "doubted": [{"symbol": "sz000001"}]}),
                record("2026-12-24", {"confirmed": [{"symbol": "sz000001"}],
                                      "doubted": [{"symbol": "sz000002"}]}),
            ],
            "u28_pre_layout": [record("2026-12-24", {"public_boxes": {
                "candidate": [{"symbol": "sz000010"}], "watch": [{"symbol": "sz000011"}],
            }})],
            "u09_candidate_t": [record("2026-12-24", {"public_boxes": {
                "candidate": [{"symbol": "sz000020"}],
            }})],
        }
        def read_history(uid, mode="normal"):
            return history.get(uid, [])
        with patch("units.u23_daily_review.today_str", return_value="2026-12-24"), \
             patch("units.u23_daily_review.pool.read_output_history", side_effect=read_history) as reader:
            result = self.unit.analyze({"params": self.unit.params})
        u01 = next(x for x in result["publish"]["stats"] if x["unit"] == "u01_leader")
        self.assertEqual([u01[x] for x in ("recommend", "candidate", "watch", "pending")], [2, 3, 4, 1])
        self.assertEqual(u01["delta"]["recommend"], 1)
        self.assertEqual(u01["delta"]["candidate"], 1)
        self.assertEqual(u01["risk_overlap"], ["sh600000"])
        self.assertEqual(result["coverage"]["confirmed_by_u19"], 2)
        self.assertEqual(result["coverage"]["doubted_by_u19"], 1)
        # E-165 遗留统一：计数字段必须带 _count 后缀，不与 u19 列表语义键同名
        self.assertEqual(result["publish"]["confirmed_count"], 2)
        self.assertEqual(result["publish"]["doubted_count"], 1)
        self.assertNotIn("confirmed", result["publish"])
        self.assertNotIn("doubted", result["publish"])
        self.assertEqual(result["coverage"]["u19_confirmation_rate"], 0.6667)
        self.assertEqual(result["coverage"]["research_units"], 1)
        self.assertEqual(result["coverage"]["t_candidate_units"], 1)
        called = {call.args[0] for call in reader.call_args_list}
        self.assertNotIn("u08_position_t", called)


if __name__ == "__main__":
    unittest.main()
