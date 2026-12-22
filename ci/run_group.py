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

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core.clock import is_trade_day, now_iso, now_sh, trading_phase  # noqa: E402
from core.config import ensure_dirs  # noqa: E402
from registry import UNITS  # noqa: E402

# 分组 = 蓝图时段 → 单元清单。单元之间无依赖强制，仅按数据供给习惯排序。
GROUPS: dict[str, list[str]] = {
    "premarket": ["u15_global_review", "u16_prewarm"],
    "auction": ["u14_market_feed", "u17_auction"],
    "intraday": ["u14_market_feed", "u01_leader", "u02_second_leader", "u06_demon_radar",
                 "u09_candidate_t", "u11_theme_sentiment", "u13_fund_flow",
                 "u18_intraday_scan", "u19_double_check", "u20_afternoon_watch"],
    "daily": ["u03_old_leader", "u04_ambush", "u05_ecosystem", "u07_omission_scan",
              "u10_announcement"],
    "close": ["u14_market_feed", "u21_tail_watch"],
    "afterhours": ["u14_market_feed", "u22_close_archive", "u23_daily_review",
                   "u26_learning", "u27_display"],
    "weekly": ["u12_risk_profile", "u24_weekly_review"],
    "monthly": ["u25_monthly_review"],
}
GROUPS["all"] = [uid for g in ("premarket", "auction", "intraday", "daily", "close",
                               "afterhours", "weekly", "monthly") for uid in GROUPS[g]]
# 去重保序
GROUPS["all"] = list(dict.fromkeys(GROUPS["all"]))

PRIVATE_NEVER_CI = {"u08_position_t"}


def _run_one(uid: str, cls, mode: str, force: bool) -> dict:
    """隔离单个单元的完整生命周期；构造/配置/运行/关闭异常都不得中断同组后续单元。"""
    unit = None
    receipt = None
    stage = "construct"
    try:
        unit = cls(mode=mode)
        stage = "configure"
        if force:
            unit.params["ignore_phase"] = True
        stage = "run"
        receipt = unit.run()
        if not isinstance(receipt, dict):
            raise TypeError("unit.run() 必须返回 dict 回执")
        receipt.setdefault("unit_id", uid)
    except Exception as exc:  # noqa: BLE001 —— Runner 外围异常也必须局部隔离
        receipt = {"unit_id": uid, "status": "failed",
                   "failure_stage": stage, "error_type": type(exc).__name__}
    finally:
        if unit is not None:
            try:
                unit.close()
            except Exception as exc:  # noqa: BLE001 —— 关闭失败不能中断后续单元
                if receipt is None:
                    receipt = {"unit_id": uid, "status": "failed"}
                receipt.setdefault("unit_id", uid)
                receipt["cleanup_error_type"] = type(exc).__name__
                if receipt.get("status") != "failed":
                    previous = receipt.get("status")
                    receipt.update({"status": "failed", "failure_stage": "close",
                                    "previous_status": previous})
    return receipt or {"unit_id": uid, "status": "failed", "failure_stage": "unknown"}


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
}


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


def _summary_receipt(receipt: dict) -> dict:
    """压缩 Runner 回执，但保留跳过原因、时段和诊断说明。"""
    notes = receipt.get("notes") if isinstance(receipt.get("notes"), dict) else {}
    compact = {
        k: receipt.get(k) for k in
        ("unit_id", "status", "written", "coverage", "published_to_pool",
         "error", "failure_stage", "error_type", "cleanup_error_type",
         "previous_status", "run_id", "started_at", "finished_at")
    }
    compact.update({
        "reason": receipt.get("reason") or notes.get("reason"),
        "phase": receipt.get("phase") or notes.get("phase")
                 or (receipt.get("coverage") or {}).get("phase"),
        "notes": notes,
    })
    return compact


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--group")
    ap.add_argument("--schedule")
    ap.add_argument("--mode", choices=["normal", "test"], default="normal")
    ap.add_argument("--force", action="store_true", help="忽略交易日/时段限制（仅调试用）")
    args = ap.parse_args()

    ensure_dirs()
    group = resolve_group(args.schedule, args.group)
    uids = [u for u in GROUPS[group] if u not in PRIVATE_NEVER_CI]
    skipped_private = [u for u in GROUPS[group] if u in PRIVATE_NEVER_CI]

    summary = {"group": group, "mode": args.mode, "started_at": now_iso(),
               "phase": trading_phase(), "trade_day": is_trade_day(),
               "private_excluded": skipped_private, "receipts": []}

    if not is_trade_day() and not args.force:
        summary["status"] = "skipped"
        summary["reason"] = "非交易日（周末；法定节假日由单元数据日期校验兜底，见 S-03）"
        _finish(summary)
        return 0

    for uid in uids:
        cls = UNITS.get(uid)
        if cls is None:
            summary["receipts"].append({"unit_id": uid, "status": "not_implemented"})
            continue
        r = _run_one(uid, cls, args.mode, args.force)
        summary["receipts"].append(_summary_receipt(r))
        print(f"[{now_iso()}] {uid}: {r.get('status')}", flush=True)

    statuses = [r.get("status") for r in summary["receipts"]]
    summary["status"] = (
        "failed" if statuses and all(s == "failed" for s in statuses)
        else "partial" if any(s == "failed" for s in statuses)
        else "done"
    )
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
                 "", "| 单元 | 状态 | 写入 | 入池 | 原因/说明 |",
                 "|---|---|---:|---|---|"]
        for r in summary["receipts"]:
            w = (r.get("written") or {}).get("total", "-")
            notes = r.get("notes") or {}
            detail = r.get("reason") or notes.get("reason") or notes.get("note") or ""
            detail = str(detail).replace("|", "/").replace("\\n", " ")[:160]
            lines.append(f"| {r.get('unit_id')} | {r.get('status')} | {w} | "
                         f"{r.get('published_to_pool', '-')} | {detail} |")
        with open(step_summary, "a", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    sys.exit(main())
