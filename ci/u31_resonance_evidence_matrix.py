#!/usr/bin/env python3
"""U31 cross-unit resonance: read-only PARALLEL EVIDENCE MATRIX prototype.

Implements ``SYS-12 / U31只读证据矩阵`` from the 31-unit evolution blueprint
(PR #525, ``docs/blueprint-evolution/``), which is a *candidate* document and
does not replace main's authoritative ``docs/blueprint.md``.

Design contract (blueprint §2.5 / §7 and the PR #519 Owner review):

* U31 is a **cross-unit second-layer research view**. It only reads already
  published public unit outputs, public facts and (optionally) the U26 case
  ledger. It never writes back, never blocks upstream units, never gates.
* There is **NO composite score, NO weighted sum, NO ranking, NO vote**. The
  user's 2026-12-06 "不做六只股票内部排名，不输出综合总分" and v3.4
  "不合并总分、不排名" were not revoked by "继续"; PR #519's
  ``RESONANCE_WEIGHTS`` / ``resonance_score`` / ``top_symbols`` were rejected
  by Owner review. Rows are emitted in stable symbol lexicographic order and
  that ordering is explicitly declared non-ranking.
* Evidence is presented **in parallel**: which units support / doubt, each
  unit's own reason, whether sources are independent, fund attitude, news
  clues, board/theme moves, curve / position / technical shape, and what is
  still unknown. Same-source repeated references are NOT counted as multiple
  independent pieces of evidence.
* ``evidence_completeness`` is a descriptive structure label, not a score.

Read-only: zero network, zero clock, zero calendar, no GitHub reads, no
writes to stdout's default target, no registry/schedule/cron changes.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import gzip
import json
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))
if str(_REPO_ROOT / "ci") not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT / "ci"))

from core.u31_public_output_schema import (
    U31_PUBLIC_OUTPUT_SCHEMA_CONTRACT,
    U31_PUBLIC_OUTPUT_SCHEMA_VERSION,
    qualify_public_ticket_row,
)
from ci.u31_fact_lineage import verify_public_fact_ref

PUBLIC_OUTPUT_CONTRACT_VERSION = U31_PUBLIC_OUTPUT_SCHEMA_VERSION

RULE_ID = "U31_RESONANCE_EVIDENCE_MATRIX_001"
DEFAULT_OUTPUTS = _REPO_ROOT / "data" / "shared_pool" / "outputs"

# Boxes whose rows carry a symbol and therefore participate in the evidence
# matrix. Same naming semantics as ci/unit_consensus_audit.py STRONG_BOXES.
PICK_BOXES = (
    "recommend", "candidate", "confirmed", "watch", "pending", "active",
    "early_watch",
)
STRONG_BOXES = frozenset({"recommend", "candidate", "confirmed", "active"})
NEGATIVE_BOXES = ("doubted",)
EXCLUDED_UNITS = frozenset({"u08_position_t"})

MATRIX_STATES = (
    "date_unspecified", "invalid_date", "invalid_review_lag", "no_outputs",
    "date_mismatch_only", "matrix_ready",
)
ATTRIBUTION = "unit_declared_main_line_exact_name_match"

# Owner 唯一红线 M-00 的声明性范围：U01–U30（署名：混元英钊）。
# 这是「接到前 30 个小单元已发布推荐票」的口径声明，不是 registry 名单、
# 不是注册状态、不是调度清单；U30 未注册、U08 私有排除，均不在此臆造。
DECLARED_TICKET_PREFIXES = tuple(f"u{i:02d}" for i in range(1, 31))
TICKET_ARRIVAL_STATES = (
    "not_evaluated", "no_declared_tickets_received", "partial_tickets_received",
    "all_declared_tickets_received",
)
TICKET_ARRIVAL_BASE: dict[str, Any] = {
    "state": "not_evaluated",
    "declaration_basis": "owner_m00_u01_u30_scope",
    "declared_unit_prefixes": list(DECLARED_TICKET_PREFIXES),
    "declared_prefix_count": len(DECLARED_TICKET_PREFIXES),
    "registry_based": False,
    "authoritative_unit_roster": False,
    "ticket_definition": ("unit_latest_json_published_with_caller_verified_data_date"
                          "_and_at_least_one_public_schema_qualified_symbol_bearing_STRONG_BOXES_row"),
    "ticket_box_scope": {
        "scope": "published_latest_json_public_schema_qualified_formal_recommendation_boxes_with_symbol",
        "box_naming_source": "ci/u31_resonance_evidence_matrix.py STRONG_BOXES",
        "same_source_as_evidence_matrix": True,
        "includes_observe_boxes": False,
        "strong_box_only": True,
        "observe_boxes_are_separate": True,
        "note": ("正式推荐票只统计结构校验通过的 STRONG_BOXES（recommend/candidate/confirmed/active）；"
                 "watch/pending/early_watch 仅计入结构校验通过的观察证据，不计正式票；"
                 "角色资格仍由U31适配层按权威manifest判断；所有计数只读，不写入registry/调度"),
    },
    "per_unit_observations": [],
    "observation_is_upstream_ticket_status_claim": False,
    "strong_box_ticket_units": [],
    "strong_box_contrast_received_prefixes": [],
    "strong_box_contrast_received_prefix_count": 0,
    "strong_box_contrast_is_arrival_count": False,
    "strong_box_contrast_note": ("仅结构校验通过的 STRONG_BOXES 带 symbol 行的描述性口径敏感性对照，"
                                 "不参与 received_declared_prefixes 到达计数、"
                                 "不改 review_eligible、不触发评分、不是排名或推荐强度判定"),
    "published_output_units": [],
    "published_ticket_units": [],
    "received_declared_prefixes": [],
    "received_declared_prefix_count": 0,
    "missing_declared_prefixes": [],
    "undeclared_loaded_units": [],
    "review_eligible": False,
    "review_eligible_is_gate": False,
    "review_eligible_is_score_trigger": False,
    "matrix_emission_independent": True,
    "no_wait": True,
    "no_chase": True,
    "no_padding": True,
    "no_blocking": True,
    "upstream_vote_mechanism_participation": False,
    "output_reflow_to_upstream": False,
    "note": ("只消费已发布公开输出，登记 M-00「接到前 30 个小单元（U01–U30）已发布推荐票」的到达事实；"
             "票未到齐不等待、不催办、不阻塞、不凑数；missing 只是 UNKNOWN 观察差集，不是失败或待办；"
             "review_eligible 仅为描述性到达标记，不触发评分、不建门禁、不改调度、不回流为上游输入；"
             "本原型无评分能力，不控制也不参与其他独立单元的自我选票机制"),
}

# Descriptive structure labels only. Never a score, band, rank or threshold.
COMPLETENESS_LABELS = (
    "multi_unit_independent_sources_with_fund_and_shape",
    "multi_unit_partial_independence",
    "multi_unit_shared_sources_only",
    "multi_unit_unknown_sources",
    "single_unit_only",
    "evidence_gaps_present",
)

GOVERNANCE = {
    "rule_id": RULE_ID,
    "public_output_schema_version": U31_PUBLIC_OUTPUT_SCHEMA_VERSION,
    "public_output_schema_contract": U31_PUBLIC_OUTPUT_SCHEMA_CONTRACT,
    "public_output_schema_validates_structure_only": True,
    "formal_unit_count_is_role_qualified": False,
    "role_qualification_is_deferred_to_adapter": True,
    "unit_candidate": "U31",
    "scope": "read_only_cross_unit_parallel_evidence_research_prototype",
    "composite_score": False,
    "weighted_sum": False,
    "ranking": False,
    "vote": False,
    "writes_upstream": False,
    "writes_runtime": False,
    "non_gate": True,
    "adjudication": "none",
    "fail_open": True,
    "blocks_upstream": False,
    "ordering": "symbol_lexicographic_stable_not_ranking",
    "registry_entry_created": False,
    "scheduled": False,
    "deployed": False,
    "u08_excluded": True,
    "evidence_completeness_is_score_like": False,
    "owner_architecture_amendment_required": True,
    "ticket_arrival_is_gate": False,
    "ticket_readiness_is_descriptive_only": True,
    "upstream_vote_mechanism_participation": False,
    "review_eligible_is_score_trigger": False,
    "per_unit_arrival_observations_are_descriptive_only": True,
    "strong_box_contrast_is_arrival_count": False,
    "fund_fusion_is_gate": False,
    "fund_fusion_does_not_change_attitude": True,
    "fusion_views_are_gate": False,
    "fusion_views_do_not_change_attitude": True,
    "fusion_views_do_not_change_upstream": True,
    "fusion_view_scope": "u01_u30_any_unit_on_u31_need",
    "blueprint_source": "PR #525 docs/blueprint-evolution/ (candidate, not main authoritative)",
}

LIMITATIONS = (
    "只读并列证据矩阵原型，不是中央评分器、不是推荐裁决、不注册单元、不调度、不部署、不构成买卖建议",
    "无加权总分、无内部排名、无投票；按 symbol 字典序稳定输出仅为可复核的排列，不构成排序",
    "source_ids/fact_ref字符串仅为声明引用；U31可核验内部事实快照内容哈希，但供应商身份与raw-source来源真实性仍UNKNOWN",
    "资金态度复用 core.fund_attitude 五态，只消费 U13 公开 3/5 日净流入窗口；窗口不完整为 insufficient_data，不用量价/换手代理补齐",
    "消息面只取 U10/U15/U16/U27 已发布公开线索；published_at=missing 不等于消息不存在或已验证；全局新闻不归因到个股",
    "题材热度与板块异动按单元显式 main_lines 与 U11 hot / U05 top_boards 精确同名匹配，unit_level_only=True，不冒充个股成分映射",
    "曲线/位置/技术形态复用 core.features.kline_features 与已发布 market_kline_daily_* 事实；knowledge_mode=public_history_reconstruction、source_timestamp=missing 时不冒充系统采集 PIT",
    "U26 案例库共识只作历史交叉对照，不与当日公开输出混算；U30 价格响应未注册/无公开输出，一律 not_observed",
    "--review-lag-hours 只是调用方声明的元数据，不读时钟、不推断时间、不改 cron 或调度组",
    "ticket_arrival 只登记已发布推荐票到达事实，不等待/不催办/不阻塞/不凑数；票到齐也不触发评分或门禁，不控制也不参与其他独立单元的自我选票机制",
    "per_unit_observations 只是逐已发布输出的票箱行描述性观察（box 行数与带 symbol 行数），不推断上游是否出票/故障/被阻塞；strong_box_contrast 仅作口径敏感性对照，不计入到达、不改 review_eligible",
    "--fund-fusion 只是可选只读的 U13 资金证据融合视图引用；缺省关闭，启用时也只在 fund_support 并列追加描述性证据，不改 attitude 主判定、不改 items 其它字段、不成为 U31 前置门槛、不反向牵引 U13 选票机制",
    "--fusion-view <uXX>=<视图 JSON> 是 M-18 通用可选只读通道，可并列提供 U01–U30 任意单元按通用契约产出的融合视图；缺省关闭、信封恒值不符 bounded 拒绝，启用时也只在每行并列追加 fusion_evidence 描述性字段，不改任何既有字段、不改 ticket_arrival、不成为 U31 前置门槛、不反向牵引任何单元选票机制",
    "公开票行schema只验证结构（symbol、正式理由、可选字段类型），不认证事实真实性、来源权威性、raw-source lineage或审核者身份",
    "矩阵中的formal_unit_count只表示结构校验通过的强票箱单元数，尚未应用独立业务角色资格；最终正式单元数只能由U31适配层按权威manifest计算",
    "unknown / insufficient_data / 无充分共振候选 不等于资金不认可、消息不存在或单元判断错误",
)


def _load_json(path: Path) -> dict[str, Any] | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8", errors="replace"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def _load_fact(path: Path) -> dict[str, Any] | None:
    try:
        if path.suffix == ".gz":
            data = json.loads(gzip.open(path, "rt", encoding="utf-8", errors="replace").read())
        else:
            data = json.loads(path.read_text(encoding="utf-8", errors="replace"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def _valid_date(value: str | None) -> bool:
    """Strict YYYY-MM-DD; date.fromisoformat also accepts compact 20261231."""
    if not value or not isinstance(value, str):
        return False
    if len(value) != 10 or value[4] != "-" or value[7] != "-":
        return False
    try:
        return _dt.date.fromisoformat(value).isoformat() == value
    except ValueError:
        return False


def _snapshot_private_unit_ids() -> frozenset[str] | None:
    """Reuse snapshot.py's authoritative private-unit exclusion; fail closed if unreadable."""
    try:
        from ci.snapshot import EXCLUDE_UNITS as snapshot_excluded
    except Exception:  # noqa: BLE001 - privacy exclusion must fail closed
        return None
    if not isinstance(snapshot_excluded, (set, frozenset, list, tuple)):
        return None
    if any(not isinstance(uid, str) or not uid.strip() for uid in snapshot_excluded):
        return None
    return frozenset(set(EXCLUDED_UNITS) | {uid.strip() for uid in snapshot_excluded})


