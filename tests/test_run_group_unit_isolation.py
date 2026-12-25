"""The public runner must isolate each unit's outcome and continue the group.

These tests exercise orchestration only. They do not load U08 private state,
real market data, production databases, or external providers.
"""
import contextlib
import io
import unittest

from ci.run_group import run_units


def _unit_class(unit_id, *, status="success", init_error=None, close_error=None):
    class FakeUnit:
        def __init__(self, mode="test"):
            if init_error is not None:
                raise init_error
            self.params = {}

        def run(self):
            return {"unit_id": unit_id, "status": status, "coverage": {"fixture": True}}

        def close(self):
            if close_error is not None:
                raise close_error

    FakeUnit.unit_id = unit_id
    return FakeUnit


class RunGroupUnitIsolationTests(unittest.TestCase):
    def _run(self, unit_map, unit_ids):
        import ci.run_group as runner

        previous = runner.UNITS
        runner.UNITS = unit_map
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                return run_units(unit_ids, mode="test", force=False)
        finally:
            runner.UNITS = previous

    def test_insufficient_data_is_local_and_later_units_still_run(self):
        receipts = self._run(
            {
                "u_test_missing": _unit_class("u_test_missing", status="insufficient_data"),
                "u_test_ok": _unit_class("u_test_ok", status="success"),
            },
            ["u_test_missing", "u_test_ok"],
        )
        self.assertEqual([r["status"] for r in receipts], ["insufficient_data", "success"])
        self.assertEqual([r["unit_id"] for r in receipts], ["u_test_missing", "u_test_ok"])

    def test_constructor_exception_does_not_block_later_units(self):
        receipts = self._run(
            {
                "u_test_broken": _unit_class(
                    "u_test_broken", init_error=RuntimeError("fixture constructor failure")
                ),
                "u_test_ok": _unit_class("u_test_ok"),
            },
            ["u_test_broken", "u_test_ok"],
        )
        self.assertEqual(receipts[0]["status"], "failed")
        self.assertEqual(receipts[0]["error_type"], "RuntimeError")
        self.assertEqual(receipts[1]["status"], "success")

    def test_close_exception_is_local_and_later_units_still_run(self):
        receipts = self._run(
            {
                "u_test_close_error": _unit_class(
                    "u_test_close_error", close_error=RuntimeError("fixture close failure")
                ),
                "u_test_ok": _unit_class("u_test_ok"),
            },
            ["u_test_close_error", "u_test_ok"],
        )
        self.assertEqual(receipts[0]["status"], "failed")
        self.assertEqual(receipts[0]["cleanup_error_type"], "RuntimeError")
        self.assertEqual(receipts[1]["status"], "success")

    def test_unimplemented_unit_does_not_block_later_units(self):
        receipts = self._run(
            {"u_test_ok": _unit_class("u_test_ok")},
            ["u_test_not_registered", "u_test_ok"],
        )
        self.assertEqual([r["status"] for r in receipts], ["not_implemented", "success"])


if __name__ == "__main__":
    unittest.main()
