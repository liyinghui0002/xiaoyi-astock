#!/usr/bin/env python3
"""Read-only audit: compare multi-AI recommendations with Xiaoyi unit outputs.

阶段4 第6项。读 data/multi_ai_pool/recommendations.jsonl 与 shared_pool 公开输出，
按 (unit_id, data_date, symbol) 比较 box 集合，输出 agreement / ai_only / xiaoyi_only。

只读：不裁决优劣、不改策略/阈值、不下单、不推通知。
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from core import multi_ai_pool  # noqa: E402
from core import pool  # noqa: E402

BOXES = ("recommend", "candidate", "watch", "pending")

# ---- 段 76 / MULTI_AI_COMPARE_INDEPENDENCE_LAYERING_001 ----
# 只消费已生成的对比报告 dict 与调用方显式提供的标注 dict；不做任何 IO/网络/时钟调用。
INDEPENDENCE_CLASSES = ("INDEPENDENT", "NON_BLIND", "COPIED_REFERENCE", "UNVERIFIED")
PROVENANCE_CLASSES = ("main_system_output_extraction", "independent_inference", "unknown")
OUTCOME_HORIZONS = ("T+1", "T+3", "T+5", "T+10")
MANIFEST_KEYS = ("ai_independence", "locked_at", "revealed_at", "outcomes", "provenance")
LAYERING_STATES = (
    "invalid_report",
    "manifest_not_supplied",
    "manifest_shape_invalid",
    "unverified_or_copied_only",
    "independent_subset_declared",
    "mixed_independence_classes",
)
REVEAL_STATES = (
    "reveal_evidence_not_supplied",
    "reveal_shape_invalid",
    "locked_before_reveal_declared",
    "reveal_order_unverified",
)
OUTCOME_STATES = (
    "outcome_data_not_supplied",
    "outcome_shape_invalid",
    "outcome_data_declared_unverified",
)
LAYERING_NOTES = {
    "invalid_report": "报告不是 build_comparison 形态或缺少 counts，fail closed 不作分层",
    "manifest_not_supplied": "调用方未提供独立性标注，一律不混算、不推断独立性",
    "manifest_shape_invalid": "标注形状非法（未知键/非法 ai_id/非法类别/格式错误），fail closed",
    "unverified_or_copied_only": "全部已标注类别为 UNVERIFIED/COPIED_REFERENCE，同源抽取不得作为独立共识样本",
    "independent_subset_declared": "仅调用方显式声明 INDEPENDENT/NON_BLIND 子集；声明不等于已核验独立推演或盲测",
    "mixed_independence_classes": "已标注类别混合；分组统计仅供分层观察，不得混算为多 AI 共识证据",
}
REVEAL_NOTES = {
    "reveal_evidence_not_supplied": "未提供锁定/揭盲时间，揭盲时序不成立",
    "reveal_shape_invalid": "时间格式非法或不可解析，揭盲时序 fail closed",
    "locked_before_reveal_declared": "显式标注显示锁定早于揭盲，仅为声明顺序，不代表揭盲已核验",
    "reveal_order_unverified": "时间顺序不满足先锁定后揭盲，或无法判定，不宣称揭盲完成",
}
OUTCOME_NOTES = {
    "outcome_data_not_supplied": "未提供 T+1/T+3/T+5/T+10 后续表现显式声明，不臆造行情或收益",
    "outcome_shape_invalid": "后续表现声明形状非法（未知窗口/非布尔值），fail closed",
    "outcome_data_declared_unverified": "仅有调用方显式声明的窗口标记，未核验、不计算收益、不宣称表现结论",
}
LAYERING_HINTS = {
    "invalid_report": "先用 build_comparison 生成标准报告再调用分层",
    "manifest_not_supplied": "由调用方显式提供已核实的 ai_independence 标注；缺省保持 UNVERIFIED 口径",
    "manifest_shape_invalid": "按 MANIFEST_KEYS / AI_ID_RE / INDEPENDENCE_CLASSES 收紧标注后重试",
    "unverified_or_copied_only": "维持 README 的 main_system_output_extraction 口径，不把 154 条同源记录当独立样本",
    "independent_subset_declared": "仅作分层观察；独立推演/盲测须另走身份认证与证据核验流程",
    "mixed_independence_classes": "按 by_independence 分组观察，不合并 counts、不改对比结论",
}
INVALID_MANIFEST_SENTINEL = {"__invalid_layering_manifest__": True}


def _xiaoyi_boxes(unit_id: str, data_date: str, mode: str = "normal") -> dict[str, set[str]]:
    """symbol -> boxes from the unit's latest public output for that data_date."""
    records = pool.read_output_history(unit_id, mode=mode, limit=50)
    result: dict[str, set[str]] = {}
    for record in reversed(records):
        if str(record.get("data_date") or "") != data_date:
            continue
        payload = record.get("payload") or {}
        boxes = payload.get("public_boxes") if isinstance(payload.get("public_boxes"), dict) else payload
        for box in BOXES:
            items = boxes.get(box)
            if not isinstance(items, list):
                continue
            for item in items:
                if isinstance(item, dict) and item.get("symbol"):
                    result.setdefault(str(item["symbol"]), set()).add(box)
        break
    return result


