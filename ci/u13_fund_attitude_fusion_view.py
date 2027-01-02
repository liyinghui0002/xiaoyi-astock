#!/usr/bin/env python3
"""U13 read-only fund-attitude fusion view (all-dimension, no gate).

Owner 2027-01-01 08:57 +08 asked to extend work to upstream units that U31
needs: "对于U31需要的，你可以扩展同步到其他单元，比如U31需要资金验证，但是
资金小单元目前还没做到，那你可以先帮其按这个小单元的设定综合全盘融合设定，
去完善".

This view consolidates U13's *own* existing setting (``U13-U08-U09`` unit
blueprint, ``U13_FUND_FACT_QUALITY_CONTRACT.md`` and the
``core.fund_attitude`` single semantics source) into one read-only parallel
fund-evidence view:

* U13's published ``active`` rows with ``flow_windows`` (already produced);
* the latest already-published ``fund_flow_daily`` shared fact, classified by
  ``core.fund_attitude.build_symbol_attitudes`` (existing single source,
  reusing ``units.u13_fund_flow_windows.aggregate_fund_flow_windows``);
* U13 time-evidence fields (``source_time_quality`` / ``source_available_at`` /
  ``collected_at``) and the ``quality`` freshness counters;
* U13 board-flow alignment semantics via
  ``core.fund_attitude.classify_sector_flow_alignment`` (annotation only).

It NEVER writes back, NEVER changes U13 selection / scores / thresholds /
scheduling, NEVER becomes a prerequisite for U31 or any other unit, NEVER
ranks, scores or votes. UNKNOWN is never padded with zero. Zero network, zero
clock dependency; the opt-in window audit reads only the versioned local calendar for the requested historical data_date. No registry / schedule / cron changes.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import gzip
import json
import sys
from pathlib import Path
from typing import Any

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

RULE_ID = "U13_FUND_ATTITUDE_FUSION_VIEW_001"
DEFAULT_OUTPUTS = _REPO_ROOT / "data" / "shared_pool" / "outputs"
DEFAULT_FACTS = _REPO_ROOT / "data" / "shared_pool" / "facts"
U13_UNIT = "u13_fund_flow"
FACT_KIND = "fund_flow_daily"

FUSION_STATES = (
    "date_unspecified", "invalid_date", "no_fund_fact", "fusion_ready",
)

GOVERNANCE = {
    "rule_id": RULE_ID,
    "unit_scope": U13_UNIT,
    "scope": "read_only_u13_fund_attitude_fusion_view",
    "composite_score": False,
    "weighted_sum": False,
    "ranking": False,
    "vote": False,
    "non_gate": True,
    "fail_open": True,
    "adjudication": "none",
    "ordering": "symbol_lexicographic_stable_not_ranking",
    "writes_upstream": False,
    "writes_runtime": False,
    "modifies_u13_selection": False,
    "not_a_u31_prerequisite": True,
    "registry_entry_created": False,
    "scheduled": False,
    "deployed": False,
    "pit_eligible_claim": False,
    "blueprint_source": ("docs/unit_blueprints/U13-U08-U09-fund-price-chip-research.md "
                         "+ docs/U13_FUND_FACT_QUALITY_CONTRACT.md"),
}

LIMITATIONS = (
    "只读融合视图，不是 U13 单元实现、不改 U13 选票/评分/候选/推荐状态/策略参数/阈值/调度，不部署、不构成买卖建议",
    "资金态度单一语义源为 core.fund_attitude；不新造第二套分类、第二套窗口聚合、第二套板块 taxonomy",
    "U13 已发布 active 行与 fund_flow_daily 公共事实同属一套资金事实体系，标 shared_source_only，不重复计为独立证据",
    "只取 data_date <= --data-date 的最新已发布 fund_flow_daily/<date>/latest.json.gz；knowledge_mode=public_history_reconstruction、source_timestamp_state=missing、pit_eligible_claim=False",
    "窗口不完整一律 insufficient_data，不用量价/换手/VWAP 代理补齐净额窗口，UNKNOWN 不补零",
    "板块资金事实缺失时 classify_sector_flow_alignment 落 sector_flow_unknown，不臆造板块成分映射或净额",
    "time_evidence_tier 等 U13_FUND_FACT_QUALITY_001 新字段在该事实形态下缺失即标 not_observed，不伪造发布时刻",
    "本视图可为 U31 等下游单元提供并列资金证据，但绝不反向成为其前置门槛；U31 是否消费属独立决策",
    "evidence_completeness 是描述性结构标签，不是分数、等级、排名或阈值",
)

COMPLETENESS_LABELS = (
    "u13_and_fact_attitude_observed",
    "fact_attitude_only",
    "u13_attitude_only",
    "insufficient_data_only",
)


def _valid_date(value: Any) -> bool:
    if not isinstance(value, str) or len(value) != 10 or value[4] != "-" or value[7] != "-":
        return False
    try:
        return _dt.date.fromisoformat(value).isoformat() == value
    except ValueError:
        return False


def _load_json(path: Path) -> dict[str, Any] | None:
    try:
        if path.suffix == ".gz":
            with gzip.open(path, "rt", encoding="utf-8") as fh:
                doc = json.load(fh)
        else:
            doc = json.loads(path.read_text(encoding="utf-8"))
        return doc if isinstance(doc, dict) else None
    except (OSError, ValueError, json.JSONDecodeError):
        return None


def _latest_fact(facts_dir: Path, data_date: str) -> tuple[dict[str, Any] | None, dict[str, Any]]:
    """Pick the newest already-published fact with data_date <= caller date."""
    meta: dict[str, Any] = {"fact_candidates": [], "selected_fact": None,
                            "excluded_future": [], "excluded_quality": []}
    if not facts_dir.is_dir():
        return None, meta
    for path in sorted((facts_dir / FACT_KIND).glob("*/latest.json.gz")):
        doc = _load_json(path)
        if doc is None:
            continue
        fact_date = str(doc.get("data_date") or "")
        entry = {"path": str(path), "data_date": fact_date,
                 "quality_status": str((doc.get("quality") or {}).get("status") or "")}
        meta["fact_candidates"].append(entry)
        if not _valid_date(fact_date) or fact_date > data_date:
            meta["excluded_future"].append(entry)
            continue
        if entry["quality_status"] not in ("ok", "partial"):
            meta["excluded_quality"].append(entry)
            continue
        meta["selected_fact"] = entry
    if meta["selected_fact"] is None:
        return None, meta
    return _load_json(Path(meta["selected_fact"]["path"])), meta


def _u13_published(outputs_dir: Path, data_date: str) -> dict[str, Any]:
    out: dict[str, Any] = {"state": "not_observed", "unit_id": U13_UNIT,
                           "rows": [], "date_mismatch": False}
    path = outputs_dir / U13_UNIT / "latest.json"
    doc = _load_json(path) if path.is_file() else None
    if doc is None:
        return out
    if str(doc.get("data_date") or "") != data_date:
        out["date_mismatch"] = True
        return out
    payload = doc.get("payload")
    if not isinstance(payload, dict):
        return out
    rows = payload.get("active")
    out["rows"] = [r for r in rows if isinstance(r, dict)] if isinstance(rows, list) else []
    out["state"] = "observed" if out["rows"] else "published_empty"
    out["run_id"] = doc.get("run_id")
    out["rule_version"] = doc.get("rule_version")
    return out


def _time_evidence(row: dict[str, Any], fact: dict[str, Any]) -> dict[str, Any]:
    quality = fact.get("quality") or {}
    return {
        "time_evidence_tier": row.get("time_evidence_tier") or "not_observed",
        "availability_lower_bound": row.get("availability_lower_bound"),
        "availability_upper_bound": row.get("availability_upper_bound"),
        "source_time_quality": row.get("source_time_quality"),
        "source_available_at": row.get("source_available_at"),
        "collected_at": row.get("collected_at"),
        "quality_status": quality.get("status"),
        "freshness_counts": quality.get("freshness_counts"),
        "knowledge_mode": "public_history_reconstruction",
        "source_timestamp_state": "missing",
        "pit_eligible_claim": False,
        "note": ("采集时间不冒充源端时间；date-only 源不伪造发布时刻；"
                 "事实日期落后时只作历史结构证据"),
    }


def build_window_diagnostics(fact: dict[str, Any], u13: dict[str, Any],
                             data_date: str) -> dict[str, Any]:
    """Read-only per-symbol 3/5/10/20 window audit using the U13 canonical aggregator.

    Scope is the public fund_flow_daily fact universe plus U13's published active
    sample. It cannot enumerate the full private 49-target selection list; a target
    with no fact is only identifiable when it is present in the published active rows.
    """
    from core import calendar
    from units.u13_fund_flow_windows import (aggregate_fund_flow_windows,
                                             invalid_fund_flow_windows)

    records = fact.get("payload") if isinstance(fact.get("payload"), list) else []
    grouped: dict[str, list[dict[str, Any]]] = {}
    for row in records:
        if not isinstance(row, dict):
            continue
        symbol = str(row.get("symbol") or "").strip()
        if symbol:
            grouped.setdefault(symbol, []).append(row)
    active_rows = [r for r in (u13.get("rows") or []) if isinstance(r, dict)]
    active_by_symbol = {str(r.get("symbol") or "").strip(): r
                        for r in active_rows if str(r.get("symbol") or "").strip()}
    symbols = sorted(set(grouped) | set(active_by_symbol))
    as_of = f"{data_date}T23:59:59+08:00"
    expected_days = calendar.expected_completed_trading_days(as_of)
    horizons = ("3", "5", "10", "20")
    statuses = ("complete", "insufficient_data", "unit_unverified",
                "mixed_provider_contract", "calendar_unavailable",
                "invalid_data", "no_fund_fact", "other")
    fact_counts = {h: {s: 0 for s in statuses if s != "no_fund_fact"}
                   for h in horizons}
    active_counts = {h: {s: 0 for s in statuses} for h in horizons}
    items: list[dict[str, Any]] = []
    mismatches: list[dict[str, str]] = []
    for symbol in symbols:
        rows = grouped.get(symbol) or []
        active = active_by_symbol.get(symbol)
        if rows:
            try:
                aggregated = aggregate_fund_flow_windows(
                    rows, as_of, expected_trading_days=expected_days,
                )
            except Exception as exc:  # noqa: BLE001 - audit must retain per-symbol failure
                aggregated = invalid_fund_flow_windows(as_of, type(exc).__name__)
            windows = aggregated.get("windows") or {}
        else:
            windows = {}
        horizon_rows: dict[str, Any] = {}
        for horizon in horizons:
            result = windows.get(horizon) or {}
            status = str(result.get("status") or ("no_fund_fact" if not rows else "other"))
            if status not in statuses:
                status = "other"
            if rows:
                fact_counts[horizon][status] = fact_counts[horizon].get(status, 0) + 1
            if active:
                active_counts[horizon][status] = active_counts[horizon].get(status, 0) + 1
            published_window = ((active or {}).get("flow_windows") or {}).get(horizon) or {}
            published_status = published_window.get("status")
            matches = (published_status == status) if active and rows and published_status else None
            if matches is False:
                mismatches.append({"symbol": symbol, "horizon": horizon,
                                   "published_status": str(published_status),
                                   "recomputed_status": status})
            horizon_rows[horizon] = {
                "status": status,
                "required_trading_days": result.get("required_trading_days"),
                "available_trading_days": result.get("available_trading_days"),
                "missing_trading_days": result.get("missing_trading_days") or [],
                "provider_contract": result.get("provider_contract"),
                "provider_contracts": result.get("provider_contracts"),
                "turnover_missing_days": result.get("turnover_missing_days"),
                "turnover_unit_unverified_days": result.get("turnover_unit_unverified_days"),
                "net_pct_of_turnover_available": result.get("net_pct_of_turnover") is not None,
                "published_status": published_status,
                "published_status_matches_recomputed": matches,
            }
        items.append({"symbol": symbol, "fact_rows": len(rows),
                      "is_published_active": bool(active), "windows": horizon_rows})
    return {
        "status": "window_audit_ready" if expected_days is not None else "calendar_unavailable",
        "data_date": data_date,
        "as_of": as_of,
        "expected_trading_days": len(expected_days) if expected_days is not None else None,
        "fact_record_count": len(records),
        "fact_symbol_count": len(grouped),
        "published_active_row_count": len(active_rows),
        "published_active_symbols_without_fact": sorted(set(active_by_symbol) - set(grouped)),
        "selected_target_list_available": False,
        "scope_note": ("按fund_flow_daily公共事实中的所有symbol逐股审计，并并入U13已发布active样本；"
                       "该事实symbol集合不等于U13本轮49个selected targets，"
                       "未发布且无fact的target无法从只读公共数据命名。"),
        "fact_universe_status_counts": fact_counts,
        "published_active_sample_status_counts": active_counts,
        "published_vs_recomputed_status_mismatch_count": len(mismatches),
        "published_vs_recomputed_status_mismatches": mismatches,
        "items": items,
        "governance": {"read_only": True, "writes_runtime": False,
                       "changes_u13_selection": False, "score": False,
                       "ranking": False, "pit_eligible_claim": False},
    }

def build_view(outputs_dir: Path, facts_dir: Path,
               data_date: str, *, window_diagnostics: bool = False) -> dict[str, Any]:
    result: dict[str, Any] = {
        "tool": "u13_fund_attitude_fusion_view",
        "rule_id": RULE_ID,
        "unit_scope": U13_UNIT,
        "status": "date_unspecified",
        "data_date": data_date,
        "governance": dict(GOVERNANCE),
        "inputs": {},
        "summary": {},
        "items": [],
        "limitations": list(LIMITATIONS),
    }
    if not _valid_date(data_date):
        result["status"] = "invalid_date" if data_date else "date_unspecified"
        return result

    fact, fact_meta = _latest_fact(facts_dir, data_date)
    u13 = _u13_published(outputs_dir, data_date)
    result["inputs"] = {
        "outputs_dir": str(outputs_dir),
        "facts_dir": str(facts_dir),
        "fact_kind": FACT_KIND,
        "fact_candidates": fact_meta["fact_candidates"],
        "selected_fact": fact_meta["selected_fact"],
        "excluded_future": fact_meta["excluded_future"],
        "excluded_quality": fact_meta["excluded_quality"],
        "u13_output_state": u13["state"],
        "u13_date_mismatch": u13["date_mismatch"],
        "u13_published_rows": len(u13["rows"]),
        "fact_records": len(fact.get("payload") or []) if fact else 0,
    }
    if fact is None:
        result["status"] = "no_fund_fact"
        result["summary"] = _summary([], u13, fact)
        if window_diagnostics:
            result["window_diagnostics"] = {"status": "no_fund_fact", "items": []}
        return result
    result["status"] = "fusion_ready"

    from core.fund_attitude import (build_symbol_attitudes,
                                    classify_fund_attitude,
                                    classify_sector_flow_alignment)

    payload = fact.get("payload") if isinstance(fact.get("payload"), list) else []
    fact_rows: dict[str, dict[str, Any]] = {}
    for row in payload:
        if not isinstance(row, dict):
            continue
        symbol = str(row.get("symbol") or "").strip()
        if symbol:
            fact_rows.setdefault(symbol, row)
    u13_rows: dict[str, dict[str, Any]] = {}
    for row in u13["rows"]:
        symbol = str(row.get("symbol") or "").strip()
        if symbol:
            u13_rows[symbol] = row
    symbols = sorted(set(fact_rows) | set(u13_rows))

    fact_attitudes = build_symbol_attitudes(fact, data_date, symbols=symbols)
    items: list[dict[str, Any]] = []
    for symbol in symbols:
        u13_row = u13_rows.get(symbol)
        u13_att = (classify_fund_attitude({"windows": u13_row.get("flow_windows") or {}})
                   if u13_row else None)
        fact_att = fact_attitudes.get(symbol)
        primary = fact_att or u13_att
        alignment = classify_sector_flow_alignment(primary or {}, None, None)
        observed = [label for label, att in (("u13_published", u13_att),
                                             ("fund_flow_daily_fact", fact_att))
                    if att is not None]
        if u13_att and fact_att:
            completeness = "u13_and_fact_attitude_observed"
        elif fact_att:
            completeness = "fact_attitude_only"
        elif u13_att:
            completeness = "u13_attitude_only"
        else:
            completeness = "insufficient_data_only"
        gaps: list[str] = []
        if not u13_att:
            gaps.append("u13_published_active_row_missing")
        if not fact_att:
            gaps.append("fund_flow_daily_symbol_missing")
        if not primary or primary.get("attitude") == "insufficient_data":
            gaps.append("window_incomplete_insufficient_data")
        if alignment.get("alignment") == "sector_flow_unknown":
            gaps.append("sector_fund_flow_fact_missing")
        items.append({
            "symbol": symbol,
            "u13_published_attitude": _slim(u13_att),
            "fund_fact_attitude": _slim(fact_att),
            "source_independence": {
                "state": "shared_source_only",
                "observed_sources": observed,
                "distinct_source_count": 1 if observed else 0,
                "note": ("U13 已发布输出与 fund_flow_daily 公共事实同属一套资金事实体系，"
                         "并列展示但不重复计为独立证据；单元数 ≠ 独立证据数"),
            },
            "sector_alignment": {
                "alignment": alignment.get("alignment"),
                "reason_code": alignment.get("reason_code"),
                "sector_board": alignment.get("sector_board"),
                "sector_main_net_cny": alignment.get("sector_main_net_cny"),
                "annotation_only": True,
            },
            "time_evidence": _time_evidence(fact_rows.get(symbol) or {}, fact),
            "evidence_completeness": completeness,
            "evidence_completeness_note": "描述性结构标签，不是分数、等级、排名或阈值",
            "risk_gaps": gaps,
        })
    result["items"] = items
    result["summary"] = _summary(items, u13, fact)
    if window_diagnostics:
        result["window_diagnostics"] = build_window_diagnostics(fact, u13, data_date)
    return result


def _slim(attitude: dict[str, Any] | None) -> dict[str, Any] | None:
    if not attitude:
        return None
    keys = ("rule", "attitude", "sustained", "evidence_tier", "window_status",
            "net_3d", "net_5d", "net_pct_of_turnover_5d", "positive_day_ratio_5d",
            "direction_5d", "provider_contract", "limitation")
    return {k: attitude.get(k) for k in keys}


def _summary(items: list[dict[str, Any]], u13: dict[str, Any],
             fact: dict[str, Any] | None) -> dict[str, Any]:
    def count(att: str) -> int:
        return sum(1 for i in items
                   if (i["fund_fact_attitude"] or {}).get("attitude") == att
                   or (i["fund_fact_attitude"] is None
                       and (i["u13_published_attitude"] or {}).get("attitude") == att))
    return {
        "symbols_in_view": len(items),
        "u13_published_rows": len(u13["rows"]),
        "fact_records": len(fact.get("payload") or []) if fact else 0,
        "u13_and_fact_attitude_observed": sum(
            1 for i in items if i["evidence_completeness"] == "u13_and_fact_attitude_observed"),
        "fact_attitude_only": sum(
            1 for i in items if i["evidence_completeness"] == "fact_attitude_only"),
        "u13_attitude_only": sum(
            1 for i in items if i["evidence_completeness"] == "u13_attitude_only"),
        "attitude_counts": {a: count(a) for a in (
            "fund_backed", "fund_withdrawing", "fund_divergent",
            "fund_balanced", "insufficient_data")},
        "sector_flow_unknown": sum(
            1 for i in items if i["sector_alignment"]["alignment"] == "sector_flow_unknown"),
        "note": ("均为描述性计数与并列枚举，无加权、无总分、无排名、无投票；"
                 "不是 U13 选票结果、不是 U31 前置门槛、不构成买卖建议"),
    }


def markdown_report(result: dict[str, Any]) -> str:
    lines = [
        "# U13 资金态度｜只读全盘融合视图（非评分、非排名、非门禁）",
        "",
        f"- 状态：`{result['status']}`；日期：`{result['data_date']}`；规则：`{RULE_ID}`",
        "- 治理：`composite_score=False` / `ranking=False` / `vote=False` / "
        "`non_gate=True` / `fail_open=True` / `not_a_u31_prerequisite=True` / `deployed=False`",
        "- 排列：`symbol_lexicographic_stable_not_ranking`",
        "",
        "## 描述性计数（不是评分表）",
        "",
    ]
    s = result["summary"]
    if s:
        lines.append(f"标的 {s['symbols_in_view']} / U13 已发布行 {s['u13_published_rows']} / "
                     f"事实记录 {s['fact_records']} / 双来源 {s['u13_and_fact_attitude_observed']} / "
                     f"仅事实 {s['fact_attitude_only']} / 仅 U13 {s['u13_attitude_only']}")
        lines.append("资金态度：" + " / ".join(f"{k} {v}" for k, v in s["attitude_counts"].items()))
    lines += ["", "> 并列展示 U13 已发布输出与 fund_flow_daily 公共事实的资金证据；"
              "同源不重复计数，UNKNOWN 不补零，不是推荐、筛选结果或买卖建议", ""]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--outputs-dir", type=Path, default=DEFAULT_OUTPUTS)
    parser.add_argument("--facts-dir", type=Path, default=DEFAULT_FACTS)
    parser.add_argument("--data-date", default="")
    parser.add_argument("--format", choices=("json", "markdown"), default="json")
    parser.add_argument("--window-diagnostics", action="store_true", help="include read-only per-symbol 3/5/10/20-day status audit")
    parser.add_argument("--output", type=Path, default=None)
    args = parser.parse_args(argv)
    result = build_view(args.outputs_dir, args.facts_dir, args.data_date, window_diagnostics=args.window_diagnostics)
    text = (json.dumps(result, ensure_ascii=False, indent=2) if args.format == "json"
            else markdown_report(result))
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text + "\n", encoding="utf-8")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
