#!/usr/bin/env python3
"""Read-only candidate view: unified cross-unit resonance screen (segment 111).

Rule UNIFIED_RESONANCE_SCREEN_001 (2026-12-31).

Why this exists: the Owner asked whether the now-independent small units can be
screened centrally, aggregating each unit's daily picks into one composite view
with multi-unit resonance, fund support, theme heat and sector movement. The
blueprint already has a minimal read-only consensus observer
(``ci/unit_consensus_audit.py``) over the U26 case ledger, but no view that
puts a single day's public unit outputs side by side with those four evidence
dimensions.

This is a **candidate research view**, not a central scorer:

- it only reads caller-supplied public ``outputs/<unit>/latest.json`` files and
  (optionally) the U26 case ledger; no network, no clock, no calendar, no
  runtime-data writes, no schedule trigger;
- it never produces a signal, never votes, never overrides a unit's conclusion,
  never writes back to any unit output / fact / pool / receipt;
- ``resonance_score`` is a declared, public **view-level evidence-count weighted
  sum** used only to order the observation rows. It is NOT a strategy score,
  NOT the §42.5 / 59-B U19 score-delta table (``score_table_defined=False``),
  and NOT a recommendation or buy/sell advice;
- it does not invent a symbol -> theme/sector membership mapping: theme heat
  and sector movement are matched only by exact name against the *unit-declared*
  ``main_lines``, and are explicitly labelled as unit-level attribution;
- fund support reuses ``core.fund_attitude.classify_fund_attitude`` as the
  single semantics source; incomplete windows degrade to
  ``insufficient_data`` and are never filled with turnover/volume proxies;
- ``u08_position_t`` (private holdings) is excluded.

Blueprint boundary: §47.2/§47.4 forbid central scoring, voting and
recommendation adjudication, and require an explicit Owner decision before any
redline revision. §47.9 permits a *minimal read-only consolidation* when
existing summaries cannot express the key association; that is this tool's
scope. Upgrading it into a formal central screen / display layer requires a
separate Owner decision (see ``governance.blueprint_redline``).

By default it writes nothing (stdout only); an explicit ``--output`` writes a
local report file.
"""
from __future__ import annotations

import argparse
import datetime as _dt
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

RULE_ID = "UNIFIED_RESONANCE_SCREEN_001"
DEFAULT_OUTPUTS = _REPO_ROOT / "data" / "shared_pool" / "outputs"

# Only boxes whose items carry a symbol count as "daily picks".
PICK_BOXES = (
    "recommend", "candidate", "confirmed", "watch", "pending", "active",
    "early_watch",
)
STRONG_BOXES = frozenset({"recommend", "candidate", "confirmed", "active"})
NEGATIVE_BOXES = ("doubted",)
EXCLUDED_UNITS = frozenset({"u08_position_t"})

# Declared view-level ordering weights (NOT a unit score formula, NOT the 59-B
# score-delta table). Kept public and bounded so the view is reproducible.
RESONANCE_WEIGHTS: dict[str, float] = {
    "per_unit": 10.0,
    "per_strong_unit": 5.0,
    "fund_backed": 15.0,
    "fund_withdrawing": -15.0,
    "fund_divergent": -6.0,
    "theme_hot_match": 6.0,
    "sector_board_match": 6.0,
}
SCORE_MAX_UNITS_CAP = 4  # bounded: at most 4 units count for per_unit weight

SCREEN_STATES = (
    "date_unspecified", "invalid_date", "no_outputs",
    "date_mismatch_only", "observation_ready",
)
RESONANCE_BANDS = (
    "multi_unit_with_fund", "multi_unit", "single_unit", "insufficient_evidence",
)
ATTITUDE_STATES = (
    "fund_backed", "fund_withdrawing", "fund_divergent", "fund_balanced",
    "insufficient_data", "not_observed",
)
ATTRIBUTION = "unit_declared_main_line_exact_name_match"

