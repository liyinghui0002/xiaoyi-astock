"""段 94：CI_COVERAGE_VISIBILITY_001 契约与四处接线静态/双负向守卫。

只做只读静态对账：契约文档、AGENTS/启动自检/preflight 两个必需标记列表与
REQUIRED_FILES、大蓝图 §45.40、接口唯一权威表、文档权威索引、PROGRESS、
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
sys.path.insert(0, str(ROOT / "ci"))
import xiaoyi_full_mode_preflight as preflight

RULE = "CI_COVERAGE_VISIBILITY_001"
MARKER = "回执覆盖可见性"
CONTRACT = "docs/CI_COVERAGE_VISIBILITY_CONTRACT.md"
AGENTS = "AGENTS.md"
SELFCHECK = "docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md"
BLUEPRINT = "docs/blueprint.md"
DEPLOYMENT = "docs/deployment.md"
AUTHORITY = "docs/DOCUMENT_AUTHORITY_INDEX.md"
PROGRESS = "PROGRESS.md"
WORKFLOW = ".github/workflows/test-pre-layout.yml"
TEST_FILE = "tests/test_ci_coverage_visibility_contract.py"
BEHAVIOR_TEST = "tests/test_ci_coverage_visibility.py"
U17_FILE = "units/u17_auction.py"
U15_FILE = "units/u15_global_review.py"
POOL = "core/pool.py"
SNAPSHOT = "ci/snapshot.py"
SUMMARY = "ci/governance_summary.py"

NEW_COVERAGE_KEYS = (
    "phase", "skip_reason_code", "quoted",
    "indices", "avg_chg_pct", "tone", "market_trade_day", "index_fetch",
    "index_failure_type", "global_news_items", "global_news_feed_failures",
    "offhours_context_saved", "offhours_context_published",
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
            "一、先对账再动手", "二、实测缺口", "三、受控标量清单", "四、U17 跳过原因码",
            "五、U15 索引失败类型", "六、硬边界与状态分层", "七、接手清单", "八、验证",
        ):
            self.assertIn(heading, text, f"契约缺节: {heading}")
        self.assertIn(RULE, text)

    def test_contract_covers_key_terms(self):
        text = _text(CONTRACT)
        for phrase in (
            "skip_reason_code", "phase_outside_auction_window", "no_watch_symbols",
            "index_failure_type", "index_error", "global_news_feeds",
            "三层白名单", "不改评分", "不登记",
        ):
            self.assertIn(phrase, text, f"契约缺关键字段或边界: {phrase}")


class CodeWiringTests(unittest.TestCase):
    def test_u17_emits_skip_reason_codes(self):
        text = _text(U17_FILE)
        for phrase in ("SKIP_REASON_PHASE", "SKIP_REASON_NO_SYMBOLS", "skip_reason_code"):
            self.assertIn(phrase, text, f"U17 缺实现: {phrase}")

    def test_u15_emits_index_failure_type(self):
        text = _text(U15_FILE)
        for phrase in ("index_failure_type", "type(exc).__name__"):
            self.assertIn(phrase, text, f"U15 缺实现: {phrase}")

    def test_new_coverage_keys_are_whitelisted_three_times(self):
        for path in (POOL, SNAPSHOT, SUMMARY):
            text = _text(path)
            for key in NEW_COVERAGE_KEYS:
                self.assertIn(f'"{key}"', text, f"{path} 未登记 {key}")

    def test_free_text_fields_not_whitelisted(self):
        for path in (POOL, SNAPSHOT, SUMMARY):
            text = _text(path)
            for key in ("index_error", "global_news_feeds"):
                self.assertNotIn(f'"{key}"', text,
                                 f"{path} 不应登记自由文本键 {key}")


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
        self.assertIn("45.40", _text(BLUEPRINT))
        self.assertIn("CI_COVERAGE_VISIBILITY_CONTRACT.md", _text(BLUEPRINT))
        self.assertIn("回执覆盖可见性契约入口", _text(DEPLOYMENT))
        self.assertIn(RULE, _text(AUTHORITY))
        self.assertIn("第九十四段", _text(PROGRESS))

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
