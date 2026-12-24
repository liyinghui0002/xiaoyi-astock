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
    def test_run_units_keeps_consumed_fact_references(self):
        with patch.dict(run_group.UNITS, {"u_test_lineage": _DummyUnit}):
            receipts = run_group.run_units(["u_test_lineage"], "test", False)
        self.assertEqual(len(receipts), 1)
        self.assertEqual(receipts[0]["status"], "success")
        self.assertEqual(receipts[0]["consumed_facts"][0]["fact_id"],
                         "market_all:2026-12-22:test")


if __name__ == "__main__":
    unittest.main()
