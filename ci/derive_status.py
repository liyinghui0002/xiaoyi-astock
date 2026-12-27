#!/usr/bin/env python3
"""G2/G3 single-source status derivation (read-only PoC).

Derives a single-source STATUS snapshot from already-persisted runtime receipts
(runtime-data `data/logs/ci_*.json`), so progress documents can *reference* generated
state instead of hand-writing PR/HEAD tables (E-148/E-152 root cause).

Contract:
- read-only: never calls GitHub, never reads private unit stores, never writes
  runtime-data, never changes schedules, thresholds, secrets or notifications;
- output goes to stdout or an explicit --out path only (no push, no commit);
- every generated line binds to receipt files (evidence), not to claims.

This is a PoC for the G2/G3 "single source of truth" track; it does not gate anything.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

try:
    from ci.schedule_coverage_audit import (
        TERMINAL_BAD,
        TERMINAL_OK,
        expected_groups,
        load_receipts,
    )
except ImportError:  # pragma: no cover
    from schedule_coverage_audit import (  # type: ignore
        TERMINAL_BAD,
        TERMINAL_OK,
        expected_groups,
        load_receipts,
    )

STATE_LABEL = {
    "ok": "ok",
    "late": "ok(late)",
    "missing": "missing",
    "incomplete": "incomplete",
    "unexpected": "unexpected",
    "unknown": "unknown",
}


def _receipt_state(receipts: list) -> str:
    """Group state from persisted receipts.

    The latest attempt wins: a later failure must not be masked by an earlier
    success (same contract as watchdog RECEIPT_RULES).
    """
    if not receipts:
        return "missing"
    latest = max(receipts, key=lambda r: (r.day, r.stamp))
    if latest.status in TERMINAL_OK:
        return "ok"
    if latest.status in TERMINAL_BAD:
        return "incomplete"
    return "unknown"


def derive(logs_dir: Path) -> dict:
    """Build the single-source status structure from receipt files."""
    receipts = load_receipts(logs_dir)
    by_day: dict[str, dict] = {}
    for r in receipts:
        by_day.setdefault(r.day, {}).setdefault(r.group, []).append(r)

    days: dict[str, dict] = {}
    for day, groups in sorted(by_day.items()):
        from datetime import datetime

        d = datetime.strptime(day, "%Y-%m-%d").date()
        expected = expected_groups(d)
        expected_groups_list = expected["groups"]
        known = expected.get("certainty") == "known"
        rows = {}
        for group in sorted(expected_groups_list):
            hits = [r for r in groups.get(group, []) if r.mode == "normal"]
            state = _receipt_state(hits)
            attempts = len(hits)
            latest = max(hits, key=lambda r: r.stamp).stamp if hits else "-"
            unit_summary = Counter()
            for r in hits:
                for uid, st in r.unit_statuses.items():
                    unit_summary[f"{uid}:{st}"] += 1
            if not known:
                state = "unknown" if state == "missing" else state
            rows[group] = {
                "state": state,
                "attempts": attempts,
                "latest": latest,
                "trading_day_certainty": "known" if known else "unknown",
                "units": dict(sorted(unit_summary.items())),
            }
        for group, hits in groups.items():
            if group in expected_groups_list or group in ("watchdog",):
                continue
            normal_hits = [r for r in hits if r.mode == "normal"]
            if normal_hits:
                rows[group] = {
                    "state": "unexpected",
                    "attempts": len(normal_hits),
                    "latest": max(normal_hits, key=lambda r: r.stamp).stamp,
                    "trading_day_certainty": "known" if known else "unknown",
                    "units": {},
                }
        watchdogs = [r for r in groups.get("watchdog", []) if r.mode == "normal"]
        days[day] = {
            "trading_day": expected.get("trading_day"),
            "certainty": expected.get("certainty"),
            "watchdog_runs": len(watchdogs),
            "watchdog_catchup": sorted(
                {g for r in watchdogs for g in r.catchup_plan}
            ),
            "groups": rows,
        }

    total_files = len(list(logs_dir.glob("ci_*.json"))) if logs_dir.is_dir() else 0
    return {
        "rule": "G2G3_STATUS_DERIVE_001",
        "evidence": {
            "logs_dir": str(logs_dir),
            "receipt_files": total_files,
            "receipts_parsed": len(receipts),
        },
        "days": days,
    }


def render_markdown(data: dict) -> str:
    """Render the derived structure as a referenceable STATUS document."""
    lines = [
        "# 小艺选股运行状态（单一来源，只读派生）",
        "",
        f"- rule: `{data['rule']}`",
        f"- 证据源: `{data['evidence']['logs_dir']}`（回执文件 {data['evidence']['receipt_files']} 个，解析 {data['evidence']['receipts_parsed']} 条）",
        "- 本文档由回执文件派生，不手写状态；文档引用须指向派生结果。",
        "",
    ]
    if not data["days"]:
        lines.append("> 无可用回执：状态 UNKNOWN。")
        return "\n".join(lines) + "\n"
    for day, info in data["days"].items():
        td = info.get("trading_day")
        td_label = {True: "交易日", False: "休市日", None: "日历未知"}[td]
        cert = "已知" if info.get("certainty") == "known" else "未知"
        lines.append(
            f"## {day}（{td_label}/{cert}，watchdog {info['watchdog_runs']} 次"
            + (f"，补跑 {','.join(info['watchdog_catchup'])}" if info["watchdog_catchup"] else "")
            + "）"
        )
        lines.append("")
        lines.append("| group | state | attempts | latest | 单元状态摘要 |")
        lines.append("|---|---|---|---|---|")
        for group, row in info["groups"].items():
            units = "、".join(f"{k}×{v}" for k, v in row["units"].items()) or "-"
            lines.append(
                f"| {group} | {row['state']} | {row['attempts']} | {row['latest']} | {units} |"
            )
        lines.append("")
    lines.append("> 只读观测：不做门禁、不触发补跑、不修改任何运行状态。")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Derive single-source STATUS from receipts")
    parser.add_argument("--logs-dir", required=True, help="runtime-data data/logs directory")
    parser.add_argument("--json", action="store_true", help="emit JSON instead of markdown")
    parser.add_argument("--out", help="optional output file path (otherwise stdout)")
    args = parser.parse_args(argv)

    data = derive(Path(args.logs_dir))
    text = json.dumps(data, ensure_ascii=False, indent=1) if args.json else render_markdown(data)
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
        print(f"written: {args.out}", file=sys.stderr)
    else:
        print(text)
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
