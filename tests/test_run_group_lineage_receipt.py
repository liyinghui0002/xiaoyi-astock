"""CI runner must preserve fact lineage in its public group receipt."""
import unittest
from unittest.mock import patch

from ci import run_group


class _DummyUnit:
    def __init__(self, mode="test"):
        self.params = {}

    def run(self):
        return {"unit_id": "u_test_lineage", "status": "success",
                "consumed_facts": [{"fact_id": "market_all:2026-12-22:test",
                                    "fact_version": "a" * 64, "kind": "market_all"}]}

    def close(self):
        return None


class RunGroupLineageTests(unittest.TestCase):
    def test_run_units_keeps_sanitized_error_frame(self):
        class FailingUnit:
            def __init__(self, mode="test"):
                self.params = {}

            def run(self):
                return {"unit_id": "u_test_failure", "status": "failed",
                        "error": "ValueError: fixture",
                        "error_type": "ValueError",
                        "error_frame": {"path": "units/example.py", "function": "analyze", "line": 12}}

            def close(self):
                return None

        with patch.dict(run_group.UNITS, {"u_test_failure": FailingUnit}):
            receipts = run_group.run_units(["u_test_failure"], "test", False)
        self.assertEqual(receipts[0]["error_type"], "ValueError")
        self.assertEqual(receipts[0]["error_frame"]["path"], "units/example.py")

    def test_constructor_exception_has_structured_error_frame(self):
        class ConstructorFailure:
            def __init__(self, mode="test"):
                raise ValueError("constructor fixture")

        with patch.dict(run_group.UNITS, {"u_test_constructor": ConstructorFailure}):
            receipts = run_group.run_units(["u_test_constructor"], "test", False)
        self.assertEqual(receipts[0]["status"], "failed")
        self.assertEqual(receipts[0]["error_type"], "ValueError")
        self.assertTrue(receipts[0]["error_frame"]["path"].endswith("test_run_group_lineage_receipt.py"))

    def test_close_exception_has_structured_error_frame(self):
        class CloseFailure(_DummyUnit):
            def close(self):
                raise RuntimeError("close fixture")

        with patch.dict(run_group.UNITS, {"u_test_close": CloseFailure}):
            receipts = run_group.run_units(["u_test_close"], "test", False)
        self.assertEqual(receipts[0]["status"], "failed")
        self.assertEqual(receipts[0]["error_type"], "RuntimeError")
        self.assertTrue(receipts[0]["error_frame"]["path"].endswith("test_run_group_lineage_receipt.py"))

    def test_cleanup_error_does_not_overwrite_primary_run_error(self):
        class RunAndCloseFailure:
            def __init__(self, mode="test"):
                self.params = {}

            def run(self):
                raise ValueError("primary fixture")

            def close(self):
                raise RuntimeError("cleanup fixture")

        with patch.dict(run_group.UNITS, {"u_test_both": RunAndCloseFailure}):
            receipts = run_group.run_units(["u_test_both"], "test", False)
        self.assertEqual(receipts[0]["error_type"], "ValueError")
        self.assertEqual(receipts[0]["error"], "ValueError: primary fixture")
        self.assertEqual(receipts[0]["cleanup_error_type"], "RuntimeError")
        self.assertEqual(receipts[0]["cleanup_error"], "RuntimeError: cleanup fixture")

    def test_run_units_keeps_write_lineage_counters(self):
        class WriteLineageUnit(_DummyUnit):
            def run(self):
                return {
                    "unit_id": "u_test_lineage", "status": "success",
                    "facts_written": [{"fact_id": "market_all:2026-12-22:test",
                                       "fact_version": "b" * 64, "kind": "market_all"}],
                    "facts_written_count": 1, "events_written": 4, "outputs_published": 1,
                }
        with patch.dict(run_group.UNITS, {"u_test_lineage": WriteLineageUnit}):
            receipts = run_group.run_units(["u_test_lineage"], "test", False)
        self.assertEqual(receipts[0]["facts_written_count"], 1)
        self.assertEqual(receipts[0]["events_written"], 4)
        self.assertEqual(receipts[0]["outputs_published"], 1)
        self.assertEqual(receipts[0]["facts_written"][0]["fact_version"], "b" * 64)

    def test_run_units_keeps_consumed_fact_references(self):
        with patch.dict(run_group.UNITS, {"u_test_lineage": _DummyUnit}):
            receipts = run_group.run_units(["u_test_lineage"], "test", False)
        self.assertEqual(len(receipts), 1)
        self.assertEqual(receipts[0]["status"], "success")
        self.assertEqual(receipts[0]["consumed_facts"][0]["fact_id"],
                         "market_all:2026-12-22:test")


if __name__ == "__main__":
    unittest.main()
