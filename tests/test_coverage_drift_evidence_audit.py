#!/usr/bin/env python3
"""Behaviour tests for coverage-drift evidence tiering (segment 106)."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "ci"))

from ci import coverage_drift_evidence_audit as audit  # noqa: E402

RULE = "COVERAGE_DRIFT_EVIDENCE_TIER_001"


def _write(base: Path, relative: str, text: str) -> None:
    target = base / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")


def _root(allowed_keys=("a", "b"), unit_keys=("a", "c"), receipts=None):
    tmp = tempfile.TemporaryDirectory()
    root = Path(tmp.name)
    allowed = ", ".join(f'"{k}"' for k in allowed_keys)
    _write(root, "ci/snapshot.py",
           "def _safe_ci_coverage(value):\n"
           f"    allowed = {{{allowed}}}\n    return {{}}\n")
    _write(root, "ci/governance_summary.py", "SAFE_COVERAGE_FIELDS = {\"a\", \"b\"}\n")
    _write(root, "core/pool.py", "_PUBLIC_NESTED_FIELDS = {\"a\", \"b\"}\n")
    keys = ", ".join(f'"{k}": 1' for k in unit_keys)
    _write(root, "units/u01_demo.py", f"coverage = {{{keys}}}\ncoverage[\"d\"] = 1\n")
    if receipts:
        for name, payload in receipts.items():
            _write(root, "receipts", "") if False else None
            _write(root, f"receipts/{name}", json.dumps(payload))
    return tmp, root


class TestWhitelistExtraction(unittest.TestCase):

    def test_real_snapshot_allowed(self):
        keys = audit.extract_snapshot_allowed(ROOT)
        self.assertEqual(len(keys), 142)
        self.assertIn("fund_flow_records", keys)

    def test_missing_and_unparseable(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(audit.extract_snapshot_allowed(Path(tmp)), set())
        with tempfile.TemporaryDirectory() as tmp:
            _write(Path(tmp), "ci/snapshot.py", "def broken(:\n")
            self.assertEqual(audit.extract_snapshot_allowed(Path(tmp)), set())

    def test_whitelist_key_counts(self):
        out = audit.whitelist_key_counts(ROOT)
        self.assertEqual(out["snapshot_allowed"], 142)
        self.assertEqual(out["governance_safe"], 143)
        self.assertIsNotNone(out["pool_public_nested"])


class TestAstKeys(unittest.TestCase):

    def test_extract_dict_and_subscript(self):
        tmp, root = _root(unit_keys=("a", "c"))
        self.addCleanup(tmp.cleanup)
        out = audit.extract_ast_keys(root)
        self.assertEqual(out["u01_demo"], {"a", "c", "d"})

    def test_missing_units_dir(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(audit.extract_ast_keys(Path(tmp)), {})


class TestReceipts(unittest.TestCase):

    def test_runs_and_keys(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _write(root, "a.json", json.dumps({"receipts": [
                {"unit_id": "u01_demo", "coverage": {"a": 1, "z": 2}}]}))
            _write(root, "b.json", json.dumps({"receipts": [
                {"unit_id": "u01_demo", "coverage": {"a": 1}}]}))
            out = audit.read_receipts(root)
            self.assertEqual(out["u01_demo"]["runs"], 2)
            self.assertEqual(out["u01_demo"]["keys"], {"a", "z"})

    def test_malformed_and_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _write(root, "bad.json", "not-json")
            _write(root, "list.json", json.dumps([1, 2]))
            self.assertEqual(audit.read_receipts(root), {})
        self.assertEqual(audit.read_receipts(None), {})
        self.assertEqual(audit.read_receipts(Path("/nonexistent-coverage-drift-dir")), {})


class TestBuildAudit(unittest.TestCase):

    def test_whitelist_gap_tier(self):
        tmp, root = _root(receipts={"a.json": {"receipts": [
            {"unit_id": "u01_demo", "coverage": {"a": 1, "z": 2}}]}})
        self.addCleanup(tmp.cleanup)
        out = audit.build_audit(root, receipts_dir=root / "receipts")
        item = next(u for u in out["units"] if u["unit_id"] == "u01_demo")
        self.assertEqual(item["tier"], "whitelist_gap")
        self.assertEqual(item["whitelist_gap_keys"], ["z"])
        self.assertEqual(out["summary"]["total_whitelist_gap_keys"], 1)

    def test_runtime_evidence_gap_tier(self):
        tmp, root = _root(receipts={"a.json": {"receipts": [
            {"unit_id": "u01_demo", "coverage": {"a": 1}}]}})
        self.addCleanup(tmp.cleanup)
        out = audit.build_audit(root, receipts_dir=root / "receipts")
        item = next(u for u in out["units"] if u["unit_id"] == "u01_demo")
        self.assertEqual(item["tier"], "runtime_evidence_gap")
        self.assertEqual(item["unregistered_ast_key_count"], 2)
        self.assertEqual(out["summary"]["total_whitelist_gap_keys"], 0)

    def test_no_receipt_tier(self):
        tmp, root = _root()
        self.addCleanup(tmp.cleanup)
        out = audit.build_audit(root)
        item = next(u for u in out["units"] if u["unit_id"] == "u01_demo")
        self.assertEqual(item["tier"], "no_receipt")
        self.assertEqual(item["natural_runs"], 0)
        self.assertFalse(out["receipts_supplied"])

    def test_aligned_tier(self):
        tmp, root = _root(allowed_keys=("a", "b", "c", "d"),
                          unit_keys=("a",), receipts={"a.json": {"receipts": [
                              {"unit_id": "u01_demo", "coverage": {"a": 1}}]}})
        self.addCleanup(tmp.cleanup)
        out = audit.build_audit(root, receipts_dir=root / "receipts")
        item = next(u for u in out["units"] if u["unit_id"] == "u01_demo")
        self.assertEqual(item["tier"], "aligned")

    def test_unknown_tier_when_whitelist_unreadable(self):
        tmp, root = _root()
        self.addCleanup(tmp.cleanup)
        out = audit.build_audit(root, receipts_dir=None)
        # whitelist readable here; force unreadable by removing snapshot file
        (root / "ci/snapshot.py").unlink()
        out = audit.build_audit(root)
        self.assertTrue(all(u["tier"] == "unknown" for u in out["units"]))

    def test_market_all_excluded(self):
        tmp, root = _root(unit_keys=("a",), receipts={"a.json": {"receipts": [
            {"unit_id": "u01_demo", "coverage": {"a": 1, "market_all": {"x": 1}}}]}})
        self.addCleanup(tmp.cleanup)
        out = audit.build_audit(root, receipts_dir=root / "receipts")
        item = next(u for u in out["units"] if u["unit_id"] == "u01_demo")
        self.assertEqual(item["whitelist_gap_keys"], [])
        self.assertTrue(out["summary"]["market_all_excluded"])

    def test_zero_adjudication_and_policy(self):
        out = audit.build_audit(ROOT, receipts_dir=None)
        self.assertEqual(out["rule"], RULE)
        self.assertEqual(out["mode"], "read_only_zero_adjudication_fail_open")
        self.assertEqual(out["adjudication"], "none")
        self.assertTrue(out["policy"]["no_ast_bulk_registration"])
        self.assertTrue(out["policy"]["only_controlled_scalars"])
        self.assertTrue(out["policy"]["tiers_are_classification_not_verdict"])
        self.assertIn("互不冒充", out["state_layering"])

    def test_no_verdict_words(self):
        out = audit.build_audit(ROOT)
        payload = json.dumps(out, ensure_ascii=False)
        for forbidden in ('"blocked"', '"approved"', '"eligible"', '"violation"'):
            self.assertNotIn(forbidden, payload, forbidden)

    def test_exact_unit_shape(self):
        out = audit.build_audit(ROOT)
        for item in out["units"]:
            self.assertEqual(set(item), {
                "unit_id", "ast_key_count", "receipt_key_count", "natural_runs",
                "unregistered_ast_key_count", "whitelist_gap_key_count",
                "whitelist_gap_keys", "tier", "requires"})
            self.assertIn(item["tier"], audit.TIER_DEFINITIONS)
            self.assertTrue(item["requires"])

    def test_missing_root_fail_open(self):
        out = audit.build_audit(Path("/nonexistent-coverage-drift-root"))
        self.assertEqual(out["adjudication"], "none")
        self.assertEqual(out["units"], [])
        self.assertEqual(out["summary"]["total_ast_keys"], 0)

    def test_real_repo_smoke(self):
        out = audit.build_audit(ROOT, receipts_dir=Path("/tmp/receipts106")
                                if Path("/tmp/receipts106").is_dir() else None)
        self.assertEqual(out["whitelist_key_counts"]["snapshot_allowed"], 142)
        self.assertGreaterEqual(out["summary"]["total_ast_keys"], 300)
        self.assertEqual(out["adjudication"], "none")


if __name__ == "__main__":
    unittest.main(verbosity=2)
