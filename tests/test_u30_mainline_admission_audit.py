#!/usr/bin/env python3
"""Behaviour tests for the read-only U30 mainline-admission audit (segment 105)."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "ci"))

from ci import u30_mainline_admission_audit as audit  # noqa: E402

RULE = "U30_MAINLINE_ADMISSION_AUDIT_001"
MODE = "read_only_zero_adjudication_fail_open"

REGISTRY_SOURCE = """\
from units.u01_leader import U01Leader
from units.u30_cross_board import U30CrossBoard
UNITS: dict = {c.unit_id: c for c in [U01Leader, U30CrossBoard]}
PLANNED = {"u01_leader": "x", "u30_cross_board": "y"}
"""

RUN_GROUP_SOURCE = """\
GROUPS = {"close": ["u21_tail_watch"], "prelayout": ["u28_pre_layout"]}
SCHEDULE_MAP = {"0 30 8 * * *": "prelayout"}
"""


def _write(base: Path, relative: str, text: str) -> None:
    target = base / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")


class TestParseRegistry(unittest.TestCase):

    def test_normal_counts_and_u30(self):
        out = audit.parse_registry(REGISTRY_SOURCE)
        self.assertEqual(out["parse_status"], "ok")
        self.assertEqual(out["units_count"], 2)
        self.assertEqual(out["planned_count"], 2)
        self.assertTrue(out["u30_registered"])
        self.assertTrue(out["u30_planned"])

    def test_without_u30(self):
        out = audit.parse_registry(REGISTRY_SOURCE.replace("U30CrossBoard", "U29EarlyRisk")
                                   .replace('"u30_cross_board": "y"', '"u29_early_risk": "y"'))
        self.assertFalse(out["u30_registered"])
        self.assertFalse(out["u30_planned"])
        self.assertEqual(out["units_count"], 2)

    def test_empty_source_degrades(self):
        out = audit.parse_registry("")
        self.assertEqual(out["parse_status"], "missing")
        self.assertEqual(out["units_count"], 0)
        self.assertFalse(out["u30_registered"])

    def test_unparseable_degrades(self):
        out = audit.parse_registry("def broken(:\n")
        self.assertEqual(out["parse_status"], "unparseable")
        self.assertFalse(out["u30_registered"])

    def test_plain_dict_units_form(self):
        out = audit.parse_registry('UNITS = {"u30_cross_board": 1}\n')
        self.assertEqual(out["units_count"], 1)
        self.assertTrue(out["u30_registered"])


class TestParseRunGroup(unittest.TestCase):

    def test_normal(self):
        out = audit.parse_run_group(RUN_GROUP_SOURCE)
        self.assertEqual(out["parse_status"], "ok")
        self.assertEqual(out["groups_count"], 2)
        self.assertEqual(out["schedule_crons"], 1)
        self.assertFalse(out["u30_in_groups"])
        self.assertFalse(out["u30_in_schedule_map"])

    def test_u30_present(self):
        out = audit.parse_run_group(RUN_GROUP_SOURCE.replace(
            '"close": ["u21_tail_watch"]', '"close": ["u30_cross_board"]'))
        self.assertTrue(out["u30_in_groups"])

    def test_missing_and_unparseable(self):
        self.assertEqual(audit.parse_run_group("")["parse_status"], "missing")
        self.assertEqual(audit.parse_run_group("GROUPS = {")["parse_status"], "unparseable")


class TestReaders(unittest.TestCase):

    def test_workflow_references(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _write(root, ".github/workflows/a.yml", "paths:\n - units/u30_cross_board.py\n")
            _write(root, ".github/workflows/b.yml", "paths:\n - units/u28_pre_layout.py\n")
            self.assertEqual(audit.workflow_references(root), ["a.yml"])

    def test_workflow_references_missing_dir(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(audit.workflow_references(Path(tmp)), [])

    def test_blueprint_signals(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _write(root, audit.UNIT_BLUEPRINT_FILE,
                   "- 状态：独立研究原型；未注册、未调度、未生产运行。\n"
                   "P2 许可未核实，持续采集暂停；P6 mode=test 合成 fixture；P7 未开始 生产接线评审\n")
            _write(root, audit.MAIN_BLUEPRINT_FILE,
                   "46.10 红线 47.4 不授予 U30 47.8 不批准生产行为变更 不得以文档或测试代替生产验收")
            out = audit.blueprint_signals(root)
            self.assertTrue(out["unit_blueprint_present"])
            self.assertIn("未注册", out["unit_blueprint_status_line"])
            self.assertEqual(out["phase_signals"]["P7"]["status"], "text_signal_only")
            self.assertTrue(out["phase_signals"]["P7"]["observation_only"])
            self.assertIn("47.8", out["redline_markers_present"])

    def test_blueprint_signals_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = audit.blueprint_signals(Path(tmp))
            self.assertFalse(out["unit_blueprint_present"])
            self.assertEqual(out["redline_markers_present"], [])

    def test_natural_run_receipts_none(self):
        out = audit.natural_run_receipts(None)
        self.assertEqual(out["status"], "not_observed")
        self.assertEqual(out["files"], [])

    def test_natural_run_receipts_present(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _write(root, "data/logs/ci_close_a.json", json.dumps({"receipts": [
                {"unit_id": "u30_cross_board"}]}))
            _write(root, "data/logs/ci_close_b.json", json.dumps({"receipts": []}))
            out = audit.natural_run_receipts(root)
            self.assertEqual(out["status"], "present")
            self.assertEqual(out["files"], ["ci_close_a.json"])

    def test_natural_run_receipts_absent_logs(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = audit.natural_run_receipts(Path(tmp))
            self.assertEqual(out["status"], "not_observed")


class TestBuildAudit(unittest.TestCase):

    def _root(self) -> Path:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        _write(root, audit.REGISTRY_FILE, REGISTRY_SOURCE)
        _write(root, audit.RUN_GROUP_FILE, RUN_GROUP_SOURCE)
        _write(root, audit.UNIT_SOURCE_FILE, "# u30 source\n")
        _write(root, audit.UNIT_BLUEPRINT_FILE, "- 状态：独立研究原型；未注册、未调度、未生产运行。\nP7 未开始\n")
        _write(root, audit.MAIN_BLUEPRINT_FILE, "46.10 47.4 47.8 不批准生产行为变更")
        _write(root, ".github/workflows/test-pre-layout.yml", "- units/u30_cross_board.py")
        return root

    def test_constants_and_zero_adjudication(self):
        out = audit.build_audit(self._root())
        self.assertEqual(out["rule"], RULE)
        self.assertEqual(out["mode"], MODE)
        self.assertEqual(out["adjudication"], "none")
        self.assertEqual(out["admission_verdict"], "not_adjudicated")
        self.assertIn("互不冒充", out["state_layering"])

    def test_gate_items_exact_keys_and_shape(self):
        out = audit.build_audit(self._root())
        keys = [item["key"] for item in out["gate_items"]]
        self.assertEqual(keys, [spec[0] for spec in audit.GATE_SPECS])
        for item in out["gate_items"]:
            self.assertEqual(set(item), {"key", "title", "status", "evidence", "requires"})
            self.assertTrue(item["requires"])

    def test_no_verdict_words_in_gate_statuses(self):
        out = audit.build_audit(self._root())
        for item in out["gate_items"]:
            self.assertNotIn(item["status"], {"eligible", "approved", "blocked", "violation"})

    def test_source_present_is_not_registration(self):
        out = audit.build_audit(self._root())
        self.assertTrue(out["unit_source_present"])
        status = {i["key"]: i["status"] for i in out["gate_items"]}
        self.assertEqual(status["unit_source_in_main"], "present")
        # registry source here intentionally includes U30 -> present; assert no
        # claim that "present source" implies natural run.
        self.assertEqual(status["natural_run_receipt"], "not_observed")

    def test_workflow_reference_note(self):
        out = audit.build_audit(self._root())
        self.assertEqual(out["workflow_test_path_references"], ["test-pre-layout.yml"])
        self.assertIn("不等于运行组或调度", out["workflow_reference_note"])

    def test_missing_root_is_fail_open(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = audit.build_audit(Path(tmp) / "does-not-exist")
        self.assertEqual(out["adjudication"], "none")
        self.assertEqual(out["registry"]["parse_status"], "missing")
        self.assertFalse(out["unit_source_present"])
        self.assertEqual(out["workflow_test_path_references"], [])
        self.assertEqual(len(out["gate_items"]), len(audit.GATE_SPECS))

    def test_runtime_tree_observation(self):
        root = self._root()
        _write(root, "runtime/data/logs/r.json", json.dumps({"unit_id": "u30_cross_board"}))
        out = audit.build_audit(root, runtime_tree=root / "runtime")
        status = {i["key"]: i["status"] for i in out["gate_items"]}
        self.assertEqual(status["natural_run_receipt"], "present")

    def test_json_serialisable(self):
        json.dumps(audit.build_audit(self._root()), ensure_ascii=False)


if __name__ == "__main__":
    unittest.main(verbosity=2)