LIMITATIONS = (
    "只读候选研究视图，不是中央评分器、不是推荐裁决、不构成买卖建议；不写回任何单元输出/事实/回执",
    "资金态度只消费 U13 公开输出中的 3/5 日净流入窗口，供应商估算口径，窗口不完整一律 insufficient_data，不用量价/换手代理补齐",
    "题材热度与板块异动只按单元显式 main_lines 与 U11 hot / U05 top_boards 精确同名匹配，属单元级归属线索，不代表个股权威成分映射；同一单元下所有标的共享同一主线匹配结果，不具个股区分度",
    "resonance_score 是公开的视图级证据计数加权和，仅用于观察排序；不是策略评分、不是 §42.5/59-B 的 U19 加减分表",
    "U26 案例库共识仅作历史交叉对照，不与当日公开输出混算；U08 私有持仓数据排除",
    "视图通过不等于单元上线、不等于自然调度回执、不等于真实行情或生产验收；升级为正式集中筛选/展示层须 Owner 决策",
)


def _load_json(path: Path) -> dict[str, Any] | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8", errors="replace"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def _valid_date(value: str | None) -> bool:
    if not value or not isinstance(value, str):
        return False
    # Strict YYYY-MM-DD only; date.fromisoformat() also accepts compact 20261231
    # on Python 3.11, which would let an unverified shape through.
    if len(value) != 10 or value[4] != "-" or value[7] != "-":
        return False
    try:
        return _dt.date.fromisoformat(value).isoformat() == value
    except ValueError:
        return False


