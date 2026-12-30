#!/usr/bin/env python3
"""Behaviour tests for the read-only U30 production-admission reconciliation (segment 108)."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ci import u30_production_admission_reconciliation as R  # noqa: E402

SCRIPT = Path(__file__).resolve().parents[1] / "ci" / "u30_production_admission_reconciliation.py"
ROOT = Path(__file__).resolve().parents[1]


class ReconciliationTest(unittest.TestCase):
    def _root(self):
        tmp = tempfile.TemporaryDirectory()
        return tmp, Path(tmp.name)

    def test_rule_mode_and_zero_adjudication(self):
        tmp, root = self._root()
        with tmp:
            d = R.reconcile(root)
            self.assertEqual(d["rule"], "U30_PRODUCTION_ADMISSION_RECONCILIATION_001")
            self.assertEqual(d["mode"], "read_only_zero_adjudication_fail_open")
            self.assertEqual(d["adjudication"], "none")
            self.assertEqual(d["admission_verdict"], "not_adjudicated")

    def test_four_views_converged(self):
        tmp, root = self._root()
        with tmp:
            d = R.reconcile(root)
            self.assertEqual(set(d["inputs"]), {"segment_105", "segment_106",
                                                "segment_107", "segment_108"})
            self.assertEqual(d["inputs"]["segment_105"], "U30_MAINLINE_ADMISSION_AUDIT_001")
            self.assertEqual(d["inputs"]["segment_106"], "COVERAGE_DRIFT_EVIDENCE_TIER_001")
            self.assertEqual(d["inputs"]["segment_107"], "U30_PHASE_EVIDENCE_CONVERGENCE_001")
            self.assertEqual(d["inputs"]["segment_108"], "RECEIPT_DELIVERY_CHAIN_ALIGNMENT_001")

    def test_nine_reconciliation_items_shape(self):
        tmp, root = self._root()
        with tmp:
            items = R.reconcile(root)["reconciliation_items"]
            self.assertEqual(len(items), 9)
            for i in items:
                self.assertEqual(set(i), {"key", "status", "evidence", "evidence_source",
                                         "evidence_tier", "evidence_state", "evidence_driven",
                                         "markers_present", "requires", "note"})
                self.assertTrue(i["requires"])
                self.assertIn("不是准入裁决", i["note"])

    def test_three_evidence_driven_gates(self):
        tmp, root = self._root()
        with tmp:
            d = R.reconcile(root)
            self.assertTrue(d["static_status_eliminated"])
            self.assertEqual(d["evidence_driven_gate_count"], 3)
            driven = [i for i in d["reconciliation_items"] if i["evidence_driven"]]
            self.assertEqual({i["key"] for i in driven}, set(R.GATES.EVIDENCE_DRIVEN_GATES))
            for i in driven:
                self.assertEqual(i["evidence_tier"], "blueprint_phase_evidence")
                self.assertEqual(i["evidence_source"], R.GATES.UNIT_BLUEPRINT_FILE)

    def test_real_repo_evidence_driven_statuses(self):
        d = R.reconcile(ROOT)
        status = {i["key"]: i["status"] for i in d["reconciliation_items"]}
        self.assertEqual(status["mode_test_natural_run"], "ci_synthetic_fixture_only")
        self.assertEqual(status["p2_data_license"], "license_not_verified")
        self.assertEqual(status["p7_production_review"], "not_started")
        self.assertEqual(status["unit_source_in_main"], "present")
        self.assertEqual(status["natural_run_receipt"], "not_observed")

    def test_production_readiness_physical_prerequisites(self):
        tmp, root = self._root()
        with tmp:
            p = R.reconcile(root)["production_readiness"]
            self.assertEqual(p["status"], "not_adjudicated")
            self.assertTrue(p["owner_authorization_required"])
            self.assertEqual(len(p["physical_prerequisites"]), 6)
            self.assertIn("不得以文档", p["note"])

    def test_policy_flags(self):
        tmp, root = self._root()
        with tmp:
            p = R.reconcile(root)["policy"]
            for k in ("static_gate_status_eliminated", "four_views_converged",
                      "owner_authorization_still_required", "no_registry_or_schedule_mutation",
                      "evidence_state_is_not_admission_verdict"):
                self.assertTrue(p[k])

    def test_double_negative_and_state_layering(self):
        tmp, root = self._root()
        with tmp:
            d = R.reconcile(root)
            self.assertIn("既不把", d["double_negative_guard"])
            self.assertIn("也不因", d["double_negative_guard"])
            self.assertIn("互不冒充", d["state_layering"])
            self.assertIn("硬编码静态状态已消除", d["state_layering"])

    def test_coverage_and_delivery_chain_blocks(self):
        tmp, root = self._root()
        with tmp:
            d = R.reconcile(root)
            self.assertIn("u30_tier", d["coverage"])
            self.assertIn("registration_performed", d["coverage"])
            self.assertIn("upstream_receipts_wired", d["delivery_chain"])
            self.assertIn("phase_report_alignment", d["delivery_chain"])
            self.assertEqual(d["natural_run_receipt"]["status"], "not_observed")

    def test_safe_wrapper_degrades_on_exception(self):
        def boom(*_a, **_k):
            raise RuntimeError("upstream unavailable")
        self.assertEqual(R._safe(boom, Path("/nowhere")), {})

    def test_missing_root_is_fail_open(self):
        tmp, root = self._root()
        with tmp:
            d = R.reconcile(root / "does-not-exist")
            self.assertEqual(d["adjudication"], "none")
            self.assertEqual(d["production_readiness"]["status"], "not_adjudicated")

    def test_json_serializable(self):
        tmp, root = self._root()
        with tmp:
            json.dumps(R.reconcile(root), ensure_ascii=False, sort_keys=True)

    def test_cli_prints_json(self):
        tmp, root = self._root()
        with tmp:
            out = subprocess.check_output([sys.executable, str(SCRIPT), "--root", str(root)],
                                          text=True)
            self.assertEqual(json.loads(out)["rule"],
                             "U30_PRODUCTION_ADMISSION_RECONCILIATION_001")

    def test_evidence_state_categories(self):
        self.assertEqual(R.EVIDENCE_STATE_BY_STATUS["present"], "evidence_observed")
        self.assertEqual(R.EVIDENCE_STATE_BY_STATUS["absent"], "evidence_absent")
        self.assertEqual(R.EVIDENCE_STATE_BY_STATUS["UNKNOWN"], "unknown")


if __name__ == "__main__":
    unittest.main()
