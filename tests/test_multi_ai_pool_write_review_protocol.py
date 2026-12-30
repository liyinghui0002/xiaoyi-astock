"""段 90：MULTI_AI_POOL_WRITE_REVIEW_PROTOCOL_001 写入授权审核契约与四处接线静态/负向守卫。

只做只读静态对账：契约文档、AGENTS/启动自检/preflight 两个必需标记列表与
REQUIRED_FILES、大蓝图 §45.36、接口唯一权威表、文档权威索引、PROGRESS、
workflow 精确 paths。不联网、不写业务文件、不触发调度、不审核任何真实写入。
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

RULE = "MULTI_AI_POOL_WRITE_REVIEW_PROTOCOL_001"
MARKER = "三项必查"
PROTOCOL = "docs/MULTI_AI_POOL_WRITE_REVIEW_PROTOCOL.md"
AGENTS = "AGENTS.md"
SELFCHECK = "docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md"
BLUEPRINT = "docs/blueprint.md"
DEPLOYMENT = "docs/deployment.md"
AUTHORITY = "docs/DOCUMENT_AUTHORITY_INDEX.md"
PROGRESS = "PROGRESS.md"
WORKFLOW = ".github/workflows/test-pre-layout.yml"
TEST_FILE = "tests/test_multi_ai_pool_write_review_protocol.py"


def _text(relative: str) -> str:
    return (ROOT / relative).read_text(encoding="utf-8")


def _preflight_tree() -> dict:
    """不用字符串猜元组：用 ast 读 REQUIRED_FILES / REQUIRED_MARKERS 常量。"""
    module = ast.parse((ROOT / "ci/xiaoyi_full_mode_preflight.py").read_text(encoding="utf-8"))
    out: dict = {}
    for node in module.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1:
            name = getattr(node.targets[0], "id", "")
            if name in {"REQUIRED_FILES", "REQUIRED_MARKERS"}:
                out[name] = ast.literal_eval(node.value)
    return out


class ProtocolPageTests(unittest.TestCase):
    def test_protocol_has_eight_sections(self):
        text = _text(PROTOCOL)
        for heading in (
            "一、一句话目的", "二、先对账再动手", "三、三项必查 checklist",
            "四、`authorization_ref` 最小引用契约", "五、写入流程四步中的审核关卡与写后回读",
            "六、与「选最优 / 自我学习」的关系", "七、硬边界与状态分层", "八、接手清单",
        ):
            self.assertIn(heading, text, f"契约文档缺节: {heading}")
        self.assertIn(RULE, text)

    def test_three_checks_and_authorization_ref_fields(self):
        text = _text(PROTOCOL)
        for phrase in (
            "P2-3", "P0-3", "身份与授权引用", "字段白名单", "非买卖建议 / 非 U08 / 非 Secret",
            "review_rejected_no_authorization", "review_rejected_field_whitelist",
            "review_rejected_hard_boundary", "ref_kind", "ref_text", "ref_location",
            "ref_ai_id", "ref_scope", "ref_verified", "owner_authorized_review_only",
            "写后回读", "不自动拉取", "不携带任何凭据", "UNKNOWN（未留存引用）",
        ):
            self.assertIn(phrase, text, f"契约文档缺关键约定: {phrase}")

    def test_existing_capabilities_not_rebuilt(self):
        """防重复开发：P0-2 段 51/65、P1-1 已落地，本段只补运营审核层。"""
        text = _text(PROTOCOL)
        for phrase in (
            "HISTORICAL_CAPABILITY_FALSE_NEGATIVE_001", "V2 防重复开发",
            "docs/multi_ai_schema_mapping.md", "MULTI_AI_SCHEMA_MAPPING_001",
            "段 51", "MULTI_AI_B_FIELDS_SCHEMA_001", "段 65",
            "main_system_output_extraction", "P1-1 已落地", "段 86",
            "MULTI_AI_LONG_TERM_COMPARISON_PROTOCOL_001", "consumer_refs",
            "不新建", "第二套字段 schema", "身份认证入口",
        ):
            self.assertIn(phrase, text, f"对账表缺已有能力: {phrase}")

    def test_checklist_rows_and_boundaries(self):
        text = _text(PROTOCOL)
        section = text[text.index("## 三、三项必查 checklist"):text.index("## 四、")]
        for phrase in ("①", "②", "③", "谁验", "存证位置", "任一项未通过"):
            self.assertIn(phrase, section, f"checklist 缺: {phrase}")
        for phrase in (
            "不追溯改写", "index.jsonl", "digest", "固定五节生成器结构",
            "不投票", "不覆盖单元输出", "不是平台自动 Hook", "如实 UNKNOWN",
        ):
            self.assertIn(phrase, text, f"契约缺边界: {phrase}")


class CallsiteClosureTests(unittest.TestCase):
    def test_four_way_rule_markers(self):
        tree = _preflight_tree()
        self.assertIn(PROTOCOL, tree["REQUIRED_FILES"])
        for key in (AGENTS, SELFCHECK):
            markers = tree["REQUIRED_MARKERS"][key]
            self.assertIn(RULE, markers)
            self.assertIn(MARKER, markers)
        self.assertIn(RULE, _text(AGENTS))
        self.assertIn(MARKER, _text(AGENTS))
        self.assertIn(RULE, _text(SELFCHECK))
        self.assertIn(MARKER, _text(SELFCHECK))

    def test_blueprint_and_interface_table(self):
        blueprint = _text(BLUEPRINT)
        self.assertIn("45.36", blueprint)
        self.assertIn("MULTI_AI_POOL_WRITE_REVIEW_PROTOCOL.md", blueprint)
        deployment = _text(DEPLOYMENT)
        self.assertIn("写入授权审核契约入口（只读文档）", deployment)
        self.assertIn("authorization_ref", deployment)
        self.assertIn(RULE, _text(AUTHORITY))
        self.assertIn("第九十段", _text(PROGRESS))

    def test_workflow_wires_guard(self):
        wf = _text(WORKFLOW)
        self.assertIn(f'"{PROTOCOL}"', wf)
        self.assertIn(f'"{TEST_FILE}"', wf)
        self.assertIn(f"python {TEST_FILE} -v", wf)

    def test_real_root_passes(self):
        result = preflight.evaluate(ROOT)
        self.assertEqual(result.get("status"), "pass")
        self.assertEqual(result.get("missing_files"), [])
        self.assertEqual(result.get("missing_rule_markers"), [])

    def test_negative_guard_missing_rule_marker(self):
        """删掉 AGENTS.md 里的规则标记后，preflight 必须报缺标记（证明真接线）。"""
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

    def test_negative_guard_missing_protocol_file(self):
        """删掉契约文档后，preflight 必须报缺文件（证明 REQUIRED_FILES 真接线）。"""
        tree = _preflight_tree()
        needed = set(tree["REQUIRED_FILES"]) | set(tree["REQUIRED_MARKERS"])
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for relative in sorted(needed):
                src, dst = ROOT / relative, root / relative
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(src, dst)
            (root / PROTOCOL).unlink()
            result = preflight.evaluate(root)
            self.assertEqual(result.get("status"), "fail")
            self.assertIn(PROTOCOL, result.get("missing_files", []))


if __name__ == "__main__":
    unittest.main()
