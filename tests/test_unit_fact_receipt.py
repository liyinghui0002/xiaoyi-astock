"""UnitBase消费事实时，把无payload引用写入单元回执。"""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from core import facts
from core.unit import UnitBase


class _ReadsFactUnit(UnitBase):
    unit_id = "u_test_fact_receipt"
    name = "fact receipt test"

    def analyze(self, ctx):
        fact = ctx["facts"].read_fact("market_all", mode=ctx["mode"])
        return {"status": "success", "coverage": {"scanned": 1},
                "notes": {"fact_id": fact["fact_id"]}}


class UnitFactReceiptTests(unittest.TestCase):
    def test_unit_receipt_contains_consumed_fact_reference(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            unit_path = root / "unit"
            unit_path.mkdir()
            pool_path = root / "pool"
            with patch("core.unit.unit_dir", return_value=unit_path), patch.object(facts, "POOL_TEST", pool_path), patch.object(facts, "ensure_dirs", lambda: None):
                facts.write_fact("market_all", [{"symbol": "sh600000"}],
                                 quality={"status": "ok", "source": "test"},
                                 source_timestamp="2026-12-22T10:00:00+08:00",
                                 data_date="2026-12-22", mode="test")
                unit = _ReadsFactUnit(mode="test")
                try:
                    receipt = unit.run()
                finally:
                    unit.close()
        self.assertEqual(receipt["status"], "success")
        self.assertEqual(len(receipt["consumed_facts"]), 1)
        self.assertEqual(receipt["consumed_facts"][0]["kind"], "market_all")
        self.assertNotIn("payload", receipt["consumed_facts"][0])


if __name__ == "__main__":
    unittest.main()
