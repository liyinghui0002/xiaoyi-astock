#!/usr/bin/env python3
"""Behaviour tests for the read-only U30 phase-evidence convergence view (segment 107)."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ci import u30_phase_evidence_convergence as C  # noqa: E402

SCRIPT = Path(__file__).resolve().parents[1] / "ci" / "u30_phase_evidence_convergence.py"

BLUEPRINT = """# U30 blueprint (fixture)

| 阶段 | 内容 | 验收重点 | 当前状态 |
| P0 | 去重 | 明确缺口 | 静态审查完成 |
| P2 | schema | 时间证据 | 许可未核实，持续采集暂停 |
| P6 | 独立试运行 | 回执完整 | PR #364 合成 fixture，mode=test 已合入main，SUCCESS |
| P7 | 生产接线评审 | Owner 批准 | 未开始 |

## 本轮阶段状态校准（2026-12-30）

- P3：PR #405 已合入main，merge 805f844b997d70aba8b8fc621d3e5180316ca87b。
- P5：共享PIT引擎PR #391已合入main；P2/P3严格PIT资格仍未满足。
- P6：PR #364 的 U30CrossBoard(mode=test) 合成数据隔离烟测已合入；不代表生产运行。
- P7未开始；U30仍未注册、未调度、未生产运行。
"""

SOURCE = '''coverage = {
    "as_of": as_of,
    "board_count": len(boards),
    "central_score_or_vote": False,
    "sampling_rule": "x",
}
coverage["market_rows"] = len(rows)
'''

SNAPSHOT = '''def _safe_ci_coverage(coverage):
    allowed = {"as_of", "board_count"}
    return {k: v for k, v in coverage.items() if k in allowed}
'''


def _write(root: Path, rel: str, text: str) -> None:
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


def _root(*, blueprint=BLUEPRINT, source=SOURCE, snapshot=SNAPSHOT,
          main="46.10 47.4 47.8 红线在", gates=True, drift=True):
    tmp = tempfile.TemporaryDirectory()
    root = Path(tmp.name)
    if blueprint is not None:
        _write(root, C.UNIT_BLUEPRINT_FILE, blueprint)
    if source is not None:
        _write(root, C.UNIT_SOURCE_FILE, source)
    if snapshot is not None:
        _write(root, C.SNAPSHOT_FILE, snapshot)
    if main is not None:
        _write(root, C.MAIN_BLUEPRINT_FILE, main)
    if gates:
        _write(root, C.GATE_AUDIT_FILE, "# gate audit")
    if drift:
        _write(root, C.DRIFT_AUDIT_FILE, "# drift audit")
    return tmp, root


def _runtime(tmp_holder, *, u30=False, count=2):
    d = Path(tmp_holder) / "rd" / C.RECEIPT_DIR
    d.mkdir(parents=True, exist_ok=True)
    for i in range(count):
        (d / f"ci_close_{i}.json").write_text(
            json.dumps({"receipts": [{"unit_id": "u30_cross_board" if u30 else "u13_fund_flow"}]}),
            encoding="utf-8")
    return Path(tmp_holder) / "rd"


class ConvergenceTest(unittest.TestCase):
    def test_rule_mode_and_adjudication(self):
        tmp, root = _root()
        with tmp:
            d = C.build_convergence(root)
            self.assertEqual(d["rule"], "U30_PHASE_EVIDENCE_CONVERGENCE_001")
            self.assertEqual(d["mode"], "read_only_zero_adjudication_fail_open")
            self.assertEqual(d["adjudication"], "none")
            self.assertEqual(d["admission_verdict"], "not_adjudicated")

    def test_all_eight_phases_present(self):
        tmp, root = _root()
        with tmp:
            d = C.build_convergence(root)
            self.assertEqual([i["phase"] for i in d["phases"]["items"]], list(C.PHASES))
            self.assertTrue(all("restart_condition" in i for i in d["phases"]["items"]))

    def test_ci_synthetic_fixture_tier_for_p6(self):
        tmp, root = _root()
        with tmp:
            d = C.build_convergence(root)
            p6 = next(i for i in d["phases"]["items"] if i["phase"] == "P6")
            self.assertEqual(p6["evidence_tier"], C.TIER_CI_SYNTHETIC)
            self.assertIn(C.TIER_CI_SYNTHETIC, p6["tier_markers"])

    def test_blueprint_claim_is_not_natural_receipt(self):
        tmp, root = _root(blueprint=BLUEPRINT + "\n- P4：PR #359 已合入main，SUCCESS，通过 CI，已验证。\n")
        with tmp:
            d = C.build_convergence(root)
            self.assertEqual(d["evidence_tier_counts"][C.TIER_NATURAL_RECEIPT], 0)
            self.assertEqual(d["natural_receipts"]["status"], "not_observed")
            self.assertFalse(any(i["natural_receipt_observed"] for i in d["phases"]["items"]))

    def test_natural_receipt_scan_is_positive_only_on_evidence(self):
        tmp, root = _root()
        with tmp:
            with tempfile.TemporaryDirectory() as holder:
                rt = _runtime(holder, u30=False)
                self.assertEqual(C.build_convergence(root, runtime_tree=rt)["natural_receipts"]["status"],
                                 "not_observed")
                rt = _runtime(holder, u30=True)
                d = C.build_convergence(root, runtime_tree=rt)
                self.assertEqual(d["natural_receipts"]["status"], "present")
                self.assertEqual(d["evidence_tier_counts"][C.TIER_NATURAL_RECEIPT], 8)
                self.assertTrue(all(i["natural_receipt_observed"] for i in d["phases"]["items"]))

    def test_receipt_absence_is_not_a_violation(self):
        tmp, root = _root()
        with tmp:
            d = C.build_convergence(root)
            self.assertIn("不判违规", d["natural_receipts"]["note"])
            self.assertIn("既不", d["double_negative_guard"])

    def test_coverage_preclassification_without_registration(self):
        tmp, root = _root()
        with tmp:
            c = C.build_convergence(root)["coverage_key_preclassification"]
            self.assertEqual(c["ast_key_count"], 5)
            self.assertEqual(c["counts"]["registered"], 2)
            self.assertEqual(c["counts"]["excluded_free_text_or_internal"], 2)
            self.assertEqual(c["counts"]["controlled_scalar_candidate"], 1)
            self.assertFalse(c["registration_performed"])
            self.assertIn("只有真实回执", c["requires"])

    def test_coverage_subscript_assignment_is_captured(self):
        tmp, root = _root()
        with tmp:
            keys = {k["key"] for k in C.coverage_keys(root)["keys"]}
            self.assertIn("market_rows", keys)

    def test_missing_files_fail_open(self):
        tmp, root = _root(blueprint=None, source=None, snapshot=None, main=None,
                          gates=False, drift=False)
        with tmp:
            d = C.build_convergence(root)
            self.assertEqual(d["evidence_tier_counts"][C.TIER_UNKNOWN], 8)
            self.assertEqual(d["coverage_key_preclassification"]["parse_status"], "missing")
            self.assertEqual(d["redline_markers_present"], [])
            self.assertFalse(d["complementary_views"]["segment_105_gate_audit_present"])
            self.assertFalse(d["complementary_views"]["segment_106_drift_audit_present"])

    def test_malformed_python_fail_open(self):
        tmp, root = _root(source="def broken(:\n", snapshot="def bad(:\n")
        with tmp:
            d = C.build_convergence(root)
            self.assertEqual(d["coverage_key_preclassification"]["parse_status"], "parse_failed")
            self.assertEqual(d["coverage_key_preclassification"]["snapshot_allowed_status"],
                             "parse_failed")

    def test_evidence_refs_are_clues_only(self):
        tmp, root = _root()
        with tmp:
            items = C.build_convergence(root)["phases"]["items"]
            p3 = next(i for i in items if i["phase"] == "P3")
            self.assertTrue(any("PR #405" in r for r in p3["evidence_refs"]))
            self.assertLessEqual(len(p3["evidence_refs"]), 20)
            self.assertIn("不是准入裁决", p3["note"])

    def test_policy_flags(self):
        tmp, root = _root()
        with tmp:
            p = C.build_convergence(root)["policy"]
            for k in ("no_coverage_bulk_registration", "blueprint_claim_not_equal_natural_run",
                      "ci_fixture_not_equal_production", "admission_requires_owner_authorization",
                      "tiers_are_classification_not_verdict"):
                self.assertTrue(p[k])

    def test_state_layering_and_complementary_views(self):
        tmp, root = _root()
        with tmp:
            d = C.build_convergence(root)
            self.assertIn("互不冒充", d["state_layering"])
            self.assertIn("自然运行回执", d["state_layering"])
            self.assertTrue(d["complementary_views"]["segment_105_gate_audit_present"])
            self.assertIn("三者互补", d["complementary_views"]["note"])

    def test_redline_markers(self):
        tmp, root = _root(main="46.10 与 47.4 与 47.8 均声明")
        with tmp:
            self.assertEqual(C.build_convergence(root)["redline_markers_present"],
                             ["46.10", "47.4", "47.8"])

    def test_json_serializable(self):
        tmp, root = _root()
        with tmp:
            json.dumps(C.build_convergence(root), ensure_ascii=False, sort_keys=True)

    def test_cli_prints_json(self):
        tmp, root = _root()
        with tmp:
            out = subprocess.check_output(
                [sys.executable, str(SCRIPT), "--root", str(root)], text=True)
            self.assertEqual(json.loads(out)["rule"], "U30_PHASE_EVIDENCE_CONVERGENCE_001")

    def test_snapshot_allowed_extraction(self):
        tmp, root = _root()
        with tmp:
            allowed, status = C._snapshot_allowed(root)
            self.assertEqual(status, "ok")
            self.assertEqual(allowed, {"as_of", "board_count"})

    def test_receipt_scan_counts_files(self):
        tmp, root = _root()
        with tmp:
            with tempfile.TemporaryDirectory() as holder:
                rt = _runtime(holder, count=7)
                self.assertEqual(C.natural_receipts(rt)["scanned_files"], 7)
                self.assertEqual(C.natural_receipts(None)["scanned_files"], 0)

    def test_phase_restart_conditions_are_facts_not_approvals(self):
        tmp, root = _root()
        with tmp:
            p2 = next(i for i in C.build_convergence(root)["phases"]["items"] if i["phase"] == "P2")
            self.assertIn("许可", p2["restart_condition"])
            self.assertIn("Owner 审批", p2["restart_condition"])
            self.assertNotIn("approved", p2["restart_condition"])


if __name__ == "__main__":
    unittest.main()
