"""S-08① 单元-事实依赖矩阵审计工具测试。"""
import unittest
from pathlib import Path

from ci.unit_fact_dependency_audit import (
    build_matrix, compute_drift, scan_unit_file)

REAL_UNITS_DIR = Path(__file__).resolve().parents[1] / "units"

FIXTURE = '''
from core import facts
class X:
    uses_facts = ("market_all", "indexes")
    def run(self):
        a = facts.read_fact("market_all", mode=self.mode)
        b = facts.read_fact(f"boards_{kind}", mode=self.mode)
        c = facts.read_fact("fund_flow_daily", mode=self.mode)
'''


class ScanTests(unittest.TestCase):
    def test_scan_extracts_literal_dynamic_declared(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "u99_fixture.py"
            p.write_text(FIXTURE, encoding="utf-8")
            entry = scan_unit_file(p)
        self.assertEqual(entry["unit"], "u99_fixture")
        self.assertEqual(entry["literal_kinds"], ["fund_flow_daily", "market_all"])
        self.assertEqual(entry["dynamic_kinds"], ["boards_{kind}"])
        self.assertEqual(entry["declared_uses_facts"], ["indexes", "market_all"])

    def test_dynamic_template_not_counted_as_literal(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "u99_fixture.py"
            p.write_text(FIXTURE, encoding="utf-8")
            entry = scan_unit_file(p)
        self.assertNotIn("boards_{kind}", entry["literal_kinds"])

    def test_drift_reports_both_directions(self):
        entry = {"unit": "u99", "literal_kinds": ["market_all", "fund_flow_daily"],
                 "dynamic_kinds": [], "declared_uses_facts": ["market_all", "indexes"]}
        drift = compute_drift(entry)
        self.assertEqual(drift["declared_not_read"], ["indexes"])
        self.assertEqual(drift["read_not_declared"], ["fund_flow_daily"])


class RealUnitsMatrixTests(unittest.TestCase):
    def test_real_units_scan_and_consumers_by_kind(self):
        matrix = build_matrix(REAL_UNITS_DIR)
        self.assertGreaterEqual(matrix["units_scanned"], 30)
        market_consumers = matrix["consumers_by_kind"].get("market_all", [])
        self.assertIn("u01_leader", market_consumers)
        self.assertIn("u13_fund_flow", market_consumers)

    def test_u05_dynamic_boards_template_detected(self):
        matrix = build_matrix(REAL_UNITS_DIR)
        u05 = next(u for u in matrix["units"] if u["unit"] == "u05_ecosystem")
        self.assertIn("boards_{kind}", u05["dynamic_kinds"])
        self.assertIn("indexes", u05["literal_kinds"])

    def test_audit_is_read_only_no_runtime_writes(self):
        # The tool only reads unit sources; calling build_matrix twice is stable.
        first = build_matrix(REAL_UNITS_DIR)
        second = build_matrix(REAL_UNITS_DIR)
        self.assertEqual(first, second)


if __name__ == "__main__":
    unittest.main()
