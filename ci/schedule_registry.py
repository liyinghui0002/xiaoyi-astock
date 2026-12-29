"""Single schedule/group registry and declarative producer-consumer contract."""
from __future__ import annotations

ACTIVE_SCHEDULE_MAP: dict[str, str] = {
    "0 0 * * 0,6": "global_collect",
    "40 0 * * 1-5": "premarket",
    "20 1 * * 1-5": "auction",
    "35 1,2,3,5 * * 1-5": "intraday",
    "35 6 * * 1-5": "close",
    "5 2,3,5,6 * * 1-5": "intraday",
    "15 2 * * 1-5": "daily",
    "25 2 * * 1-5": "prelayout",
    "45 7 * * 1-5": "watchdog",  # 15:45 独立 watchdog：复核并补跑 15:10 未完成的 afterhours（#111 等价）
    "10 7 * * 1-5": "afterhours",
    "40 7 * * 5": "weekly",
    "50 7 1 * *": "monthly",
    "7,27,47 * * * 1-5": "watchdog",
}
LEGACY_SCHEDULE_ALIASES: dict[str, str] = {
    "7 * * * 1-5": "watchdog",
    "35 1,2,3,5,6 * * 1-5": "intraday",
}
SCHEDULE_MAP: dict[str, str] = {**ACTIVE_SCHEDULE_MAP, **LEGACY_SCHEDULE_ALIASES}

GROUP_ORDER = (
    "premarket", "auction", "intraday", "daily", "close",
    "afterhours", "weekly", "monthly", "prelayout",
)
PRODUCER_UNITS = ("u14_market_feed", "u13_fund_flow")

GROUPS: dict[str, list[str]] = {
    "premarket": ["u15_global_review", "u16_prewarm", "u27_display"],
    "auction": ["u14_market_feed", "u17_auction"],
    "intraday": [
        "u14_market_feed", "u13_fund_flow",
        "u01_leader", "u02_second_leader", "u06_demon_radar",
        "u09_candidate_t", "u11_theme_sentiment", "u18_intraday_scan",
        "u19_double_check", "u20_afternoon_watch", "u27_display",
    ],
    "daily": [
        "u14_market_feed", "u13_fund_flow",
        "u03_old_leader", "u04_ambush", "u05_ecosystem",
        "u07_omission_scan", "u10_announcement", "u29_early_risk",
    ],
    "close": ["u14_market_feed", "u13_fund_flow", "u21_tail_watch", "u27_display"],
    "afterhours": [
        "u14_market_feed", "u13_fund_flow",
        "u22_close_archive", "u23_daily_review", "u26_learning", "u27_display",
    ],
    "weekly": ["u12_risk_profile", "u24_weekly_review"],
    "monthly": ["u25_monthly_review"],
    "prelayout": ["u28_pre_layout"],
    "global_collect": ["u15_global_review"],
    "watchdog": [],
}
GROUPS["all"] = list(dict.fromkeys(uid for group in GROUP_ORDER for uid in GROUPS[group]))

UNIT_DEPENDENCIES: dict[str, tuple[str, ...]] = {
    "u17_auction": ("u14_market_feed",),
    "u01_leader": PRODUCER_UNITS,
    "u02_second_leader": PRODUCER_UNITS,
    "u03_old_leader": PRODUCER_UNITS,
    "u04_ambush": PRODUCER_UNITS,
    "u05_ecosystem": PRODUCER_UNITS,
    "u06_demon_radar": PRODUCER_UNITS,
    "u07_omission_scan": PRODUCER_UNITS,
    "u09_candidate_t": PRODUCER_UNITS,
    "u10_announcement": PRODUCER_UNITS,
    "u11_theme_sentiment": PRODUCER_UNITS,
    "u18_intraday_scan": PRODUCER_UNITS,
    "u19_double_check": PRODUCER_UNITS,
    "u20_afternoon_watch": PRODUCER_UNITS,
    "u21_tail_watch": PRODUCER_UNITS,
    "u22_close_archive": PRODUCER_UNITS,
    "u23_daily_review": PRODUCER_UNITS,
    "u26_learning": PRODUCER_UNITS,
    "u27_display": PRODUCER_UNITS,
}
GROUP_INPUT_FACTS: dict[str, tuple[str, ...]] = {
    "auction": ("market_all", "market_index"),
    "intraday": ("market_all", "market_index", "fund_flow_daily", "fund_flow_windows"),
    "daily": ("market_all", "fund_flow_daily", "fund_flow_windows"),
    "close": ("market_all", "fund_flow_daily", "fund_flow_windows"),
    "afterhours": ("market_all", "fund_flow_daily", "fund_flow_windows"),
}
RECEIPT_RULES: dict[str, str] = {
    "default": "latest attempt; success/partial/skipped are terminal observations; failed/missing/not_implemented remain incomplete",
    "premarket": "same-day U15/U16 facts plus U27 morning_report output; U27 must be terminal",
    "close": "same-day U14/U13/U21 facts plus U27 close_watch_report output; U27 must be terminal",
    "prelayout": "U28 same-day broad snapshot with rows_written > 0",
    "afterhours": "same-day usable U14 market_all plus receipt-bound U22/U23/U26/U27 outputs; U13 fund_flow_daily is optional enrichment and does not determine completion",
    "watchdog": "reconcile latest attempt per group and unique per-unit receipts; stale earlier success cannot mask later failure",
}
WATCHDOG_INTRADAY_THROTTLE_MIN = 75
