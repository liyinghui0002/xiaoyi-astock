"""Regression tests for Candidate-T public watch output and daily brief rendering."""
import unittest

from units.u09_candidate_t import _public_watch_items
from units.u27_display import _candidate_t_lines


class CandidateTVisibilityTests(unittest.TestCase):
    def test_public_watch_payload_keeps_source_and_excludes_private_fields(self):
        source = [{
            "symbol": "000001", "name": "平安银行", "score": 82.5,
            "evidence": {"from_unit": "u01_leader", "from_box": "watch",
                         "cost": 10.2, "qty": 1000, "available": 500},
        }]
        result = _public_watch_items(source)
        self.assertEqual(result, [{
            "symbol": "000001", "name": "平安银行", "score": 82.5,
            "from_unit": "u01_leader", "from_box": "watch",
        }])
        self.assertNotIn("cost", result[0])
        self.assertNotIn("qty", result[0])

    def test_daily_brief_shows_recommend_candidate_and_watch(self):
        lines = _candidate_t_lines({
            "recommend": [{"symbol": "000001", "name": "平安银行", "score": 82}],
            "candidate": [{"symbol": "000002", "name": "万科A", "score": 61}],
            "watch": [{"symbol": "000001", "name": "平安银行", "score": 82,
                       "from_unit": "u01_leader", "from_box": "watch"},
                      {"symbol": "000003", "name": "中兴通讯", "score": 58,
                       "from_unit": "u03_old_leader", "from_box": "watch"}],
        })
        self.assertIn("- 做T推荐 1 只 / 候选 1 只 / 持续观察 2 只", lines)
        self.assertTrue(any("平安银行(000001)" in line for line in lines))
        self.assertTrue(any("万科A(000002)" in line for line in lines))
        self.assertTrue(any("中兴通讯(000003)" in line and "u03_old_leader/watch" in line
                            for line in lines))
        self.assertEqual(sum("平安银行(000001)" in line for line in lines), 1)


if __name__ == "__main__":
    unittest.main()
