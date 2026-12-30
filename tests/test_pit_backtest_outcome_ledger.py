"""Shared PIT outcome-ledger integrity tests; no U26 or production wiring."""
import fcntl
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from research.pit_backtest.engine import OutcomeLabel
from research.pit_backtest.outcome_ledger import (
    append_validated_outcomes,
    load_available_outcomes,
)

AS_OF = "2024-08-20T15:05:00+08:00"
CASE_ID = "u03_old_leader:600839:2024-08-20:s1"
EVALUATION = "2024-08-27T09:00:00+08:00"


def matured_label(forward_return=0.05, evidence_mode="public_reconstruction"):
    return OutcomeLabel(
        symbol="600839",
        signal_as_of=AS_OF,
        outcome_start="2024-08-21T09:30:00+08:00",
        outcome_end="2024-08-26T15:00:00+08:00",
        label_available_at="2024-08-26T18:00:00+08:00",
        forward_return=forward_return,
        label_source_ref="archive:ohlcv:600839:20240821-20240826",
        case_id=CASE_ID,
        evidence_mode=evidence_mode,
    )


class PITOutcomeLedgerIntegrityTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "outcomes.test.jsonl"

    def tearDown(self):
        self.tmp.cleanup()

    def test_append_is_idempotent(self):
        first = append_validated_outcomes(self.path, [matured_label()], evaluation_as_of=EVALUATION)
        second = append_validated_outcomes(self.path, [matured_label()], evaluation_as_of=EVALUATION)
        self.assertEqual(first["appended_count"], 1)
        self.assertEqual(second["appended_count"], 0)
        self.assertEqual(second["duplicate_count"], 1)

    def test_append_rejects_tampered_existing_row_without_suppressing_valid_append(self):
        append_validated_outcomes(self.path, [matured_label()], evaluation_as_of=EVALUATION)
        row = json.loads(self.path.read_text(encoding="utf-8").splitlines()[0])
        row["forward_return"] = 0.99
        self.path.write_text(json.dumps(row) + "\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "outcome ledger"):
            append_validated_outcomes(
                self.path, [matured_label()],
                evaluation_as_of="2024-08-28T09:00:00+08:00",
            )
        self.assertEqual(len(self.path.read_text(encoding="utf-8").splitlines()), 1)

    def test_append_repairs_missing_terminal_newline_without_rewriting_prior_bytes(self):
        append_validated_outcomes(self.path, [matured_label(0.05)], evaluation_as_of=EVALUATION)
        original = self.path.read_text(encoding="utf-8").rstrip("\n")
        self.path.write_text(original, encoding="utf-8")
        append_validated_outcomes(
            self.path, [matured_label(0.06)],
            evaluation_as_of="2024-08-28T09:00:00+08:00",
        )
        final = self.path.read_text(encoding="utf-8")
        self.assertTrue(final.startswith(original + "\n"))
        rows = [json.loads(line) for line in final.splitlines()]
        self.assertEqual(len(rows), 2)
        self.assertEqual({row["forward_return"] for row in rows}, {0.05, 0.06})

    def test_load_returns_only_matured_validated_labels(self):
        append_validated_outcomes(self.path, [matured_label()], evaluation_as_of=EVALUATION)
        loaded = load_available_outcomes(self.path, evaluation_as_of=EVALUATION)
        self.assertEqual(loaded["status"], "ok")
        self.assertEqual(loaded["invalid_rows"], 0)
        self.assertEqual(loaded["rows_read"], 1)
        self.assertEqual(loaded["by_case_id"][CASE_ID]["forward_return"], 0.05)

    def test_future_label_is_not_visible_before_label_available_at(self):
        append_validated_outcomes(self.path, [matured_label()], evaluation_as_of=EVALUATION)
        loaded = load_available_outcomes(
            self.path, evaluation_as_of="2024-08-26T15:00:00+08:00"
        )
        self.assertEqual(loaded["status"], "ok")
        self.assertEqual(loaded["by_case_id"], {})

    def test_tampered_row_fails_closed_for_the_entire_read(self):
        append_validated_outcomes(self.path, [matured_label()], evaluation_as_of=EVALUATION)
        row = json.loads(self.path.read_text(encoding="utf-8").splitlines()[0])
        row["forward_return"] = 0.99
        self.path.write_text(json.dumps(row) + "\n", encoding="utf-8")
        loaded = load_available_outcomes(self.path, evaluation_as_of="2026-12-30T09:00:00+08:00")
        self.assertEqual(loaded["status"], "invalid_ledger")
        self.assertEqual(loaded["invalid_rows"], 1)
        self.assertEqual(loaded["by_case_id"], {})
        self.assertEqual(loaded["rows_read"], 0)

    def test_malformed_json_fails_closed(self):
        self.path.write_text("{not-json}\n", encoding="utf-8")
        loaded = load_available_outcomes(self.path, evaluation_as_of="2026-12-30T09:00:00+08:00")
        self.assertEqual(loaded["status"], "invalid_ledger")
        self.assertEqual(loaded["by_case_id"], {})
        self.assertEqual(loaded["invalid_rows"], 1)

    def test_reader_uses_shared_file_lock(self):
        append_validated_outcomes(self.path, [matured_label()], evaluation_as_of=EVALUATION)
        with patch("research.pit_backtest.outcome_ledger.fcntl.flock") as flock:
            load_available_outcomes(self.path, evaluation_as_of=EVALUATION)
        lock_types = [call.args[1] for call in flock.call_args_list]
        self.assertIn(fcntl.LOCK_SH, lock_types)
        self.assertIn(fcntl.LOCK_UN, lock_types)

    def test_proxy_reconstruction_is_not_promoted_to_learning_ledger(self):
        result = append_validated_outcomes(
            self.path,
            [matured_label(evidence_mode="proxy_reconstruction")],
            evaluation_as_of=EVALUATION,
        )
        self.assertEqual(result["appended_count"], 0)
        self.assertIn(
            "proxy_outcome_not_promoted_to_learning_label",
            [row["reason"] for row in result["rejected_labels"]],
        )

    def test_conflicting_labels_for_one_case_are_not_selected(self):
        append_validated_outcomes(
            self.path, [matured_label(0.05), matured_label(0.06)],
            evaluation_as_of=EVALUATION,
        )
        loaded = load_available_outcomes(self.path, evaluation_as_of=EVALUATION)
        self.assertEqual(loaded["conflicts"], [CASE_ID])
        self.assertEqual(loaded["by_case_id"], {})


if __name__ == "__main__":
    unittest.main()
