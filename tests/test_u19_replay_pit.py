"""U19_REPLAY_PIT_001 静态/净化守卫：回放不得读取实时分时。

行为断言在 tests/test_fund_attitude.py 的 U19FundAttitudeIntegrationTests；
本文件负责守住"回执 coverage 标量键双白名单"与"实时调用被 replay 门禁包裹"
两条容易被后续改动悄悄破坏的契约。
"""
from __future__ import annotations

import ast
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

KEY = "minute_live_requests"
U19_SOURCE = ROOT / "units" / "u19_double_check.py"


def _analyze_function() -> ast.FunctionDef:
    tree = ast.parse(U19_SOURCE.read_text(encoding="utf-8"))
    cls = next(n for n in tree.body
               if isinstance(n, ast.ClassDef) and n.name == "U19DoubleCheck")
    return next(n for n in cls.body
                if isinstance(n, ast.FunctionDef) and n.name == "analyze")


def _minute_calls(node: ast.AST) -> list[ast.Call]:
    return [c for c in ast.walk(node)
            if isinstance(c, ast.Call) and isinstance(c.func, ast.Attribute)
            and c.func.attr == "tencent_minute"]


def _replay_none_guards(node: ast.AST) -> list[ast.If]:
    return [n for n in ast.walk(node)
            if isinstance(n, ast.If) and ast.unparse(n.test) == "replay is None"
            and _minute_calls(n)]


class U19ReplayPitGuards(unittest.TestCase):
    def test_coverage_key_registered_in_both_whitelists_and_unit(self):
        governance = (ROOT / "ci" / "governance_summary.py").read_text(encoding="utf-8")
        snapshot = (ROOT / "ci" / "snapshot.py").read_text(encoding="utf-8")
        for text in (governance, snapshot, U19_SOURCE.read_text(encoding="utf-8")):
            self.assertIn(f'"{KEY}"', text)

    def test_both_sanitizers_keep_replay_zero_and_live_count(self):
        from ci.governance_summary import _safe_coverage
        from ci.snapshot import _safe_ci_coverage
        for value in (0, 5):
            payload = {KEY: value}
            self.assertEqual(_safe_coverage(payload)[KEY], value)
            self.assertEqual(_safe_ci_coverage(payload)[KEY], value)

    def test_only_live_branch_calls_tencent_minute(self):
        fn = _analyze_function()
        calls = _minute_calls(fn)
        self.assertEqual(len(calls), 1, "U19 应只有一处实时分时调用")
        guards = _replay_none_guards(fn)
        self.assertEqual(len(guards), 1, "实时分时调用必须被 replay is None 门禁包裹")
        self.assertIn(calls[0], _minute_calls(guards[0]))

    def test_live_request_counter_increments_only_inside_replay_guard(self):
        fn = _analyze_function()
        increments = [n for n in ast.walk(fn)
                      if isinstance(n, ast.AugAssign) and isinstance(n.target, ast.Name)
                      and n.target.id == KEY]
        self.assertEqual(len(increments), 1)
        guards = _replay_none_guards(fn)
        self.assertEqual(len(guards), 1)
        self.assertIn(increments[0], ast.walk(guards[0]))

    def test_coverage_key_reports_the_counter_not_a_hardcoded_zero(self):
        fn = _analyze_function()
        assigns = [n for n in ast.walk(fn)
                   if isinstance(n, ast.Assign)
                   and any(isinstance(t, ast.Name) and t.id == "coverage" for t in n.targets)
                   and isinstance(n.value, ast.Dict)]
        matching = [n.value for n in assigns
                    if any(isinstance(k, ast.Constant) and k.value == KEY
                           for k in n.value.keys)]
        self.assertEqual(len(matching), 1)
        value = matching[0].values[
            [k.value for k in matching[0].keys].index(KEY)]
        self.assertIsInstance(value, ast.Name)
        self.assertEqual(value.id, KEY)

    def test_source_ids_declare_live_sources_only_when_not_replaying(self):
        source = U19_SOURCE.read_text(encoding="utf-8")
        self.assertIn("[] if replay is not None", source)
        self.assertIn('else ["tencent_minute", "eastmoney_sector_flow"]', source)

    def test_docstring_records_the_pit_contract(self):
        tree = ast.parse(U19_SOURCE.read_text(encoding="utf-8"))
        self.assertIn("U19_REPLAY_PIT_001", ast.get_docstring(tree) or "")


if __name__ == "__main__":
    unittest.main()
