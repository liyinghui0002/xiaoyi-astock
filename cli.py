"""命令行入口（v2）。

用法：
  python3 cli.py list
  python3 cli.py run u14_market_feed
  python3 cli.py run u05_ecosystem --test          # 测试模式：写测试库/测试池，不碰实盘
  python3 cli.py run all --force                   # 全部已实现单元（--force 忽略时段限制）
  python3 cli.py report u05_ecosystem
  python3 cli.py selfcheck u05_ecosystem
"""
from __future__ import annotations

import argparse
import json
import sys

from core.config import ensure_dirs
from core.clock import trading_phase
from registry import ORDERED_IDS, PLANNED, UNITS


def _print(obj) -> None:
    print(json.dumps(obj, ensure_ascii=False, indent=2, default=str))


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
    p_rep.add_argument("--test", action="store_true", help="读取测试库/测试池")
    p_sc = sub.add_parser("selfcheck")
    p_sc.add_argument("unit")
    p_sc.add_argument("--test", action="store_true", help="对测试库/测试池自检")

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
        _print({"implemented": len(UNITS), "planned": len(PLANNED), "current_phase": trading_phase(), "units": units})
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
        u = UNITS[args.unit](mode="test" if args.test else "normal")
        try:
            _print(u.report())
        finally:
            u.close()
        return 0

    if args.cmd == "selfcheck":
        u = UNITS[args.unit](mode="test" if args.test else "normal")
        try:
            _print(u.selfcheck())
        finally:
            u.close()
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
