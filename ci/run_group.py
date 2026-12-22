"""CI 分组启动器（外部闹钟，不是中央调度器）。

职责：按分组逐个独立启动单元（每个单元自带单实例锁/时段校验/异常隔离），
汇总回执。任何单元失败不影响其他单元，也不让 workflow 整体失败。

红线：u08_position_t（用户持仓私有数据）永不在公共 Runner 上运行。
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from time import perf_counter

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core.calendar import is_trade_day  # S-03：真实交易日（周末+交易所休市日）
from core.clock import now_iso, now_sh, trading_phase  # noqa: E402
from core.config import ensure_dirs  # noqa: E402
from registry import UNITS  # noqa: E402

# 分组 = 蓝图时段 → 单元清单。单元之间无依赖强制，仅按数据供给习惯排序。
GROUPS: dict[str, list[str]] = {
    "premarket": ["u15_global_review", "u16_prewarm"],
    "auction": ["u14_market_feed", "u17_auction"],
    "intraday": ["u14_market_feed", "u11_theme_sentiment", "u01_leader", "u02_second_leader",
                 "u13_fund_flow", "u06_demon_radar", "u09_candidate_t",
                 "u18_intraday_scan", "u19_double_check", "u20_afternoon_watch"],
    "daily": ["u03_old_leader", "u04_ambush", "u05_ecosystem", "u07_omission_scan",
              "u09_candidate_t", "u10_announcement"],
    "close": ["u14_market_feed", "u21_tail_watch"],
    "afterhours": ["u14_market_feed", "u22_close_archive", "u23_daily_review",
                   "u26_learning", "u27_display"],
    "weekly": ["u12_risk_profile", "u24_weekly_review"],
    "monthly": ["u25_monthly_review"],
}
# 全量隔离验收先运行一次U14，确保所有单元读取同一份本轮market_all事实快照。
# 生产分组/cron不变；这里仅调整GROUPS["all"]的隔离验收顺序。
# U09仍保留在intraday生产组供早期观察；全量验收组只在daily组U07之后运行一次。
_all_groups = ("premarket", "auction", "intraday", "daily", "close",
               "afterhours", "weekly", "monthly")
GROUPS["all"] = ["u14_market_feed"] + [
    uid for g in _all_groups for uid in GROUPS[g]
    if uid != "u14_market_feed"
    and not (g == "intraday" and uid == "u09_candidate_t")
]
GROUPS["all"] = list(dict.fromkeys(GROUPS["all"]))

PRIVATE_NEVER_CI = {"u08_position_t"}

# schedule(cron 字符串) → 分组；同一 cron 覆盖多个小时时用当前上海时间细分
SCHEDULE_MAP = {
    "40 0 * * 1-5": "premarket",
    "20 1 * * 1-5": "auction",
    "15 2 * * 1-5": "daily",
    "10 7 * * 1-5": "afterhours",
    "40 7 * * 5": "weekly",
    "50 7 1 * *": "monthly",
    "5 2,3,5,6 * * 1-5": "intraday",
    "35 1,2,3,5,6 * * 1-5": "intraday",  # 14:35 那次细分为 close
    "7 * * * 1-5": "watchdog",           # E-24：每小时第7分钟兑底心跳，补跑该跑未跑的组
}

WATCHDOG_INTRADAY_THROTTLE_MIN = 75  # 盘中组为刷新型：距上次运行不足此分钟数则不补跑


def _today_group_receipts(today: str) -> list[dict]:
    """读回当日 CI 回执（restore 会从 runtime-data 带回 data/logs/ci_*.json）。"""
    log_dir = ROOT / "data" / "logs"
    if not log_dir.exists():
        return []
    out = []
    for f in sorted(log_dir.glob("ci_*.json")):
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if str(d.get("started_at", "")).startswith(today) and d.get("mode") != "test":
            out.append(d)
    return out


def catchup_plan(now=None) -> list[str]:
    """watchdog 兑底：按调度表返回“截至现在今天应跑但未跑/需要刷新”的组。

    原则：一次性组（premarket/daily/close/afterhours/weekly/monthly）当日没跑过就补；
    竞价组只在窗口内补（出窗不补，u17 按设计 skip）；
    盘中组是刷新型，窗口内且距上次运行超过节流间隔才补。
    """
    from core.clock import now_sh as _now
    now = now or _now()
    if now.weekday() >= 5:  # 防御：函数级也拒绝周末（法定节假日仍由 main 守卫+单元数据日期校验兑底）
        return []
    today = now.strftime("%Y-%m-%d")
    t = now.strftime("%H:%M")
    ran: dict[str, str] = {}  # group -> 最后一次 HH:MM
    for d in _today_group_receipts(today):
        g = d.get("group")
        ts = str(d.get("finished_at") or d.get("started_at") or "")
        if g and ts[11:16] and (g not in ran or ts[11:16] > ran[g]):
            ran[g] = ts[11:16]

    def _last(g: str) -> str:
        return ran.get(g, "")

    def _minutes_ago(hhmm: str) -> int:
        if not hhmm:
            return 24 * 60
        return max(now.hour * 60 + now.minute - (int(hhmm[:2]) * 60 + int(hhmm[3:5])), 0)

    plan: list[str] = []
    if "08:40" <= t <= "12:00" and not _last("premarket"):
        plan.append("premarket")
    if "09:20" <= t <= "09:40" and not _last("auction"):
        plan.append("auction")
    if "10:15" <= t <= "16:30" and not _last("daily"):
        plan.append("daily")
    if "09:35" <= t <= "14:30" and _minutes_ago(_last("intraday")) >= WATCHDOG_INTRADAY_THROTTLE_MIN:
        plan.append("intraday")
    if "14:35" <= t <= "15:20" and not _last("close"):
        plan.append("close")
    if "15:10" <= t <= "23:59" and not _last("afterhours"):
        plan.append("afterhours")
    if now.weekday() == 4 and "15:40" <= t <= "23:59" and not _last("weekly"):
        plan.append("weekly")
    if now.day == 1 and "15:50" <= t <= "23:59" and not _last("monthly"):
        plan.append("monthly")
    return plan


def resolve_group(schedule: str | None, group: str | None) -> str:
    if group:
        return group
    if not schedule:
        raise SystemExit("必须提供 --group 或 --schedule")
    g = SCHEDULE_MAP.get(schedule.strip())
    if g is None:
        raise SystemExit(f"未登记的 schedule: {schedule!r}（新增 cron 必须同步登记 SCHEDULE_MAP）")
    if schedule.strip() == "35 1,2,3,5,6 * * 1-5" and now_sh().hour >= 14:
        return "close"
    return g


def run_units(uids: list[str], mode: str, force: bool) -> list[dict]:
    """逐个独立启动单元；构造/运行/关闭外围异常同样局部隔离，不中断同组后续单元（同 E-19 方向）。"""
    receipts = []
    for uid in uids:
        queued_at = now_iso()
        phase_at_start = trading_phase()
        tick = perf_counter()
        runner_started_at = queued_at
        cls = UNITS.get(uid)
        if cls is None:
            finished_at = now_iso()
            receipts.append({
                "unit_id": uid, "status": "not_implemented",
                "queued_at": queued_at, "runner_started_at": queued_at,
                "runner_finished_at": finished_at,
                "runner_elapsed_ms": round((perf_counter() - tick) * 1000, 3),
                "phase_at_start": phase_at_start,
                "reason": "unit_id未注册",
                "consumed_facts": [],
                "consumed_outputs": [],
            })
            continue
        u = None
        r: dict | None = None
        try:
            u = cls(mode=mode)
            if force:
                u.params["ignore_phase"] = True
            runner_started_at = now_iso()
            r = u.run()
            if r is None:
                r = {"unit_id": uid, "status": "failed",
                     "error": "UnitBase.run() returned None"}
        except Exception as exc:  # noqa: BLE001 —— 外围异常不得中断同组后续单元
            r = {"unit_id": uid, "status": "failed", "error": f"{type(exc).__name__}: {exc}"}
        finally:
            if u is not None:
                try:
                    u.close()
                except Exception as exc:  # noqa: BLE001 —— 关闭失败不能中断后续单元
                    r = r or {"unit_id": uid, "status": "failed"}
                    r.setdefault("unit_id", uid)
                    if r.get("status") != "failed":
                        r.update({"status": "failed",
                                  "error": f"close failed: {type(exc).__name__}: {exc}"})
        runner_finished_at = now_iso()
        receipt = {k: r.get(k) for k in
                   ("unit_id", "name", "run_id", "mode", "rule_version",
                    "started_at", "finished_at", "status", "written", "coverage",
                    "published_to_pool", "consumed_facts", "consumed_outputs", "reason", "phase", "notes",
                    "error", "traceback")}
        receipt.update({
            "queued_at": queued_at,
            "runner_started_at": runner_started_at,
            "runner_finished_at": runner_finished_at,
            "runner_elapsed_ms": round((perf_counter() - tick) * 1000, 3),
            "phase_at_start": phase_at_start,
            "consumed_fact_count": len(r.get("consumed_facts") or []),
            "consumed_output_count": len(r.get("consumed_outputs") or []),
        })
        receipts.append(receipt)
        print(f"[{runner_finished_at}] {uid}: {r.get('status')}", flush=True)
    return receipts


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--group")
    ap.add_argument("--schedule")
    ap.add_argument("--mode", choices=["normal", "test"], default="normal")
    ap.add_argument("--force", action="store_true", help="忽略交易日/时段限制（仅调试用）")
    args = ap.parse_args()

    ensure_dirs()
    group = resolve_group(args.schedule, args.group)

    if not is_trade_day() and not args.force:
        summary = {"group": group, "mode": args.mode, "started_at": now_iso(),
                   "phase": trading_phase(), "trade_day": is_trade_day(),
                   "private_excluded": [], "receipts": [], "status": "skipped",
                   "reason": "非交易日（周末；法定节假日由单元数据日期校验兜底，见 S-03）"}
        _finish(summary)
        return 0

    if group == "watchdog":
        plans = catchup_plan()
        if not plans:
            summary = {"group": "watchdog", "mode": args.mode, "started_at": now_iso(),
                       "phase": trading_phase(), "trade_day": is_trade_day(),
                       "status": "skipped", "catchup_plan": [],
                       "reason": "今天计划内的组均已运行或不在补跑窗口，无需兜底",
                       "private_excluded": [], "receipts": []}
            _finish(summary)
            return 0
        uids = list(dict.fromkeys(uid for g in plans for uid in GROUPS.get(g, [])))
        uids = [u for u in uids if u not in PRIVATE_NEVER_CI]
        summary = {"group": "watchdog", "mode": args.mode, "started_at": now_iso(),
                   "phase": trading_phase(), "trade_day": is_trade_day(),
                   "catchup_plan": plans, "private_excluded": [], "receipts": []}
        summary["receipts"] = run_units(uids, args.mode, args.force)
        statuses = [r.get("status") for r in summary["receipts"]]
        summary["status"] = ("failed" if statuses and all(s == "failed" for s in statuses)
                             else "done")
        summary["finished_at"] = now_iso()
        _finish(summary)
        return 0

    uids = [u for u in GROUPS[group] if u not in PRIVATE_NEVER_CI]
    skipped_private = [u for u in GROUPS[group] if u in PRIVATE_NEVER_CI]

    summary = {"group": group, "mode": args.mode, "started_at": now_iso(),
               "phase": trading_phase(), "trade_day": is_trade_day(),
               "private_excluded": skipped_private, "receipts": []}

    summary["receipts"] = run_units(uids, args.mode, args.force)

    statuses = [r.get("status") for r in summary["receipts"]]
    summary["status"] = ("failed" if statuses and all(s == "failed" for s in statuses)
                         else "done")
    summary["finished_at"] = now_iso()
    _finish(summary)
    return 0


def _finish(summary: dict) -> None:
    log_dir = ROOT / "data" / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    ts = now_sh().strftime("%Y%m%d_%H%M%S")
    out = log_dir / f"ci_{summary['group']}_{ts}.json"
    out.write_text(json.dumps(summary, ensure_ascii=False, indent=2, default=str),
                   encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2, default=str))
    step_summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if step_summary:
        lines = [f"## 小艺分组运行：{summary['group']}（{summary['mode']}）",
                 f"- 状态：{summary.get('status')} ｜ 时段：{summary['phase']} ｜ 交易日：{summary['trade_day']}",
                 "", "| 单元 | 状态 | 写入 | 入池 |", "|---|---|---|---|"]
        for r in summary["receipts"]:
            w = (r.get("written") or {}).get("total", "-")
            lines.append(f"| {r.get('unit_id')} | {r.get('status')} | {w} | "
                         f"{r.get('published_to_pool', '-')} |")
        with open(step_summary, "a", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    sys.exit(main())
