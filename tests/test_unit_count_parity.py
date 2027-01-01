"""段 88：单元数量口径（29个已注册 + 1个代码已合入但未注册的U30）静态与负向守卫。

只做只读静态对账：registry/PLANNED、大蓝图 §14 一览表、表后口径说明、
U30 单元蓝图状态、接手说明、接口唯一权威表、文档权威索引、PROGRESS、workflow。
不联网、不写业务文件、不改注册表/调度、不触发任何生产副作用。
"""
from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from registry import PLANNED, UNITS  # noqa: E402

BLUEPRINT = "docs/blueprint.md"
U30_BLUEPRINT = "docs/unit_blueprints/U30-cross-board-discovery.md"
HANDOVER = "docs/XIAOYI_PROJECT_VISION_AND_HANDOVER.md"
DEPLOYMENT = "docs/deployment.md"
AUTHORITY = "docs/DOCUMENT_AUTHORITY_INDEX.md"
PROGRESS = "PROGRESS.md"
WORKFLOW = ".github/workflows/test-pre-layout.yml"
TEST_FILE = "tests/test_unit_count_parity.py"

EXPECTED_IDS = [f"U{i:02d}" for i in range(1, 30)]


def _text(relative: str) -> str:
    return (ROOT / relative).read_text(encoding="utf-8")


def _overview_section(text: str) -> str:
    """只取 §14 完整独立小单元清单，避免把 §46 协作对照表的 U 行算进来。"""
    start = text.index("# 十四、完整独立小单元清单")
    end = text.index("# 十五、系统最终形态的整体关系", start)
    return text[start:end]


def _overview_ids(text: str) -> list[str]:
    return re.findall(r"^\| (U\d{2}) \|", _overview_section(text), flags=re.M)


class UnitCountParityTests(unittest.TestCase):
    def test_registry_and_planned_are_29(self):
        self.assertEqual(len(UNITS), 29)
        self.assertEqual(len(PLANNED), 29)
        registered = {uid.upper().replace("_", " ") for uid in UNITS}
        self.assertIn("U28 PRE LAYOUT", registered)
        self.assertIn("U29 EARLY RISK", registered)
        self.assertFalse(any(k.startswith("u30") for k in UNITS))

    def test_overview_table_has_exactly_u01_to_u29(self):
        ids = _overview_ids(_text(BLUEPRINT))
        self.assertEqual(ids, EXPECTED_IDS, f"§14 一览表编号与 29 单元口径不一致: {ids}")

    def test_overview_ids_match_registry(self):
        ids = _overview_ids(_text(BLUEPRINT))
        registered = {k.split("_")[0].upper() for k in UNITS}
        self.assertEqual(set(ids), registered)

    def test_parity_statement_and_u30_boundary(self):
        section = _overview_section(_text(BLUEPRINT))
        self.assertIn("29个已注册单元 + 1个代码已合入但未注册的U30 = 30", section)
        self.assertIn("未进入registry/PLANNED/运行组、未调度、未部署、未生产运行", section)
        self.assertIn("28 公共 + 1 私有", section)
        self.assertNotIn("| U30 |", section, "U30 不得出现在已并入单元一览表")
        u30 = _text(U30_BLUEPRINT)
        self.assertIn("未注册、未调度、未生产运行", u30)

    def test_handover_and_interface_table_register_the_count(self):
        self.assertIn("29个实现单元", _text(HANDOVER))
        self.assertIn("U30 是第30个，代码已合入main但未注册", _text(HANDOVER))
        deployment = _text(DEPLOYMENT)
        self.assertIn("单元数量口径入口（只读文档）", deployment)
        self.assertIn("29个已注册单元（28公共 + 1私有U08）+ 1个代码已合入但未注册的U30 = 30", deployment)
        self.assertIn("单元数量口径", _text(AUTHORITY))
        self.assertIn("第八十八段", _text(PROGRESS))

    def test_workflow_wires_guard(self):
        wf = _text(WORKFLOW)
        self.assertIn(f'"{TEST_FILE}"', wf)
        self.assertIn(f"python {TEST_FILE} -v", wf)

    def test_negative_guard_missing_u28_u29(self):
        """删掉 U28/U29 两行后对账必须报差异（证明守卫真接线，不是恒真断言）。"""
        text = _text(BLUEPRINT)
        broken = text.replace("| U28 | 低位反复异动与资金预布局观察", "| X28 | 低位反复异动与资金预布局观察")
        broken = broken.replace("| U29 | 上市公司异常经营与重大风险早期观察", "| X29 | 上市公司异常经营与重大风险早期观察")
        ids = _overview_ids(broken)
        self.assertNotEqual(ids, EXPECTED_IDS)
        self.assertEqual(len([i for i in ids if i in ("U28", "U29")]), 0)


if __name__ == "__main__":
    unittest.main()
