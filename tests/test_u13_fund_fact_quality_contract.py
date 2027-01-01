"""段 92：U13_FUND_FACT_QUALITY_001 契约与四处接线静态/双负向守卫。

只做只读静态对账：契约文档、AGENTS/启动自检/preflight 两个必需标记列表与
REQUIRED_FILES、大蓝图 §45.38、接口唯一权威表、文档权威索引、PROGRESS、
workflow 精确 paths、两个 coverage 白名单。不联网、不写业务文件、不触发调度。
"""
from __future__ import annotations

import ast
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "ci"))
import xiaoyi_full_mode_preflight as preflight

RULE = "U13_FUND_FACT_QUALITY_001"
MARKER = "时间证据分层"
CONTRACT = "docs/U13_FUND_FACT_QUALITY_CONTRACT.md"
AGENTS = "AGENTS.md"
SELFCHECK = "docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md"
BLUEPRINT = "docs/blueprint.md"
DEPLOYMENT = "docs/deployment.md"
AUTHORITY = "docs/DOCUMENT_AUTHORITY_INDEX.md"
PROGRESS = "PROGRESS.md"
WORKFLOW = ".github/workflows/test-pre-layout.yml"
TEST_FILE = "tests/test_u13_fund_fact_quality_contract.py"
BEHAVIOR_TEST = "tests/test_u13_fund_fact_quality.py"
UNIT_FILE = "units/u13_fund_flow.py"
WINDOW_FILE = "units/u13_fund_flow_windows.py"
SNAPSHOT = "ci/snapshot.py"
SUMMARY = "ci/governance_summary.py"

NEW_COVERAGE_KEYS = (
    "fund_flow_time_evidence_full_timestamp_records",
    "fund_flow_time_evidence_date_only_records",
    "fund_flow_time_evidence_observed_only_records",
    "fund_flow_time_evidence_unclassified_records",
    "fund_flow_internal_consistency_checked_records",
    "fund_flow_internal_consistency_mismatch_records",
    "fund_flow_provider_switch_count",
    "fund_flow_cross_source_sign_checked",
    "fund_flow_cross_source_sign_disagree",
    "fund_flow_cross_source_sign_agree", "fund_flow_cross_source_sign_flat",
    "fund_flow_cross_source_sign_rank_unavailable",
    "fund_flow_cross_source_sign_rank_amount_unknown",
    "fund_flow_cross_source_sign_daily_amount_unknown",
    "sector_linkage_fact_available", "sector_boards_covered", "sector_boards_known",
    "sector_linkage_annotated", "sector_linkage_unknown", "sector_fetch_status",
    "sector_snapshot_failure_category",
    "sector_boards_fetched_this_run", "sector_industry_lookup_failed_this_run",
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
            "一、先对账再动手", "二、时间证据分层", "三、历史资金窗口质量",
            "四、多源校验", "五、板块资金联动", "六、硬边界与状态分层",
            "七、接手清单", "八、验证",
        ):
            self.assertIn(heading, text, f"契约缺节: {heading}")
        self.assertIn(RULE, text)

    def test_contract_covers_four_directions(self):
        text = _text(CONTRACT)
        for phrase in (
            "provider_date_only", "first_observed_at", "availability_lower_bound",
            "horizon_alignment", "sign_only_no_arithmetic", "provider_switches",
            "sector_fund_flow_industry_daily", "只比方向",
            "sector_history_fetch_limit", "sector_industry_lookup_limit",
            "turnover_amount_unit", "turnover_amount_unit_evidence",
            "verified_turnover_unit_evidence_ids", "任意非空字符串", "默认空集合", "测试fixture",
            "daily_direction_sequence", "time_evidence_tier",
            "availability_lower_bound", "availability_upper_bound",
            "provider_reported_available_at", "availability_basis",
            "finance.sina.cn/app/SFAuser.shtml", "corp.eastmoney.com/fuwutiaokuan.html",
            "NOT_VERIFIED", "逐日", "分母单位", "UNKNOWN",
        ):
            self.assertIn(phrase, text, f"契约缺关键字段或边界: {phrase}")


class CodeWiringTests(unittest.TestCase):
    def test_unit_uses_new_contract_fields(self):
        text = _text(UNIT_FILE)
        for phrase in (
            "time_evidence_tier", "first_observed_at", "availability_lower_bound",
            "multi_source_check", "sector_linkage", "sector_fund_flow_industry_daily",
            "sign_only_no_arithmetic",
        ):
            self.assertIn(phrase, text, f"U13 缺实现: {phrase}")

    def test_window_module_exposes_quality_fields(self):
        text = _text(WINDOW_FILE)
        for phrase in (
            "window_start_date", "net_amount_per_day", "daily_net_slope",
            "momentum_shift", "turnover_coverage_ratio", "horizon_alignment",
            "turnover_amount_unit", "turnover_unit_unverified_days",
            "turnover_amount_unit_evidence", "turnover_evidence_conflict",
            "daily_direction_sequence", "first_observed_at",
            "time_evidence_tier", "availability_lower_bound",
            "availability_upper_bound", "provider_reported_available_at",
        ):
            self.assertIn(phrase, text, f"窗口模块缺字段: {phrase}")

    def test_new_coverage_keys_are_whitelisted_twice(self):
        for path in (SNAPSHOT, SUMMARY):
            text = _text(path)
            for key in NEW_COVERAGE_KEYS:
                self.assertIn(f'"{key}"', text, f"{path} 未登记 {key}")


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
        self.assertIn("45.38", _text(BLUEPRINT))
        self.assertIn("U13_FUND_FACT_QUALITY_CONTRACT.md", _text(BLUEPRINT))
        self.assertIn("U13 资金事实质量契约入口", _text(DEPLOYMENT))
        self.assertIn(RULE, _text(AUTHORITY))
        self.assertIn("第九十二段", _text(PROGRESS))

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