def load_outputs(outputs_dir: Path, data_date: str) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Load public latest.json outputs whose data_date matches the caller's date.

    Returns (documents, scan_meta). Never reads outside ``outputs_dir`` and
    never inspects private unit databases.
    """
    documents: list[dict[str, Any]] = []
    meta: dict[str, Any] = {
        "outputs_dir": str(outputs_dir),
        "files_seen": 0,
        "units_loaded": [],
        "units_skipped_date": [],
        "units_excluded": [],
        "units_unreadable": [],
    }
    if not outputs_dir.is_dir():
        return documents, meta
    for path in sorted(outputs_dir.glob("*/latest.json")):
        meta["files_seen"] += 1
        unit = path.parent.name
        if unit in EXCLUDED_UNITS:
            meta["units_excluded"].append(unit)
            continue
        doc = _load_json(path)
        if doc is None:
            meta["units_unreadable"].append(unit)
            continue
        if str(doc.get("data_date") or "") != data_date:
            meta["units_skipped_date"].append(unit)
            continue
        documents.append({
            "unit_id": str(doc.get("unit_id") or unit),
            "data_date": str(doc.get("data_date") or ""),
            "run_id": str(doc.get("run_id") or ""),
            "rule_version": str(doc.get("rule_version") or ""),
            "published_at": str(doc.get("published_at") or ""),
            "payload": doc.get("payload") if isinstance(doc.get("payload"), dict) else {},
        })
        meta["units_loaded"].append(unit)
    meta["units_loaded"].sort()
    meta["units_skipped_date"].sort()
    return documents, meta


def _items(payload: dict[str, Any], boxes: tuple[str, ...]) -> list[tuple[str, dict[str, Any]]]:
    out: list[tuple[str, dict[str, Any]]] = []
    for box in boxes:
        rows = payload.get(box)
        if not isinstance(rows, list):
            continue
        for row in rows:
            if isinstance(row, dict) and str(row.get("symbol") or "").strip():
                out.append((box, row))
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


def build_screen(outputs_dir: Path,
                 data_date: str | None,
                 *,
                 cases_path: Path | None = None,
                 min_units: int = 2,
                 top: int = 20) -> dict[str, Any]:
    """Pure, read-only consolidation over caller-supplied public outputs."""
    base: dict[str, Any] = {
        "tool": "unified_resonance_screen",
        "rule": RULE_ID,
        "scope": "read_only_resonance_view",
        "mode": "candidate_research_view_not_deployed",
        "data_date": data_date,
        "date_source": "caller_supplied_verified" if data_date else "unspecified",
        "status": None,
        "outputs_scan": {},
        "dimension_definitions": {
            "multi_unit": "同日同标的被 >=2 个独立单元放入 PICK_BOXES；复用 unit_consensus_audit 的共识语义，不与案例库混算",
            "fund_support": "U13 active 项的 3/5 日净流入窗口经 core.fund_attitude.classify_fund_attitude 五态判定",
            "theme_heat": "单元显式 main_lines 与 U11 hot 精确同名匹配（单元级归属线索）",
            "sector_move": "单元显式 main_lines 与 U05 top_boards 精确同名匹配（单元级归属线索）",
        },
        "pick_boxes": list(PICK_BOXES),
        "strong_boxes": sorted(STRONG_BOXES),
        "negative_boxes": list(NEGATIVE_BOXES),
        "excluded_units": sorted(EXCLUDED_UNITS),
        "resonance_weights": dict(RESONANCE_WEIGHTS),
        "score_formula": "bounded_evidence_count_weighted_sum_view_only",
        "items": [],
        "summary": {},
        "case_consensus": {"supplied": False},
        "governance": {
            "owner_decision_required": True,
            "non_gate": True,
            "is_central_gate": False,
            "constitutes_recommendation": False,
            "produces_signal": False,
            "votes_or_overrides_units": False,
            "writes_runtime": False,
            "writes_receipts": False,
            "triggers_schedule": False,
            "registers_unit": False,
            "score_table_defined": False,
            "score_is_research_view_only": True,
            "adjudication": "none",
            "blueprint_redline": "§47.2/§47.4 禁止中央评分与推荐裁决；升级为正式集中筛选/展示层须 Owner 明确修订红线并单独授权",
        },
        "limitations": list(LIMITATIONS),
    }
    if not _valid_date(data_date):
        base["status"] = "date_unspecified" if not data_date else "invalid_date"
        base["date_source"] = "unspecified" if not data_date else "invalid"
        base["summary"] = {"reason": "调用方须提供已核实 YYYY-MM-DD；不臆造今天"}
        return base

    documents, meta = load_outputs(outputs_dir, str(data_date))
    base["outputs_scan"] = meta
    if not documents:
        base["status"] = "no_outputs"
        base["summary"] = {"reason": "指定日期下无可读公开输出；不推断系统无产出"}
        return base

    attitudes = _fund_attitude_map(documents)
    theme_doc = _unit_of(documents, "u11_theme_sentiment")
    ecosystem_doc = _unit_of(documents, "u05_ecosystem")
    hot_scores = _named_scores(theme_doc["payload"], "hot", "score") if theme_doc else {}
    board_scores = _named_scores(ecosystem_doc["payload"], "top_boards", "chg_pct") if ecosystem_doc else {}
    main_lines = _unit_main_lines(documents)

    grouped: dict[str, dict[str, Any]] = defaultdict(lambda: {
        "units": {}, "names": [], "evidence_refs": [],
    })
    doubt_map: dict[str, list[str]] = defaultdict(list)
    for doc in documents:
        for box, row in _items(doc["payload"], PICK_BOXES):
            symbol = str(row.get("symbol") or "").strip()
            group = grouped[symbol]
            group["units"].setdefault(doc["unit_id"], set()).add(box)
            name = str(row.get("name") or "").strip()
            if name:
                group["names"].append(name)
            if doc["run_id"]:
                group["evidence_refs"].append({
                    "unit_id": doc["unit_id"], "box": box, "run_id": doc["run_id"],
                    "data_date": doc["data_date"], "rule_version": doc["rule_version"],
                })
        for _box, row in _items(doc["payload"], NEGATIVE_BOXES):
            symbol = str(row.get("symbol") or "").strip()
            if symbol and doc["unit_id"] not in doubt_map[symbol]:
                doubt_map[symbol].append(doc["unit_id"])

    items: list[dict[str, Any]] = []
    for symbol, group in sorted(grouped.items()):
        units = sorted(group["units"])
        boxes_by_unit = {u: sorted(group["units"][u]) for u in units}
        strong_units = sorted(u for u in units if STRONG_BOXES & set(boxes_by_unit[u]))
        fund = attitudes.get(symbol)
        fund_state = str((fund or {}).get("attitude") or "not_observed")
        if fund_state not in ATTITUDE_STATES:
            fund_state = "insufficient_data"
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

        w = RESONANCE_WEIGHTS
        score = (min(len(units), SCORE_MAX_UNITS_CAP) * w["per_unit"]
                 + min(len(strong_units), SCORE_MAX_UNITS_CAP) * w["per_strong_unit"])
        if fund_state == "fund_backed":
            score += w["fund_backed"]
        elif fund_state == "fund_withdrawing":
            score += w["fund_withdrawing"]
        elif fund_state == "fund_divergent":
            score += w["fund_divergent"]
        if matched_themes:
            score += w["theme_hot_match"]
        if matched_boards:
            score += w["sector_board_match"]
        score = round(score, 2)

        if len(units) >= min_units and fund_state == "fund_backed":
            band = "multi_unit_with_fund"
        elif len(units) >= min_units:
            band = "multi_unit"
        elif units:
            band = "single_unit"
        else:
            band = "insufficient_evidence"

        items.append({
            "symbol": symbol,
            "name": sorted(set(group["names"]))[0] if group["names"] else None,
            "unit_count": len(units),
            "units": units,
            "boxes_by_unit": boxes_by_unit,
            "strong_units": strong_units,
            "doubt_units": sorted(doubt_map.get(symbol, [])),
            "fund_support": {
                "state": fund_state,
                "sustained": (fund or {}).get("sustained"),
                "evidence_tier": (fund or {}).get("evidence_tier"),
                "window_status": (fund or {}).get("window_status"),
                "source": (fund or {}).get("source_unit") or "not_observed",
                "note": "供应商估算口径；窗口不完整不得代理补齐",
            },
            "theme_heat": {
                "matched_main_lines": matched_themes,
                "hot_scores": {k: hot_scores[k] for k in matched_themes},
                "attribution": ATTRIBUTION,
                "unit_level_only": True,
                "source_unit": "u11_theme_sentiment" if theme_doc else "not_observed",
            },
            "sector_move": {
                "matched_main_lines": matched_boards,
                "board_chg_pct": {k: board_scores[k] for k in matched_boards},
                "attribution": ATTRIBUTION,
                "unit_level_only": True,
                "source_unit": "u05_ecosystem" if ecosystem_doc else "not_observed",
            },
            "resonance_score": score,
            "resonance_band": band,
            "evidence_refs": sorted(group["evidence_refs"], key=lambda x: (x["unit_id"], x["box"])),
        })

    items.sort(key=lambda x: (-x["resonance_score"], -x["unit_count"], x["symbol"]))
    attitude_counts = {state: 0 for state in ATTITUDE_STATES}
    for item in items:
        attitude_counts[item["fund_support"]["state"]] += 1
    base["items"] = items
    base["summary"] = {
        "total_symbols": len(items),
        "multi_unit_symbols": sum(1 for i in items if i["unit_count"] >= min_units),
        "multi_unit_with_fund_symbols": sum(1 for i in items if i["resonance_band"] == "multi_unit_with_fund"),
        "strong_unit_symbols": sum(1 for i in items if i["strong_units"]),
        "theme_matched_symbols": sum(1 for i in items if i["theme_heat"]["matched_main_lines"]),
        "sector_matched_symbols": sum(1 for i in items if i["sector_move"]["matched_main_lines"]),
        "attitude_counts": attitude_counts,
        "units_loaded": meta["units_loaded"],
        "units_loaded_count": len(meta["units_loaded"]),
        "top_symbols": [{"symbol": i["symbol"], "resonance_score": i["resonance_score"],
                         "unit_count": i["unit_count"], "resonance_band": i["resonance_band"]}
                        for i in items[:max(0, int(top))]],
        "min_units": min_units,
        "top": max(0, int(top)),
    }
    base["status"] = "observation_ready"

    if cases_path is not None:
        try:
            from ci.unit_consensus_audit import CONSENSUS_MIN_UNITS, build_consensus, load_cases
            consensus = build_consensus(load_cases(cases_path),
                                        min_units=CONSENSUS_MIN_UNITS)
            base["case_consensus"] = {
                "supplied": True,
                "cases_path": str(cases_path),
                "total_cases": consensus.get("total_cases"),
                "consensus_groups": consensus.get("consensus_groups"),
                "note": "U26 历史案例库共识仅作交叉对照，不与当日公开输出混算为独立共识证据",
            }
        except (ImportError, OSError, ValueError):
            base["case_consensus"] = {"supplied": True, "status": "unreadable_cases"}
    return base


def markdown_report(result: dict[str, Any]) -> str:
    lines = [
        f"# 集中筛选候选研究视图｜{result['data_date'] or 'UNKNOWN'}",
        "",
        f"- 规则 `{RULE_ID}`；状态 `{result['status']}`；模式 `candidate_research_view_not_deployed`",
        f"- 只读、零裁决、非门禁、不构成推荐；升级为正式集中筛选/展示层须 Owner 决策",
        "",
        "## 汇总",
        "",
    ]
    summary = result.get("summary") or {}
    for key in ("total_symbols", "multi_unit_symbols", "multi_unit_with_fund_symbols",
                "strong_unit_symbols", "theme_matched_symbols", "sector_matched_symbols",
                "units_loaded_count"):
        lines.append(f"- {key}: {summary.get(key, 'n/a')}")
    lines += ["", "## 观察排序（视图级证据计数，非策略评分）", "",
              "| symbol | 名称 | 单元数 | 强箱单元 | 资金态度 | 题材命中 | 板块命中 | 视图分 | 带 |",
              "|---|---|---|---|---|---|---|---|---|"]
    for item in result["items"][:max(0, int(summary.get("top", 20)))]:
        lines.append("| {} | {} | {} | {} | {} | {} | {} | {} | {} |".format(
            item["symbol"], item["name"] or "-", item["unit_count"], len(item["strong_units"]),
            item["fund_support"]["state"], len(item["theme_heat"]["matched_main_lines"]),
            len(item["sector_move"]["matched_main_lines"]), item["resonance_score"],
            item["resonance_band"]))
    lines += ["", "## 边界", ""]
    lines += [f"- {x}" for x in result["limitations"]]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Unified cross-unit resonance screen (read-only candidate research view).")
    parser.add_argument("--outputs-dir", type=Path, default=DEFAULT_OUTPUTS)
    parser.add_argument("--data-date", default=None,
                        help="Caller-verified YYYY-MM-DD; omitted => date_unspecified, never 'today'.")
    parser.add_argument("--cases", type=Path, default=None,
                        help="Optional U26 cases.jsonl for historical cross-check only.")
    parser.add_argument("--min-units", type=int, default=2)
    parser.add_argument("--top", type=int, default=20)
    parser.add_argument("--format", choices=("json", "markdown"), default="json")
    parser.add_argument("--output", type=Path, default=None,
                        help="Optional local report path; default is stdout only (no writes).")
    args = parser.parse_args(argv)
    result = build_screen(args.outputs_dir, args.data_date,
                          cases_path=args.cases,
                          min_units=max(2, int(args.min_units)), top=int(args.top))
    text = markdown_report(result) if args.format == "markdown" else json.dumps(
        result, ensure_ascii=False, indent=2)
    if args.output is not None:
        args.output.write_text(text, encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