def load_outputs(outputs_dir: Path, data_date: str) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Load only direct, non-symlinked public outputs with matching directory/JSON identity."""
    documents: list[dict[str, Any]] = []
    meta: dict[str, Any] = {
        "outputs_dir": str(outputs_dir),
        "units_loaded": [], "units_skipped_date": [],
        "units_excluded": [], "units_invalid_document": [],
        "units_rejected_identity": [], "unit_output_contracts": {},
        "files_seen": 0,
        "private_exclusion_state": "unknown",
        "privacy_fail_closed": True,
    }
    if outputs_dir.is_symlink():
        meta["outputs_root_state"] = "symlink_rejected"
        return documents, meta
    try:
        outputs_root = outputs_dir.resolve(strict=True)
    except (OSError, RuntimeError):
        meta["outputs_root_state"] = "unavailable"
        return documents, meta
    if not outputs_root.is_dir():
        meta["outputs_root_state"] = "not_directory"
        return documents, meta

    private_ids = _snapshot_private_unit_ids()
    if private_ids is None:
        meta["outputs_root_state"] = "private_exclusion_unknown"
        return documents, meta
    meta["private_exclusion_state"] = "verified"
    meta["privacy_fail_closed"] = False
    meta["outputs_root_state"] = "verified"

    for path in sorted(outputs_dir.glob("*/latest.json")):
        meta["files_seen"] += 1
        unit_id = path.parent.name
        if path.parent.is_symlink() or path.is_symlink():
            meta["units_rejected_identity"].append({
                "unit_id": unit_id, "reason": "symlinked_output_path_rejected",
            })
            continue
        try:
            resolved_path = path.resolve(strict=True)
            relative_parts = resolved_path.relative_to(outputs_root).parts
        except (OSError, RuntimeError, ValueError):
            meta["units_rejected_identity"].append({
                "unit_id": unit_id, "reason": "output_path_outside_root_or_unavailable",
            })
            continue
        if relative_parts != (unit_id, "latest.json") or not path.is_file():
            meta["units_rejected_identity"].append({
                "unit_id": unit_id, "reason": "output_path_not_direct_regular_file",
            })
            continue
        if unit_id in private_ids:
            meta["units_excluded"].append(unit_id)
            continue
        doc = _load_json(path)
        if doc is None:
            meta["units_invalid_document"].append(unit_id)
            continue
        declared_unit_id = doc.get("unit_id")
        if not isinstance(declared_unit_id, str) or not declared_unit_id:
            meta["units_rejected_identity"].append({
                "unit_id": unit_id, "reason": "json_unit_id_missing_or_invalid",
            })
            continue
        if declared_unit_id != unit_id:
            meta["units_rejected_identity"].append({
                "unit_id": unit_id, "reason": "directory_json_unit_id_mismatch",
            })
            continue
        if str(doc.get("data_date") or "") != data_date:
            meta["units_skipped_date"].append(unit_id)
            continue
        payload = doc.get("payload")
        if not isinstance(payload, dict):
            meta["units_invalid_document"].append(unit_id)
            continue
        published_at = doc.get("published_at")
        run_id = doc.get("run_id")
        rule_version = doc.get("rule_version")
        output_contract_valid = (
            isinstance(run_id, str) and bool(run_id.strip())
            and isinstance(rule_version, str) and bool(rule_version.strip())
            and isinstance(published_at, str) and bool(published_at.strip())
        )
        documents.append({
            "unit_id": unit_id,
            "data_date": str(doc.get("data_date")),
            "run_id": run_id,
            "rule_version": rule_version,
            "published_at": published_at,
            "payload": payload,
        })
        meta["unit_output_contracts"][unit_id] = {
            "state": "qualified" if output_contract_valid else "invalid",
            "contract_version": U31_PUBLIC_OUTPUT_SCHEMA_VERSION,
            "unit_id": unit_id,
            "data_date": str(doc.get("data_date")),
            "run_id": run_id,
            "rule_version": rule_version,
            "published_at": published_at,
        }
        meta["units_loaded"].append(unit_id)
    for key in ("units_loaded", "units_skipped_date", "units_excluded", "units_invalid_document"):
        meta[key] = sorted(set(meta[key]))
    meta["units_rejected_identity"] = sorted(
        meta["units_rejected_identity"],
        key=lambda row: (row.get("unit_id", ""), row.get("reason", "")),
    )
    return documents, meta


def _ticket_arrival(documents: list[dict[str, Any]],
                    meta: dict[str, Any]) -> dict[str, Any]:
    """M-00 arrival evidence: read-only, descriptive, never a gate or trigger.

    Only counts already-published ``latest.json`` documents whose
    ``data_date`` matches the caller-verified date. It does not wait, chase,
    poll, pad, retry, block or write anything back; the declared U01-U30
    prefix set is an Owner-scope declaration, not a registry roster.
    """
    out = dict(TICKET_ARRIVAL_BASE)
    declared = set(DECLARED_TICKET_PREFIXES)
    loaded = sorted({doc["unit_id"] for doc in documents})
    # Only structurally qualified strong-box rows count as published formal-ticket arrivals.
    ticket_units = sorted({
        doc["unit_id"] for doc in documents
        if any(
            qualify_public_ticket_row(row.get("symbol"), box, row, reason_required=True)[
                "public_output_qualified"
            ]
            for box, row in _items(doc["payload"], tuple(sorted(STRONG_BOXES)))
        )
    })
    # M-15: make the 11/30 aggregate traceable to each published output file.
    # Descriptive only: box row counts, symbol-bearing counts and an
    # observation label. Never infers upstream ticket state or failure.
    strong_boxes = tuple(sorted(STRONG_BOXES))
    observations: list[dict[str, Any]] = []
    strong_box_units: list[str] = []
    for doc in documents:
        uid = doc["unit_id"]
        rows = _items(doc["payload"], PICK_BOXES)
        box_counts: dict[str, int] = {}
        for box, _row in rows:
            box_counts[box] = box_counts.get(box, 0) + 1
        symbol_rows = sum(1 for _box, row in rows
                          if str(row.get("symbol") or "").strip())
        formal_rows = sum(
            1 for box, row in _items(doc["payload"], tuple(sorted(STRONG_BOXES)))
            if qualify_public_ticket_row(row.get("symbol"), box, row, reason_required=True)[
                "public_output_qualified"
            ]
        )
        observe_rows = sum(
            1 for box, row in rows if box not in STRONG_BOXES
            and qualify_public_ticket_row(row.get("symbol"), box, row, reason_required=False)[
                "public_output_qualified"
            ]
        )
        unqualified_symbol_rows = sum(
            1 for box, row in rows if str(row.get("symbol") or "").strip()
            and not qualify_public_ticket_row(
                row.get("symbol"), box, row, reason_required=box in STRONG_BOXES
            )["public_output_qualified"]
        )
        prefix = uid.split("_", 1)[0]
        observations.append({
            "unit_id": uid,
            "declared_prefix": prefix,
            "prefix_is_declared": prefix in declared,
            "observed_pick_box_rows": dict(sorted(box_counts.items())),
            "symbol_bearing_pick_box_rows": symbol_rows,
            "formal_recommendation_symbol_rows": formal_rows,
            "observation_symbol_rows": observe_rows,
            "unqualified_symbol_rows": unqualified_symbol_rows,
            "arrival_observation": (
                "schema_qualified_formal_ticket_observed" if formal_rows else
                "schema_qualified_observation_only_no_formal_ticket" if observe_rows else
                "no_schema_qualified_symbol_bearing_pick_box_rows"),
            "upstream_ticket_state_inferred": False,
        })
        if any(
            qualify_public_ticket_row(row.get("symbol"), box, row, reason_required=True)[
                "public_output_qualified"
            ]
            for box, row in _items(doc["payload"], strong_boxes)
        ):
            strong_box_units.append(uid)
    strong_units = sorted(set(strong_box_units))
    strong_prefixes = sorted({uid.split("_", 1)[0] for uid in strong_units
                              if uid.split("_", 1)[0] in declared})
    prefixes: set[str] = set()
    undeclared: list[str] = []
    for uid in loaded:
        prefix = uid.split("_", 1)[0]
        if prefix not in declared:
            undeclared.append(uid)
    for uid in ticket_units:
        prefix = uid.split("_", 1)[0]
        if prefix in declared:
            prefixes.add(prefix)
    received = sorted(prefixes)
    missing = sorted(declared - prefixes)
    out["declared_unit_prefixes"] = list(DECLARED_TICKET_PREFIXES)
    out["per_unit_observations"] = observations
    out["strong_box_ticket_units"] = strong_units
    out["strong_box_contrast_received_prefixes"] = strong_prefixes
    out["strong_box_contrast_received_prefix_count"] = len(strong_prefixes)
    out["published_output_units"] = loaded
    out["published_ticket_units"] = ticket_units
    out["received_declared_prefixes"] = received
    out["received_declared_prefix_count"] = len(received)
    out["missing_declared_prefixes"] = missing
    out["undeclared_loaded_units"] = sorted(undeclared)
    out["documents_loaded"] = len(documents)
    out["units_skipped_date"] = list(meta.get("units_skipped_date") or [])
    out["units_excluded"] = list(meta.get("units_excluded") or [])
    if not received:
        out["state"] = "no_declared_tickets_received"
    elif not missing:
        out["state"] = "all_declared_tickets_received"
        out["review_eligible"] = True
    else:
        out["state"] = "partial_tickets_received"
    return out


def _items(payload: dict[str, Any], boxes: tuple[str, ...]) -> list[tuple[str, dict[str, Any]]]:
    out: list[tuple[str, dict[str, Any]]] = []
    for box in boxes:
        rows = payload.get(box)
        if not isinstance(rows, list):
            continue
        for row in rows:
            if isinstance(row, dict):
                out.append((box, row))
    return out


def _fund_fusion_map(path: Path | None) -> tuple[dict[str, dict[str, Any]], str]:
    """Optional read-only U13 fusion view; never gates or changes attitudes."""
    if path is None:
        return {}, "not_provided"
    doc = _load_json(path)
    if doc is None:
        return {}, "unreadable"
    if doc.get("rule_id") != "U13_FUND_ATTITUDE_FUSION_VIEW_001":
        return {}, "rule_id_mismatch"
    if doc.get("status") != "fusion_ready":
        return {}, "fusion_not_ready"
    rows = doc.get("items")
    if not isinstance(rows, list):
        return {}, "no_items"
    out: dict[str, dict[str, Any]] = {}
    for row in rows:
        if not isinstance(row, dict):
            continue
        symbol = str(row.get("symbol") or "").strip()
        if symbol:
            out[symbol] = row
    return out, "observed"


# M-18 通用跨单元融合视图消费（docs/CROSS_UNIT_FUSION_VIEW_GENERAL_CONTRACT.md）。
# 可扩到 U01–U30 任意单元，只要 U31 需要；三条红线不变，缺省关闭、非门禁。
FUSION_VIEW_KIND = "cross_unit_fusion_view"
FUSION_VIEW_SCOPE = "u01_u30_any_unit_on_u31_need"
FUSION_VIEW_STATES = (
    "not_provided", "invalid_spec", "prefix_out_of_scope", "duplicate_prefix_rejected",
    "unreadable", "view_kind_mismatch", "unit_prefix_mismatch", "rule_id_mismatch",
    "fusion_not_ready", "redline_violation_rejected", "no_items", "observed",
)
FUSION_VIEW_BASE: dict[str, Any] = {
    "state": "not_provided",
    "view_kind": FUSION_VIEW_KIND,
    "scope": FUSION_VIEW_SCOPE,
    "declaration_basis": "owner_2027_01_01_generalization_any_unit_m18",
    "unit_prefix_roster": list(DECLARED_TICKET_PREFIXES),
    "unit_prefix_roster_is_authoritative_roster": False,
    "views": [],
    "matched_item_rows": 0,
    "fusion_views_are_gate": False,
    "fusion_views_do_not_change_attitude": True,
    "fusion_views_do_not_change_upstream": True,
    "fusion_views_do_not_change_ticket_arrival": True,
    "fusion_views_are_not_u31_prerequisite": True,
    "no_wait": True,
    "no_chase": True,
    "no_padding": True,
    "no_blocking": True,
    "note": ("按通用契约可并列挂载 U01–U30 任意单元按自身设定产出的只读融合视图；"
             "每个视图只作并列描述性证据，不混算、不改各单元选票或输出、不改 M-00 到达层、"
             "不触发评分/排名/投票/注册、不成为 U31 前置门槛"),
}
# 只从视图行取描述性白名单键；evidence 内再做一次评分语义键名过滤（双保险）。
FUSION_EVIDENCE_FIELDS = (
    "state", "attribution", "unit_level_only", "does_not_claim_component_mapping",
    "evidence_completeness", "risk_gaps", "source_independence", "evidence",
)
FUSION_BANNED_KEY_PARTS = ("score", "rank", "vote", "weight", "total")


def _safe_fusion_evidence(row: dict[str, Any]) -> dict[str, Any]:
    ev = row.get("evidence")
    if not isinstance(ev, dict):
        return {}
    return {k: v for k, v in ev.items()
            if not any(part in str(k).lower() for part in FUSION_BANNED_KEY_PARTS)}


def _parse_fusion_views(specs: list[str] | None) -> tuple[list[tuple[str, Path]], list[dict[str, Any]]]:
    """Bounded parsing of <uXX>=<path>; never raises, never waits, never pads."""
    parsed: list[tuple[str, Path]] = []
    states: list[dict[str, Any]] = []
    for spec in specs or []:
        prefix, sep, raw = str(spec).partition("=")
        prefix = prefix.strip().lower()
        path_text = raw.strip()
        if not sep or not prefix or not path_text:
            states.append({"unit_prefix": prefix or None, "path": path_text,
                           "state": "invalid_spec"})
            continue
        if prefix not in DECLARED_TICKET_PREFIXES:
            states.append({"unit_prefix": prefix, "path": path_text,
                           "state": "prefix_out_of_scope"})
            continue
        if any(p == prefix for p, _ in parsed):
            states.append({"unit_prefix": prefix, "path": path_text,
                           "state": "duplicate_prefix_rejected"})
            continue
        parsed.append((prefix, Path(path_text)))
    return parsed, states


def _view_redline_ok(doc: dict[str, Any]) -> bool:
    """Envelope governance must keep every cross-unit redline constant."""
    gov = doc.get("governance")
    if not isinstance(gov, dict):
        return False
    for key in ("composite_score", "weighted_sum", "ranking", "vote",
                "writes_upstream", "writes_runtime", "pit_eligible_claim",
                "registry_entry_created", "scheduled", "deployed"):
        if gov.get(key) is not False:
            return False
    for key in ("non_gate", "fail_open", "not_a_u31_prerequisite"):
        if gov.get(key) is not True:
            return False
    selection_keys = [k for k in gov
                      if k.startswith("modifies_") and k.endswith("_selection")]
    if not selection_keys or any(gov[k] is not False for k in selection_keys):
        return False
    return (gov.get("adjudication") == "none"
            and str(gov.get("ordering") or "") == "symbol_lexicographic_stable_not_ranking")


def _fusion_view_map(specs: list[str] | None) -> tuple[dict[str, dict[str, Any]], list[dict[str, Any]]]:
    """Load any-unit fusion views as OPTIONAL parallel evidence, never a gate."""
    parsed, states = _parse_fusion_views(specs)
    views: dict[str, dict[str, Any]] = {}
    for prefix, path in parsed:
        doc = _load_json(path)
        rec: dict[str, Any] = {"unit_prefix": prefix, "path": str(path),
                              "state": "observed", "rule_id": None,
                              "items": 0, "matched_symbols": 0}
        if doc is None:
            rec["state"] = "unreadable"
        elif str(doc.get("view_kind") or "") != FUSION_VIEW_KIND:
            rec["state"] = "view_kind_mismatch"
        elif str(doc.get("unit_prefix") or "") != prefix:
            rec["state"] = "unit_prefix_mismatch"
        elif not str(doc.get("rule_id") or "").strip():
            rec["state"] = "rule_id_mismatch"
        elif doc.get("status") != "fusion_ready":
            rec["state"] = "fusion_not_ready"
        elif not _view_redline_ok(doc):
            rec["state"] = "redline_violation_rejected"
        else:
            rows = doc.get("items")
            if not isinstance(rows, list):
                rec["state"] = "no_items"
            else:
                mapping: dict[str, dict[str, Any]] = {}
                for row in rows:
                    if isinstance(row, dict):
                        symbol = str(row.get("symbol") or "").strip()
                        if symbol:
                            mapping[symbol] = row
                rec["items"] = len(rows)
                rec["matched_symbols"] = len(mapping)
                rec["rule_id"] = doc.get("rule_id")
                views[prefix] = {"envelope": doc, "rows": mapping}
        states.append(rec)
    return views, states


def _fusion_evidence_for(symbol: str, views: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """Whitelisted, per-unit-prefix parallel evidence; never changes attitudes."""
    out: dict[str, Any] = {}
    for prefix in sorted(views):
        view = views[prefix]
        doc = view["envelope"]
        row = view["rows"].get(symbol)
        entry: dict[str, Any] = {
            "unit_prefix": prefix,
            "unit_scope": doc.get("unit_scope"),
            "rule_id": doc.get("rule_id"),
            "state": "observed" if row else "not_observed",
            "does_not_change_attitude": True,
            "does_not_change_upstream": True,
            "is_gate": False,
            "note": ("按该单元自身设定产出的只读并列证据，经通用契约信封校验后挂载；"
                     "不改任何 U31 既有判定、不改上游选票、不构成门禁或评分输入"),
        }
        if row:
            for key in FUSION_EVIDENCE_FIELDS:
                if key in row:
                    entry[key] = (_safe_fusion_evidence(row) if key == "evidence"
                                  else row[key])
        out[prefix] = entry
    return out


def _fund_attitude_map(documents: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """Reuse core.fund_attitude as the single semantics source, read-only."""
    from core.fund_attitude import classify_fund_attitude

    result: dict[str, dict[str, Any]] = {}
    for doc in documents:
        if doc["unit_id"] != "u13_fund_flow":
            continue
        for _box, row in _items(doc["payload"], ("active",)):
            symbol = str(row.get("symbol") or "").strip()
            windows = row.get("flow_windows")
            if not symbol or not isinstance(windows, dict):
                continue
            attitude = classify_fund_attitude({"windows": windows})
            result[symbol] = {
                "attitude": attitude.get("attitude"),
                "sustained": attitude.get("sustained"),
                "evidence_tier": attitude.get("evidence_tier"),
                "window_status": attitude.get("window_status"),
                "source_unit": doc["unit_id"],
            }
    return result


def _named_scores(payload: dict[str, Any], key: str, score_key: str) -> dict[str, float]:
    out: dict[str, float] = {}
    rows = payload.get(key)
    if not isinstance(rows, list):
        return out
    for row in rows:
        if not isinstance(row, dict):
            continue
        name = str(row.get("name") or "").strip()
        value = row.get(score_key)
        if name and isinstance(value, (int, float)):
            out[name] = float(value)
    return out


def _unit_main_lines(documents: list[dict[str, Any]]) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    for doc in documents:
        lines = doc["payload"].get("main_lines")
        if isinstance(lines, list):
            names = sorted({str(x).strip() for x in lines if isinstance(x, str) and str(x).strip()})
            if names:
                out[doc["unit_id"]] = names
    return out


def _unit_of(documents: list[dict[str, Any]], unit_id: str) -> dict[str, Any] | None:
    for doc in documents:
        if doc["unit_id"] == unit_id:
            return doc
    return None


def _normalise_source_refs(row: dict[str, Any]) -> list[str]:
    """Collect declared source strings; never invent or infer a source."""
    refs: set[str] = set()
    ids = row.get("source_ids")
    if isinstance(ids, list):
        for value in ids:
            text = str(value).strip()
            if text:
                refs.add("id:" + text)
    evidence = row.get("evidence")
    if isinstance(evidence, dict):
        ref = evidence.get("fact_ref")
        if isinstance(ref, dict):
            parts = [str(ref.get(k) or "") for k in ("kind", "data_date", "collected_at")]
            if any(parts):
                refs.add("fact_ref:" + "|".join(parts))
        elif isinstance(ref, str) and ref.strip():
            refs.add("fact_ref:" + ref.strip())
        for key in ("source_ids", "sources"):
            values = evidence.get(key)
            if isinstance(values, list):
                for value in values:
                    text = str(value).strip()
                    if text:
                        refs.add("id:" + text)
    return sorted(refs)


def _find_kline_fact(facts_dir: Path | None, symbol: str, data_date: str) -> dict[str, Any] | None:
    """Pick the newest published fact strictly not newer than the caller's date."""
    if facts_dir is None or not facts_dir.is_dir():
        return None
    base = facts_dir / ("market_kline_daily_" + symbol)
    if not base.is_dir():
        return None
    candidates: list[tuple[str, Path]] = []
    for path in base.rglob("latest.json*"):
        if not (path.name == "latest.json" or path.name == "latest.json.gz"):
            continue
        day = path.parent.name
        if _valid_date(day) and day <= data_date:
            candidates.append((day, path))
    for day, path in sorted(candidates, reverse=True):
        doc = _load_fact(path)
        if doc is None:
            continue
        quality = doc.get("quality") if isinstance(doc.get("quality"), dict) else {}
        if quality.get("status") != "ok":
            continue
        payload = doc.get("payload")
        if not isinstance(payload, list) or not payload:
            continue
        doc["_fact_day"] = day
        doc["_fact_path"] = str(path)
        return doc
    return None


