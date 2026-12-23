import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from research.pit_backtest.engine import OutcomeLabel
from research.pit_backtest.outcome_ledger import append_validated_outcomes, load_available_outcomes
from units.u26_learning import U26Learning


AS_OF = "2024-08-20T15:05:00+08:00"
CASE_ID = "u03_old_leader:600839:2024-08-20:s1"


def recommendation_history():
    return [{
        "unit_id": "u03_old_leader",
        "published_at": AS_OF,
        "data_date": "2024-08-20",
        "run_id": "u03-run-1",
        "payload": {"recommend": [{
            "symbol": "600839", "name": "四川长虹", "score": 77.0,
            "reason": "fund acceptance", "strategy_id": "s1",
        }]},
    }]


def matured_label(forward_return=0.05):
    return OutcomeLabel(
        symbol="600839", signal_as_of=AS_OF,
        outcome_start="2024-08-21T09:30:00+08:00",
        outcome_end="2024-08-26T15:00:00+08:00",
        label_available_at="2024-08-26T18:00:00+08:00",
        forward_return=forward_return,
        label_source_ref="archive:ohlcv:600839:20240821-20240826",
        case_id=CASE_ID,
        evidence_mode="public_reconstruction",
    )


class U26PITOutcomeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.cases = self.root / "cases.test.jsonl"
        self.outcomes = self.root / "pit_outcomes.test.jsonl"
        self.unit = U26Learning(mode="test")
        self.patches = [
            patch.object(self.unit, "_cases_path", return_value=self.cases),
            patch.object(self.unit, "_outcomes_path", return_value=self.outcomes),
            patch("units.u26_learning.pool.read_output_history",
                  side_effect=lambda uid, mode="normal":
                  recommendation_history() if uid == "u03_old_leader" else []),
        ]
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in reversed(self.patches):
            p.stop()
        self.unit.store.conn.close()
        self.tmp.cleanup()

    def test_u26_uses_matured_outcome_label_not_latest_kline(self):
        append_validated_outcomes(
            self.outcomes, [matured_label()],
            evaluation_as_of="2024-08-27T09:00:00+08:00",
        )
        result = self.unit.analyze({"params": self.unit.params, "mode": "test"})
        self.assertEqual(result["coverage"]["verified"]["success"], 1)
        self.assertEqual(result["coverage"]["latest_kline_fetches"], 0)
        self.assertEqual(len(result["boxes"]["watch"]), 1)
        record = json.loads(self.cases.read_text(encoding="utf-8").splitlines()[-1])
        self.assertEqual(record["evidence_level"], "validated_pit_outcome")
        self.assertEqual(record["ret_pct"], 5.0)

    def test_outcome_ledger_append_is_idempotent(self):
        first = append_validated_outcomes(
            self.outcomes, [matured_label()],
            evaluation_as_of="2024-08-27T09:00:00+08:00",
        )
        second = append_validated_outcomes(
            self.outcomes, [matured_label()],
            evaluation_as_of="2024-08-27T09:00:00+08:00",
        )
        self.assertEqual(first["appended_count"], 1)
        self.assertEqual(second["appended_count"], 0)
        self.assertEqual(second["duplicate_count"], 1)

    def test_future_label_is_not_visible_before_label_available_at(self):
        append_validated_outcomes(
            self.outcomes, [matured_label()],
            evaluation_as_of="2024-08-27T09:00:00+08:00",
        )
        loaded = load_available_outcomes(
            self.outcomes, evaluation_as_of="2024-08-26T15:00:00+08:00"
        )
        self.assertEqual(loaded["by_case_id"], {})

    def test_tampered_outcome_ledger_row_is_not_consumed(self):
        append_validated_outcomes(
            self.outcomes, [matured_label()],
            evaluation_as_of="2024-08-27T09:00:00+08:00",
        )
        row = json.loads(self.outcomes.read_text(encoding="utf-8").splitlines()[0])
        row["forward_return"] = 0.99
        self.outcomes.write_text(json.dumps(row) + "\n", encoding="utf-8")
        loaded = load_available_outcomes(
            self.outcomes, evaluation_as_of="2026-12-23T09:00:00+08:00"
        )
        self.assertEqual(loaded["by_case_id"], {})

    def test_missing_label_stays_pending_and_is_rechecked_without_duplicate_events(self):
        first = self.unit.analyze({"params": self.unit.params, "mode": "test"})
        self.assertEqual(first["coverage"]["verified"]["pending"], 1)
        self.assertEqual(first["boxes"]["watch"], [])
        self.assertEqual(first["coverage"]["latest_kline_fetches"], 0)
        second = self.unit.analyze({"params": self.unit.params, "mode": "test"})
        self.assertEqual(second["coverage"]["verified"]["pending"], 1)
        self.assertEqual(second["coverage"]["new_case_events"], 0)
        self.assertEqual(len(self.cases.read_text(encoding="utf-8").splitlines()), 1)

    def test_legacy_unverified_success_is_not_accepted_as_learning_label(self):
        self.cases.write_text(json.dumps({
            "key": CASE_ID, "outcome": "success", "ret_pct": 12.0,
            "note": "legacy latest-kline result",
        }) + "\n", encoding="utf-8")
        result = self.unit.analyze({"params": self.unit.params, "mode": "test"})
        self.assertEqual(result["coverage"]["verified"]["pending"], 1)
        self.assertEqual(result["boxes"]["watch"], [])
        rows = [json.loads(line) for line in self.cases.read_text(encoding="utf-8").splitlines()]
        self.assertEqual(rows[-1]["evidence_level"], "awaiting_pit_outcome_label")


    def test_tampered_existing_row_cannot_suppress_valid_append(self):
        append_validated_outcomes(
            self.outcomes, [matured_label()],
            evaluation_as_of="2024-08-27T09:00:00+08:00",
        )
        row = json.loads(self.outcomes.read_text(encoding="utf-8").splitlines()[0])
        row["forward_return"] = 0.99
        self.outcomes.write_text(json.dumps(row) + "\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "outcome ledger"):
            append_validated_outcomes(
                self.outcomes, [matured_label()],
                evaluation_as_of="2024-08-28T09:00:00+08:00",
            )
        self.assertEqual(len(self.outcomes.read_text(encoding="utf-8").splitlines()), 1)



if __name__ == "__main__":
    unittest.main()
