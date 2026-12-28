"""quality 字段契约静态守卫（S-08④）。

回执白名单（ci/receipt_fields.py）的每个键必须在 docs/quality_field_contract.md
登记表中出现——防新增判定字段走"白名单未登记/契约未登记"导致静默丢弃。
"""
import re
import unittest
from pathlib import Path

from ci.receipt_fields import MARKET_ALL_SNAPSHOT_FIELDS, MARKET_ALL_SUMMARY_FIELDS

CONTRACT_PATH = Path(__file__).resolve().parents[1] / "docs" / "quality_field_contract.md"


def registered_fields(text: str) -> set[str]:
    fields: set[str] = set()
    for line in text.splitlines():
        if not line.startswith("|"):
            continue
        cell = line.split("|")[1].strip()
        if re.fullmatch(r"[a-z][a-z0-9_]*", cell):
            fields.add(cell)
    return fields


class QualityFieldContractTests(unittest.TestCase):
    def setUp(self):
        self.registered = registered_fields(CONTRACT_PATH.read_text(encoding="utf-8"))

    def test_contract_doc_exists_and_parses(self):
        self.assertIn("date_verification_status", self.registered)
        self.assertIn("date_basis", self.registered)

    def test_all_summary_whitelist_fields_registered(self):
        missing = set(MARKET_ALL_SUMMARY_FIELDS) - self.registered
        self.assertEqual(missing, set(),
                         f"白名单字段未在契约表登记: {sorted(missing)}")

    def test_all_snapshot_whitelist_fields_registered(self):
        missing = set(MARKET_ALL_SNAPSHOT_FIELDS) - self.registered
        self.assertEqual(missing, set(),
                         f"snapshot 白名单字段未在契约表登记: {sorted(missing)}")

    def test_snapshot_fields_superset_of_summary(self):
        # snapshot 中转必须至少覆盖治理摘要需要的全部子键
        self.assertEqual(
            set(MARKET_ALL_SUMMARY_FIELDS) - set(MARKET_ALL_SNAPSHOT_FIELDS), set())


if __name__ == "__main__":
    unittest.main()