def _price_shape(facts_dir: Path | None, symbol: str, name: str | None,
                 data_date: str) -> dict[str, Any]:
    """Curve / position / technical shape from an ALREADY PUBLISHED fact."""
    empty = {
        "available": False, "state": "not_observed",
        "knowledge_mode": "unknown", "source_timestamp_state": "unknown",
        "source_available_at_precision": "unknown",
        "pit_eligible_claim": False, "bars": 0,
        "note": "无已发布 market_kline_daily 事实；曲线/位置/技术形态 UNKNOWN，不用量价代理补齐",
    }
    fact = _find_kline_fact(facts_dir, symbol, data_date)
    if fact is None:
        return empty
    rows = [r for r in fact["payload"] if isinstance(r, dict)
            and all(k in r for k in ("open", "high", "low", "close", "volume"))]
    if not rows:
        return empty
    quality = fact.get("quality") if isinstance(fact.get("quality"), dict) else {}
    modes = sorted({str(r.get("knowledge_mode")) for r in rows
                    if isinstance(r, dict) and r.get("knowledge_mode")})
    code = symbol[2:] if len(symbol) > 2 else symbol
    from core.features import kline_features
    feat = kline_features(rows, code, name or "")
    if feat.get("missing"):
        return {**empty, "state": "insufficient_bars",
                "note": "已发布 K 线不足 21 根，结构特征 missing=True，不推断形态"}
    keys = ("close", "ma5", "ma10", "ma20", "ma60", "ret5", "ret10", "ret20",
            "from_high60_pct", "from_low60_pct", "range20_pct", "volatility20",
            "smoothness", "vol_ratio5_20", "above_ma20", "above_ma60",
            "breakout20", "zt_count_10", "consec_limit_up")
    return {
        "available": True,
        "state": "observed_published_history_reconstruction",
        "knowledge_mode": modes or ["unknown"],
        "source_timestamp_state": ("missing" if str(fact.get("source_timestamp") or "missing") == "missing"
                                   else "present"),
        "source_available_at_precision": str(rows[0].get("availability_precision") or "unknown"),
        "pit_eligible_claim": False,
        "fact_data_date": fact.get("data_date"),
        "fact_day_selected": fact.get("_fact_day"),
        "staleness_note": ("已发布事实日期早于审核日期，仅作历史结构特征，不冒充当日"
                           if str(fact.get("data_date") or "") < data_date else "同日已发布事实"),
        "bars": feat.get("bars"),
        "features": {k: feat.get(k) for k in keys},
        "note": "core.features.kline_features 纯计算结果；历史重建口径，不证明历史时点系统已知",
    }


