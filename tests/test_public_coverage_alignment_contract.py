"""段 95：PUBLIC_COVERAGE_ALIGNMENT_001 契约与四处接线静态/双负向守卫。

只做只读静态对账：契约文档、AGENTS/启动自检/preflight 两个必需标记列表与
REQUIRED_FILES、大蓝图 §45.41、接口唯一权威表、文档权威索引、PROGRESS、
workflow 精确 paths、pool 与治理摘要白名单。不联网、不写业务文件、不触发调度。
"""
from __future__ import annotations

import ast
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "ci"))
import xiaoyi_full_mode_preflight as preflight
from ci import governance_summary
from core import pool

RULE = "PUBLIC_COVERAGE_ALIGNMENT_001"
MARKER = "公开输出覆盖对齐"
CONTRACT = "docs/PUBLIC_COVERAGE_ALIGNMENT_CONTRACT.md"
AGENTS = "AGENTS.md"
SELFCHECK = "docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md"
BLUEPRINT = "docs/blueprint.md"
DEPLOYMENT = "docs/deployment.md"
AUTHORITY = "docs/DOCUMENT_AUTHORITY_INDEX.md"
PROGRESS = "PROGRESS.md"
WORKFLOW = ".github/workflows/test-pre-layout.yml"
TEST_FILE = "tests/test_public_coverage_alignment_contract.py"
BEHAVIOR_TEST = "tests/test_public_coverage_alignment.py"
POOL = "core/pool.py"
SUMMARY = "ci/governance_summary.py"

POOL_KEYS = (
    "symbols", "kline_ok", "kline_fail", "scanned", "file",
    "fund_attitude_annotated", "fund_attitude_backed", "fund_attitude_withdrawing",
    "fund_attitude_divergent", "fund_attitude_balanced", "fund_attitude_insufficient",
    "fund_flow_fact_available", "fund_flow_fact_date",
    "fund_flow_priority_targets", "fund_flow_priority_covered",
    "fund_flow_priority_fetched_this_run",
    "sector_flow_available", "sector_alignment_annotated",
    "sector_flow_failure_category", "sector_flow_snapshot_rows",
    "sector_industry_lookup_failed", "minute_live_requests",
    "broad_path_status", "broad_snapshot_rows_written",
    "fund_flow_time_evidence_full_timestamp_records",
    "fund_flow_time_evidence_date_only_records",
    "fund_flow_time_evidence_observed_only_records",
    "fund_flow_time_evidence_unclassified_records",
    "fund_flow_internal_consistency_checked_records",
    "fund_flow_internal_consistency_mismatch_records",
    "fund_flow_provider_switch_count",
    "fund_flow_cross_source_sign_checked",
    "fund_flow_cross_source_sign_disagree",
    "sector_linkage_fact_available", "sector_boards_covered", "sector_boards_known",
    "sector_linkage_annotated", "sector_linkage_unknown", "sector_fetch_status",
    "sector_boards_fetched_this_run", "sector_industry_lookup_failed_this_run",
    "sector_flow_failure_code", "sector_snapshot_order",
)
GOVERNANCE_KEYS = (
    "source_units_expected", "source_units_available", "watch_count", "pending_count",
    "market_fact_date", "limitation",
    "broad_path_status", "broad_snapshot_rows_written",
)


def _text(relative: str) -> str:
    return (ROOT / relative).read_text(encoding="utf-8")


def _preflight_tree() -> dict:
    module = ast.parse((ROOT / "ci/xiaoyi_full_mode_preflight.py").read_text(encoding="utf-8"))
    out: dict = {}
    for node in module.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1:
            name = getattr(node.targets[0], "id", "")
            if name in {"REQUIRED_FILES", "REQUIRED_MARKERS"}:
                out[name] = ast.literal_eval(node.value)
    return out


class ContractPageTests(unittest.TestCase):
    def test_contract_has_eight_sections(self):
        text = _text(CONTRACT)
        for heading in (
            "一、先对账再动手", "二、实测缺口", "三、受控标量清单", "四、为什么只对齐",
            "五、行为与保护", "六、硬边界与状态分层", "七、接手清单", "八、验证",
        ):
            self.assertIn(heading, text, f"契约缺节: {heading}")
        self.assertIn(RULE, text)

    def test_contract_covers_key_terms(self):
        text = _text(CONTRACT)
        for phrase in (
            "sector_flow_failure_code", "sector_snapshot_order", "fund_attitude_backed",
            "broad_path_status", "error_frame", "_PUBLIC_NESTED_FIELDS",
            "SAFE_COVERAGE_FIELDS", "不改评分",
        ):
            self.assertIn(phrase, text, f"契约缺关键字段或边界: {phrase}")