def _parse_iso_time(value: Any):
    """纯解析已核实时间字符串；无时钟、不取当前时间。"""
    if not isinstance(value, str) or not multi_ai_pool.ISO_TIME_RE.fullmatch(value):
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def _validate_layering_manifest(manifest: Any) -> dict[str, Any] | None:
    """形状校验：未知键/非法 ai_id/非法类别/非法时间/非法窗口一律 fail closed。"""
    if not isinstance(manifest, dict) or any(k not in MANIFEST_KEYS for k in manifest):
        return None
    ai_independence = manifest.get("ai_independence", {})
    if not isinstance(ai_independence, dict):
        return None
    for key, value in ai_independence.items():
        if not isinstance(key, str) or not multi_ai_pool.AI_ID_RE.fullmatch(key):
            return None
        if value not in INDEPENDENCE_CLASSES:
            return None
    provenance = manifest.get("provenance", "unknown")
    if provenance not in PROVENANCE_CLASSES:
        return None
    for time_key in ("locked_at", "revealed_at"):
        if time_key in manifest and _parse_iso_time(manifest[time_key]) is None:
            return None
    outcomes = manifest.get("outcomes")
    if outcomes is not None:
        if not isinstance(outcomes, dict):
            return None
        for horizon, value in outcomes.items():
            if horizon not in OUTCOME_HORIZONS or not isinstance(value, (bool, type(None))):
                return None
    return {"ai_independence": ai_independence, "provenance": provenance,
            "locked_at": manifest.get("locked_at"), "revealed_at": manifest.get("revealed_at"),
            "outcomes": outcomes}


def _comparison_ai_counts(report: dict[str, Any]) -> dict[str, dict[str, int]]:
    """只统计带 ai_id 的 agreements/ai_only 行；xiaoyi_only 不计入 AI 侧计数。"""
    counts: dict[str, dict[str, int]] = {}
    for section in ("agreements", "ai_only"):
        rows = report.get(section)
        if not isinstance(rows, list):
            continue
        for row in rows:
            if not isinstance(row, dict):
                continue
            ai_id = str(row.get("ai_id") or "")
            if not ai_id:
                continue
            bucket = counts.setdefault(ai_id, {"agreements": 0, "ai_only": 0})
            bucket[section] += 1
    return counts