def _news_support(documents: list[dict[str, Any]], symbol: str) -> dict[str, Any]:
    ann = _unit_of(documents, "u10_announcement")
    announcement_hits: list[dict[str, Any]] = []
    published_states: set[str] = set()
    if ann:
        for row in ann["payload"].get("symbols", []) or []:
            if isinstance(row, dict) and str(row.get("symbol") or "") == symbol:
                published = str(row.get("published_at") or "missing")
                published_states.add("missing" if published == "missing" else "present")
                announcement_hits.append({"name": row.get("name"), "published_at": published})
    global_news: list[str] = []
    for uid in ("u15_global_review", "u16_prewarm"):
        doc = _unit_of(documents, uid)
        if not doc:
            continue
        for row in doc["payload"].get("global_news", []) or []:
            if isinstance(row, dict):
                title = str(row.get("title") or row.get("headline") or "").strip()
                if title and title not in global_news:
                    global_news.append(title)
    display = _unit_of(documents, "u27_display")
    sections: list[str] = []
    if display:
        for row in display["payload"].get("source_sections", []) or []:
            if isinstance(row, dict):
                text = str(row.get("name") or row.get("unit") or "").strip()
                if text:
                    sections.append(text)
    state = "announcement_symbol_clue" if announcement_hits else "not_observed"
    return {
        "state": state,
        "announcement_hits": announcement_hits,
        "published_at_state": sorted(published_states) or ["unknown"],
        "global_news_clues": global_news[:10],
        "global_news_unit_level_only": True,
        "display_source_sections": sorted(set(sections)),
        "note": "公告个股线索按 symbol 精确匹配；全局新闻与展示分区是单元级线索，不归因到个股；published_at=missing 不等于消息不存在或已验证",
    }