class WhitelistTests(unittest.TestCase):
    def test_pool_registers_all_keys(self):
        for key in POOL_KEYS:
            self.assertIn(key, pool._PUBLIC_NESTED_FIELDS, f"pool 嵌套白名单缺 {key}")

    def test_governance_registers_all_keys(self):
        for key in GOVERNANCE_KEYS:
            self.assertIn(key, governance_summary.SAFE_COVERAGE_FIELDS,
                          f"治理摘要白名单缺 {key}")

    def test_no_internal_diagnostic_keys_in_public_whitelists(self):
        for key in ("error", "error_frame", "consumed_facts", "u08_position_t",
                    "cleanup_error_frame", "written", "published_to_pool"):
            self.assertNotIn(key, pool._PUBLIC_NESTED_FIELDS, f"pool 不应登记 {key}")
            self.assertNotIn(key, governance_summary.SAFE_COVERAGE_FIELDS,
                             f"治理摘要不应登记 {key}")


class CallsiteClosureTests(unittest.TestCase):
    def test_four_way_rule_markers(self):
        tree = _preflight_tree()
        self.assertIn(CONTRACT, tree["REQUIRED_FILES"])
        for key in (AGENTS, SELFCHECK):
            markers = tree["REQUIRED_MARKERS"][key]
            for phrase in (RULE, MARKER):
                self.assertIn(phrase, markers, f"{key} 缺必需标记: {phrase}")
        for path in (AGENTS, SELFCHECK):
            for phrase in (RULE, MARKER):
                self.assertIn(phrase, _text(path), f"{path} 正文缺: {phrase}")

    def test_blueprint_and_interface_table(self):
        blueprint = _text(BLUEPRINT)
        self.assertIn("45.41", blueprint)
        self.assertIn("PUBLIC_COVERAGE_ALIGNMENT_001", blueprint)
        self.assertIn("公开输出覆盖对齐契约入口", _text(DEPLOYMENT))
        self.assertIn(RULE, _text(AUTHORITY))
        self.assertIn("第九十五段", _text(PROGRESS))

    def test_workflow_wires_guard(self):
        wf = _text(WORKFLOW)
        self.assertIn(f'"{CONTRACT}"', wf)
        self.assertIn(f'"{TEST_FILE}"', wf)
        self.assertIn(f'"{BEHAVIOR_TEST}"', wf)
        self.assertIn(f"python {TEST_FILE} -v", wf)

    def test_real_root_passes(self):
        result = preflight.evaluate(ROOT)
        self.assertEqual(result.get("status"), "pass")
        self.assertEqual(result.get("missing_files"), [])
        self.assertEqual(result.get("missing_rule_markers"), [])


class NegativeGuardTests(unittest.TestCase):
    def test_negative_guard_missing_rule_marker(self):
        tree = _preflight_tree()
        needed = set(tree["REQUIRED_FILES"]) | set(tree["REQUIRED_MARKERS"])
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for relative in sorted(needed):
                src, dst = ROOT / relative, root / relative
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(src, dst)
            agents = root / AGENTS
            agents.write_text(agents.read_text(encoding="utf-8").replace(RULE, "REMOVED_RULE_ID"),
                              encoding="utf-8")
            result = preflight.evaluate(root)
            self.assertEqual(result.get("status"), "fail")
            missing = result.get("missing_rule_markers", [])
            self.assertTrue(any(m.get("marker") == RULE for m in missing),
                            f"负向守卫未生效: {missing}")

    def test_negative_guard_missing_contract_file(self):
        tree = _preflight_tree()
        needed = set(tree["REQUIRED_FILES"]) | set(tree["REQUIRED_MARKERS"])
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for relative in sorted(needed):
                src, dst = ROOT / relative, root / relative
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(src, dst)
            (root / CONTRACT).unlink()
            result = preflight.evaluate(root)
            self.assertEqual(result.get("status"), "fail")
            self.assertIn(CONTRACT, result.get("missing_files", []))


if __name__ == "__main__":
    unittest.main()