def comparison_layering_attribution(report: dict[str, Any],
                                    layering_manifest: dict[str, Any] | None = None
                                    ) -> dict[str, Any]:
    """段 76：纯内容判定，不读文件、不联网、无时钟、不重复解析共享池。

    layering_manifest 只能由调用方显式提供；缺省即 manifest_not_supplied，
    绝不从文风/评分/推荐差异反推独立性（云仓 shared_pool/README.md 契约）。
    """
    result: dict[str, Any] = {
        "rule": "MULTI_AI_COMPARE_INDEPENDENCE_LAYERING_001",
        "scope": "read_only_comparison_layering",
        "state": "invalid_report",
        "reveal_state": "reveal_evidence_not_supplied",
        "outcome_state": "outcome_data_not_supplied",
        "by_independence": {},
        "declared_ai_ids": [],
        "undeclared_ai_ids": [],
        "provenance": "unknown",
        "outcome_horizons_declared": [],
        "independence_verified": False,
        "independent_inference_claimed": False,
        "blind_test_claimed": False,
        "counts_are_consensus_evidence": False,
        "votes": False,
        "writes_recommendations": False,
        "changes_shared_pool": False,
        "overrides_unit_output": False,
        "fetches_market_data": False,
        "asserts_performance": False,
        "outcome_verified": False,
        "triggers_schedule": False,
        "non_gate": True,
    }
    ai_counts = _comparison_ai_counts(report) if isinstance(report, dict) else {}
    if not isinstance(report, dict) or not isinstance(report.get("counts"), dict):
        result["notes"] = {"layering": LAYERING_NOTES["invalid_report"],
                           "reveal": REVEAL_NOTES["reveal_evidence_not_supplied"],
                           "outcome": OUTCOME_NOTES["outcome_data_not_supplied"]}
        result["next_check_hint"] = LAYERING_HINTS["invalid_report"]
        return result

    if layering_manifest is None:
        result["state"] = "manifest_not_supplied"
        result["undeclared_ai_ids"] = sorted(ai_counts)
        result["notes"] = {"layering": LAYERING_NOTES["manifest_not_supplied"],
                           "reveal": REVEAL_NOTES["reveal_evidence_not_supplied"],
                           "outcome": OUTCOME_NOTES["outcome_data_not_supplied"]}
        result["next_check_hint"] = LAYERING_HINTS["manifest_not_supplied"]
        return result

    normalized = _validate_layering_manifest(layering_manifest)
    if normalized is None:
        result["state"] = "manifest_shape_invalid"
        result["reveal_state"] = "reveal_shape_invalid"
        result["outcome_state"] = "outcome_shape_invalid"
        result["undeclared_ai_ids"] = sorted(ai_counts)
        result["notes"] = {"layering": LAYERING_NOTES["manifest_shape_invalid"],
                           "reveal": REVEAL_NOTES["reveal_shape_invalid"],
                           "outcome": OUTCOME_NOTES["outcome_shape_invalid"]}
        result["next_check_hint"] = LAYERING_HINTS["manifest_shape_invalid"]
        return result

    declared = normalized["ai_independence"]
    by_independence = {c: {"ai_ids": [], "agreements": 0, "ai_only": 0}
                       for c in INDEPENDENCE_CLASSES}
    declared_ids: list[str] = []
    undeclared: list[str] = []
    for ai_id in sorted(ai_counts):
        if ai_id not in declared:
            undeclared.append(ai_id)
            continue
        declared_ids.append(ai_id)
        bucket = by_independence[declared[ai_id]]
        bucket["ai_ids"].append(ai_id)
        bucket["agreements"] += ai_counts[ai_id]["agreements"]
        bucket["ai_only"] += ai_counts[ai_id]["ai_only"]
    classes = {declared[ai_id] for ai_id in declared_ids}
    if not classes or classes <= {"UNVERIFIED", "COPIED_REFERENCE"}:
        state = "unverified_or_copied_only"
    elif classes <= {"INDEPENDENT", "NON_BLIND"}:
        state = "independent_subset_declared"
    else:
        state = "mixed_independence_classes"

    locked = _parse_iso_time(normalized["locked_at"])
    revealed = _parse_iso_time(normalized["revealed_at"])
    if locked is None or revealed is None:
        reveal_state = "reveal_evidence_not_supplied"
    elif (locked.tzinfo is None) != (revealed.tzinfo is None):
        reveal_state = "reveal_shape_invalid"
    elif locked < revealed:
        reveal_state = "locked_before_reveal_declared"
    else:
        reveal_state = "reveal_order_unverified"

    outcomes = normalized["outcomes"]
    if outcomes is None:
        outcome_state = "outcome_data_not_supplied"
        horizons: list[str] = []
    else:
        outcome_state = "outcome_data_declared_unverified"
        horizons = sorted(k for k, v in outcomes.items() if v is True)

    result.update({
        "state": state,
        "reveal_state": reveal_state,
        "outcome_state": outcome_state,
        "by_independence": by_independence,
        "declared_ai_ids": declared_ids,
        "undeclared_ai_ids": undeclared,
        "provenance": normalized["provenance"],
        "outcome_horizons_declared": horizons,
        "notes": {"layering": LAYERING_NOTES[state],
                  "reveal": REVEAL_NOTES[reveal_state],
                  "outcome": OUTCOME_NOTES[outcome_state]},
        "next_check_hint": LAYERING_HINTS[state],
    })
    return result