def build_matrix(outputs_dir: Path,
                 data_date: str | None,
                 facts_dir: Path | None = None,
                 cases_path: Path | None = None,
                 review_lag_hours: int | None = None,
                 fund_fusion: Path | None = None,
                 fusion_views: list[str] | None = None) -> dict[str, Any]:
    result: dict[str, Any] = {
        "tool": "u31_resonance_evidence_matrix",
        "rule_id": RULE_ID,
        "unit_candidate": "U31",
        "scope": "read_only_cross_unit_parallel_evidence_research_prototype",
        "status": "date_unspecified",
        "public_output_schema_version": U31_PUBLIC_OUTPUT_SCHEMA_VERSION,
        "public_output_schema_contract": U31_PUBLIC_OUTPUT_SCHEMA_CONTRACT,
        "data_date": data_date,
        "review_lag_hours": review_lag_hours,
        "review_lag_note": ("调用方声明的推荐后审核滞后小时数，仅为元数据；不读时钟、不推断时间、不改 cron/调度组"
                            if review_lag_hours is not None else "未提供，不臆造审核时点"),
        "governance": dict(GOVERNANCE),
        "inputs": {},
        "ticket_arrival": dict(TICKET_ARRIVAL_BASE),
        "fusion_views": dict(FUSION_VIEW_BASE),
        "summary": {},
        "items": [],
        "case_consensus_crosscheck": None,
        "limitations": list(LIMITATIONS),
        "no_sufficient_resonance_statement": None,
    }
    if not _valid_date(data_date):
        result["status"] = "invalid_date" if data_date else "date_unspecified"
        return result
    if review_lag_hours is not None and not (0 <= int(review_lag_hours) <= 24):
        result["status"] = "invalid_review_lag"
        result["limitations"] = list(LIMITATIONS) + ["--review-lag-hours 只接受 0–24 整数"]
        return result

    documents, meta = load_outputs(outputs_dir, data_date)
    source_facts_roots = [outputs_dir.parent / "facts"]
    if facts_dir is not None and facts_dir not in source_facts_roots:
        source_facts_roots.append(facts_dir)
    result["inputs"] = {
        **meta,
        "facts_dir": str(facts_dir) if facts_dir else None,
        "cases_path": str(cases_path) if cases_path else None,
        "documents_loaded": len(documents),
        "pick_boxes": list(PICK_BOXES),
        "strong_boxes": sorted(STRONG_BOXES),
        "negative_boxes": list(NEGATIVE_BOXES),
        "fund_fusion_path": str(fund_fusion) if fund_fusion else None,
        "fund_fusion_state": "not_provided",
        "fund_fusion_symbols": 0,
    }
    result["ticket_arrival"] = _ticket_arrival(documents, meta)
    if not outputs_dir.is_dir() or meta["files_seen"] == 0:
        result["status"] = "no_outputs"
        return result
    if not documents:
        result["status"] = "date_mismatch_only"
        return result
    result["status"] = "matrix_ready"

    fund_map = _fund_attitude_map(documents)
    fusion_map, fusion_state = _fund_fusion_map(fund_fusion)
    result["inputs"]["fund_fusion_state"] = fusion_state
    result["inputs"]["fund_fusion_symbols"] = len(fusion_map)
    view_maps, view_states = _fusion_view_map(fusion_views)
    result["fusion_views"]["views"] = view_states
    result["fusion_views"]["state"] = (
        "parallel_evidence_attached" if view_maps else
        "not_provided" if not view_states else "no_observed_views")
    theme_doc = _unit_of(documents, "u11_theme_sentiment")
    ecosystem_doc = _unit_of(documents, "u05_ecosystem")
    hot_scores = _named_scores(theme_doc["payload"], "hot", "score") if theme_doc else {}
    board_scores = _named_scores(ecosystem_doc["payload"], "top_boards", "chg_pct") if ecosystem_doc else {}
    main_lines = _unit_main_lines(documents)

    grouped: dict[str, dict[str, Any]] = defaultdict(lambda: {
        "units": {}, "names": [], "evidence": [],
    })
    doubt_map: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for doc in documents:
        uid = doc["unit_id"]
        for box, row in _items(doc["payload"], PICK_BOXES):
            symbol = str(row.get("symbol") or "").strip()
            if not symbol:
                continue
            group = grouped[symbol]
            group["units"].setdefault(uid, set()).add(box)
            name = str(row.get("name") or "").strip()
            if name:
                group["names"].append(name)
            qualification = qualify_public_ticket_row(
                row.get("symbol"), box, row, reason_required=box in STRONG_BOXES
            )
            group["evidence"].append({
                "unit_id": uid,
                "box": box,
                "stance": "support" if box in STRONG_BOXES else "observe",
                "name": row.get("name"),
                "reason": row.get("reason"),
                "reason_type": (
                    row.get("reason_type").strip()
                    if isinstance(row.get("reason_type"), str)
                    and row.get("reason_type").strip()
                    and len(row.get("reason_type").strip()) <= 64 else None
                ),
                "reason_type_state": (
                    "provided" if isinstance(row.get("reason_type"), str)
                    and row.get("reason_type").strip()
                    and len(row.get("reason_type").strip()) <= 64
                    else "not_provided" if row.get("reason_type") is None else "invalid"
                ),
                "reason_id": (
                    row.get("reason_id").strip()
                    if isinstance(row.get("reason_id"), str)
                    and row.get("reason_id").strip()
                    and len(row.get("reason_id").strip()) <= 128 else None
                ),
                "reason_id_state": (
                    "provided" if isinstance(row.get("reason_id"), str)
                    and row.get("reason_id").strip()
                    and len(row.get("reason_id").strip()) <= 128
                    else "not_provided" if row.get("reason_id") is None else "invalid"
                ),
                "score": row.get("score"),
                "source_ids": list(row.get("source_ids") or []) if isinstance(row.get("source_ids"), list) else [],
                "fact_ref": (row.get("evidence") or {}).get("fact_ref")
                            if isinstance(row.get("evidence"), dict) else None,
                "fact_lineage": verify_public_fact_ref(
                    (row.get("evidence") or {}).get("fact_ref")
                    if isinstance(row.get("evidence"), dict) else None,
                    source_facts_roots,
                ),
                "source_timestamp": row.get("source_timestamp"),
                "source_refs": _normalise_source_refs(row),
                "risks": list(row.get("risks") or []) if isinstance(row.get("risks"), list) else [],
                "invalid_conditions": list(row.get("invalid_conditions") or []) if isinstance(row.get("invalid_conditions"), list) else [],
                "public_output_schema_contract": U31_PUBLIC_OUTPUT_SCHEMA_CONTRACT,
                **qualification,
            })
        for _box, row in _items(doc["payload"], NEGATIVE_BOXES):
            symbol = str(row.get("symbol") or "").strip()
            qualification = qualify_public_ticket_row(
                row.get("symbol"), "doubted", row, reason_required=True
            )
            if (symbol and qualification["public_output_qualified"]
                    and uid not in [x["unit_id"] for x in doubt_map[symbol]]):
                doubt_map[symbol].append({
                    "unit_id": uid, "box": "doubted",
                    "reason": row.get("reason"), "name": row.get("name"),
                    "fact_ref": (row.get("evidence") or {}).get("fact_ref")
                                if isinstance(row.get("evidence"), dict) else None,
                    "fact_lineage": verify_public_fact_ref(
                        (row.get("evidence") or {}).get("fact_ref")
                        if isinstance(row.get("evidence"), dict) else None,
                        source_facts_roots,
                    ),
                    "public_output_schema_contract": U31_PUBLIC_OUTPUT_SCHEMA_CONTRACT,
                    **qualification,
                })

    items: list[dict[str, Any]] = []
    for symbol in sorted(grouped):  # stable symbol order, explicitly NOT a ranking
        group = grouped[symbol]
        units = sorted(group["units"])
        boxes_by_unit = {u: sorted(group["units"][u]) for u in units}
        evidence = sorted(group["evidence"], key=lambda x: (x["unit_id"], x["box"]))
        qualified_evidence = [
            evidence_row for evidence_row in evidence
            if evidence_row.get("public_output_qualified") is True
        ]
        qualified_units = sorted({row["unit_id"] for row in qualified_evidence})
        strong_units = sorted({
            evidence_row["unit_id"] for evidence_row in qualified_evidence
            if evidence_row["box"] in STRONG_BOXES
        })
        name = sorted(set(group["names"]))[0] if group["names"] else None

        # ---- source independence: same source is NOT multiple independent evidence ----
        source_by_unit: dict[str, set[str]] = defaultdict(set)
        all_refs: set[str] = set()
        for ev in qualified_evidence:
            for ref in ev["source_refs"]:
                source_by_unit[ev["unit_id"]].add(ref)
                all_refs.add(ref)
        ref_units: dict[str, set[str]] = defaultdict(set)
        for uid, refs in source_by_unit.items():
            for ref in refs:
                ref_units[ref].add(uid)
        shared = sorted(r for r, us in ref_units.items() if len(us) >= 2)
        distinct = sorted(all_refs)
        if not distinct:
            si_state = "unknown"
        elif len(qualified_units) >= 2 and len(distinct) >= 2 and len(shared) < len(distinct):
            si_state = "independent_with_some_shared"
        elif len(distinct) >= 2:
            si_state = "partial_independence"
        else:
            si_state = "shared_source_only"
        source_independence = {
            # Declared string diversity is descriptive only; it cannot prove
            # supplier independence or raw-source lineage.
            "state": "unknown",
            "declared_reference_state": si_state,
            "basis": "declared_source_strings_only",
            "supplier_independence_state": "unknown_not_authenticated",
            "distinct_source_refs": distinct,
            "shared_source_refs": shared,
            "distinct_source_ref_count": len(distinct),
            "units_with_declared_sources": sorted(source_by_unit),
            "note": "source_ids/fact_ref字符串仅显示声明引用多样性；未核验供应商身份和底层事实前，独立来源状态必须UNKNOWN",
        }

        verified_fact_rows = [
            ev for ev in qualified_evidence
            if isinstance(ev.get("fact_lineage"), dict)
            and ev["fact_lineage"].get("state") == "verified_internal_fact_content"
        ]
        fact_ref_rows = [ev for ev in qualified_evidence if isinstance(ev.get("fact_ref"), dict)]
        fact_units: dict[str, set[str]] = defaultdict(set)
        for ev in verified_fact_rows:
            lineage = ev["fact_lineage"]
            key = f'{lineage.get("fact_id")}@{lineage.get("fact_version")}'
            fact_units[key].add(ev["unit_id"])
        verified_fact_refs = sorted(fact_units)
        shared_fact_refs = sorted(key for key, unit_ids in fact_units.items() if len(unit_ids) >= 2)
        fact_lineage_state = (
            "all_declared_fact_refs_verified"
            if fact_ref_rows and len(verified_fact_rows) == len(fact_ref_rows)
            else "partial_internal_fact_links_verified" if verified_fact_rows
            else "unknown_not_inferred"
        )
        fact_lineage = {
            "state": fact_lineage_state,
            "verification_scope": "local_stored_fact_snapshot_sha256_content_only",
            "storage_immutability_state": "not_verified",
            "verified_internal_fact_ref_count": len(verified_fact_refs),
            "unverified_fact_ref_count": max(0, len(fact_ref_rows) - len(verified_fact_rows)),
            "distinct_verified_fact_refs": verified_fact_refs,
            "shared_verified_fact_refs": shared_fact_refs,
            "units_with_verified_fact_refs": sorted({ev["unit_id"] for ev in verified_fact_rows}),
            "supplier_independence_state": "unknown_not_authenticated",
            "source_origin_authentication": "not_connected",
            "note": "只验证公开fact_ref与本地已存储事实快照的SHA-256内容一致性；存储层不可变性未验证；不认证供应商/采集器身份或原始来源真实性",
        }

        # ---- divergence / opposing evidence ----
        doubt_units = sorted(x["unit_id"] for x in doubt_map.get(symbol, []))
        opposing_reasons = [x["reason"] for x in doubt_map.get(symbol, []) if x.get("reason")]
        risks = sorted({r for ev in qualified_evidence for r in ev["risks"] if isinstance(r, str)})
        invalid_conditions = sorted({c for ev in qualified_evidence
                                     for c in ev["invalid_conditions"] if isinstance(c, str)})
        observe_units = sorted(
            u for u in qualified_units
            if not any(ev["unit_id"] == u and ev["box"] in STRONG_BOXES for ev in qualified_evidence)
        )
        observe_reasons = [ev["reason"] for ev in qualified_evidence
                           if ev["stance"] == "observe" and ev.get("reason")]
        divergence = {
            "doubt_units": doubt_units,
            "opposing_reasons": opposing_reasons,
            "observe_only_units": observe_units,
            "observe_reasons": observe_reasons,
            "risks": risks,
            "invalid_conditions": invalid_conditions,
            "note": "保留反对意见与失效条件，不覆盖、不否决上游结论",
        }

        fund = fund_map.get(symbol, {
            "attitude": "not_observed", "sustained": None,
            "evidence_tier": None, "window_status": None, "source_unit": None,
        })
        if fusion_map:
            fusion = fusion_map.get(symbol)
            fund["fusion"] = {
                "state": "observed" if fusion else "not_observed",
                "fund_fact_attitude": (fusion or {}).get("fund_fact_attitude"),
                "source_independence": (fusion or {}).get("source_independence"),
                "evidence_completeness": (fusion or {}).get("evidence_completeness"),
                "risk_gaps": (fusion or {}).get("risk_gaps"),
                "rule_id": "U13_FUND_ATTITUDE_FUSION_VIEW_001",
                "does_not_change_attitude": True,
                "is_gate": False,
                "note": ("并列只读资金证据，不改 attitude 主判定；"
                         "U13 已发布输出与 fund_flow_daily 事实同源，不重复计为独立证据"),
            }
        news = _news_support(documents, symbol)
        shape = _price_shape(facts_dir, symbol, name, data_date)

        matched_themes: list[str] = []
        matched_boards: list[str] = []
        for unit in units:
            for line in main_lines.get(unit, []):
                if line in hot_scores and line not in matched_themes:
                    matched_themes.append(line)
                if line in board_scores and line not in matched_boards:
                    matched_boards.append(line)
        matched_themes.sort()
        matched_boards.sort()
        theme_heat = {
            "state": "matched" if matched_themes else "not_observed",
            "matched_main_lines": matched_themes,
            "hot_scores": {k: hot_scores[k] for k in matched_themes},
            "unit_level_only": True, "attribution": ATTRIBUTION,
        }
        sector_move = {
            "state": "matched" if matched_boards else "not_observed",
            "matched_main_lines": matched_boards,
            "board_chg_pct": {k: board_scores[k] for k in matched_boards},
            "unit_level_only": True, "attribution": ATTRIBUTION,
        }

        risk_gaps: list[str] = []
        if si_state == "unknown":
            risk_gaps.append("来源字段缺失：证据来源独立性 UNKNOWN")
        if fund.get("attitude") in (None, "not_observed", "insufficient_data"):
            risk_gaps.append("资金态度窗口缺失或不完整：insufficient_data/not_observed，不代理补齐")
        if news["state"] == "not_observed":
            risk_gaps.append("无个股公告线索：消息面 not_observed")
        if "missing" in news["published_at_state"]:
            risk_gaps.append("公告 published_at=missing：无权威发布时间，不推断消息时点")
        if not shape["available"]:
            risk_gaps.append("无已发布 K 线事实：曲线/位置/技术形态 UNKNOWN")
        if not matched_themes:
            risk_gaps.append("单元主线与 U11 hot 无精确同名：题材热度 not_observed")
        if not matched_boards:
            risk_gaps.append("单元主线与 U05 top_boards 无精确同名：板块异动 not_observed")

        if len(qualified_units) >= 2 and si_state == "independent_with_some_shared" \
                and fund.get("attitude") == "fund_backed" and shape["available"]:
            completeness = "multi_unit_independent_sources_with_fund_and_shape"
        elif len(qualified_units) >= 2 and si_state == "independent_with_some_shared":
            completeness = "multi_unit_partial_independence"
        elif len(qualified_units) >= 2 and si_state == "partial_independence":
            completeness = "multi_unit_partial_independence"
        elif len(qualified_units) >= 2 and si_state == "shared_source_only":
            completeness = "multi_unit_shared_sources_only"
        elif len(units) >= 2:
            completeness = "multi_unit_unknown_sources"
        else:
            completeness = "single_unit_only"

        item = {
            "symbol": symbol,
            "name": name,
            "unit_count": len(units),
            "units": units,
            "schema_qualified_unit_count": len(qualified_units),
            "unqualified_unit_ids": sorted(set(units) - set(qualified_units)),
            "strong_units": strong_units,
            "formal_unit_count": len(strong_units),
            "schema_qualified_strong_unit_count": len(strong_units),
            "schema_qualified_strong_unit_ids": strong_units,
            "formal_unit_ids": strong_units,
            "formal_unit_count_is_role_qualified": False,
            "formal_unit_count_note": "结构合格强票箱计数；最终U31正式单元数还须应用权威manifest中的独立业务/研究角色资格",
            "observation_only_units": observe_units,
            "boxes_by_unit": boxes_by_unit,
            "unit_evidence": evidence,
            "source_independence": source_independence,
            "fact_lineage": fact_lineage,
            "divergence": divergence,
            "fund_support": fund,
            "news_support": news,
            "theme_heat": theme_heat,
            "sector_move": sector_move,
            "price_response": {"state": "not_observed",
                               "note": "U30 未注册/无公开输出；价格响应矩阵 UNKNOWN"},
            "price_shape": shape,
            "risk_gaps": risk_gaps,
            "evidence_completeness": completeness,
            "evidence_completeness_note": "描述性结构标签，不是分数、等级、排名或阈值",
        }
        if view_maps:
            item["fusion_evidence"] = _fusion_evidence_for(symbol, view_maps)
        items.append(item)

    # Descriptive counts only, never a ranking or score table.
    resonance_candidates = sorted(
        i["symbol"] for i in items
        if i.get("formal_unit_count", 0) >= 2
        and i["source_independence"]["state"] in
        ("independent_with_some_shared", "partial_independence", "shared_source_only")
        and not i["divergence"]["doubt_units"]
    )
    summary = {
        "symbols_in_matrix": len(items),
        "units_loaded": len(meta["units_loaded"]),
        "multi_unit_symbols": sum(1 for i in items if i["unit_count"] >= 2),
        "formal_multi_unit_symbols": sum(1 for i in items
                                         if i.get("formal_unit_count", 0) >= 2),
        "formal_multi_unit_symbols_are_role_qualified": False,
        "strong_unit_symbols": sum(1 for i in items if i["strong_units"]),
        "independent_source_symbols": sum(1 for i in items
                                         if i["source_independence"]["state"]
                                         == "independent_with_some_shared"),
        "shared_source_only_symbols": sum(1 for i in items
                                         if i["source_independence"]["state"] == "shared_source_only"),
        "declared_reference_diversity_symbols": sum(
            1 for i in items if i["source_independence"]["declared_reference_state"]
            in {"independent_with_some_shared", "partial_independence"}),
        "declared_shared_reference_symbols": sum(
            1 for i in items if i["source_independence"]["declared_reference_state"]
            == "shared_source_only"),
        "symbols_with_verified_internal_fact_refs": sum(
            1 for i in items if i["fact_lineage"]["verified_internal_fact_ref_count"] > 0),
        "symbols_with_shared_verified_fact_refs": sum(
            1 for i in items if i["fact_lineage"]["shared_verified_fact_refs"]),
        "unknown_source_symbols": sum(1 for i in items
                                     if i["source_independence"]["state"] == "unknown"),
        "with_fund_support_symbols": sum(1 for i in items
                                        if i["fund_support"].get("attitude") == "fund_backed"),
        "with_news_clue_symbols": sum(1 for i in items
                                     if i["news_support"]["state"] != "not_observed"),
        "with_theme_match_symbols": sum(1 for i in items if i["theme_heat"]["matched_main_lines"]),
        "with_sector_match_symbols": sum(1 for i in items if i["sector_move"]["matched_main_lines"]),
        "with_price_shape_symbols": sum(1 for i in items if i["price_shape"]["available"]),
        "with_divergence_symbols": sum(1 for i in items if i["divergence"]["doubt_units"]),
        "resonance_candidate_symbols": resonance_candidates,
        "resonance_candidate_count": len(resonance_candidates),
        "fund_backed_resonance_rows": sum(
            1 for i in items if i["symbol"] in resonance_candidates
            and i["fund_support"].get("attitude") == "fund_backed"),
        "no_sufficient_resonance": len(resonance_candidates) == 0,
        "note": ("均为描述性计数与并列枚举，无加权、无总分、无排名、无投票；"
                 "formal_unit_count仅为结构合格强票箱单元数，未应用业务角色资格；"
                 "resonance_candidate_symbols 是待二次审核的跨单元重合观察行，"
                 "不是筛选结果、不是推荐名单、不构成买卖建议"),
    }
    result["summary"] = summary
    result["items"] = items
    result["fusion_views"]["matched_item_rows"] = sum(
        1 for i in items
        if any(v["state"] == "observed"
               for v in (i.get("fusion_evidence") or {}).values()))
    result["no_sufficient_resonance_statement"] = (
        "无充分共振候选：本轮并列证据未形成满足条件的跨单元候选；不凑数、不强行输出特别推荐，"
        "也不代表资金不认可、消息不存在或上游单元判断错误"
        if summary["no_sufficient_resonance"] else
        "已并列枚举待二次审核的跨单元重合观察行（按 symbol 字典序，非排名、非推荐、非筛选结果、非买卖建议）"
    )

    if cases_path is not None and cases_path.exists():
        from ci.unit_consensus_audit import CONSENSUS_MIN_UNITS, build_consensus, load_cases
        consensus = build_consensus(load_cases(cases_path), min_units=CONSENSUS_MIN_UNITS)
        result["case_consensus_crosscheck"] = {
            "tool": consensus["tool"], "total_cases": consensus["total_cases"],
            "groups": consensus["groups"], "consensus_groups": consensus["consensus_groups"],
            "consensus_min_units": consensus["consensus_min_units"],
            "note": "U26 历史案例共识仅作交叉对照，不与当日公开输出混算、不参与任何计数或排列",
        }
    else:
        result["case_consensus_crosscheck"] = {"state": "not_provided", "note": "未提供 U26 案例库"}
    return result


