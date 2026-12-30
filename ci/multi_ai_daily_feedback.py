#!/usr/bin/env python3
"""Read-only daily feedback builder for the multi-AI shared pool (cloud writeback contract).

规则ID：MULTI_AI_DAILY_FEEDBACK_001（第六十九段，蓝图 §45.16）。
上位规则：MULTI_AI_SHARED_POOL_CLOUD_001 / MULTI_AI_POOL_CONTRACT_001 /
MULTI_AI_COMPARISON_SAFETY_BOUNDARY_001 / MULTI_AI_PARTICIPANT_BOOTSTRAP_001。

每天按既有契约生成一份「多 AI 参与状态 + 当日结构化推荐 + 合规与证据分层」反馈包，
供 Owner 授权审核后回写云仓 `ai-cloud-workstation/shared_pool/daily_feedback/`。

复用单一语义源：`ci/multi_ai_pool_export.py`（字段白名单与归一化）、
`core/multi_ai_pool.py`（正则 / BOXES / B 类溯源字段校验）。

零网络、不写云仓、不产生回执、不触发调度、不改单元/评分/阈值/通知/U08；
默认 stdout，仅显式 --output 写本地报告。文档或工具存在不等于每日自动执行已生效。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

try:
    from ci import multi_ai_compare_audit as compare
    from ci import multi_ai_pool_export as exporter
    from ci import multi_ai_seat_identity as seat
except ImportError:  # pragma: no cover - direct ci/ import
    import multi_ai_compare_audit as compare  # type: ignore
    import multi_ai_pool_export as exporter  # type: ignore
    import multi_ai_seat_identity as seat  # type: ignore

from core import multi_ai_pool  # noqa: E402

RULE_ID = "MULTI_AI_DAILY_FEEDBACK_001"
CLOUD_RULE_ID = "MULTI_AI_SHARED_POOL_CLOUD_001"
POOL_RULE_ID = "MULTI_AI_POOL_CONTRACT_001"

FEEDBACK_STATUSES = frozenset({
    "feedback_with_records", "feedback_no_new_records",
    "date_unspecified", "invalid_date", "no_pool_data",
})
COMPLIANCE_STATES = frozenset({"compliant", "records_dropped", "no_records"})
WRITEBACK_STATES = frozenset({"owner_authorized_review_only"})
LAYER = "static_read_only_observation"
STATUS_NOTES = {
    "feedback_with_records": "当日存在经白名单归一化的结构化推荐记录",
    "feedback_no_new_records": "本地池有数据但无当日记录；不复制历史记录冒充当日推演",
    "no_pool_data": "本地池未检出/未持久化（data/ 被 .gitignore 排除）；不臆造推荐或运行回执",
    "date_unspecified": "未提供 --feedback-date，不猜测反馈日期",
    "invalid_date": "反馈日期不符合 YYYY-MM-DD，不生成有日期的反馈",
}

# 唯一字段语义源：导出白名单 + reason + B 类溯源字段
FEEDBACK_FIELDS = tuple(exporter.EXPORT_FIELDS) + ("reason",) + tuple(exporter.B_EXPORT_FIELDS)
IDEMPOTENCY_KEY = ("ai_id", "unit_id", "data_date", "symbol", "box")
FORBIDDEN_UNITS = frozenset({"u08_position_t"})

# 段 72（并行线 B）：把只读席位身份卡桥接进每日反馈包。
SEAT_BRIDGE_RULE = "MULTI_AI_DAILY_FEEDBACK_SEAT_BRIDGE_001"
SEAT_BRIDGE_STATES = frozenset({
    "seat_card_included", "seat_card_omitted", "seat_card_invalid_ai_id",
})
# 只允许最小必要的只读身份字段进入反馈包；绝不携带推荐、意见或凭据。
SEAT_BRIDGE_FIELDS = (
    "ai_id", "display_name", "seat_status", "identity_auth_state",
    "identity_auth_verified", "independence_state", "model_identity_status",
    "model_identity_verified", "write_access", "recommendations_written",
    "digest_sha256",
)

# 段 85：参与席位准入与每日反馈状态对账（纯内容、只读、fail closed、非门禁）。
# `hunyuan13` /「混元13」是云仓成员表本来就有的账户；Owner 另指定「混元9815」/
# `hunyuan9815` 为另一个账户，两者并存。别名一律复用 seat.SEAT_ALIASES 单一语义源，
# 成员表名称列复用 seat.member_table_display_name 同源只读复验，不新建解析体系。
SEAT_ADMISSION_RULE = "MULTI_AI_DAILY_FEEDBACK_SEAT_ADMISSION_PARITY_001"
SEAT_ADMISSION_STATES = frozenset({
    "seat_admission_shape_invalid", "seat_alias_undeclared", "seat_alias_mismatch",
    "seat_registration_unknown", "seat_not_registered",
    "seat_member_table_name_mismatch", "seat_admission_flags_invalid",
    "seat_admission_verified",
})
SEAT_ADMISSION_NOTES = {
    "seat_admission_shape_invalid": "席位卡或成员表名称列复验结果形状非法，fail closed 只记状态不纳入字段",
    "seat_alias_undeclared": "ai_id 不在 Owner 已登记账户别名表；自报身份不单独证明身份、不开放共享池写入",
    "seat_alias_mismatch": "席位卡 display_name 与已登记账户别名不一致；不冒充其他账户称呼",
    "seat_registration_unknown": "调用方未显式提供云仓成员表，登记状态无法判定，不臆造登记",
    "seat_not_registered": "成员表已提供但无该 ai_id 登记行；按新席位默认 UNREGISTERED / READ_ONLY 处理",
    "seat_member_table_name_mismatch": "成员表登记行名称列与 Owner 已登记别名不一致，只读对账不改写文件",
    "seat_admission_flags_invalid": "只读准入/身份核验/独立性/写入权限标志不自洽，fail closed 只记状态",
    "seat_admission_verified": "席位别名、成员表登记行与只读准入标志机械一致；不代表认证、独立推演或每日自动执行已生效",
}
SEAT_ADMISSION_HINTS = {
    "seat_admission_shape_invalid": "重新由段 70 唯一入口生成席位卡并显式提供成员表；不手工拼接字段",
    "seat_alias_undeclared": "先由 Owner 在云仓成员表与 seat.SEAT_ALIASES 登记账户别名，再开启准入对账",
    "seat_alias_mismatch": "按 seat.SEAT_ALIASES 重新解析 display_name，不改写已有账户",
    "seat_registration_unknown": "显式传入 --seat-member-table <云仓 shared_pool/README.md> 作只读核对",
    "seat_not_registered": "由 Owner 登记席位别名与资料权威行；未登记即只读，不写共享池",
    "seat_member_table_name_mismatch": "核对云仓成员表名称列与 Owner 登记别名，按资料权威回写更正，不绕过安全门",
    "seat_admission_flags_invalid": "重新生成席位卡；身份核验入口未实现前恒 read_only / UNVERIFIED",
    "seat_admission_verified": "仅作席位准入只读观察；席位登记 ≠ 每日反馈包生成 ≠ 授权审核回写 ≠ 首次自然 schedule 回执 ≠ 每日自动执行生效 ≠ 生产验收",
}
# 输出白名单：一律 seat_admission_ 前缀，不与段 72 席位桥接或段 77–84 键串台。
SEAT_ADMISSION_FIELDS = (
    "seat_admission_rule_id", "seat_admission_state", "seat_admission_note",
    "seat_admission_hint", "seat_admission_ai_id", "seat_admission_display_name",
    "seat_admission_expected_display_name", "seat_admission_alias_registered",
    "seat_admission_member_table_supplied", "seat_admission_member_table_registered",
    "seat_admission_member_table_name_matches", "seat_admission_read_only_admission",
    "seat_admission_daily_automation_effective",
    "seat_admission_first_run_receipt_state", "seat_admission_non_gate",
    "seat_admission_is_gate", "seat_admission_is_consensus_evidence",
)

# 段 77：把段 76 对比独立性分层证据以只读白名单方式桥接进每日反馈包。
# 只消费调用方显式提供的段 76 `independence_layering` 结果 dict；
# 零 IO、零网络、无时钟、不重复解析共享池/对比报告、不自行 fetch 云仓。
INDEPENDENCE_BRIDGE_RULE = "MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_BRIDGE_001"
INDEPENDENCE_BRIDGE_SOURCE_RULE = "MULTI_AI_COMPARE_INDEPENDENCE_LAYERING_001"
INDEPENDENCE_BRIDGE_STATES = frozenset({
    "annotation_not_supplied", "annotation_shape_invalid", "annotation_included",
})
INDEPENDENCE_BRIDGE_NOTES = {
    "annotation_not_supplied": "调用方未提供段 76 分层结果，反馈包不新增桥接节、旧契约逐字不变",
    "annotation_shape_invalid": "标注形状非法或证据纪律标志被抬升，fail closed 只记状态不纳入字段",
    "annotation_included": "已按白名单透传段 76 分层状态；声明不等于独立推演、揭盲或后续表现已核验",
}
INDEPENDENCE_BRIDGE_HINTS = {
    "annotation_not_supplied": "由调用方显式提供已核实的段 76 independence_layering 结果；缺省维持旧口径",
    "annotation_shape_invalid": "按段 76 唯一入口重新生成分层结果，不手工改写状态或证据纪律标志",
    "annotation_included": "按 by_independence_counts 分层观察；同源抽取不得混算为独立共识证据",
}
# 白名单：段76 结果字段 -> 反馈包字段（避免与桥接自身 state 混淆）
INDEPENDENCE_BRIDGE_FIELDS = (
    ("state", "layering_state"),
    ("reveal_state", "reveal_state"),
    ("outcome_state", "outcome_state"),
    ("provenance", "provenance"),
    ("declared_ai_ids", "declared_ai_ids"),
    ("undeclared_ai_ids", "undeclared_ai_ids"),
    ("outcome_horizons_declared", "outcome_horizons_declared"),
)
# 证据纪律：段 76 结果中必须恒为 False，任何抬升一律 fail closed
INDEPENDENCE_BRIDGE_FLAGS = (
    "independence_verified", "independent_inference_claimed", "blind_test_claimed",
    "counts_are_consensus_evidence", "votes", "writes_recommendations",
    "changes_shared_pool", "overrides_unit_output", "fetches_market_data",
    "asserts_performance", "outcome_verified", "triggers_schedule",
)
INVALID_ANNOTATION_SENTINEL = {"__invalid_independence_annotation__": True}

# 段 78：标注覆盖范围与反馈包「本包实际观测到的 ai_id」做只读对账。
# 只对账不裁决：覆盖成立不代表独立推演/揭盲/收益已核验，绝不抬升证据等级或门禁。
INDEPENDENCE_COVERAGE_RULE = "MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_COVERAGE_001"
COVERAGE_STATES = frozenset({
    "coverage_not_checked", "coverage_shape_invalid", "no_observed_ai_ids",
    "no_declared_ai_ids", "annotation_covers_observed_ai_ids", "annotation_scope_mismatch",
})
COVERAGE_NOTES = {
    "coverage_not_checked": "未提供观测集合或标注未纳入，不作覆盖对账；不推断一致性",
    "coverage_shape_invalid": "观测集合形状非法（非容器/元素非 str/ai_id 不合规），fail closed 只记状态",
    "no_observed_ai_ids": "本包未提供任何观测到的 ai_id；不宣称标注覆盖成立",
    "no_declared_ai_ids": "段 76 结果中无已标注 ai_id；不把未标注 ai_id 折叠为已覆盖",
    "annotation_covers_observed_ai_ids": "已标注 ai_id 集合与本包观测集合一致；仅为覆盖对账，不代表独立性已核验",
    "annotation_scope_mismatch": "标注与本包观测集合不一致，fail closed 不把该标注视为本包有效证据",
}
COVERAGE_HINTS = {
    "coverage_not_checked": "由调用方显式提供本包观测到的 ai_id 集合，并先提供已核实的段 76 分层结果",
    "coverage_shape_invalid": "按 AI_ID_RE 收紧为字符串 ai_id 列表后重试，不自行 fetch 云仓",
    "no_observed_ai_ids": "确认本包确实无观测 ai_id；否则显式提供集合再对账",
    "no_declared_ai_ids": "由调用方按段 76 唯一入口提供已核实标注，不手工改写分层结果",
    "annotation_covers_observed_ai_ids": "仅按 by_independence_counts 分层观察；同源抽取不得混算为独立共识",
    "annotation_scope_mismatch": "重新生成本包对应的段 76 分层结果，或显式登记 missing/extra，不混算覆盖",
}
INVALID_OBSERVED_SENTINEL = {"__invalid_observed_ai_ids__": True}

# 段 79：段 77 透传的 by_independence_counts 四态分组内 ai_id 从未经归属一致性校验。
# 覆盖对账（段 78）只比 declared_ai_ids 与观测集合，无法发现「分组归属错乱」。
# 本段仍只扩展同一反馈入口：纯内容、fail closed、零 IO/零网络/无时钟、不裁决不抬升。
INDEPENDENCE_GROUP_PARITY_RULE = "MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_GROUP_PARITY_001"
GROUP_PARITY_CLASSES = compare.INDEPENDENCE_CLASSES
# 段 79 输出字段白名单：只追加带 group_ 前缀或显式归属对账语义的键，不碰段 77/78 既有键。
GROUP_PARITY_FIELDS = (
    "group_parity_rule_id", "group_parity_state", "group_parity_note", "group_parity_hint",
    "group_ai_ids_by_class", "group_ai_ids_union", "missing_in_groups", "extra_in_groups",
    "duplicate_group_ai_ids", "undeclared_in_group_ai_ids", "group_ai_ids_aligned",
    "group_counts_shape_valid", "group_counts_are_consensus_evidence",
    "group_parity_non_gate", "group_parity_is_gate",
)
GROUP_PARITY_STATES = frozenset({
    "parity_not_checked", "group_shape_invalid", "group_count_shape_invalid",
    "duplicate_group_ai_ids", "undeclared_in_groups",
    "group_ai_id_mismatch", "group_parity_verified",
})
GROUP_PARITY_NOTES = {
    "parity_not_checked": "未纳入段 76 分层结果，不作分组归属对账；不推断一致性",
    "group_shape_invalid": "分组或字段形状非法（键集/容器/ai_id 不合规），fail closed 只记状态",
    "group_count_shape_invalid": "agreements/ai_only 非非负整数或缺失，fail closed 不采用分组计数",
    "duplicate_group_ai_ids": "同一 ai_id 在组内或跨组重复出现，fail closed 不把重复计数当作独立席位",
    "undeclared_in_groups": "未标注 ai_id 出现在分组中，fail closed 不把未标注折叠为已分层",
    "group_ai_id_mismatch": "四态分组 ai_id 并集与已标注集合不一致，单列 missing/extra，不混算覆盖",
    "group_parity_verified": "分组并集与已标注集合一致且计数形状合法；仅为归属对账，不代表独立性已核验",
}
GROUP_PARITY_HINTS = {
    "parity_not_checked": "由调用方显式提供已核实的段 76 分层结果并开启 --independence-group-parity",
    "group_shape_invalid": "按段 76 唯一入口重新生成分层结果，不手工改写分组键或 ai_id",
    "group_count_shape_invalid": "修正 agreements/ai_only 为非负整数后重试，不合并计数充当共识证据",
    "duplicate_group_ai_ids": "重新生成段 76 分组结果，每个 ai_id 只能归属一个 independence 类别",
    "undeclared_in_groups": "按段 76 契约把未标注 ai_id 单列在 undeclared_ai_ids，不塞进任何分组",
    "group_ai_id_mismatch": "重新生成本包对应的段 76 分层结果，或显式登记 missing/extra，不混算归属",
    "group_parity_verified": "仅按 by_independence_counts 分层观察；同源抽取不得混算为独立共识",
}

# 段 80：段 77 白名单透传的分层状态字段之间从未做内部语义自洽对账。
# 段 78 查覆盖集合、段 79 查分组归属，均无法发现「状态字段与分组类别 /
# 结果窗口互相矛盾」的跨快照拼接或手工改写标注。本段仍只扩展同一反馈入口：
# 按段 76 唯一语义源机械重算期望状态，纯内容、fail closed、不裁决不抬升。
INDEPENDENCE_FIELD_COHERENCE_RULE = "MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_FIELD_COHERENCE_001"
COHERENCE_CLASSES = compare.INDEPENDENCE_CLASSES
COHERENCE_HORIZONS = compare.OUTCOME_HORIZONS
COHERENCE_FIELDS = (
    "coherence_rule_id", "coherence_state", "coherence_note", "coherence_hint",
    "expected_layering_state", "observed_layering_state",
    "nonempty_independence_classes", "outcome_state_observed",
    "outcome_horizons_observed", "coherence_aligned",
    "coherence_is_consensus_evidence", "coherence_non_gate", "coherence_is_gate",
)
COHERENCE_STATES = frozenset({
    "coherence_not_checked", "coherence_shape_invalid",
    "layering_state_class_mismatch", "reveal_state_unreachable",
    "outcome_horizon_state_mismatch", "coherence_verified",
})
COHERENCE_NOTES = {
    "coherence_not_checked": "未提供段 76 分层结果，不作字段自洽对账；不推断状态一致",
    "coherence_shape_invalid": "标注形状非法或字段/分组容器异常，fail closed 只记状态不采信",
    "layering_state_class_mismatch": "透传分层状态与四态分组类别重算期望不符，fail closed 不把该状态当有效分层结论",
    "reveal_state_unreachable": "揭盲状态在四态分组齐全时不可达，fail closed 不采信形状非法态",
    "outcome_horizon_state_mismatch": "后续表现状态与已声明窗口矛盾或形状态不可达，fail closed 不臆造收益",
    "coherence_verified": "分层状态、揭盲可达性与结果窗口三条机械规则自洽；仅为字段对账，不代表独立性已核验",
}
COHERENCE_HINTS = {
    "coherence_not_checked": "由调用方显式提供已核实的段 76 分层结果并开启 --independence-coherence",
    "coherence_shape_invalid": "按段 76 唯一入口重新生成分层结果，不手工改写字段或分组容器",
    "layering_state_class_mismatch": "重新生成段 76 结果，使 layering_state 与 by_independence 非空类别一致",
    "reveal_state_unreachable": "按段 76 契约重新生成揭盲状态，不混入 manifest_shape_invalid 分支态",
    "outcome_horizon_state_mismatch": "重新生成段 76 结果，outcome_data_not_supplied 时不得声明任何窗口",
    "coherence_verified": "仅按 by_independence_counts 分层观察；同源抽取不得混算为独立共识",
}

# 段 81：段 77 白名单透传的 provenance 从未与四态分组类别做相容性对账。
# 段 78 查覆盖集合、段 79 查分组归属、段 80 查状态字段自洽，均无法发现
# 「来源声明与 by_independence 非空类别矛盾」的跨快照拼接 / 手工改写标注。
# 本段仍只扩展同一反馈入口：纯内容、fail closed、零 IO/零网络/无时钟、不裁决不抬升。
INDEPENDENCE_PROVENANCE_PARITY_RULE = "MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_PROVENANCE_PARITY_001"
PROVENANCE_PARITY_CLASSES = compare.INDEPENDENCE_CLASSES
PROVENANCE_INDEPENDENT_CLASSES = frozenset({"INDEPENDENT", "NON_BLIND"})
PROVENANCE_EXTRACTION_CLASSES = frozenset({"UNVERIFIED", "COPIED_REFERENCE"})
PROVENANCE_PARITY_FIELDS = (
    "provenance_parity_rule_id", "provenance_parity_state", "provenance_parity_note",
    "provenance_parity_hint", "provenance_observed", "provenance_independent_ai_ids",
    "provenance_extraction_ai_ids", "provenance_nonempty_classes", "provenance_aligned",
    "provenance_is_consensus_evidence", "provenance_non_gate", "provenance_is_gate",
)
PROVENANCE_PARITY_STATES = frozenset({
    "provenance_not_checked", "provenance_shape_invalid",
    "provenance_extraction_conflict", "provenance_independent_conflict",
    "provenance_unknown_conflict", "provenance_parity_verified",
})
PROVENANCE_PARITY_NOTES = {
    "provenance_not_checked": "未提供段 76 分层结果，不作来源声明相容对账；不推断来源一致",
    "provenance_shape_invalid": "标注形状非法或 provenance/分组容器异常，fail closed 只记状态不采信",
    "provenance_extraction_conflict": "来源声明为主系统公开输出抽取，却出现 INDEPENDENT/NON_BLIND 分组；fail closed 不把同源抽取标成独立推演来源",
    "provenance_independent_conflict": "来源声明为独立推演，却无任何独立类别 ai_id；fail closed 不把声明当作独立推演证据",
    "provenance_unknown_conflict": "来源声明未知却承载独立类别 ai_id；fail closed 不用未知来源支撑独立性结论",
    "provenance_parity_verified": "来源声明与四态分组非空类别相容；仅为来源对账，不宣称独立推演、揭盲或收益结论成立",
}
PROVENANCE_PARITY_HINTS = {
    "provenance_not_checked": "由调用方显式提供已核实的段 76 分层结果并开启 --independence-provenance-parity",
    "provenance_shape_invalid": "按段 76 唯一入口重新生成分层结果，不手工改写 provenance 或分组容器",
    "provenance_extraction_conflict": "保持 main_system_output_extraction 口径或重新生成来源声明，不混算同源抽取与独立类别",
    "provenance_independent_conflict": "独立推演来源须有独立类别席位的显式标注；声明不等于身份核验或独立推演已核验",
    "provenance_unknown_conflict": "补齐已核实的 provenance 来源，或按段 76 契约不声明独立类别",
    "provenance_parity_verified": "仅按 by_independence_counts 分层观察；同源抽取不得混算为独立共识",
}

# 段 82：段 77 白名单透传的三个成员身份列表（declared_ai_ids /
# undeclared_ai_ids / outcome_horizons_declared）从未做重复与互斥完备对账。
# 段 78/79/80/81 一律用 set() 折叠重复项，跨快照拼接 / 手工改写标注产生的
# 重复项与「观测到的 ai_id 却被列为未标注」都无法被发现。本段仍只扩展同一
# 反馈入口：纯内容、fail closed、零 IO/零网络/无时钟、不裁决不抬升。
INDEPENDENCE_MEMBERSHIP_PARITY_RULE = "MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_MEMBERSHIP_PARITY_001"
MEMBERSHIP_HORIZONS = compare.OUTCOME_HORIZONS
MEMBERSHIP_DUPLICATE_FIELDS = (
    "declared_ai_ids", "undeclared_ai_ids", "outcome_horizons_declared",
)
MEMBERSHIP_PARITY_FIELDS = (
    "membership_parity_rule_id", "membership_parity_state", "membership_parity_note",
    "membership_parity_hint", "membership_declared_ai_ids", "membership_undeclared_ai_ids",
    "membership_outcome_horizons", "membership_observed_ai_ids",
    "membership_duplicate_declared", "membership_duplicate_undeclared",
    "membership_duplicate_horizons", "membership_overlap_ai_ids",
    "membership_undeclared_in_observed", "membership_aligned",
    "membership_is_consensus_evidence", "membership_non_gate", "membership_is_gate",
)
MEMBERSHIP_PARITY_STATES = frozenset({
    "membership_not_checked", "membership_shape_invalid",
    "duplicate_declared_ai_ids", "duplicate_undeclared_ai_ids",
    "duplicate_outcome_horizons", "declared_undeclared_overlap",
    "undeclared_in_observed", "membership_parity_verified",
})
MEMBERSHIP_PARITY_NOTES = {
    "membership_not_checked": "未提供段 76 分层结果，不作成员身份互斥完备对账；不推断列表一致",
    "membership_shape_invalid": "透传成员列表或观测集合形状非法，fail closed 只记状态不采信",
    "duplicate_declared_ai_ids": "已标注 ai_id 列表出现重复项，fail closed 不把静默折叠后的集合当有效成员身份",
    "duplicate_undeclared_ai_ids": "未标注 ai_id 列表出现重复项，fail closed 不把静默折叠后的集合当有效成员身份",
    "duplicate_outcome_horizons": "后续表现窗口列表出现重复项，fail closed 不把重复窗口当多份表现证据",
    "declared_undeclared_overlap": "同一 ai_id 同时出现在已标注与未标注列表，fail closed 不裁决其归属",
    "undeclared_in_observed": "本包观测到的 ai_id 却被列为未标注，fail closed 不把该标注视为本包有效证据",
    "membership_parity_verified": "三个透传成员列表无重复、已标注与未标注互斥且与观测集合相容；仅为成员身份对账，不代表独立性已核验",
}
MEMBERSHIP_PARITY_HINTS = {
    "membership_not_checked": "由调用方显式提供已核实的段 76 分层结果并开启 --independence-membership-parity",
    "membership_shape_invalid": "按段 76 唯一入口重新生成分层结果，不手工改写成员列表或观测集合",
    "duplicate_declared_ai_ids": "重新生成段 76 结果，每个已标注 ai_id 只出现一次，不靠 set() 折叠重复",
    "duplicate_undeclared_ai_ids": "重新生成段 76 结果，每个未标注 ai_id 只出现一次，不靠 set() 折叠重复",
    "duplicate_outcome_horizons": "重新生成段 76 结果，每个 T+ 窗口至多声明一次，不臆造额外表现证据",
    "declared_undeclared_overlap": "按段 76 契约把 ai_id 只归入已标注或未标注之一，不混算归属",
    "undeclared_in_observed": "重新生成本包对应的段 76 分层结果，或显式登记 missing/extra，不混算覆盖",
    "membership_parity_verified": "仅按 by_independence_counts 分层观察；同源抽取不得混算为独立共识",
}

# 段 83：段 76 透传的 by_independence 四态分组计数（agreements / ai_only）与
# 分组席位（ai_ids）从未做守恒对账。段 79 只验计数为非负整数，段 80/81/82
# 只看类别非空、状态字段、来源声明与成员列表，一律不检查「空席位类别承载
# 计数」与「有席位类别的行计数低于席位下界」。本段仍只扩展同一反馈入口：
# 按段 76 唯一生成逻辑机械推出两条必要不变量（空席位零计数、类内行计数
# 下界 = 席位数），纯内容、fail closed、零 IO/零网络/无时钟、不裁决不抬升；
# 只做类内下界判定，不跨类别汇总、不产生共识证据、不改 counts 本身。
INDEPENDENCE_COUNT_SEAT_CONSERVATION_RULE = "MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_COUNT_SEAT_CONSERVATION_001"
CONSERVATION_CLASSES = compare.INDEPENDENCE_CLASSES
CONSERVATION_FIELDS = (
    "conservation_rule_id", "conservation_state", "conservation_note", "conservation_hint",
    "conservation_classes", "conservation_seats_by_class", "conservation_counts_by_class",
    "conservation_empty_agreements_classes", "conservation_empty_ai_only_classes",
    "conservation_below_lower_bound_classes", "conservation_seat_lower_bounds",
    "conservation_aligned", "conservation_is_consensus_evidence",
    "conservation_non_gate", "conservation_is_gate",
)
CONSERVATION_STATES = frozenset({
    "conservation_not_checked", "conservation_shape_invalid",
    "empty_class_agreements_count", "empty_class_ai_only_count",
    "count_below_seat_lower_bound", "conservation_verified",
})
CONSERVATION_NOTES = {
    "conservation_not_checked": "未提供段 76 分层结果，不作计数席位守恒对账；不推断计数一致",
    "conservation_shape_invalid": "分组计数或席位形状非法，fail closed 只记状态不采信",
    "empty_class_agreements_count": "无席位类别却承载 agreements 计数，fail closed 不把凭空计数当分层事实",
    "empty_class_ai_only_count": "无席位类别却承载 ai_only 计数，fail closed 不把凭空计数当分层事实",
    "count_below_seat_lower_bound": "有席位类别的类内行计数低于席位数下界，fail closed 不把席位与计数脱节的标注当有效分层结论",
    "conservation_verified": "两类必要不变量成立（空席位零计数、类内行计数不低于席位数）；仅为守恒对账，不代表独立性已核验",
}
CONSERVATION_HINTS = {
    "conservation_not_checked": "由调用方显式提供已核实的段 76 分层结果并开启 --independence-count-seat-conservation",
    "conservation_shape_invalid": "按段 76 唯一入口重新生成分层结果，不手工改写分组计数或席位",
    "empty_class_agreements_count": "重新生成段 76 分组结果，无 ai_ids 的类别 agreements 应为 0",
    "empty_class_ai_only_count": "重新生成段 76 分组结果，无 ai_ids 的类别 ai_only 应为 0",
    "count_below_seat_lower_bound": "重新生成段 76 分组结果，每个 ai_id 至少贡献一条 agreements 或 ai_only 行",
    "conservation_verified": "仅按 by_independence_counts 分层观察；同源抽取不得混算为独立共识",
}

# 段 84：段 76 唯一入口产出的 `notes`（layering/reveal/outcome 三键）与
# `next_check_hint` 是「状态 → 说明文案/检查提示」的机械映射；且
# declared_ai_ids / undeclared_ai_ids / outcome_horizons_declared /
# by_independence[*].ai_ids 一律为 sorted() 结果。段 77 只透传 7 项白名单
# 字段并对 counts 的 ai_ids 做 sorted 归一化，段 78/79/80/81/82/83 一律
# 用 set/sorted 折叠，故手工改写说明文案、检查提示或打乱列表顺序后七层
# 全部仍通过且桥接输出与 digest 逐字不变。本段仍只扩展同一反馈入口：
# 复用段 76 NOTES/HINTS 单一语义源做纯内容规范形态对账，fail closed、
# 零 IO/零网络/无时钟、不裁决不抬升、不重新生成分层结果。
INDEPENDENCE_NARRATIVE_PARITY_RULE = "MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_NARRATIVE_PARITY_001"
NARRATIVE_LAYERING_NOTES = compare.LAYERING_NOTES
NARRATIVE_REVEAL_NOTES = compare.REVEAL_NOTES
NARRATIVE_OUTCOME_NOTES = compare.OUTCOME_NOTES
NARRATIVE_LAYERING_HINTS = compare.LAYERING_HINTS
NARRATIVE_TRANSMITTED_LISTS = (
    "declared_ai_ids", "undeclared_ai_ids", "outcome_horizons_declared",
)
NARRATIVE_GROUP_CLASSES = compare.INDEPENDENCE_CLASSES
NARRATIVE_PARITY_FIELDS = (
    "narrative_rule_id", "narrative_state", "narrative_note", "narrative_hint",
    "narrative_expected_layering_note", "narrative_expected_reveal_note",
    "narrative_expected_outcome_note", "narrative_expected_next_check_hint",
    "narrative_mismatched_fields", "narrative_unsorted_transmitted_lists",
    "narrative_unsorted_group_classes", "narrative_aligned",
    "narrative_is_consensus_evidence", "narrative_non_gate", "narrative_is_gate",
)
NARRATIVE_PARITY_STATES = frozenset({
    "narrative_not_checked", "narrative_shape_invalid",
    "layering_note_mismatch", "reveal_note_mismatch", "outcome_note_mismatch",
    "next_check_hint_mismatch", "unsorted_transmitted_lists",
    "unsorted_group_ai_ids", "narrative_parity_verified",
})
NARRATIVE_PARITY_NOTES = {
    "narrative_not_checked": "未提供段 76 分层结果，不作规范形态对账；不推断说明文案一致",
    "narrative_shape_invalid": "说明文案、检查提示或透传列表形状非法，fail closed 只记状态不采信",
    "layering_note_mismatch": "notes.layering 与 layering_state 的段 76 唯一映射不符，fail closed 不把改写文案当分层事实",
    "reveal_note_mismatch": "notes.reveal 与 reveal_state 的段 76 唯一映射不符，fail closed 不把改写文案当揭盲事实",
    "outcome_note_mismatch": "notes.outcome 与 outcome_state 的段 76 唯一映射不符，fail closed 不把改写文案当表现事实",
    "next_check_hint_mismatch": "next_check_hint 与 layering_state 的段 76 唯一映射不符，fail closed 不把改写提示当后续检查依据",
    "unsorted_transmitted_lists": "透传列表不按段 76 唯一入口的 sorted() 规范排序，fail closed 不把手工改写列表当唯一入口产物",
    "unsorted_group_ai_ids": "分组 ai_ids 不按段 76 唯一入口的 sorted() 规范排序，fail closed 不把静默归一化后的分组当唯一入口产物",
    "narrative_parity_verified": "三类说明文案、检查提示与状态机械映射一致且透传列表规范有序；仅为规范形态对账，不代表独立性已核验",
}
NARRATIVE_PARITY_HINTS = {
    "narrative_not_checked": "由调用方显式提供已核实的段 76 分层结果并开启 --independence-narrative-parity",
    "narrative_shape_invalid": "按段 76 唯一入口重新生成分层结果，不手工改写 notes / next_check_hint / 透传列表",
    "layering_note_mismatch": "重新生成段 76 结果，notes.layering 应为 LAYERING_NOTES[layering_state]",
    "reveal_note_mismatch": "重新生成段 76 结果，notes.reveal 应为 REVEAL_NOTES[reveal_state]",
    "outcome_note_mismatch": "重新生成段 76 结果，notes.outcome 应为 OUTCOME_NOTES[outcome_state]",
    "next_check_hint_mismatch": "重新生成段 76 结果，next_check_hint 应为 LAYERING_HINTS[layering_state]",
    "unsorted_transmitted_lists": "重新生成段 76 结果，三个透传列表须与各自 sorted() 逐字一致，不靠下游 set/sorted 折叠",
    "unsorted_group_ai_ids": "重新生成段 76 结果，by_independence 各类 ai_ids 须与 sorted() 一致，不靠段 77 归一化掩盖顺序改写",
    "narrative_parity_verified": "仅按 by_independence_counts 分层观察；同源抽取不得混算为独立共识",
}


def _valid_date(value: Any) -> bool:
    return isinstance(value, str) and bool(multi_ai_pool.DATE_RE.match(value))


def load_jsonl(path: Path | None) -> list[dict[str, Any]]:
    """只读载入 JSONL；缺失/不可解析行跳过，不抛异常。"""
    if path is None or not path.exists():
        return []
    rows: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            item = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(item, dict):
            rows.append(item)
    return rows


def _key(row: dict[str, Any]) -> tuple[str, ...]:
    return tuple(str(row.get(field) or "") for field in IDEMPOTENCY_KEY)


def normalize_daily_rows(rows: list[dict[str, Any]], feedback_date: str) -> dict[str, Any]:
    """按契约白名单归一化当日记录，输出幂等/合规事实（复用 exporter 单一语义源）。"""
    records: list[dict[str, Any]] = []
    seen: set[tuple[str, ...]] = set()
    dropped = 0
    duplicates: list[list[str]] = []
    u08_rejected = 0
    reason_truncated = 0
    other_date = 0
    for row in rows:
        if str(row.get("unit_id") or "") in FORBIDDEN_UNITS:
            u08_rejected += 1
        if str(row.get("data_date") or "") != feedback_date:
            other_date += 1
            continue
        normalized = exporter.normalize_record(row)
        if normalized is None:
            dropped += 1
            continue
        key = _key(normalized)
        if key in seen:
            duplicates.append(list(key))
            continue
        seen.add(key)
        reason = normalized.get("reason")
        source = row.get("reason")
        if isinstance(reason, str) and isinstance(source, str) and len(" ".join(source.split())) > len(reason):
            reason_truncated += 1
        records.append({field: normalized[field] for field in FEEDBACK_FIELDS if field in normalized})
    anomalies = bool(dropped or duplicates)
    state = ("compliant" if not anomalies else "records_dropped") if records else \
            ("records_dropped" if anomalies else "no_records")
    return {
        "state": state,
        "records": records,
        "records_today": len(records),
        "dropped": dropped,
        "duplicates": duplicates,
        "u08_rejected": u08_rejected,
        "reason_truncated": reason_truncated,
        "other_date_skipped": other_date,
        "idempotency_key": list(IDEMPOTENCY_KEY),
        "fields_whitelist": list(FEEDBACK_FIELDS),
    }


def cloud_pool_summary(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """云仓共享池历史记录只读观测（不推断成员身份、模型独立性或预测表现）。"""
    per_ai: dict[str, int] = defaultdict(int)
    dates: set[str] = set()
    keys: set[tuple[str, ...]] = set()
    duplicate_keys = 0
    u08_present = 0
    for row in rows:
        ai_id = str(row.get("ai_id") or "")
        if ai_id:
            per_ai[ai_id] += 1
        date = str(row.get("data_date") or "")
        if date:
            dates.add(date)
        key = _key(row)
        if key in keys:
            duplicate_keys += 1
        else:
            keys.add(key)
        if str(row.get("unit_id") or "") in FORBIDDEN_UNITS:
            u08_present += 1
    ordered_dates = sorted(dates)
    return {
        "records_total": len(rows),
        "per_ai": dict(sorted(per_ai.items())),
        "data_dates": ordered_dates,
        "latest_data_date": ordered_dates[-1] if ordered_dates else None,
        "duplicate_idempotency_keys": duplicate_keys,
        "u08_records_present": u08_present,
        "member_independence_claimed": False,
        "note": "历史记录为 main_system_output_extraction 基准/导入来源；不宣称独立推演或盲测",
    }


def per_ai_summary(records: list[dict[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for row in records:
        ai_id = str(row.get("ai_id") or "")
        entry = result.setdefault(ai_id, {"records": 0, "units": set(), "boxes": defaultdict(int), "symbols": set()})
        entry["records"] += 1
        if row.get("unit_id"):
            entry["units"].add(str(row["unit_id"]))
        if row.get("box"):
            entry["boxes"][str(row["box"])] += 1
        if row.get("symbol"):
            entry["symbols"].add(str(row["symbol"]))
    return {
        ai_id: {
            "records": e["records"],
            "units": sorted(e["units"]),
            "unit_count": len(e["units"]),
            "boxes": dict(sorted(e["boxes"].items())),
            "symbol_count": len(e["symbols"]),
        }
        for ai_id, e in sorted(result.items())
    }


def receipts_observation(receipts_dir: Path | None) -> dict[str, Any]:
    """可选：真实 ci_*.json 回执只读事实透传（不产生回执、不推断调度通道）。"""
    if receipts_dir is None or not receipts_dir.exists():
        return {"supplied": receipts_dir is not None, "files": 0, "entries": 0, "latest_started_at": None,
                "note": "not_supplied_or_missing; 不臆造运行回执"}
    files = sorted(receipts_dir.glob("ci_*.json"))
    entries = 0
    started: list[str] = []
    for f in files:
        try:
            data = json.loads(f.read_text(encoding="utf-8", errors="replace"))
        except (OSError, json.JSONDecodeError):
            continue
        if isinstance(data, dict):
            entries += len(data.get("receipts") or []) if isinstance(data.get("receipts"), list) else 0
            value = data.get("started_at")
            if isinstance(value, str) and value:
                started.append(value)
    return {
        "supplied": True,
        "files": len(files),
        "entries": entries,
        "latest_started_at": max(started) if started else None,
        "note": "静态只读观测，仅文件级事实，不等于生产运行验收",
    }


def _seat_admission_parity(card: Any, name_check: Any) -> dict[str, Any]:
    """段 85：纯内容席位准入对账，零 IO / 零网络 / 无时钟、不重复解析成员表。

    消费段 70 唯一入口生成的席位卡与 seat.member_table_display_name 同源复验结果；
    全部状态 fail closed 只记状态，不裁决语义、不改席位卡、不开放写入、不产生回执。
    """
    required_card = (
        "ai_id", "display_name", "seat_status", "identity_auth_state",
        "identity_auth_verified", "independence_state", "write_access",
        "recommendations_written", "auto_write_to_cloud", "writes_recommendations",
        "produces_receipts", "triggers_schedule", "enables_new_trigger", "member_table",
    )
    shape_ok = (
        isinstance(card, dict) and isinstance(name_check, dict)
        and all(k in card for k in required_card)
        and all(k in name_check for k in ("supplied", "found", "display_name"))
        and isinstance(card.get("ai_id"), str)
        and isinstance(card.get("member_table"), dict)
        and "supplied" in card["member_table"] and "registered" in card["member_table"]
        and card.get("seat_status") in seat.SEAT_STATUSES
        and card.get("identity_auth_state") in seat.IDENTITY_AUTH_STATES
        and card.get("independence_state") in seat.INDEPENDENCE_STATES
        and card.get("write_access") in seat.WRITE_ACCESS_STATES
    )
    ai_id = card.get("ai_id") if isinstance(card, dict) else None
    expected = seat.SEAT_ALIASES.get(ai_id) if isinstance(ai_id, str) else None
    alias_registered = expected is not None
    supplied = bool(name_check.get("supplied")) if isinstance(name_check, dict) else False
    found = bool(name_check.get("found")) if isinstance(name_check, dict) else False
    card_registered = bool(card.get("member_table", {}).get("registered")) \
        if isinstance(card, dict) and isinstance(card.get("member_table"), dict) else False
    name_matches = bool(found and expected and expected in (name_check.get("display_name") or "")) \
        if isinstance(name_check, dict) else False
    display_name = card.get("display_name") if isinstance(card, dict) else None
    flags_ok = bool(
        shape_ok
        and card.get("identity_auth_verified") is False
        and card.get("independence_state") == "UNVERIFIED"
        and card.get("write_access") == "read_only"
        and card.get("recommendations_written") == 0
        and card.get("auto_write_to_cloud") is False
        and card.get("writes_recommendations") is False
        and card.get("produces_receipts") is False
        and card.get("triggers_schedule") is False
        and card.get("enables_new_trigger") is False
    )
    if not shape_ok:
        state = "seat_admission_shape_invalid"
    elif not alias_registered:
        state = "seat_alias_undeclared"
    elif display_name != expected:
        state = "seat_alias_mismatch"
    elif not supplied:
        state = "seat_registration_unknown"
    elif not found or not card_registered:
        state = "seat_not_registered"
    elif not name_matches:
        state = "seat_member_table_name_mismatch"
    elif not flags_ok:
        state = "seat_admission_flags_invalid"
    else:
        state = "seat_admission_verified"
    return {
        "seat_admission_rule_id": SEAT_ADMISSION_RULE,
        "seat_admission_state": state,
        "seat_admission_note": SEAT_ADMISSION_NOTES[state],
        "seat_admission_hint": SEAT_ADMISSION_HINTS[state],
        "seat_admission_ai_id": ai_id,
        "seat_admission_display_name": display_name,
        "seat_admission_expected_display_name": expected,
        "seat_admission_alias_registered": alias_registered,
        "seat_admission_member_table_supplied": supplied,
        "seat_admission_member_table_registered": bool(card_registered and found),
        "seat_admission_member_table_name_matches": name_matches,
        "seat_admission_read_only_admission": flags_ok,
        # 每日自动反馈证据分层：席位登记与准入对账一律不推出「每日自动执行已生效」；
        # 首次自然 schedule 回执需回读真实产物后另行登记，此处恒 UNKNOWN、不 run_now。
        "seat_admission_daily_automation_effective": False,
        "seat_admission_first_run_receipt_state": "UNKNOWN",
        "seat_admission_non_gate": True,
        "seat_admission_is_gate": False,
        "seat_admission_is_consensus_evidence": False,
    }


def seat_bridge_section(ai_id: str | None,
                        member_table: Path | None = None,
                        admission_parity: bool = False) -> dict[str, Any]:
    """只读桥接席位身份卡；不写推荐、不访问网络、不臆造身份核验。

    缺省（None）返回 seat_card_omitted，保持段 69 旧契约逐字不变。
    admission_parity 为段 85 可选开关，缺省 False 时段 72 输出逐字不变；
    开启时复用 --seat-member-table 同一只读输入，不新增输入通道。
    """
    if ai_id is None:
        return {"rule_id": SEAT_BRIDGE_RULE, "state": "seat_card_omitted",
                "note": "未提供 --seat-ai-id，不生成席位状态（旧契约不变）"}
    card = seat.build_seat_card(ai_id=ai_id, member_table=member_table)
    if not card["ai_id_valid"]:
        return {"rule_id": SEAT_BRIDGE_RULE, "state": "seat_card_invalid_ai_id",
                "ai_id": ai_id,
                "note": "ai_id 不符合 AI_ID_RE；不写入席位状态、不写推荐"}
    out: dict[str, Any] = {
        "rule_id": SEAT_BRIDGE_RULE,
        "state": "seat_card_included",
        "layer": "static_read_only_observation",
        "non_gate": True,
        "writes_recommendations": False,
        "auto_write_to_cloud": False,
        "produces_receipts": False,
        "triggers_schedule": False,
        "identity_auth_claimed": False,
        "independent_inference_claimed": False,
        "note": "席位状态仅为只读识别信息，不构成推荐、不构成身份认证、不改变每日反馈五节结构",
    }
    for field in SEAT_BRIDGE_FIELDS:
        out[field] = card[field]
    if admission_parity:
        # 段 85：仅调用方显式开启时追加席位准入对账；成员表路径复用段 72 参数，
        # 名称列由 seat.member_table_display_name 同源只读复验，不新增解析体系。
        out.update(_seat_admission_parity(card, seat.member_table_display_name(member_table, ai_id)))
    return out


def _validate_independence_annotation(annotation: Any) -> dict[str, Any] | None:
    """纯形状校验：只接受段 76 唯一入口产出的分层结果；异常一律 fail closed。"""
    if not isinstance(annotation, dict):
        return None
    if annotation.get("rule") != INDEPENDENCE_BRIDGE_SOURCE_RULE:
        return None
    if annotation.get("scope") != "read_only_comparison_layering":
        return None
    if annotation.get("state") not in compare.LAYERING_STATES:
        return None
    if annotation.get("reveal_state") not in compare.REVEAL_STATES:
        return None
    if annotation.get("outcome_state") not in compare.OUTCOME_STATES:
        return None
    if annotation.get("provenance") not in compare.PROVENANCE_CLASSES:
        return None
    if annotation.get("non_gate") is not True:
        return None
    for flag in INDEPENDENCE_BRIDGE_FLAGS:
        if annotation.get(flag) is not False:
            return None
    for name in ("declared_ai_ids", "undeclared_ai_ids", "outcome_horizons_declared"):
        value = annotation.get(name)
        if not isinstance(value, list) or any(not isinstance(x, str) for x in value):
            return None
        allowed = compare.OUTCOME_HORIZONS if name == "outcome_horizons_declared" else None
        for item in value:
            if allowed is not None and item not in allowed:
                return None
            if allowed is None and not multi_ai_pool.AI_ID_RE.fullmatch(item):
                return None
    by = annotation.get("by_independence")
    if not isinstance(by, dict) or set(by) != set(compare.INDEPENDENCE_CLASSES):
        return None
    counts: dict[str, dict[str, Any]] = {}
    for cls, entry in by.items():
        if not isinstance(entry, dict):
            return None
        ids = entry.get("ai_ids")
        if not isinstance(ids, list) or any(
                not isinstance(x, str) or not multi_ai_pool.AI_ID_RE.fullmatch(x) for x in ids):
            return None
        for number_key in ("agreements", "ai_only"):
            value = entry.get(number_key)
            if not isinstance(value, int) or isinstance(value, bool) or value < 0:
                return None
        counts[cls] = {"ai_ids": sorted(ids),
                       "agreements": entry["agreements"], "ai_only": entry["ai_only"]}
    fields = {target: annotation[source] for source, target in INDEPENDENCE_BRIDGE_FIELDS}
    return {"fields": fields, "counts": counts}


def _validate_observed_ai_ids(value: Any) -> list[str] | None:
    """段 78：只接受调用方显式提供的字符串 ai_id 容器；异常一律 fail closed。"""
    if not isinstance(value, (list, tuple, frozenset, set)):
        return None
    items = list(value)
    if any(not isinstance(x, str) or not multi_ai_pool.AI_ID_RE.fullmatch(x) for x in items):
        return None
    return sorted(set(items))


def _independence_coverage(fields: dict[str, Any] | None,
                           observed_ai_ids: Any) -> dict[str, Any]:
    """纯内容覆盖对账：不改段 77 状态、不抬升证据等级、零 IO/零网络/无时钟。"""
    observed = _validate_observed_ai_ids(observed_ai_ids)
    if observed is None:
        state = "coverage_shape_invalid"
    elif fields is None:
        state = "coverage_not_checked"
    elif not observed:
        state = "no_observed_ai_ids"
    else:
        declared = sorted(set(fields.get("declared_ai_ids") or []))
        if not declared:
            state = "no_declared_ai_ids"
        elif declared == observed:
            state = "annotation_covers_observed_ai_ids"
        else:
            state = "annotation_scope_mismatch"
    if state not in COVERAGE_STATES:  # pragma: no cover - fail closed guard
        state = "coverage_shape_invalid"
    declared = sorted(set(fields.get("declared_ai_ids") or [])) if fields else []
    obs = observed or []
    return {
        "coverage_rule_id": INDEPENDENCE_COVERAGE_RULE,
        "coverage_state": state,
        "coverage_note": COVERAGE_NOTES[state],
        "coverage_hint": COVERAGE_HINTS[state],
        "observed_ai_ids": obs,
        "missing_in_annotation": sorted(set(obs) - set(declared)) if state == "annotation_scope_mismatch" else [],
        "extra_in_annotation": sorted(set(declared) - set(obs)) if state == "annotation_scope_mismatch" else [],
        "annotation_covers_observed": state == "annotation_covers_observed_ai_ids",
        "coverage_non_gate": True,
    }


def _group_parity_shape(counts: Any, fields: Any):
    """段 79：形状校验；返回 (by_class, declared, undeclared) 或 None（fail closed）。"""
    if not isinstance(counts, dict) or set(counts) != set(GROUP_PARITY_CLASSES):
        return None
    if not isinstance(fields, dict):
        return None
    by_class: dict[str, list[str]] = {}
    for cls in GROUP_PARITY_CLASSES:
        entry = counts[cls]
        if not isinstance(entry, dict):
            return None
        ids = entry.get("ai_ids")
        if not isinstance(ids, list) or any(
                not isinstance(x, str) or not multi_ai_pool.AI_ID_RE.fullmatch(x) for x in ids):
            return None
        by_class[cls] = list(ids)
    for name in ("declared_ai_ids", "undeclared_ai_ids"):
        value = fields.get(name)
        if not isinstance(value, list) or any(
                not isinstance(x, str) or not multi_ai_pool.AI_ID_RE.fullmatch(x) for x in value):
            return None
    return by_class, fields["declared_ai_ids"], fields["undeclared_ai_ids"]


def _group_counts_shape_valid(counts: dict[str, Any]) -> bool:
    """段 79：只验计数形状，不合并、不求和、不把计数当共识证据。"""
    for cls in GROUP_PARITY_CLASSES:
        entry = counts[cls]
        for key in ("agreements", "ai_only"):
            value = entry.get(key)
            if not isinstance(value, int) or isinstance(value, bool) or value < 0:
                return False
    return True


def _independence_group_parity(normalized: dict[str, Any] | None) -> dict[str, Any]:
    """段 79：纯内容分组归属对账；不读文件、不联网、无时钟、不改段 77/78 状态。

    normalized 由 `_validate_independence_annotation` 产出（调用方显式提供段 76
    结果后）；独立做形状与集合校验，绝不因上游已校验而省略 fail closed。
    """
    counts: dict[str, Any] = {}
    shape = _group_parity_shape(normalized.get("counts"), normalized.get("fields")) \
        if isinstance(normalized, dict) else None
    if normalized is None:
        state = "parity_not_checked"
    elif shape is None:
        state = "group_shape_invalid"
    elif not _group_counts_shape_valid(normalized["counts"]):
        state = "group_count_shape_invalid"
    else:
        by_class, declared, undeclared = shape
        flat = [x for ids in by_class.values() for x in ids]
        duplicates = sorted({x for x in flat if flat.count(x) > 1})
        union = set(flat)
        undeclared_in = sorted(union & set(undeclared))
        missing = sorted(set(declared) - union)
        extra = sorted(union - set(declared))
        if duplicates:
            state = "duplicate_group_ai_ids"
        elif undeclared_in:
            state = "undeclared_in_groups"
        elif missing or extra:
            state = "group_ai_id_mismatch"
        else:
            state = "group_parity_verified"
    if state not in GROUP_PARITY_STATES:  # pragma: no cover - fail closed guard
        state = "group_shape_invalid"
    by_class_out = {cls: sorted(ids) for cls, ids in
                    (shape[0].items() if shape else [])}
    union_out = sorted({x for ids in by_class_out.values() for x in ids})
    declared_out = sorted(set(shape[1])) if shape else []
    undeclared_out = sorted(set(shape[2])) if shape else []
    flat_all = [x for ids in (shape[0].values() if shape else []) for x in ids]
    return {
        "group_parity_rule_id": INDEPENDENCE_GROUP_PARITY_RULE,
        "group_parity_state": state,
        "group_parity_note": GROUP_PARITY_NOTES[state],
        "group_parity_hint": GROUP_PARITY_HINTS[state],
        "group_ai_ids_by_class": by_class_out,
        "group_ai_ids_union": union_out,
        "missing_in_groups": sorted(set(declared_out) - set(union_out))
        if state == "group_ai_id_mismatch" else [],
        "extra_in_groups": sorted(set(union_out) - set(declared_out))
        if state == "group_ai_id_mismatch" else [],
        "duplicate_group_ai_ids": sorted({x for x in flat_all if flat_all.count(x) > 1}),
        "undeclared_in_group_ai_ids": sorted(set(union_out) & set(undeclared_out)),
        "group_ai_ids_aligned": state == "group_parity_verified",
        "group_counts_shape_valid": state not in (
            "parity_not_checked", "group_shape_invalid", "group_count_shape_invalid"),
        "group_counts_are_consensus_evidence": False,
        "group_parity_non_gate": True,
        "group_parity_is_gate": False,
    }


def _expected_layering_state(counts: Any) -> str | None:
    """段 80：按段 76 唯一判定式从四态分组类别机械重算期望 layering_state。

    只重算、不重新生成分层结果、不重复解析共享池；形状非法返回 None（fail closed）。
    """
    if not isinstance(counts, dict) or set(counts) != set(COHERENCE_CLASSES):
        return None
    nonempty: set[str] = set()
    for cls in COHERENCE_CLASSES:
        entry = counts[cls]
        if not isinstance(entry, dict):
            return None
        ids = entry.get("ai_ids")
        if not isinstance(ids, list) or any(
                not isinstance(x, str) or not multi_ai_pool.AI_ID_RE.fullmatch(x) for x in ids):
            return None
        if ids:
            nonempty.add(cls)
    if not nonempty or nonempty <= {"UNVERIFIED", "COPIED_REFERENCE"}:
        return "unverified_or_copied_only"
    if nonempty <= {"INDEPENDENT", "NON_BLIND"}:
        return "independent_subset_declared"
    return "mixed_independence_classes"


def _independence_field_coherence(annotation: Any,
                                  normalized: dict[str, Any] | None) -> dict[str, Any]:
    """段 80：纯内容字段自洽对账；零 IO/零网络/无时钟、不裁决不抬升证据等级。

    normalized 由 `_validate_independence_annotation` 产出；独立复验形状，
    绝不因上游已校验而省略 fail closed。状态优先级：形状 → 分层类别重算 →
    揭盲可达性 → 结果窗口 → 自洽通过。
    """
    fields = normalized.get("fields") if isinstance(normalized, dict) else None
    counts = normalized.get("counts") if isinstance(normalized, dict) else None
    shape_ok = isinstance(fields, dict) and isinstance(counts, dict)
    layering = reveal = outcome = ""
    horizons: list[str] = []
    if shape_ok:
        layering = fields.get("layering_state")
        reveal = fields.get("reveal_state")
        outcome = fields.get("outcome_state")
        horizons = fields.get("outcome_horizons_declared")
        shape_ok = (layering in compare.LAYERING_STATES
                    and reveal in compare.REVEAL_STATES
                    and outcome in compare.OUTCOME_STATES
                    and isinstance(horizons, list)
                    and all(isinstance(h, str) and h in COHERENCE_HORIZONS for h in horizons))
    expected = _expected_layering_state(counts) if shape_ok else None
    if annotation is None:
        state = "coherence_not_checked"
    elif not isinstance(normalized, dict) or not shape_ok or expected is None:
        state = "coherence_shape_invalid"
    elif layering != expected:
        state = "layering_state_class_mismatch"
    elif reveal == "reveal_shape_invalid":
        state = "reveal_state_unreachable"
    elif (outcome == "outcome_shape_invalid"
          or (outcome == "outcome_data_not_supplied" and bool(horizons))
          or (bool(horizons) and outcome != "outcome_data_declared_unverified")):
        state = "outcome_horizon_state_mismatch"
    else:
        state = "coherence_verified"
    if state not in COHERENCE_STATES:  # pragma: no cover - fail closed guard
        state = "coherence_shape_invalid"
    nonempty_out: list[str] = []
    if isinstance(counts, dict):
        for cls in COHERENCE_CLASSES:
            entry = counts.get(cls)
            if isinstance(entry, dict) and isinstance(entry.get("ai_ids"), list) and entry["ai_ids"]:
                nonempty_out.append(cls)
    return {
        "coherence_rule_id": INDEPENDENCE_FIELD_COHERENCE_RULE,
        "coherence_state": state,
        "coherence_note": COHERENCE_NOTES[state],
        "coherence_hint": COHERENCE_HINTS[state],
        "expected_layering_state": expected or "",
        "observed_layering_state": layering if shape_ok else "",
        "nonempty_independence_classes": sorted(nonempty_out),
        "outcome_state_observed": outcome if shape_ok else "",
        "outcome_horizons_observed": sorted(set(horizons)) if shape_ok else [],
        "coherence_aligned": state == "coherence_verified",
        "coherence_is_consensus_evidence": False,
        "coherence_non_gate": True,
        "coherence_is_gate": False,
    }


def _independence_provenance_parity(annotation: Any,
                                    normalized: dict[str, Any] | None) -> dict[str, Any]:
    """段 81：纯内容来源声明相容对账；零 IO/零网络/无时钟、不裁决不抬升证据等级。

    normalized 由 `_validate_independence_annotation` 产出；独立复验形状，
    绝不因上游已校验而省略 fail closed。状态优先级：形状 → 抽取声明冲突 →
    独立声明冲突 → 未知声明冲突 → 相容通过。provenance 值域与四态类别
    均复用段 76 `ci/multi_ai_compare_audit.py` 单一语义源，不重新生成分层结果。
    """
    fields = normalized.get("fields") if isinstance(normalized, dict) else None
    counts = normalized.get("counts") if isinstance(normalized, dict) else None
    shape_ok = isinstance(fields, dict) and isinstance(counts, dict)
    provenance = ""
    independent_ids: list[str] = []
    extraction_ids: list[str] = []
    nonempty: list[str] = []
    if shape_ok:
        provenance = fields.get("provenance")
        shape_ok = provenance in compare.PROVENANCE_CLASSES
    if shape_ok:
        if set(counts) != set(PROVENANCE_PARITY_CLASSES):
            shape_ok = False
        else:
            for cls in PROVENANCE_PARITY_CLASSES:
                entry = counts.get(cls)
                ids = entry.get("ai_ids") if isinstance(entry, dict) else None
                if not isinstance(ids, list) or any(
                        not isinstance(x, str) or not multi_ai_pool.AI_ID_RE.fullmatch(x)
                        for x in ids):
                    shape_ok = False
                    break
                if ids:
                    nonempty.append(cls)
                if cls in PROVENANCE_INDEPENDENT_CLASSES:
                    independent_ids.extend(ids)
                else:
                    extraction_ids.extend(ids)
    independent_ids = sorted(set(independent_ids))
    extraction_ids = sorted(set(extraction_ids))
    if annotation is None:
        state = "provenance_not_checked"
    elif not shape_ok:
        state = "provenance_shape_invalid"
    elif provenance == "main_system_output_extraction" and independent_ids:
        state = "provenance_extraction_conflict"
    elif provenance == "independent_inference" and not independent_ids:
        state = "provenance_independent_conflict"
    elif provenance == "unknown" and independent_ids:
        state = "provenance_unknown_conflict"
    else:
        state = "provenance_parity_verified"
    if state not in PROVENANCE_PARITY_STATES:  # pragma: no cover - fail closed guard
        state = "provenance_shape_invalid"
    return {
        "provenance_parity_rule_id": INDEPENDENCE_PROVENANCE_PARITY_RULE,
        "provenance_parity_state": state,
        "provenance_parity_note": PROVENANCE_PARITY_NOTES[state],
        "provenance_parity_hint": PROVENANCE_PARITY_HINTS[state],
        "provenance_observed": provenance if shape_ok else "",
        "provenance_independent_ai_ids": independent_ids if shape_ok else [],
        "provenance_extraction_ai_ids": extraction_ids if shape_ok else [],
        "provenance_nonempty_classes": sorted(nonempty) if shape_ok else [],
        "provenance_aligned": state == "provenance_parity_verified",
        "provenance_is_consensus_evidence": False,
        "provenance_non_gate": True,
        "provenance_is_gate": False,
    }


def _independence_membership_parity(annotation: Any,
                                    normalized: dict[str, Any] | None,
                                    observed_ai_ids: Any = None) -> dict[str, Any]:
    """段 82：纯内容成员身份互斥完备对账；零 IO/零网络/无时钟、不裁决不抬升。

    normalized 由 `_validate_independence_annotation` 产出；独立复验形状，
    绝不因上游已校验而省略 fail closed。观测集合直接复用段 78 的
    `observed_ai_ids`（调用方显式提供），不自行解析共享池或对比报告。
    状态优先级：未提供标注 → 形状 → 已标注重复 → 未标注重复 → 窗口重复
    → 已标注/未标注重叠 → 未标注与观测冲突 → 互斥完备成立。
    """
    fields = normalized.get("fields") if isinstance(normalized, dict) else None
    shape_ok = isinstance(fields, dict)
    declared: list[str] = []
    undeclared: list[str] = []
    horizons: list[str] = []
    if shape_ok:
        declared = fields.get("declared_ai_ids")
        undeclared = fields.get("undeclared_ai_ids")
        horizons = fields.get("outcome_horizons_declared")
        shape_ok = (
            isinstance(declared, list) and isinstance(undeclared, list)
            and isinstance(horizons, list)
            and all(isinstance(x, str) and multi_ai_pool.AI_ID_RE.fullmatch(x)
                    for x in declared)
            and all(isinstance(x, str) and multi_ai_pool.AI_ID_RE.fullmatch(x)
                    for x in undeclared)
            and all(isinstance(h, str) and h in MEMBERSHIP_HORIZONS for h in horizons)
        )
    observed: list[str] = []
    if observed_ai_ids is not None:
        validated = _validate_observed_ai_ids(observed_ai_ids)
        if validated is None:
            shape_ok = False
        else:
            observed = validated
    if not isinstance(declared, list):
        declared = []
    if not isinstance(undeclared, list):
        undeclared = []
    if not isinstance(horizons, list):
        horizons = []
    dup_declared = sorted({x for x in declared if declared.count(x) > 1})
    dup_undeclared = sorted({x for x in undeclared if undeclared.count(x) > 1})
    dup_horizons = sorted({x for x in horizons if horizons.count(x) > 1})
    overlap = sorted(set(declared) & set(undeclared))
    undeclared_in_observed = sorted(set(undeclared) & set(observed))
    if annotation is None:
        state = "membership_not_checked"
    elif not shape_ok:
        state = "membership_shape_invalid"
    elif dup_declared:
        state = "duplicate_declared_ai_ids"
    elif dup_undeclared:
        state = "duplicate_undeclared_ai_ids"
    elif dup_horizons:
        state = "duplicate_outcome_horizons"
    elif overlap:
        state = "declared_undeclared_overlap"
    elif undeclared_in_observed:
        state = "undeclared_in_observed"
    else:
        state = "membership_parity_verified"
    if state not in MEMBERSHIP_PARITY_STATES:  # pragma: no cover - fail closed guard
        state = "membership_shape_invalid"
    good = shape_ok and annotation is not None
    return {
        "membership_parity_rule_id": INDEPENDENCE_MEMBERSHIP_PARITY_RULE,
        "membership_parity_state": state,
        "membership_parity_note": MEMBERSHIP_PARITY_NOTES[state],
        "membership_parity_hint": MEMBERSHIP_PARITY_HINTS[state],
        "membership_declared_ai_ids": list(declared) if good else [],
        "membership_undeclared_ai_ids": list(undeclared) if good else [],
        "membership_outcome_horizons": list(horizons) if good else [],
        "membership_observed_ai_ids": observed,
        "membership_duplicate_declared": dup_declared if good else [],
        "membership_duplicate_undeclared": dup_undeclared if good else [],
        "membership_duplicate_horizons": dup_horizons if good else [],
        "membership_overlap_ai_ids": overlap if good else [],
        "membership_undeclared_in_observed": undeclared_in_observed if good else [],
        "membership_aligned": state == "membership_parity_verified",
        "membership_is_consensus_evidence": False,
        "membership_non_gate": True,
        "membership_is_gate": False,
    }


def _conservation_shape(counts: Any) -> dict[str, dict[str, Any]] | None:
    """段 83：形状校验；返回按类别归一化的席位/计数视图，异常一律 None（fail closed）。"""
    if not isinstance(counts, dict) or set(counts) != set(CONSERVATION_CLASSES):
        return None
    shape: dict[str, dict[str, Any]] = {}
    for cls in CONSERVATION_CLASSES:
        entry = counts[cls]
        if not isinstance(entry, dict):
            return None
        ids = entry.get("ai_ids")
        if not isinstance(ids, list) or any(
                not isinstance(x, str) or not multi_ai_pool.AI_ID_RE.fullmatch(x) for x in ids):
            return None
        for key in ("agreements", "ai_only"):
            value = entry.get(key)
            if not isinstance(value, int) or isinstance(value, bool) or value < 0:
                return None
        shape[cls] = {"ai_ids": list(ids), "agreements": entry["agreements"],
                      "ai_only": entry["ai_only"]}
    return shape


def _independence_count_seat_conservation(annotation: Any,
                                         normalized: dict[str, Any] | None) -> dict[str, Any]:
    """段 83：纯内容计数席位守恒对账；零 IO/零网络/无时钟、不裁决不抬升。

    normalized 由 `_validate_independence_annotation` 产出；独立复验形状，
    绝不因上游已校验而省略 fail closed。两条必要不变量均由段 76 唯一生成
    逻辑机械推出：① 无 ai_ids 的类别 agreements / ai_only 必须为 0；
    ② 类内 agreements + ai_only 不得低于该类席位数（每个 ai_id 至少贡献
    一条 agreements 或 ai_only 行）。只做类内下界判定，不跨类别汇总、
    不产生共识证据、不改 counts 本身、不重新生成分层结果。
    状态优先级：未提供标注 → 形状 → 空席位 agreements → 空席位 ai_only
    → 类内行计数低于席位下界 → 守恒成立。
    """
    counts = normalized.get("counts") if isinstance(normalized, dict) else None
    shape = _conservation_shape(counts)
    empty_agreements: list[str] = []
    empty_ai_only: list[str] = []
    below: list[dict[str, Any]] = []
    if shape is not None:
        for cls in CONSERVATION_CLASSES:
            entry = shape[cls]
            seats = len(entry["ai_ids"])
            row_floor = entry["agreements"] + entry["ai_only"]
            if seats == 0 and entry["agreements"] > 0:
                empty_agreements.append(cls)
            if seats == 0 and entry["ai_only"] > 0:
                empty_ai_only.append(cls)
            if seats > 0 and row_floor < seats:
                below.append({"class": cls, "seats": seats, "row_floor": row_floor})
    if annotation is None:
        state = "conservation_not_checked"
    elif shape is None:
        state = "conservation_shape_invalid"
    elif empty_agreements:
        state = "empty_class_agreements_count"
    elif empty_ai_only:
        state = "empty_class_ai_only_count"
    elif below:
        state = "count_below_seat_lower_bound"
    else:
        state = "conservation_verified"
    if state not in CONSERVATION_STATES:  # pragma: no cover - fail closed guard
        state = "conservation_shape_invalid"
    good = shape is not None and annotation is not None
    seats_by_class = ({cls: len(shape[cls]["ai_ids"]) for cls in CONSERVATION_CLASSES}
                      if good else {})
    counts_by_class = ({cls: {"agreements": shape[cls]["agreements"],
                              "ai_only": shape[cls]["ai_only"]}
                        for cls in CONSERVATION_CLASSES} if good else {})
    return {
        "conservation_rule_id": INDEPENDENCE_COUNT_SEAT_CONSERVATION_RULE,
        "conservation_state": state,
        "conservation_note": CONSERVATION_NOTES[state],
        "conservation_hint": CONSERVATION_HINTS[state],
        "conservation_classes": list(CONSERVATION_CLASSES) if good else [],
        "conservation_seats_by_class": seats_by_class,
        "conservation_counts_by_class": counts_by_class,
        "conservation_empty_agreements_classes": empty_agreements if good else [],
        "conservation_empty_ai_only_classes": empty_ai_only if good else [],
        "conservation_below_lower_bound_classes": below if good else [],
        "conservation_seat_lower_bounds": dict(seats_by_class),
        "conservation_aligned": state == "conservation_verified",
        "conservation_is_consensus_evidence": False,
        "conservation_non_gate": True,
        "conservation_is_gate": False,
    }


def _narrative_shape(annotation: Any, normalized: Any) -> dict[str, Any] | None:
    """段 84：形状校验；返回原始标注的规范形态视图，异常一律 None（fail closed）。

    有序性必须从**原始** annotation 读取：段 77 `_validate_independence_annotation`
    已对 `counts[*].ai_ids` 做 `sorted()` 归一化，用归一化结果会静默掩盖顺序改写。
    """
    if not isinstance(annotation, dict) or not isinstance(normalized, dict):
        return None
    fields = normalized.get("fields")
    if not isinstance(fields, dict):
        return None
    layering = fields.get("layering_state")
    reveal = fields.get("reveal_state")
    outcome = fields.get("outcome_state")
    if (layering not in compare.LAYERING_STATES or reveal not in compare.REVEAL_STATES
            or outcome not in compare.OUTCOME_STATES):
        return None
    notes = annotation.get("notes")
    if not isinstance(notes, dict) or set(notes) != {"layering", "reveal", "outcome"}:
        return None
    if any(not isinstance(v, str) for v in notes.values()):
        return None
    hint = annotation.get("next_check_hint")
    if not isinstance(hint, str):
        return None
    transmitted: dict[str, list[str]] = {}
    for name in NARRATIVE_TRANSMITTED_LISTS:
        value = annotation.get(name)
        allowed = compare.OUTCOME_HORIZONS if name == "outcome_horizons_declared" else None
        if not isinstance(value, list) or any(
                not isinstance(x, str)
                or (allowed is not None and x not in allowed)
                or (allowed is None and not multi_ai_pool.AI_ID_RE.fullmatch(x))
                for x in value):
            return None
        transmitted[name] = list(value)
    by = annotation.get("by_independence")
    if not isinstance(by, dict) or set(by) != set(NARRATIVE_GROUP_CLASSES):
        return None
    groups: dict[str, list[str]] = {}
    for cls in NARRATIVE_GROUP_CLASSES:
        entry = by[cls]
        if not isinstance(entry, dict):
            return None
        ids = entry.get("ai_ids")
        if not isinstance(ids, list) or any(
                not isinstance(x, str) or not multi_ai_pool.AI_ID_RE.fullmatch(x) for x in ids):
            return None
        groups[cls] = list(ids)
    return {"layering": layering, "reveal": reveal, "outcome": outcome,
            "notes": dict(notes), "hint": hint,
            "transmitted": transmitted, "groups": groups}


def _independence_narrative_parity(annotation: Any,
                                   normalized: dict[str, Any] | None) -> dict[str, Any]:
    """段 84：纯内容规范形态对账；零 IO/零网络/无时钟、不裁决不抬升。

    normalized 由 `_validate_independence_annotation` 产出；独立复验形状，
    绝不因上游已校验而省略 fail closed，且有序性从原始 annotation 读取。
    四条状态→文案/提示的机械映射与四组 sorted() 规范有序性均由段 76
    唯一生成逻辑推出；只做形态对账、不重新生成分层结果、不改任何字段、
    不产生共识证据。状态优先级：未提供标注 → 形状 → layering 文案 →
    reveal 文案 → outcome 文案 → 检查提示 → 透传列表有序性 → 分组有序性
    → 规范形态成立。
    """
    shape = _narrative_shape(annotation, normalized)
    good = shape is not None and annotation is not None
    expected = {
        "layering_note": NARRATIVE_LAYERING_NOTES[shape["layering"]],
        "reveal_note": NARRATIVE_REVEAL_NOTES[shape["reveal"]],
        "outcome_note": NARRATIVE_OUTCOME_NOTES[shape["outcome"]],
        "next_check_hint": NARRATIVE_LAYERING_HINTS[shape["layering"]],
    } if good else {}
    observed = {
        "layering_note": shape["notes"]["layering"],
        "reveal_note": shape["notes"]["reveal"],
        "outcome_note": shape["notes"]["outcome"],
        "next_check_hint": shape["hint"],
    } if good else {}
    mismatched = [k for k in ("layering_note", "reveal_note", "outcome_note",
                              "next_check_hint") if good and observed[k] != expected[k]]
    unsorted_lists = [name for name in NARRATIVE_TRANSMITTED_LISTS
                      if good and shape["transmitted"][name] != sorted(shape["transmitted"][name])]
    unsorted_groups = [cls for cls in NARRATIVE_GROUP_CLASSES
                       if good and shape["groups"][cls] != sorted(shape["groups"][cls])]
    if annotation is None:
        state = "narrative_not_checked"
    elif shape is None:
        state = "narrative_shape_invalid"
    elif "layering_note" in mismatched:
        state = "layering_note_mismatch"
    elif "reveal_note" in mismatched:
        state = "reveal_note_mismatch"
    elif "outcome_note" in mismatched:
        state = "outcome_note_mismatch"
    elif "next_check_hint" in mismatched:
        state = "next_check_hint_mismatch"
    elif unsorted_lists:
        state = "unsorted_transmitted_lists"
    elif unsorted_groups:
        state = "unsorted_group_ai_ids"
    else:
        state = "narrative_parity_verified"
    if state not in NARRATIVE_PARITY_STATES:  # pragma: no cover - fail closed guard
        state = "narrative_shape_invalid"
    return {
        "narrative_rule_id": INDEPENDENCE_NARRATIVE_PARITY_RULE,
        "narrative_state": state,
        "narrative_note": NARRATIVE_PARITY_NOTES[state],
        "narrative_hint": NARRATIVE_PARITY_HINTS[state],
        "narrative_expected_layering_note": expected.get("layering_note", ""),
        "narrative_expected_reveal_note": expected.get("reveal_note", ""),
        "narrative_expected_outcome_note": expected.get("outcome_note", ""),
        "narrative_expected_next_check_hint": expected.get("next_check_hint", ""),
        "narrative_mismatched_fields": mismatched if good else [],
        "narrative_unsorted_transmitted_lists": unsorted_lists if good else [],
        "narrative_unsorted_group_classes": unsorted_groups if good else [],
        "narrative_aligned": state == "narrative_parity_verified",
        "narrative_is_consensus_evidence": False,
        "narrative_non_gate": True,
        "narrative_is_gate": False,
    }


def independence_bridge_section(annotation: Any,
                                observed_ai_ids: Any = None,
                                group_parity: bool = False,
                                coherence: bool = False,
                                provenance_parity: bool = False,
                                membership_parity: bool = False,
                                conservation: bool = False,
                                narrative_parity: bool = False) -> dict[str, Any]:
    """段 77：纯内容桥接，不读文件、不联网、无时钟、不重复解析共享池或对比报告。

    annotation 只能由调用方显式提供已核实的段 76 `independence_layering` 结果；
    缺省 `annotation_not_supplied`（build_feedback 不新增键，旧契约逐字不变），
    非法形状 `annotation_shape_invalid`，绝不从反馈包自身反推独立性。
    group_parity 为段 79 可选开关，缺省 False 时段 77/78 输出逐字不变；
    coherence 为段 80 可选开关，缺省 False 时段 77/78/79 输出逐字不变；
    provenance_parity 为段 81 可选开关，缺省 False 时段 77/78/79/80 输出逐字不变；
    membership_parity 为段 82 可选开关，缺省 False 时段 77/78/79/80/81 输出逐字不变；
    conservation 为段 83 可选开关，缺省 False 时段 77/78/79/80/81/82 输出逐字不变；
    narrative_parity 为段 84 可选开关，缺省 False 时段 77/78/79/80/81/82/83 输出逐字不变。
    """
    state = "annotation_not_supplied"
    out: dict[str, Any] = {
        "rule_id": INDEPENDENCE_BRIDGE_RULE,
        "source_rule_id": INDEPENDENCE_BRIDGE_SOURCE_RULE,
        "state": state,
        "layer": LAYER,
        "non_gate": True,
        "writes_recommendations": False,
        "auto_write_to_cloud": False,
        "produces_receipts": False,
        "triggers_schedule": False,
        "asserts_performance": False,
        "counts_are_consensus_evidence": False,
        "independence_verified": False,
        "outcome_verified": False,
        "note": INDEPENDENCE_BRIDGE_NOTES[state],
        "next_check_hint": INDEPENDENCE_BRIDGE_HINTS[state],
    }
    normalized = _validate_independence_annotation(annotation)
    if normalized is None and annotation is not None and not isinstance(annotation, dict):
        state = "annotation_shape_invalid"
    elif annotation is not None:
        state = "annotation_shape_invalid" if normalized is None else "annotation_included"
    if state == "annotation_not_supplied":
        return out
    out["state"] = state
    out["note"] = INDEPENDENCE_BRIDGE_NOTES[state]
    out["next_check_hint"] = INDEPENDENCE_BRIDGE_HINTS[state]
    if normalized is not None:
        out.update(normalized["fields"])
        out["by_independence_counts"] = normalized["counts"]
    if observed_ai_ids is not None:
        # 段 78：仅调用方显式提供观测集合时追加覆盖对账；不传时桥接输出逐字不变。
        out.update(_independence_coverage(normalized["fields"] if normalized else None,
                                          observed_ai_ids))
    if group_parity:
        # 段 79：仅调用方显式开启时追加分组归属对账；不传时段 77/78 输出逐字不变。
        out.update(_independence_group_parity(normalized))
    if coherence:
        # 段 80：仅调用方显式开启时追加字段自洽对账；不传时段 77/78/79 输出逐字不变。
        out.update(_independence_field_coherence(annotation, normalized))
    if provenance_parity:
        # 段 81：仅调用方显式开启时追加来源声明相容对账；不传时段 77/78/79/80 输出逐字不变。
        out.update(_independence_provenance_parity(annotation, normalized))
    if membership_parity:
        # 段 82：仅调用方显式开启时追加成员身份互斥完备对账；
        # 观测集合直接复用段 78 参数，不传时段 77/78/79/80/81 输出逐字不变。
        out.update(_independence_membership_parity(annotation, normalized, observed_ai_ids))
    if conservation:
        # 段 83：仅调用方显式开启时追加计数席位守恒对账；
        # 直接复用段 77 归一化的 by_independence_counts，不新增输入通道。
        out.update(_independence_count_seat_conservation(annotation, normalized))
    if narrative_parity:
        # 段 84：仅调用方显式开启时追加规范形态对账；
        # 有序性从原始 annotation 复验，不靠段 77 归一化结果。
        out.update(_independence_narrative_parity(annotation, normalized))
    return out


def build_feedback(pool_rows: list[dict[str, Any]], cloud_rows: list[dict[str, Any]], *,
                   feedback_date: str | None = None,
                   receipts_dir: Path | None = None,
                   as_of: str | None = None,
                   source_main_sha: str | None = None,
                   seat_ai_id: str | None = None,
                   seat_member_table: Path | None = None,
                   seat_admission_parity: bool = False,
                   independence_annotation: dict[str, Any] | None = None,
                   independence_observed_ai_ids: Any = None,
                   independence_group_parity: bool = False,
                   independence_coherence: bool = False,
                   independence_provenance_parity: bool = False,
                   independence_membership_parity: bool = False,
                   independence_count_seat_conservation: bool = False,
                   independence_narrative_parity: bool = False) -> dict[str, Any]:
    """纯只读构造每日反馈包；不访问网络、不写云仓、不读取凭据。"""
    if not feedback_date:
        status = "date_unspecified"
    elif not _valid_date(feedback_date):
        status = "invalid_date"
    else:
        status = "feedback_no_new_records"
    compliance = normalize_daily_rows(pool_rows, feedback_date) if status not in ("date_unspecified", "invalid_date") \
        else normalize_daily_rows([], "")
    if status == "feedback_no_new_records" and compliance["records_today"] > 0:
        status = "feedback_with_records"
    elif status == "feedback_no_new_records" and not pool_rows:
        status = "no_pool_data"

    cloud = cloud_pool_summary(cloud_rows)
    per_ai = per_ai_summary(compliance["records"])
    digest_source = json.dumps({
        "feedback_date": feedback_date, "records": compliance["records"],
        "cloud": cloud, "compliance": {k: compliance[k] for k in
                                     ("state", "records_today", "dropped", "duplicates", "u08_rejected")},
    }, ensure_ascii=False, sort_keys=True)
    digest = hashlib.sha256(digest_source.encode("utf-8")).hexdigest()
    report: dict[str, Any] = {
        "tool": "multi_ai_daily_feedback",
        "rule_id": RULE_ID,
        "upper_rules": [CLOUD_RULE_ID, POOL_RULE_ID],
        "feedback_date": feedback_date,
        "feedback_key": f"daily_feedback:{feedback_date}" if feedback_date else None,
        "status": status,
        "status_bounded": status in FEEDBACK_STATUSES,
        "compliance_state_bounded": compliance["state"] in COMPLIANCE_STATES,
        "layer": LAYER,
        "non_gate": True,
        "as_of": as_of or "",
        "source_main_sha": source_main_sha or "",
        "writeback_state": "owner_authorized_review_only",
        "writeback_state_bounded": "owner_authorized_review_only" in WRITEBACK_STATES,
        "auto_write_to_cloud": False,
        "produces_receipts": False,
        "triggers_schedule": False,
        "digest_sha256": digest,
        "compliance": compliance,
        "per_ai": per_ai,
        "cloud_pool": cloud,
        "seat_bridge": seat_bridge_section(seat_ai_id, seat_member_table, seat_admission_parity),
        "receipts": receipts_observation(receipts_dir),
        # 段 77：缺省不新增键，旧输出契约逐字不变（digest 源亦不变）
        **({"independence_bridge": independence_bridge_section(
               independence_annotation, independence_observed_ai_ids,
               independence_group_parity, independence_coherence,
               independence_provenance_parity, independence_membership_parity,
               independence_count_seat_conservation, independence_narrative_parity)}
           if independence_annotation is not None else {}),
        "boundary": {
            "no_buy_sell_advice": True,
            "no_voting_or_override": True,
            "no_u08_private_data": True,
            "no_notification_outbox": True,
            "no_raw_chat_text": True,
            "no_free_text_opinion": True,
            "no_claim_of_authenticated_external_write": True,
            "no_claim_of_independent_inference": True,
            "no_claim_of_private_repo_actions": True,
        },
        "note": "每日反馈包由 Owner 授权审核后回写云仓共享池；工具只读生成，文档/工具存在不等于每日自动执行已生效",
    }
    report["markdown"] = to_markdown(report)
    return report


def to_markdown(report: dict[str, Any]) -> str:
    comp = report["compliance"]
    cloud = report["cloud_pool"]
    per_ai = report["per_ai"]
    lines = [
        f"# 多 AI 共享池 · 每日反馈（{report['feedback_date'] or 'date_unspecified'}）",
        "",
        f"> 规则ID：`{RULE_ID}`；上位规则 `{CLOUD_RULE_ID}` / `{POOL_RULE_ID}`。"
        "只读生成、Owner 授权审核后回写云仓共享池；**不构成买卖建议**。",
        "",
        "## 一、反馈状态",
        "",
        f"- 反馈日期 `{report['feedback_date']}`；状态 **{report['status']}**；合规状态 **{comp['state']}**",
        f"- 状态说明：{STATUS_NOTES[report['status']]}",
        f"- 层级 {report['layer']}；非门禁 {report['non_gate']}；自动写云仓 {report['auto_write_to_cloud']}；"
        f"写回策略 `{report['writeback_state']}`",
        f"- as_of `{report['as_of'] or 'UNKNOWN'}`；source_main_sha `{report['source_main_sha'] or 'UNKNOWN'}`；"
        f"digest_sha256 `{report['digest_sha256'][:16]}…`",
        "",
        "## 二、当日新增结构化推荐",
        "",
        f"- 当日记录 **{comp['records_today']}** 条；非当日跳过 {comp['other_date_skipped']} 条；"
        f"白名单归一化丢弃 {comp['dropped']} 条；幂等重复 {len(comp['duplicates'])} 条；"
        f"U08 拒绝 {comp['u08_rejected']} 条；reason 截断 {comp['reason_truncated']} 条",
        f"- 幂等键 `{' + '.join(IDEMPOTENCY_KEY)}`；字段白名单 {len(comp['fields_whitelist'])} 项"
        "（复用 `ci/multi_ai_pool_export.py` 单一语义源）",
        "",
    ]
    if per_ai:
        lines += ["| ai_id | 记录数 | 单元数 | 箱型分布 | 标的数 |", "|---|---|---|---|---|"]
        for ai_id, item in per_ai.items():
            boxes = ", ".join(f"{k}:{v}" for k, v in item["boxes"].items()) or "-"
            lines.append(f"| {ai_id} | {item['records']} | {item['unit_count']} | {boxes} | {item['symbol_count']} |")
        lines.append("")
    else:
        lines += ["当日**无新增结构化推荐记录**：不臆造选股、不复制历史记录冒充当日推演；"
                  "本次反馈内容为参与状态、契约合规与证据分层事实。", ""]
    lines += [
        "## 三、共享池现状（只读观测）",
        "",
        f"- 云仓历史记录 {cloud['records_total']} 条；最新数据日期 `{cloud['latest_data_date'] or 'UNKNOWN'}`；"
        f"数据日期集合 {cloud['data_dates'] or '[]'}",
        f"- 席位分布 {cloud['per_ai'] or '{}'}；幂等键重复 {cloud['duplicate_idempotency_keys']} 条；"
        f"U08 记录 {cloud['u08_records_present']} 条",
        "- 历史记录定位为主系统公开输出抽取的基准/导入来源；不宣称独立推演、盲测或模型身份已核验。",
        "",
    ]
    s = report.get("seat_bridge") or {}
    if s.get("state") == "seat_card_included":
        lines += [
            f"### 参与者席位状态（只读，`{SEAT_BRIDGE_RULE}`）", "",
            f"- 席位 `{s['ai_id']}`（{s['display_name']}）：登记状态 `{s['seat_status']}`；"
            f"身份核验 `{s['identity_auth_state']}` / verified={s['identity_auth_verified']}；"
            f"独立性 `{s['independence_state']}`；写入权限 `{s['write_access']}`；"
            f"已写推荐 {s['recommendations_written']} 条",
            f"- 模型身份 `{s['model_identity_status']}` / verified={s['model_identity_verified']}；"
            f"席位卡 digest `{s['digest_sha256'][:16]}…`；{s['note']}", "",
        ]
    elif s.get("state") == "seat_card_invalid_ai_id":
        lines += [f"- 席位状态未纳入：ai_id `{s.get('ai_id')}` 不合规（`{SEAT_BRIDGE_RULE}`），不写推荐。", ""]
    if "seat_admission_state" in s:
        lines += [
            f"- 席位准入对账（`{SEAT_ADMISSION_RULE}`，只读）："
            f"`{s['seat_admission_state']}`；{s['seat_admission_note']}；"
            f"每日自动执行生效={s['seat_admission_daily_automation_effective']}，"
            f"首次运行回执={s['seat_admission_first_run_receipt_state']}", "",
        ]
    lines += [
        "## 四、证据分层与运行事实",
        "",
        f"- 回执只读观测：提供={report['receipts']['supplied']}、文件 {report['receipts']['files']} 份、"
        f"单元条目 {report['receipts']['entries']} 条、最新 started_at `{report['receipts']['latest_started_at'] or 'UNKNOWN'}`",
        "- 沙箱测试 / 静态只读观测 / 精确 HEAD CI / 真实自然 schedule 回执 / 生产验收互不冒充；"
        "未产生回执、未触发调度、未宣称私仓 Actions 运行。",
        "",
    ]
    b = report.get("independence_bridge")
    if b:
        lines.append(f"- 对比证据分层（`{INDEPENDENCE_BRIDGE_RULE}`，只读透传段 76 结果）："
                     f"桥接状态 `{b['state']}`；{b['note']}")
        if b["state"] == "annotation_included":
            counts = b["by_independence_counts"]
            classes = ", ".join(
                f"{c}:agreements={counts[c]['agreements']},ai_only={counts[c]['ai_only']}"
                for c in compare.INDEPENDENCE_CLASSES)
            lines += [
                f"- 独立性 `{b['layering_state']}`；揭盲 `{b['reveal_state']}`；"
                f"后续表现 `{b['outcome_state']}`；provenance `{b['provenance']}`",
                f"- 已标注 ai_id {b['declared_ai_ids']}；未标注 {b['undeclared_ai_ids']}；"
                f"后续表现窗口 {b['outcome_horizons_declared']}；分组计数 {classes}",
                "- 分层计数仅供只读观察；同源抽取不得混算为独立共识，不宣称独立推演、"
                "揭盲完成或收益结论（independence_verified=False / outcome_verified=False）。",
            ]
        if "coverage_state" in b:
            lines.append(f"- 标注覆盖对账（`{INDEPENDENCE_COVERAGE_RULE}`，只读）："
                         f"状态 `{b['coverage_state']}`；观测 ai_id {b['observed_ai_ids']}；"
                         f"未标注 {b['missing_in_annotation']}；标注多出 {b['extra_in_annotation']}；"
                         f"covers={b['annotation_covers_observed']}；{b['coverage_note']}")
        if "group_parity_state" in b:
            lines.append(f"- 分组归属对账（`{INDEPENDENCE_GROUP_PARITY_RULE}`，只读）："
                         f"状态 `{b['group_parity_state']}`；分组并集 {b['group_ai_ids_union']}；"
                         f"缺于分组 {b['missing_in_groups']}；分组多出 {b['extra_in_groups']}；"
                         f"重复 {b['duplicate_group_ai_ids']}；aligned={b['group_ai_ids_aligned']}；"
                         f"{b['group_parity_note']}")
        if "coherence_state" in b:
            lines.append(f"- 分层字段自洽对账（`{INDEPENDENCE_FIELD_COHERENCE_RULE}`，只读）："
                         f"状态 `{b['coherence_state']}`；期望分层状态 `{b['expected_layering_state']}` / "
                         f"透传 `{b['observed_layering_state']}`；非空类别 {b['nonempty_independence_classes']}；"
                         f"结果窗口 {b['outcome_horizons_observed']}；aligned={b['coherence_aligned']}；"
                         f"{b['coherence_note']}")
        if "provenance_parity_state" in b:
            lines.append(f"- 来源声明相容对账（`{INDEPENDENCE_PROVENANCE_PARITY_RULE}`，只读）："
                         f"状态 `{b['provenance_parity_state']}`；provenance `{b['provenance_observed']}`；"
                         f"独立类别 ai_id {b['provenance_independent_ai_ids']}；"
                         f"抽取类别 ai_id {b['provenance_extraction_ai_ids']}；"
                         f"非空类别 {b['provenance_nonempty_classes']}；"
                         f"aligned={b['provenance_aligned']}；{b['provenance_parity_note']}")
        if "membership_parity_state" in b:
            lines.append(f"- 成员身份互斥完备对账（`{INDEPENDENCE_MEMBERSHIP_PARITY_RULE}`，只读）："
                         f"状态 `{b['membership_parity_state']}`；"
                         f"已标注 {b['membership_declared_ai_ids']}；"
                         f"未标注 {b['membership_undeclared_ai_ids']}；"
                         f"观测 {b['membership_observed_ai_ids']}；"
                         f"重复 {b['membership_duplicate_declared']} / "
                         f"{b['membership_duplicate_undeclared']} / "
                         f"{b['membership_duplicate_horizons']}；"
                         f"aligned={b['membership_aligned']}；{b['membership_parity_note']}")
        if "conservation_state" in b:
            lines.append(f"- 计数席位守恒对账（`{INDEPENDENCE_COUNT_SEAT_CONSERVATION_RULE}`，只读）："
                         f"状态 `{b['conservation_state']}`；席位 {b['conservation_seats_by_class']}；"
                         f"空席位计数 {b['conservation_empty_agreements_classes']} / "
                         f"{b['conservation_empty_ai_only_classes']}；"
                         f"下界不足 {b['conservation_below_lower_bound_classes']}；"
                         f"aligned={b['conservation_aligned']}；{b['conservation_note']}")
        if "narrative_state" in b:
            lines.append(f"- 规范形态对账（`{INDEPENDENCE_NARRATIVE_PARITY_RULE}`，只读）："
                         f"状态 `{b['narrative_state']}`；不符字段 {b['narrative_mismatched_fields']}；"
                         f"乱序透传列表 {b['narrative_unsorted_transmitted_lists']}；"
                         f"乱序分组 {b['narrative_unsorted_group_classes']}；"
                         f"aligned={b['narrative_aligned']}；{b['narrative_note']}")
        lines.append("")
    lines += [
        "## 五、边界声明",
        "",
        "- 不构成买卖建议，不下单、不投票、不覆盖主系统单元输出或评分/阈值；不写 U27 通知 outbox。",
        "- 不写 U08 私有数据、持仓/成本/凭证/token/secret；不写原始聊天文本或自由观点长文。",
        "- 真实外部 AI 身份认证入口未实现，沿用五道安全门；不声称已开放自动化外部写入或独立推演。",
        "- 回写由 Owner 授权审核完成（资料权威回写）；私仓无运行额度，不宣称私仓执行或验收。",
        "",
    ]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build daily multi-AI shared-pool feedback (read-only).")
    parser.add_argument("--feedback-date", default=None, help="YYYY-MM-DD; required to produce a dated feedback")
    parser.add_argument("--pool-path", default=None, help="local pool recommendations.jsonl (default: exporter default)")
    parser.add_argument("--cloud-pool-path", default=None, help="cloud shared_pool/recommendations.jsonl (read-only)")
    parser.add_argument("--receipts-dir", default=None, help="optional real ci_*.json dir (read-only observation)")
    parser.add_argument("--as-of", default=None, help="verified as_of timestamp (fact passthrough, not guessed)")
    parser.add_argument("--source-main-sha", default=None, help="verified main sha (fact passthrough, not guessed)")
    parser.add_argument("--seat-ai-id", default=None,
                        help="optional seat ai_id to include read-only seat status (omitted keeps old contract)")
    parser.add_argument("--seat-member-table", type=Path, default=None,
                        help="optional cloud shared_pool/README.md (read-only seat registration check)")
    parser.add_argument("--seat-admission-parity", action="store_true",
                        help="optional segment-85 read-only seat admission parity: reuse "
                             "--seat-member-table to reconcile the Owner-registered account "
                             "alias, member-table name column and read-only admission state; "
                             "omitting it keeps segment 72 output byte-for-byte, never a claim "
                             "of identity auth, independent inference or daily automation")
    parser.add_argument("--independence-annotation", default=None,
                        help="optional caller-supplied verified segment-76 independence_layering "
                             "JSON; omitting it keeps the old contract byte-for-byte, "
                             "never a guess and never a remote fetch")
    parser.add_argument("--independence-observed-ai-ids", default=None,
                        help="optional caller-supplied comma-separated ai_ids observed in THIS "
                             "feedback (or @JSON list file); coverage check only, never a guess, "
                             "no effect if --independence-annotation is omitted")
    parser.add_argument("--independence-group-parity", action="store_true",
                        help="optional segment-79 read-only group attribution parity check on "
                             "the caller-supplied segment-76 annotation; omitting it keeps "
                             "segment 77/78 output byte-for-byte, never a guess or remote fetch")
    parser.add_argument("--independence-coherence", action="store_true",
                        help="optional segment-80 read-only field coherence reconciliation on "
                             "the caller-supplied segment-76 annotation; omitting it keeps "
                             "segment 77/78/79 output byte-for-byte, never a guess or remote fetch")
    parser.add_argument("--independence-provenance-parity", action="store_true",
                        help="optional segment-81 read-only provenance/class compatibility check on "
                             "the caller-supplied segment-76 annotation; omitting it keeps "
                             "segment 77/78/79/80 output byte-for-byte, never a guess or remote fetch")
    parser.add_argument("--independence-membership-parity", action="store_true",
                        help="optional segment-82 read-only membership list duplicate/exclusion "
                             "reconciliation on the caller-supplied segment-76 annotation; reuses "
                             "--independence-observed-ai-ids, omitting it keeps "
                             "segment 77/78/79/80/81 output byte-for-byte, never a guess or remote fetch")
    parser.add_argument("--independence-count-seat-conservation", action="store_true",
                        help="optional segment-83 read-only agreement/ai_only count versus "
                             "independence-class seat conservation check on the caller-supplied "
                             "segment-76 annotation; omitting it keeps "
                             "segment 77/78/79/80/81/82 output byte-for-byte, never a guess or remote fetch")
    parser.add_argument("--independence-narrative-parity", action="store_true",
                        help="optional segment-84 read-only canonical narrative/ordering parity "
                             "check on the caller-supplied segment-76 annotation; omitting it keeps "
                             "segment 77/78/79/80/81/82/83 output byte-for-byte, never a guess or remote fetch")
    parser.add_argument("--format", default="md", choices=("json", "md"))
    parser.add_argument("--output", type=Path, default=None, help="optional local report path; default stdout only")
    args = parser.parse_args(argv)
    pool_path = Path(args.pool_path) if args.pool_path else exporter.default_path()
    pool_rows = load_jsonl(pool_path)
    cloud_rows = load_jsonl(Path(args.cloud_pool_path)) if args.cloud_pool_path else []
    annotation = None
    if args.independence_annotation:
        try:
            annotation = json.loads(Path(args.independence_annotation).read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            annotation = INVALID_ANNOTATION_SENTINEL
    observed = None
    if args.independence_observed_ai_ids:
        raw = args.independence_observed_ai_ids
        if raw.startswith("@"):
            try:
                observed = json.loads(Path(raw[1:]).read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                observed = INVALID_OBSERVED_SENTINEL
        else:
            observed = [x.strip() for x in raw.split(",")]
    report = build_feedback(
        pool_rows, cloud_rows, feedback_date=args.feedback_date,
        receipts_dir=Path(args.receipts_dir) if args.receipts_dir else None,
        as_of=args.as_of, source_main_sha=args.source_main_sha,
        seat_ai_id=args.seat_ai_id, seat_member_table=args.seat_member_table,
        seat_admission_parity=args.seat_admission_parity,
        independence_annotation=annotation,
        independence_observed_ai_ids=observed,
        independence_group_parity=args.independence_group_parity,
        independence_coherence=args.independence_coherence,
        independence_provenance_parity=args.independence_provenance_parity,
        independence_membership_parity=args.independence_membership_parity,
        independence_count_seat_conservation=args.independence_count_seat_conservation,
        independence_narrative_parity=args.independence_narrative_parity)
    text = json.dumps({k: v for k, v in report.items() if k != "markdown"},
                      ensure_ascii=False, indent=2) if args.format == "json" else report["markdown"]
    if args.output:
        args.output.write_text(text, encoding="utf-8")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
