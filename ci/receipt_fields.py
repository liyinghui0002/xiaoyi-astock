"""回执摘要 market_all 子键白名单单一源（S-08③）。

此前 ci/governance_summary.py 与 ci/snapshot.py 各自维护 market_all 子键白名单
（2026-12-28 新增 date_verification_status 需改两处）。抽到本模块后单一登记，
两处 import 复用。新增子键时必须同步登记 docs/quality_field_contract.md
（tests/test_quality_field_contract.py 静态检查）。
"""
from __future__ import annotations

# governance_summary（治理摘要）与 snapshot（runtime-data 中转）共用的子键。
MARKET_ALL_SUMMARY_FIELDS = (
    "status", "symbols", "data_date", "date_basis",
    "source_timestamp", "source", "date_verification_status",
)

# snapshot 中转额外保留 quality_status（历史字段，治理摘要不消费）。
MARKET_ALL_SNAPSHOT_FIELDS = MARKET_ALL_SUMMARY_FIELDS + ("quality_status",)
