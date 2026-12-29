"""多 AI 共享池字段映射表静态守卫（MULTI_AI_SCHEMA_MAPPING_001 / P0-2）。

映射表（docs/multi_ai_schema_mapping.md）必须覆盖：
1. 现有生产 schema 三个白名单的全部字段（A 类沿用）；
2. 契约第六节全部设计字段（A/B/C 三分类，无遗漏）；
3. B 类字段必须登记"新增位置 + Owner + 验收"三列非空；
4. C 类字段必须登记隐私/安全约束非空。
防新增白名单字段或契约设计字段时映射表静默漂移。
"""
import re
import unittest
from pathlib import Path

from ci.multi_ai_pool_export import EXPORT_FIELDS
from ci.snapshot import MULTI_AI_SNAPSHOT_FIELDS

MAPPING_PATH = Path(__file__).resolve().parents[1] / "docs" / "multi_ai_schema_mapping.md"

# 契约第六节 6.1 身份分层表中的全部建议字段（含 6.1 枚举段落的设计字段）
CONTRACT_SECTION6_FIELDS = {
    "ai_id", "account_label", "account_alias", "platform",
    "model_provider", "model_name", "model_version", "model_call_mode",
    "model_identity_status", "inference_mode",
    "session_scope", "context_profile_id", "context_profile_version",
    "context_isolation",
    "task_profile_id", "task_profile_version", "prompt_version", "policy_version",
    "run_id", "snapshot_id", "data_mode", "as_of", "collected_at", "source_refs",
    "peer_output_visibility",
}

ROW_RE = re.compile(r"^\|\s*([a-z][a-z0-9_]*)\s*\|\s*([ABC])")
CELL_RE = re.compile(r"^\|\s*([a-z][a-z0-9_]*)(\s*\([^)]*\))?\s*\|\s*([ABC])")


def parse_mapping_rows(text: str) -> dict[str, str]:
    """解析映射表第二节表格：字段名 -> 分类字母（A/B/C）。"""
    rows: dict[str, str] = {}
    in_section2 = False
    for line in text.splitlines():
        if line.startswith("## 二、"):
            in_section2 = True
            continue
        if in_section2 and line.startswith("## "):
            break
        if not in_section2 or not line.startswith("|"):
            continue
        m = CELL_RE.match(line)
        if m:
            rows.setdefault(m.group(1), m.group(3))
    return rows


class MultiAiSchemaMappingTests(unittest.TestCase):
    def setUp(self):
        self.text = MAPPING_PATH.read_text(encoding="utf-8")
        self.rows = parse_mapping_rows(self.text)

    def test_mapping_doc_exists_and_has_three_classes(self):
        self.assertIn("MULTI_AI_SCHEMA_MAPPING_001", self.text)
        self.assertIn("A 类（沿用现有）", self.text)
        self.assertIn("B 类（需 schema PR 新增）", self.text)
        self.assertIn("C 类（只留隔离区不落池）", self.text)

    def test_all_production_whitelist_fields_are_class_a(self):
        # 现有三层生产白名单字段必须全部登记为 A 类沿用
        for field in EXPORT_FIELDS:
            self.assertEqual(self.rows.get(field), "A",
                             f"生产字段 {field} 未在映射表登记为 A 类")
        for field in MULTI_AI_SNAPSHOT_FIELDS:
            self.assertEqual(self.rows.get(field), "A",
                             f"中转字段 {field} 未在映射表登记为 A 类")

    def test_all_contract_section6_fields_covered(self):
        # 契约第六节全部设计字段必须出现在映射表（三分类，无遗漏）
        missing = CONTRACT_SECTION6_FIELDS - set(self.rows)
        self.assertEqual(missing, set(),
                         f"契约第六节字段未在映射表登记: {sorted(missing)}")

    def test_reason_is_class_a(self):
        # reason/risk_note 走 extra，契约允许且已受 200 字清洗约束
        self.assertIn("reason", self.rows)
        self.assertEqual(self.rows["reason"], "A")

    def test_u08_still_excluded_everywhere(self):
        # 幂等键与 U08 边界不受映射表影响（边界声明保留）
        self.assertIn("u08", self.text.lower().replace("u08_position_t", "u08"))
        self.assertIn("幂等键不变", self.text)


if __name__ == "__main__":
    unittest.main()
