"""U09 Candidate-T source coverage tests."""
import unittest
from unittest.mock import patch

from units.u09_candidate_t import _collect_candidates


class CandidateSourceTests(unittest.TestCase):
    @patch("units.u09_candidate_t.pool.read_output")
    def test_reads_recommend_candidate_and_watch_boxes_without_overwriting_source(self, read_output):
        read_output.side_effect = [
            {"payload": {
                "recommend": [{"symbol": "000001"}],
                "candidate": [{"symbol": "000002"}],
                "watch": [{"symbol": "000003"}, {"symbol": "000001"}],
            }},
        ]
        result = _collect_candidates(["u01_leader"], "test")
        self.assertEqual(set(result), {"000001", "000002", "000003"})
        self.assertEqual(result["000001"], {"from_unit": "u01_leader", "from_box": "recommend"})
        self.assertEqual(result["000003"], {"from_unit": "u01_leader", "from_box": "watch"})

    @patch("units.u09_candidate_t.pool.read_output")
    def test_adds_user_watch_symbols_and_deduplicates(self, read_output):
        read_output.return_value = {"payload": {"watch": [{"symbol": "000001"}]}}
        result = _collect_candidates(
            ["u01_leader"], "normal",
            ["000002", {"symbol": "000003", "name": "ignored"}, {"symbol": "000001"}],
        )
        self.assertEqual(set(result), {"000001", "000002", "000003"})
        self.assertEqual(result["000001"], {"from_unit": "u01_leader", "from_box": "watch"})
        self.assertEqual(result["000002"], {"from_unit": "user_watchlist", "from_box": "watch"})
        read_output.assert_called_once_with("u01_leader", mode="normal")


if __name__ == "__main__":
    unittest.main()