def attach_u31_unit_convergence(
    matrix: dict[str, Any],
    registry_manifest: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Attach read-only U31 assessments using the live governance manifest.

    This reads registry/governance sources only. It does not run units, schedules,
    workflows, or write runtime state. Missing risk authentication and raw-source
    lineage remain UNKNOWN and do not block matrix generation.
    """
    if registry_manifest is None:
        from ci.governance_manifest import build_manifest
        registry_manifest = build_manifest()
    from core.u31_matrix_decision_adapter import evaluate_u31_matrix_candidates

    assessment = evaluate_u31_matrix_candidates(matrix, registry_manifest)
    summary = {
        "manifest_state": "verified" if assessment.get("status") == "candidate_assessed"
                          else assessment.get("status", "unknown"),
        "registered_unit_count": registry_manifest.get("unit_count")
                                  if isinstance(registry_manifest, dict) else None,
        "formal_ticket_eligible_unit_ids": (
            registry_manifest.get("u31_eligibility_summary", {}).get(
                "formal_ticket_eligible_unit_ids", []
            ) if isinstance(registry_manifest, dict) else []
        ),
        "consistency": registry_manifest.get("consistency", {})
                       if isinstance(registry_manifest, dict) else {},
        "candidate_count": assessment.get("candidate_count", 0),
        "special_pending_risk_review_count": sum(
            1 for row in assessment.get("candidates", [])
            if row.get("tier") == "special_pending_risk_review"
        ),
        "special_count": sum(
            1 for row in assessment.get("candidates", [])
            if row.get("tier") == "special"
        ),
        "not_recommended_count": sum(
            1 for row in assessment.get("candidates", [])
            if row.get("tier") == "not_recommended"
        ),
        "raw_source_lineage": "unknown_not_inferred",
        "risk_review_authentication": "not_connected_pending",
        "read_only": True,
        "upstream_modified": False,
        "score_calculated": False,
        "ranking": False,
    }
    matrix["u31_convergence"] = {**assessment, "governance_summary": summary}
    return matrix


def markdown_report(result: dict[str, Any]) -> str:
    lines = [
        "# U31 跨单元共振｜只读并列证据矩阵（非评分、非排名、非推荐）",
        "",
        f"- 状态：`{result['status']}`；日期：`{result.get('data_date')}`；"
        f"审核滞后（仅元数据）：`{result.get('review_lag_hours')}`",
        f"- 治理：`composite_score=False` / `ranking=False` / `vote=False` / "
        f"`adjudication=none` / `non_gate=True` / `registered=False` / `deployed=False`",
        f"- 排列：`{GOVERNANCE['ordering']}`",
        f"- 推荐票到达（M-00，仅描述）：`{result['ticket_arrival']['state']}`，"
        f"已接到 {result['ticket_arrival']['received_declared_prefix_count']}/"
        f"{result['ticket_arrival']['declared_prefix_count']}；"
        f"`review_eligible={result['ticket_arrival']['review_eligible']}`"
        "（非门禁、不触发评分、票未到齐不等待/不催办/不阻塞/不凑数）",
        "",
    ]
    if result["status"] != "matrix_ready":
        lines.append(f"未形成证据矩阵：{result['status']}（bounded 状态，不臆造数据）")
        return "\n".join(lines) + "\n"
    s = result["summary"]
    lines += [
        "## 描述性计数（不是评分表）",
        "",
        f"标的 {s['symbols_in_matrix']} / 多单元 {s['multi_unit_symbols']} / "
        f"已认证来源独立 {s['independent_source_symbols']} / 来源身份未知 {s['unknown_source_symbols']} / "
        f"声明引用多样标的 {s['declared_reference_diversity_symbols']} / "
        f"声明引用同源标的 {s['declared_shared_reference_symbols']} / "
        f"已核验内部事实引用标的 {s['symbols_with_verified_internal_fact_refs']}",
        f"资金支撑 {s['with_fund_support_symbols']} / 消息线索 {s['with_news_clue_symbols']} / "
        f"题材命中 {s['with_theme_match_symbols']} / 板块命中 {s['with_sector_match_symbols']} / "
        f"K线形态 {s['with_price_shape_symbols']} / 分歧 {s['with_divergence_symbols']}",
        "",
        f"> {result['no_sufficient_resonance_statement']}",
        "",
        "## 并列证据（按 symbol 字典序，非排名）",
        "",
        "| symbol | 名称 | 单元数 | 来源独立性 | 内部事实引用 | 资金态度 | 消息面 | 题材/板块 | K线形态 | 分歧 | 结构描述 |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for i in result["items"]:
        lines.append(
            f"| {i['symbol']} | {i['name'] or '-'} | {i['unit_count']} | "
            f"{i['source_independence']['state']} | {i['fact_lineage']['state']} | "
            f"{i['fund_support'].get('attitude')} | "
            f"{i['news_support']['state']} | "
            f"{len(i['theme_heat']['matched_main_lines'])}/{len(i['sector_move']['matched_main_lines'])} | "
            f"{i['price_shape']['state']} | {len(i['divergence']['doubt_units'])} | "
            f"{i['evidence_completeness']} |"
        )
    convergence = result.get("u31_convergence")
    if isinstance(convergence, dict):
        summary = convergence.get("governance_summary", {})
        lines += [
            "",
            "## U31正式单元资格评估（只读候选，非排名）",
            "",
            f"注册单元 {summary.get('registered_unit_count', 'UNKNOWN')} / "
            f"资格候选 {len(summary.get('formal_ticket_eligible_unit_ids', []))} / "
            f"本轮标的 {summary.get('candidate_count', 0)} / "
            f"待风险复核特别推荐 {summary.get('special_pending_risk_review_count', 0)}",
            f"来源lineage：{summary.get('raw_source_lineage', 'UNKNOWN')}；"
            f"风险审核认证：{summary.get('risk_review_authentication', 'UNKNOWN')}",
            "",
            "| 标的 | 正式触发单元数 | 正式触发单元 | U31状态 |",
            "|---|---:|---|---|",
        ]
        for candidate in convergence.get("candidates", []):
            lines.append(
                f"| {candidate.get('symbol')} | {candidate.get('formal_unit_count', 0)} | "
                f"{', '.join(candidate.get('formal_unit_ids', [])) or '-'} | "
                f"{candidate.get('tier', 'unknown')} |"
            )
    lines += ["", "## 边界", ""]
    lines += ["- " + x for x in result["limitations"]]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="U31 cross-unit parallel evidence matrix (read-only prototype).")
    parser.add_argument("--outputs-dir", type=Path, default=DEFAULT_OUTPUTS)
    parser.add_argument("--facts-dir", type=Path, default=None)
    parser.add_argument("--data-date", default=None,
                        help="caller-verified YYYY-MM-DD; never inferred from the clock")
    parser.add_argument("--cases", type=Path, default=None)
    parser.add_argument("--fund-fusion", type=Path, default=None,
                        help="optional read-only U13 fund-attitude fusion view JSON; "
                             "never a gate, never changes the attitude verdict")
    parser.add_argument("--fusion-view", action="append", default=None,
                        metavar="uXX=PATH",
                        help="optional read-only fusion view of ANY u01-u30 unit "
                             "(general contract M-18); repeatable, parallel only, "
                             "never a gate, never changes any unit's selection")
    parser.add_argument("--review-lag-hours", type=int, default=None,
                        help="caller-declared metadata only; no clock, no cron, no scheduling")
    parser.add_argument(
        "--evaluate-convergence", action="store_true",
        help="attach read-only unit eligibility assessments using the live governance manifest",
    )
    parser.add_argument("--format", choices=("json", "markdown"), default="json")
    parser.add_argument("--output", type=Path, default=None,
                        help="optional local report path; default stdout only")
    args = parser.parse_args(argv)
    result = build_matrix(args.outputs_dir, args.data_date, args.facts_dir,
                          args.cases, args.review_lag_hours, args.fund_fusion,
                          args.fusion_view)
    if args.evaluate_convergence:
        result = attach_u31_unit_convergence(result)
    text = (json.dumps(result, ensure_ascii=False, indent=2)
            if args.format == "json" else markdown_report(result))
    if args.output is not None:
        args.output.write_text(text, encoding="utf-8")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
