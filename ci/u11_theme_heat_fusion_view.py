#!/usr/bin/env python3
"""U11 read-only theme-heat fusion view (general contract instance, no gate).

Owner 2027-01-01 09:34 +08 clarified that the earlier "资金小单元" was only
an example: "他可以扩展到任何一个小单元！只要U31需要，不改变原小单元红线
总框架红线。同步优化升级式升级".  This is the FIRST non-fund instance of the
general ``docs/CROSS_UNIT_FUSION_VIEW_GENERAL_CONTRACT.md`` envelope (M-18).

It consolidates U11's *own* existing setting (``units/u11_theme_sentiment.py``
``default_params`` / ``hot`` publish / ``boards_concept`` + ``boards_industry``
optional facts, and ``docs/unit_blueprints/U10-U11-U12-company-intelligence.md``
"行业、板块、产业链与社会舆情") into one read-only parallel theme-heat view:

* U11's already published ``hot`` list (15 names, U11's own hot_value);
* the newest already published ``boards_concept`` / ``boards_industry`` facts
  (172 + 49 rows on 2026-12-31), joined by EXACT board name;
* unit-declared ``main_lines`` exact-name matches to map theme-level evidence
  onto symbol rows, with ``unit_level_only=True`` and
  ``does_not_claim_component_mapping=True`` (never a membership backfill).

It NEVER writes back, NEVER changes U11 selection / scores / thresholds /
scheduling, NEVER becomes a prerequisite for U31 or any other unit, NEVER
ranks, scores or votes.  UNKNOWN is never padded with zero.  Zero network,
zero clock, zero calendar-of-today, no registry / schedule / cron changes.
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

RULE_ID = "U11_THEME_HEAT_FUSION_VIEW_001"
VIEW_KIND = "cross_unit_fusion_view"
UNIT_PREFIX = "u11"
UNIT_SCOPE = "u11_theme_sentiment"
BOARD_KINDS = ("boards_concept", "boards_industry")
DEFAULT_OUTPUTS = _REPO_ROOT / "data" / "shared_pool" / "outputs"
DEFAULT_FACTS = _REPO_ROOT / "data" / "shared_pool" / "facts"

# Directly mirrors units/u11_theme_sentiment.py default_params and
# ci/u31_resonance_evidence_matrix.py PICK_BOXES / EXCLUDED_UNITS.
# Static guards assert byte-level equality with both sources.
U11_DEFAULT_PARAMS = {"top_n": 15, "hot_min": 3.0, "fade_max": -2.0}
PICK_BOXES = (
    "recommend", "candidate", "confirmed", "watch", "pending", "active",
    "early_watch",
)
EXCLUDED_UNITS = frozenset({"u08_position_t"})
ATTRIBUTION = "unit_declared_main_line_exact_name_match"

FUSION_STATES = (
    "date_unspecified", "invalid_date", "no_board_fact", "no_u11_output",
    "fusion_ready",
)

GOVERNANCE = {
    "rule_id": RULE_ID,
    "view_kind": VIEW_KIND,
    "unit_prefix": UNIT_PREFIX,
    "unit_scope": UNIT_SCOPE,
    "scope": "read_only_u11_theme_heat_fusion_view",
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
    "modifies_upstream_selection": False,
    "modifies_u11_selection": False,
    "not_a_u31_prerequisite": True,
    "registry_entry_created": False,
    "scheduled": False,
    "deployed": False,
    "pit_eligible_claim": False,
    "blueprint_source": ("docs/unit_blueprints/U10-U11-U12-company-intelligence.md "
                         "+ units/u11_theme_sentiment.py + "
                         "docs/CROSS_UNIT_FUSION_VIEW_GENERAL_CONTRACT.md"),
}

LIMITATIONS = (
    "只读融合视图，不是 U11 单元实现、不改 U11 选票/评分/候选/推荐状态/策略参数/阈值/调度，不部署、不构成买卖建议",
    "题材热度单一语义源为 units/u11_theme_sentiment.py 的已发布 hot 榜与其 default_params；不新造第二套热度公式、第二套板块 taxonomy",
    "U11 hot 榜与 boards_concept / boards_industry 公共事实同属一套板块事实体系，标 shared_source_only，不重复计为独立证据",
    "只取 data_date <= --data-date 且质量合格的最新已发布 <kind>/<date>/latest.json.gz；knowledge_mode=public_history_reconstruction、source_timestamp_state=missing、pit_eligible_claim=False",
    "题材名称与板块事实、单元 main_lines 一律精确同名匹配；unit_level_only=True、does_not_claim_component_mapping=True，不用今天的成分名单回填过去、不冒充个股成分映射",
    "U11 已发布 hot 的 score 字段在本视图信封内重命名为描述性 hot_value；只是信封纪律，不改写 U11 原始输出，且不作为综合评分/排名/投票输入",
    "公告/媒体发布时间、社媒与传闻核验数据源未接入即标 not_observed，不臆造消息时点或传播强度",
    "本视图可为 U31 等下游单元提供并列题材证据，但绝不反向成为其前置门槛；U31 是否消费属独立可选决策",
    "evidence_completeness 是描述性结构标签，不是分数、等级、排名或阈值",
)

COMPLETENESS_LABELS = (
    "u11_hot_and_board_fact_and_unit_main_line",
    "u11_hot_and_board_fact_only",
    "unit_main_line_only",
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


def _latest_board_facts(facts_dir: Path,
                        data_date: str) -> tuple[dict[str, dict[str, Any]], dict[str, Any]]:
    """Pick newest already-published board facts with data_date <= caller date."""
    meta: dict[str, Any] = {"fact_candidates": [], "selected_facts": {},
                            "excluded_future": [], "excluded_quality": []}
    facts: dict[str, dict[str, Any]] = {}
    for kind in BOARD_KINDS:
        if not facts_dir.is_dir():
            break
        for path in sorted((facts_dir / kind).glob("*/latest.json.gz")):
            doc = _load_json(path)
            if doc is None:
                continue
            fact_date = str(doc.get("data_date") or "")
            entry = {"path": str(path), "kind": kind, "data_date": fact_date,
                     "quality_status": str((doc.get("quality") or {}).get("status") or "")}
            meta["fact_candidates"].append(entry)
            if not _valid_date(fact_date) or fact_date > data_date:
                meta["excluded_future"].append(entry)
                continue
            if entry["quality_status"] not in ("ok", "partial"):
                meta["excluded_quality"].append(entry)
                continue
            meta["selected_facts"][kind] = entry
        if kind in meta["selected_facts"]:
            facts[kind] = _load_json(Path(meta["selected_facts"][kind]["path"])) or {}
    return facts, meta


def _u11_published(outputs_dir: Path, data_date: str) -> dict[str, Any]:
    out: dict[str, Any] = {"state": "not_observed", "unit_id": UNIT_SCOPE,
                           "hot": [], "date_mismatch": False, "fact_ref": None}
    path = outputs_dir / UNIT_SCOPE / "latest.json"
    doc = _load_json(path) if path.is_file() else None
    if doc is None:
        return out
    if str(doc.get("data_date") or "") != data_date:
        out["date_mismatch"] = True
        return out
    payload = doc.get("payload")
    if not isinstance(payload, dict):
        return out
    rows = payload.get("hot")
    out["hot"] = [r for r in rows if isinstance(r, dict)] if isinstance(rows, list) else []
    out["fact_ref"] = payload.get("fact_ref")
    out["state"] = "observed" if out["hot"] else "published_empty"
    out["run_id"] = doc.get("run_id")
    out["rule_version"] = doc.get("rule_version")
    return out


def _public_registered_unit_ids() -> set[str] | None:
    """Read a fresh authoritative manifest; UNKNOWN never widens cross-unit reads."""
    try:
        from ci.governance_manifest import build_manifest

        manifest = build_manifest(_REPO_ROOT)
    except Exception:  # noqa: BLE001 - unavailable authority must fail closed
        return None
    if (not isinstance(manifest, dict)
            or type(manifest.get("schema_version")) is not int
            or manifest.get("schema_version") != 1
            or type(manifest.get("u31_eligibility_schema_version")) is not int
            or manifest.get("u31_eligibility_schema_version") != 1
            or manifest.get("purpose") != "read_only_registration_and_schedule_observation"):
        return None
    consistency = manifest.get("consistency")
    rows = manifest.get("units")
    snapshot_policy = manifest.get("snapshot_policy")
    source_files = manifest.get("source_files")
    if (not isinstance(consistency, dict)
            or consistency.get("ok") is not True
            or type(consistency.get("error_count")) is not int
            or consistency.get("error_count") != 0
            or not isinstance(rows, list)
            or type(manifest.get("unit_count")) is not int
            or manifest.get("unit_count") != len(rows)
            or not isinstance(snapshot_policy, dict)
            or not isinstance(source_files, list)
            or not {"registry.py", "ci/run_group.py", "ci/snapshot.py"}.issubset(set(source_files))):
        return None
    excluded = snapshot_policy.get("excluded_units")
    if (not isinstance(excluded, list)
            or any(not isinstance(uid, str) or not uid.strip() for uid in excluded)
            or not EXCLUDED_UNITS.issubset(set(excluded))):
        return None
    registered: set[str] = set()
    private: set[str] = set()
    seen: set[str] = set()
    for row in rows:
        if not isinstance(row, dict):
            return None
        uid = row.get("unit_id")
        private_flag = row.get("private")
        role = row.get("u31_eligibility_class")
        formal_flag = row.get("u31_formal_ticket_eligible")
        crons = row.get("scheduled_crons")
        if (not isinstance(uid, str) or not uid.strip()
                or uid != uid.strip() or uid != uid.lower() or uid in seen
                or type(private_flag) is not bool
                or not isinstance(role, str)
                or type(formal_flag) is not bool
                or not isinstance(crons, list)
                or any(not isinstance(cron, str) for cron in crons)):
            return None
        seen.add(uid)
        if private_flag:
            private.add(uid)
        elif uid != "u31_cross_unit_resonance" and uid not in set(excluded):
            registered.add(uid)
    if private != set(excluded):
        return None
    return registered


def _published_outputs(outputs_dir: Path,
                       data_date: str) -> tuple[dict[str, list[str]], dict[str, set[str]]]:
    """Read only identity-matched, registered, public outputs without symlink traversal."""
    main_lines: dict[str, list[str]] = {}
    rows_by_symbol: dict[str, set[str]] = defaultdict(set)
    if outputs_dir.is_symlink() or not outputs_dir.is_dir():
        return main_lines, rows_by_symbol
    if any(parent.is_symlink() for parent in outputs_dir.parents):
        return main_lines, rows_by_symbol
    registered_public = _public_registered_unit_ids()
    if registered_public is None:
        return main_lines, rows_by_symbol
    try:
        root = outputs_dir.resolve(strict=True)
    except (OSError, RuntimeError):
        return main_lines, rows_by_symbol
    for path in sorted(outputs_dir.glob("*/latest.json")):
        unit_dir = path.parent
        if unit_dir.is_symlink() or path.is_symlink():
            continue
        if unit_dir.name in EXCLUDED_UNITS or unit_dir.name not in registered_public:
            continue
        try:
            resolved_dir = unit_dir.resolve(strict=True)
            resolved_file = path.resolve(strict=True)
            resolved_dir.relative_to(root)
            resolved_file.relative_to(root)
        except (OSError, RuntimeError, ValueError):
            continue
        if not resolved_dir.is_dir() or not resolved_file.is_file():
            continue
        doc = _load_json(resolved_file)
        if (doc is None or doc.get("unit_id") != unit_dir.name
                or str(doc.get("data_date") or "") != data_date):
            continue
        payload = doc.get("payload")
        if not isinstance(payload, dict):
            continue
        lines = payload.get("main_lines")
        if isinstance(lines, list):
            main_lines[unit_dir.name] = sorted({
                value.strip() for value in lines
                if isinstance(value, str) and value.strip()
            })
        for box in PICK_BOXES:
            rows = payload.get(box)
            if not isinstance(rows, list):
                continue
            for row in rows:
                if isinstance(row, dict):
                    symbol = row.get("symbol")
                    if isinstance(symbol, str) and symbol.strip():
                        rows_by_symbol[symbol.strip()].add(unit_dir.name)
    return main_lines, rows_by_symbol


def _board_rows(facts: dict[str, dict[str, Any]]) -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    for kind, doc in facts.items():
        payload = doc.get("payload")
        if not isinstance(payload, list):
            continue
        for row in payload:
            if not isinstance(row, dict):
                continue
            name = str(row.get("name") or "").strip()
            if name and name not in out:
                out[name] = {
                    "board_code": row.get("board_code"),
                    "board_kind": row.get("kind"),
                    "chg_pct": row.get("chg_pct"),
                    "count": row.get("count"),
                    "amount": row.get("amount"),
                    "lead_name": row.get("lead_name"),
                    "lead_chg_pct": row.get("lead_chg_pct"),
                    "fact_kind": kind,
                    "fact_id": doc.get("fact_id"),
                    "fact_version": doc.get("fact_version"),
                    "data_date": doc.get("data_date"),
                    "collected_at": doc.get("collected_at"),
                    "source_timestamp_state": "missing",
                }
    return out


def _theme_evidence(name: str, hot_value: Any,
                    board: dict[str, Any] | None) -> dict[str, Any]:
    """Descriptive only; no score/rank/vote/weight/total keys."""
    return {
        "theme": name,
        "hot_value": hot_value,
        "board_code": (board or {}).get("board_code"),
        "board_kind": (board or {}).get("board_kind"),
        "chg_pct": (board or {}).get("chg_pct"),
        "count": (board or {}).get("count"),
        "amount": (board or {}).get("amount"),
        "lead_name": (board or {}).get("lead_name"),
        "fact_kind": (board or {}).get("fact_kind"),
        "fact_id": (board or {}).get("fact_id"),
        "data_date": (board or {}).get("data_date"),
        "collected_at": (board or {}).get("collected_at"),
        "source_timestamp_state": "missing",
        "knowledge_mode": "public_history_reconstruction",
        "pit_eligible_claim": False,
    }


def build_view(outputs_dir: Path, facts_dir: Path,
               data_date: str) -> dict[str, Any]:
    result: dict[str, Any] = {
        "tool": "u11_theme_heat_fusion_view",
        "view_kind": VIEW_KIND,
        "unit_prefix": UNIT_PREFIX,
        "unit_scope": UNIT_SCOPE,
        "rule_id": RULE_ID,
        "status": "date_unspecified",
        "data_date": data_date,
        "governance": dict(GOVERNANCE),
        "inputs": {},
        "summary": {},
        "themes": [],
        "items": [],
        "limitations": list(LIMITATIONS),
    }
    if not _valid_date(data_date):
        result["status"] = "invalid_date" if data_date else "date_unspecified"
        return result

    facts, fact_meta = _latest_board_facts(facts_dir, data_date)
    u11 = _u11_published(outputs_dir, data_date)
    main_lines, rows_by_symbol = _published_outputs(outputs_dir, data_date)
    board_rows = _board_rows(facts)
    result["inputs"] = {
        "outputs_dir": str(outputs_dir),
        "facts_dir": str(facts_dir),
        "board_kinds": list(BOARD_KINDS),
        "fact_candidates": fact_meta["fact_candidates"],
        "selected_facts": fact_meta["selected_facts"],
        "excluded_future": fact_meta["excluded_future"],
        "excluded_quality": fact_meta["excluded_quality"],
        "u11_output_state": u11["state"],
        "u11_date_mismatch": u11["date_mismatch"],
        "u11_published_hot": len(u11["hot"]),
        "board_fact_records": {k: len(v.get("payload") or []) for k, v in facts.items()},
        "units_with_main_lines": len(main_lines),
        "published_symbol_rows": len(rows_by_symbol),
        "u11_default_params": dict(U11_DEFAULT_PARAMS),
        "pick_boxes": list(PICK_BOXES),
        "attribution": ATTRIBUTION,
    }
    if not facts:
        result["status"] = "no_board_fact"
        result["summary"] = _summary([], [], u11, board_rows)
        return result
    if u11["state"] != "observed":
        result["status"] = "no_u11_output"
        result["summary"] = _summary([], [], u11, board_rows)
        return result
    result["status"] = "fusion_ready"

    hot_values: dict[str, Any] = {}
    for row in u11["hot"]:
        name = str(row.get("name") or "").strip()
        if name and name not in hot_values:
            hot_values[name] = row.get("score")  # U11's own published value
    themes: list[dict[str, Any]] = []
    for name in sorted(hot_values):
        board = board_rows.get(name)
        themes.append({
            "theme": name,
            "u11_hot_value": hot_values[name],
            "u11_hot_min": U11_DEFAULT_PARAMS["hot_min"],
            "board_fact": _theme_evidence(name, hot_values[name], board),
            "unit_main_lines": sorted({u for u, lines in main_lines.items()
                                       if name in lines}),
            "evidence_completeness": ("u11_hot_and_board_fact_and_unit_main_line"
                                      if board and any(name in lines
                                                       for lines in main_lines.values())
                                      else "u11_hot_and_board_fact_only" if board
                                      else "unit_main_line_only"),
            "unit_level_only": True,
            "does_not_claim_component_mapping": True,
        })

    theme_by_name = {t["theme"]: t for t in themes}
    items: list[dict[str, Any]] = []
    for symbol in sorted(rows_by_symbol):
        units = sorted(rows_by_symbol[symbol])
        matched: list[str] = []
        for unit in units:
            for line in main_lines.get(unit, []):
                if line in theme_by_name and line not in matched:
                    matched.append(line)
        matched.sort()
        evidence_rows = [theme_by_name[name]["board_fact"] for name in matched
                         if theme_by_name[name]["board_fact"].get("board_code") is not None]
        observed_sources = sorted({"u11_published_hot", "boards_fact"}
                                  if evidence_rows else {"u11_published_hot"})
        gaps: list[str] = []
        if not matched:
            gaps.append("no_unit_declared_main_line_exact_name_match")
        for name in matched:
            if theme_by_name[name]["board_fact"].get("board_code") is None:
                gaps.append("board_fact_exact_name_missing")
        gaps.append("social_media_and_announcement_timing_not_observed")
        items.append({
            "symbol": symbol,
            "state": "observed" if matched else "not_observed",
            "unit_scope": UNIT_SCOPE,
            "attribution": ATTRIBUTION,
            "unit_level_only": True,
            "does_not_claim_component_mapping": True,
            "evidence": {
                "matched_theme_names": matched,
                "unit_declared_main_lines": sorted({line for u in units
                                                    for line in main_lines.get(u, [])}),
                "units": units,
                "theme_evidence": evidence_rows,
                "knowledge_mode": "public_history_reconstruction",
                "source_timestamp_state": "missing",
                "pit_eligible_claim": False,
                "note": ("题材级证据按单元显式 main_lines 精确同名挂到 symbol 行；"
                         "不冒充个股成分映射，不用今天成分名单回填过去"),
            },
            "source_independence": {
                "state": "shared_source_only",
                "observed_sources": observed_sources,
                "distinct_source_count": 1 if observed_sources else 0,
                "note": ("U11 hot 榜与 boards_concept / boards_industry 公共事实同属一套"
                         "板块事实体系，并列展示但不重复计为独立证据；单元数 ≠ 独立证据数"),
            },
            "evidence_completeness": ("u11_hot_and_board_fact_and_unit_main_line"
                                      if evidence_rows else "unit_main_line_only"
                                      if matched else "insufficient_data_only"),
            "evidence_completeness_note": "描述性结构标签，不是分数、等级、排名或阈值",
            "risk_gaps": sorted(set(gaps)),
        })
    result["themes"] = themes
    result["items"] = items
    result["summary"] = _summary(items, themes, u11, board_rows)
    return result


def _summary(items: list[dict[str, Any]], themes: list[dict[str, Any]],
             u11: dict[str, Any], board_rows: dict[str, dict[str, Any]]) -> dict[str, Any]:
    return {
        "symbols_in_view": len(items),
        "themes_in_view": len(themes),
        "u11_published_hot": len(u11["hot"]),
        "board_names_in_facts": len(board_rows),
        "symbol_rows_with_theme_match": sum(1 for i in items if i["state"] == "observed"),
        "themes_with_board_fact": sum(1 for t in themes
                                      if t["board_fact"].get("board_code") is not None),
        "themes_with_unit_main_line": sum(1 for t in themes if t["unit_main_lines"]),
        "evidence_completeness_counts": {k: sum(1 for i in items
                                                if i["evidence_completeness"] == k)
                                         for k in COMPLETENESS_LABELS},
        "note": ("均为描述性计数与并列枚举，无加权、无总分、无排名、无投票；"
                 "不是 U11 选票结果、不是 U31 前置门槛、不构成买卖建议"),
    }


def markdown_report(result: dict[str, Any]) -> str:
    lines = [
        "# U11 题材热度｜只读全盘融合视图（非评分、非排名、非门禁）",
        "",
        f"- 状态：`{result['status']}`；日期：`{result['data_date']}`；规则：`{RULE_ID}`",
        "- 治理：`composite_score=False` / `ranking=False` / `vote=False` / "
        "`non_gate=True` / `fail_open=True` / `not_a_u31_prerequisite=True` / `deployed=False`",
        "- 排列：`symbol_lexicographic_stable_not_ranking`；题材级证据 `unit_level_only=True`",
        "",
        "## 描述性计数（不是评分表）",
        "",
    ]
    s = result["summary"]
    if s:
        lines.append(f"标的行 {s['symbols_in_view']} / 题材 {s['themes_in_view']} / "
                     f"U11 已发布 hot {s['u11_published_hot']} / "
                     f"板块事实名称 {s['board_names_in_facts']} / "
                     f"有题材匹配的标的行 {s['symbol_rows_with_theme_match']}")
        lines.append("证据结构：" + " / ".join(
            f"{k} {v}" for k, v in s["evidence_completeness_counts"].items()))
    lines += ["", "> 并列展示 U11 已发布 hot 榜与 boards 公共事实的题材证据；"
              "精确同名匹配、不冒充成分映射、同源不重复计数，UNKNOWN 不补零，"
              "不是推荐、筛选结果或买卖建议", ""]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--outputs-dir", type=Path, default=DEFAULT_OUTPUTS)
    parser.add_argument("--facts-dir", type=Path, default=DEFAULT_FACTS)
    parser.add_argument("--data-date", default="")
    parser.add_argument("--format", choices=("json", "markdown"), default="json")
    parser.add_argument("--output", type=Path, default=None)
    args = parser.parse_args(argv)
    result = build_view(args.outputs_dir, args.facts_dir, args.data_date)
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
