"""Regression tests for the OPS-RECEIPT-001 dispatcher."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from ci.receipt_progress import decide

REPO_ROOT = Path(__file__).resolve().parents[1]


class ReceiptProgressTests(unittest.TestCase):
    def test_accepted_receipt_requests_verification_and_sync(self):
        result = decide({"receipt_id": "run-123", "acceptance_met": True,
                         "next_action": "continue next queued task"})
        self.assertEqual(result["rule_id"], "OPS-RECEIPT-001")
        self.assertEqual(result["receipt_action"], "verify_then_close_or_sync")
        self.assertEqual(result["independent_work"], [])
        self.assertEqual(result["sync_required"],
                         ["issue_or_pr", "progress", "learning_case", "readback"])

    def test_unaccepted_receipt_records_gap_without_blocking_independent_work(self):
        result = decide({
            "receipt_id": "run-456",
            "acceptance_met": False,
            "independent_tasks": ["review parent PR", "inspect production receipt"],
            "next_check": "after next scheduled run",
            "next_action": "review next independent PR",
            "fallback_route": "if no run, inspect PR #78 vendor unit evidence",
        })
        self.assertEqual(result["receipt_action"], "record_gap_and_set_recheck")
        self.assertEqual(result["next_check"], "after next scheduled run")
        self.assertEqual(result["next_action"]["action"], "continue_now")
        self.assertFalse(result["next_action"]["blocked_by_receipt"])
        self.assertEqual(result["fallback_route"], "if no run, inspect PR #78 vendor unit evidence")
        self.assertTrue(result["continuation_required"])
        self.assertEqual([x["action"] for x in result["independent_work"]],
                         ["continue_now", "continue_now"])
        self.assertTrue(all(not x["blocked_by_receipt"]
                            for x in result["independent_work"]))

    def test_safety_boundaries_are_explicit(self):
        safety = decide({"receipt_id": "safe", "acceptance_met": False,
                         "next_action": "continue another task",
                         "next_check": "next receipt",
                         "fallback_route": "inspect independent PR"})["safety"]
        self.assertEqual(safety, {
            "auto_merge": False,
            "production_config_changes": False,
            "real_notifications": False,
            "private_position_data_access": False,
        })

    def test_receipt_id_and_acceptance_are_required(self):
        with self.assertRaisesRegex(ValueError, "receipt_id"):
            decide({"acceptance_met": True})
        with self.assertRaisesRegex(ValueError, "acceptance_met"):
            decide({"receipt_id": "missing-acceptance"})

    def test_next_action_is_required_to_prevent_receipt_stall(self):
        with self.assertRaisesRegex(ValueError, "next_action"):
            decide({"receipt_id": "no-next-action", "acceptance_met": True})

    def test_waiting_receipt_requires_next_check_and_fallback_route(self):
        with self.assertRaisesRegex(ValueError, "next_check and fallback_route"):
            decide({"receipt_id": "waiting", "acceptance_met": False,
                    "next_action": "continue another task"})

    def test_acceptance_must_be_a_json_boolean(self):
        for value in ("false", "true", 0, 1, None, [], {}):
            with self.subTest(value=value):
                with self.assertRaisesRegex(ValueError, "must be a boolean"):
                    decide({"receipt_id": "invalid-acceptance", "acceptance_met": value})

    def test_independent_tasks_must_be_a_list(self):
        with self.assertRaisesRegex(ValueError, "must be a list"):
            decide({"receipt_id": "bad-shape", "acceptance_met": False,
                    "next_action": "continue another task",
                    "next_check": "next receipt",
                    "fallback_route": "inspect independent PR",
                    "independent_tasks": "do not block"})

    def test_cli_reads_receipt_and_emits_json(self):
        with tempfile.TemporaryDirectory() as td:
            receipt = Path(td) / "receipt.json"
            receipt.write_text(json.dumps({
                "receipt_id": "cli-run", "acceptance_met": False,
                "next_action": "continue next independent task",
                "next_check": "next watchdog",
                "fallback_route": "review PR #78",
                "independent_tasks": ["continue"],
            }), encoding="utf-8")
            result = subprocess.run(
                [sys.executable, str(REPO_ROOT / "ci" / "receipt_progress.py"), str(receipt)],
                cwd=td, capture_output=True, text=True, check=False,
            )
            self.assertEqual(result.returncode, 0, msg=result.stderr)
            output = json.loads(result.stdout)
            self.assertEqual(output["independent_work"][0]["action"], "continue_now")
            self.assertFalse(output["independent_work"][0]["blocked_by_receipt"])


if __name__ == "__main__":
    unittest.main()
