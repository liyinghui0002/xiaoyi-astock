"""命令行入口（v2）。

用法：
  python3 cli.py list
  python3 cli.py run u14_market_feed
  python3 cli.py run u05_ecosystem --test          # 测试模式：写测试库/测试池，不碰实盘
  python3 cli.py run all --force                   # 全部已实现单元（--force 忽略时段限制）
  python3 cli.py report u05_ecosystem
  python3 cli.py selfcheck u05_ecosystem
  python3 cli.py replay <run_id> [--unit u05_ecosystem] [--full]   # S-06 复盘回放
"""
from __future__ import annotations

import argparse
import json
import sqlite3
import sys
from pathlib import Path

from core import facts
from core.config import ensure_dirs, unit_dir
from core.clock import trading_phase
from registry import ORDERED_IDS, PLANNED, UNITS


def _print(obj) -> None:
    print(json.dumps(obj, ensure_ascii=False, indent=2, default=str))


def _replay(run_id: str, unit: str | None, full: bool) -> dict:
    """S-06 复盘回放：按 run_id 还原当时的结论、证据快照与引用的公共事实。

    只读生产库（state.sqlite）与共享池 facts；不写任何状态。
    facts 保留策略为每日最新4份、7天内（见 ci/snapshot.py），更早的引用会标注 unavailable。
    """
    out: dict = {"run_id": run_id, "units": []}
    for uid in ORDERED_IDS:
        if unit and uid != unit:
            continue
        db = Path(unit_dir(uid)) / "state.sqlite"
        if not db.exists():
            continue
        conn = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
        conn.row_factory = sqlite3.Row
        try:
            run = conn.execute(
                "SELECT run_id, mode, started_at, status, detail FROM runs WHERE run_id=?",
                (run_id,)).fetchone()
            evs = conn.execute(
                "SELECT symbol, name, box, strategy_id, current_status, reason, "
                "evidence_snapshot, source_timestamp, collected_at, rule_version "
                "FROM events WHERE run_id=? AND box != 'runlog' ORDER BY event_time",
                (run_id,)).fetchall()
        finally:
            conn.close()
        if not run and not evs:
            continue
        detail = json.loads(run["detail"] or "{}") if run else {}
        events = []
        for e in evs:
            ev = {"symbol": e["symbol"], "name": e["name"], "box": e["box"],
                  "strategy_id": e["strategy_id"], "status": e["current_status"],
                  "reason": e["reason"], "source_timestamp": e["source_timestamp"],
                  "collected_at": e["collected_at"]}
            try:
                evidence = json.loads(e["evidence_snapshot"] or "{}")
            except json.JSONDecodeError:
                evidence = {}
            ref = (evidence or {}).get("fact_ref") or {}
            if ref:
                ev["fact_ref"] = ref
                f = facts.read_fact(ref.get("kind", ""), date=ref.get("data_date"))
                if f is None:
                    ev["fact_replay"] = "unavailable（超出 facts 保留窗口或已清理）"
                else:
                    payload = f.get("payload")
                    summary = {"kind": f.get("kind"), "data_date": f.get("data_date"),
                               "collected_at": f.get("collected_at"), "quality": f.get("quality"),
                               "rows": len(payload) if isinstance(payload, list) else "-"}
                    ev["fact_replay"] = summary
                    if full and isinstance(payload, list):
                        ev["fact_replay"]["payload"] = payload[:50]
            ev["evidence"] = evidence
            events.append(ev)
        out["units"].append({
            "unit_id": uid,
            "started_at": run["started_at"] if run else None,
            "mode": run["mode"] if run else None,
            "status": run["status"] if run else None,
            "coverage": detail.get("coverage"),
            "events": events,
        })
    if not out["units"]:
        out["note"] = "未在任何单元生产库中找到该 run_id（注意：--test 模式写入测试库，不在回放范围）"
    return out


def main(argv=None) -> int:
    ensure_dirs()
    ap = argparse.ArgumentParser(prog="xiaoyi-astock")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("list")
    p_run = sub.add_parser("run")
    p_run.add_argument("unit")
    p_run.add_argument("--test", action="store_true", help="测试模式（写 state.test.sqlite 与 shared_pool-test）")
    p_run.add_argument("--force", action="store_true", help="忽略时段限制")
    p_rep = sub.add_parser("report")
    p_rep.add_argument("unit")
    p_sc = sub.add_parser("selfcheck")
    p_sc.add_argument("unit")
    p_rp = sub.add_parser("replay", help="复盘回放：按 run_id 还原当时结论与证据（S-06）")
    p_rp.add_argument("run_id")
    p_rp.add_argument("--unit", help="限定单元（默认全库搜索）")
    p_rp.add_argument("--full", action="store_true", help="回放时附带 fact payload 前 50 行")

    args = ap.parse_args(argv)
    if args.cmd == "list":
        units = []
        for uid in sorted(PLANNED):
            cls = UNITS.get(uid)
            units.append({
                "unit_id": uid, "name": PLANNED[uid],
                "implemented": bool(cls),
                "cycle": cls.cycle if cls else None,
                "rule_version": cls.rule_version if cls else None,
            })
        _print({"implemented": sum(1 for uid in PLANNED if uid in UNITS), "planned": len(PLANNED), "research_runtime": sorted(set(UNITS) - set(PLANNED)), "current_phase": trading_phase(), "units": units})
        return 0

    ids = ORDERED_IDS if getattr(args, "unit", "all") == "all" else [args.unit]

    if args.cmd == "run":
        out = []
        for uid in ids:
            if uid not in UNITS:
                out.append({"unit_id": uid, "status": "not_implemented", "planned_name": PLANNED.get(uid)})
                continue
            u = UNITS[uid](mode="test" if args.test else "normal")
            if args.force:
                u.params["ignore_phase"] = True
            try:
                out.append(u.run())
            finally:
                u.close()
        _print(out if len(out) > 1 else out[0])
        return 0

    if args.cmd == "report":
        u = UNITS[args.unit]()
        try:
            _print(u.report())
        finally:
            u.close()
        return 0

    if args.cmd == "replay":
        _print(_replay(args.run_id, args.unit, args.full))
        return 0

    if args.cmd == "selfcheck":
        u = UNITS[args.unit]()
        try:
            _print(u.selfcheck())
        finally:
            u.close()
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