def build_comparison(ai_rows: list[dict[str, Any]], mode: str = "normal",
                     layering_manifest: dict[str, Any] | None = None) -> dict[str, Any]:
    ai_by_key: dict[tuple[str, str, str], dict[str, set[str]]] = defaultdict(lambda: defaultdict(set))
    for row in ai_rows:
        unit_id = str(row.get("unit_id") or "")
        data_date = str(row.get("data_date") or "")
        symbol = str(row.get("symbol") or "")
        box = str(row.get("box") or "")
        ai_id = str(row.get("ai_id") or "")
        if not (unit_id and data_date and symbol and box and ai_id):
            continue
        ai_by_key[(unit_id, data_date, symbol)][ai_id].add(box)

    agreements: list[dict[str, Any]] = []
    ai_only: list[dict[str, Any]] = []
    xiaoyi_only: list[dict[str, Any]] = []
    unit_dates = sorted({(u, d) for (u, d, _s) in ai_by_key})
    for unit_id, data_date in unit_dates:
        xy_map = _xiaoyi_boxes(unit_id, data_date, mode=mode)
        symbols = sorted({s for (u, d, s) in ai_by_key if (u, d) == (unit_id, data_date)}
                         | set(xy_map))
        for symbol in symbols:
            by_ai = ai_by_key.get((unit_id, data_date, symbol), {})
            xy = xy_map.get(symbol, set())
            if not by_ai:
                xiaoyi_only.append({"unit_id": unit_id, "data_date": data_date,
                                    "symbol": symbol, "ai_id": None, "ai_boxes": [],
                                    "xiaoyi_boxes": sorted(xy), "boxes": sorted(xy)})
                continue
            for ai_id, boxes in sorted(by_ai.items()):
                shared = sorted(boxes & xy)
                only_ai = sorted(boxes - xy)
                only_xy = sorted(xy - boxes)
                row = {"unit_id": unit_id, "data_date": data_date, "symbol": symbol,
                       "ai_id": ai_id, "ai_boxes": sorted(boxes),
                       "xiaoyi_boxes": sorted(xy)}
                if shared:
                    agreements.append({**row, "shared_boxes": shared})
                if only_ai:
                    ai_only.append({**row, "boxes": only_ai})
                if only_xy and not shared:
                    xiaoyi_only.append({**row, "boxes": only_xy})
    result = {
        "tool": "multi_ai_compare_audit",
        "scope": "read_only_comparison",
        "note": "只读对比：不裁决优劣、不改策略/阈值、不下单、不推通知",
        "ai_records": len(ai_rows),
        "agreements": agreements,
        "ai_only": ai_only,
        "xiaoyi_only": xiaoyi_only,
        "counts": {
            "agreements": len(agreements),
            "ai_only": len(ai_only),
            "xiaoyi_only": len(xiaoyi_only),
        },
    }
    if layering_manifest is not None:
        # 段 76: annotation only. counts/agreements/ai_only/xiaoyi_only 逐字不变。
        result["independence_layering"] = comparison_layering_attribution(
            result, layering_manifest)
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Multi-AI vs Xiaoyi comparison (read-only).")
    parser.add_argument("--mode", default="normal", choices=("normal", "test"))
    parser.add_argument("--layering-manifest", default=None,
                        help="Caller-supplied already-verified independence/reveal/outcome "
                             "annotation JSON; omitting it yields manifest_not_supplied, "
                             "never a guess and never a remote fetch.")
    args = parser.parse_args(argv)
    rows = multi_ai_pool.read_recommendations(mode=args.mode, limit=100000)
    manifest = None
    if args.layering_manifest:
        try:
            manifest = json.loads(Path(args.layering_manifest).read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            manifest = INVALID_MANIFEST_SENTINEL
    result = build_comparison(rows, mode=args.mode, layering_manifest=manifest)
    if not rows:
        result["status"] = "no_data"
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
