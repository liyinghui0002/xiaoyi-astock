import unittest

from units.u13_fund_flow import _select_fund_flow_fetch_targets


class U13FlowFetchRotationTests(unittest.TestCase):
    def test_priority_targets_rotate_when_they_exceed_the_fetch_cap(self):
        targets = ["A", "B", "C", "D", "E", "F"]
        priority = list(targets)
        covered = {}
        cursor = 0
        batches = []
        for _ in range(3):
            selected, cursor = _select_fund_flow_fetch_targets(
                targets, priority, covered, cursor, 2
            )
            batches.append(selected)
            covered.update({symbol: "eastmoney" for symbol in selected})

        self.assertEqual(batches, [["A", "B"], ["C", "D"], ["E", "F"]])
        self.assertEqual(len({symbol for batch in batches for symbol in batch}), 6)

    def test_priority_targets_are_selected_before_ordinary_targets(self):
        selected, next_cursor = _select_fund_flow_fetch_targets(
            ["A", "B", "C", "D", "E"],
            ["D", "E"],
            {},
            0,
            3,
        )
        self.assertEqual(selected, ["D", "E", "A"])
        self.assertEqual(next_cursor, 1)

    def test_ordinary_targets_rotate_when_no_priority_target_is_pending(self):
        targets = ["A", "B", "C", "D"]
        selected1, cursor = _select_fund_flow_fetch_targets(
            targets, [], {}, 0, 2
        )
        selected2, cursor = _select_fund_flow_fetch_targets(
            targets, [], {}, cursor, 2
        )
        self.assertEqual(selected1, ["A", "B"])
        self.assertEqual(selected2, ["C", "D"])

    def test_already_covered_priority_symbols_do_not_take_slots(self):
        selected, _ = _select_fund_flow_fetch_targets(
            ["A", "B", "C"],
            ["A", "B"],
            {"A": "eastmoney", "B": "sina"},
            0,
            2,
        )
        self.assertEqual(selected, ["A", "B"])

    def test_empty_targets_and_zero_cap_are_safe(self):
        self.assertEqual(_select_fund_flow_fetch_targets([], ["A"], {}, 4, 2), ([], 0))
        self.assertEqual(_select_fund_flow_fetch_targets(["A"], ["A"], {}, 0, 0), ([], 0))


if __name__ == "__main__":
    unittest.main()
