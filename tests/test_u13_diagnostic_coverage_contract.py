"""段 97：U13_FUND_FLOW_DIAGNOSTIC_COVERAGE_001 契约与四处接线静态/双负向守卫。

只做只读静态对账：契约文档、AGENTS/启动自检/preflight 两个必需标记列表与
REQUIRED_FILES、大蓝图 §45.43、接口唯一权威表、文档权威索引、PROGRESS、
workflow 精确 paths、三层 coverage 白名单。不联网、不写业务文件、不触发调度。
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
from ci import governance_summary, snapshot
from core import pool

RULE = "U13_FUND_FLOW_DIAGNOSTIC_COVERAGE_001"
MARKER = "U13 资金事实诊断余量覆盖对齐"
CONTRACT = "docs/U13_FUND_FLOW_DIAGNOSTIC_COVERAGE_CONTRACT.md"
AGENTS = "AGENTS.md"
SELFCHECK = "docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md"
BLUEPRINT = "docs/blueprint.md"
DEPLOYMENT = "docs/deployment.md"
AUTHORITY = "docs/DOCUMENT_AUTHORITY_INDEX.md"
PROGRESS = "PROGRESS.md"
WORKFLOW = ".github/workflows/test-pre-layout.yml"
TEST_FILE = "tests/test_u13_diagnostic_coverage_contract.py"
BEHAVIOR_TEST = "tests/test_u13_diagnostic_coverage.py"
SELF_LEARNING = "docs/self_learning/2026-12-30-u13-diagnostic-coverage.md"
SNAPSHOT = "ci/snapshot.py"
POOL = "core/pool.py"
SUMMARY = "ci/governance_summary.py"

KEYS = (
    "target_date", "market_fact_current", "tracked_symbols", "fund_flow_records",
    "minute_ok", "minute_fail", "minute_missing", "minute_proxy_outlier",
    "fund_flow_fetch_succeeded_symbols", "fund_flow_fetch_failed_symbols",
    "fund_flow_fetch_fallback_symbols", "fund_flow_fetch_attempted",
    "fund_flow_calendar_status", "fund_flow_calendar_expected_trading_days",
    "fund_flow_history_status", "fund_flow_history_selected_symbols",
    "fund_flow_history_covered_symbols", "fund_flow_history_uncovered_symbols_count",
    "intraday_rank_status", "intraday_rank_symbols", "intraday_rank_failure_type",
    "complete_3d_symbols", "complete_5d_symbols", "complete_10d_symbols",
    "complete_20d_symbols", "run_mode", "as_of",
)
EXCLUDED = ("fund_flow_provider_by_symbol", "sampling_rule", "broad_error", "error",
            "error_frame", "consumed_facts", "u08_position_t", "written",
            "published_to_pool")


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
        self.assertIn(MARKER, text)

    def test_contract_covers_key_terms(self):
        text = _text(CONTRACT)
        for phrase in (
            "u13_fund_flow", "be4e746c", "minute_proxy_outlier", "fund_flow_history_status",
            "intraday_rank_failure_type", "complete_20d_symbols", "fund_flow_provider_by_symbol",
            "_safe_ci_coverage", "SAFE_COVERAGE_FIELDS", "_PUBLIC_NESTED_FIELDS",
            "不改评分", "35 份", "21 次",
        ):
            self.assertIn(phrase, text, f"契约缺关键字段或边界: {phrase}")


class WhitelistTests(unittest.TestCase):
    def test_three_layers_register_all_27_keys(self):
        probe = {k: 1 for k in KEYS}
        self.assertEqual(set(snapshot._safe_ci_coverage(probe)), set(KEYS))
        self.assertEqual(set(governance_summary._safe_coverage(probe)), set(KEYS))
        self.assertEqual(set(pool.safe_public_payload({"coverage": probe})["coverage"]), set(KEYS))

    def test_snapshot_source_registers_keys(self):
        text = _text(SNAPSHOT)
        for key in KEYS:
            self.assertIn(f'"{key}"', text, f"ci/snapshot.py 未登记 {key}")

    def test_pool_and_summary_registry_contain_keys(self):
        for key in KEYS:
            self.assertIn(key, pool._PUBLIC_NESTED_FIELDS)
            self.assertIn(key, governance_summary.SAFE_COVERAGE_FIELDS)

    def test_no_free_text_or_internal_keys_in_public_whitelists(self):
        for key in EXCLUDED:
            self.assertNotIn(key, pool._PUBLIC_NESTED_FIELDS, f"pool 不应登记 {key}")
            self.assertNotIn(key, governance_summary.SAFE_COVERAGE_FIELDS,
                             f"治理摘要不应登记 {key}")

    def test_registry_size_is_27(self):
        self.assertEqual(len(KEYS), 27)
        self.assertEqual(len(set(KEYS)), 27)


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
        self.assertIn("45.43", blueprint)
        self.assertIn(RULE, blueprint)
        self.assertIn("U13 资金事实诊断余量覆盖对齐契约入口", _text(DEPLOYMENT))
        self.assertIn(RULE, _text(AUTHORITY))
        self.assertIn("第九十七段", _text(PROGRESS))
        self.assertIn(RULE, _text(SELF_LEARNING))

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
