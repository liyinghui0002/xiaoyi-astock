"""单元注册表：unit_id -> 实现类。仅用于命令行定位，不是中央调度器。"""
from __future__ import annotations

from typing import Type

from core.unit import UnitBase
from units.u01_leader import U01Leader
from units.u02_second_leader import U02SecondLeader
from units.u03_old_leader import U03OldLeader
from units.u04_ambush import U04Ambush
from units.u05_ecosystem import U05Ecosystem
from units.u06_demon_radar import U06DemonRadar
from units.u07_omission_scan import U07OmissionScan
from units.u08_position_t import U08PositionT
from units.u09_candidate_t import U09CandidateT
from units.u10_announcement import U10Announcement
from units.u11_theme_sentiment import U11ThemeSentiment
from units.u12_risk_profile import U12RiskProfile
from units.u13_fund_flow import U13FundFlow
from units.u14_market_feed import U14MarketFeed
from units.u15_global_review import U15GlobalReview
from units.u16_prewarm import U16Prewarm
from units.u17_auction import U17Auction
from units.u18_intraday_scan import U18IntradayScan
from units.u19_double_check import U19DoubleCheck
from units.u20_afternoon_watch import U20AfternoonWatch
from units.u21_tail_watch import U21TailWatch
from units.u22_close_archive import U22CloseArchive
from units.u23_daily_review import U23DailyReview
from units.u24_weekly_review import U24WeeklyReview
from units.u25_monthly_review import U25MonthlyReview
from units.u26_learning import U26Learning
from units.u27_display import U27Display
from units.u28_pre_layout import U28PreLayout
from units.u29_early_risk import U29EarlyRisk

UNITS: dict[str, Type[UnitBase]] = {c.unit_id: c for c in [
    U14MarketFeed, U05Ecosystem,
    U01Leader, U02SecondLeader, U03OldLeader, U04Ambush, U06DemonRadar, U07OmissionScan,
    U08PositionT, U09CandidateT,
    U10Announcement, U11ThemeSentiment, U12RiskProfile, U13FundFlow,
    U15GlobalReview, U16Prewarm, U17Auction, U18IntradayScan,
    U19DoubleCheck, U20AfternoonWatch, U21TailWatch, U22CloseArchive,
    U23DailyReview, U24WeeklyReview, U25MonthlyReview, U26Learning, U27Display, U28PreLayout, U29EarlyRisk,
]}

ORDERED_IDS = sorted(UNITS)

# 总蓝图 28 单元规划（状态见 PROGRESS.md）
PLANNED = {
    "u01_leader": "龙头选股策略", "u02_second_leader": "补涨龙/替补龙策略",
    "u03_old_leader": "老龙头复活策略", "u04_ambush": "潜伏机会策略",
    "u05_ecosystem": "市场生态策略", "u06_demon_radar": "妖股情报雷达",
    "u07_omission_scan": "遗漏对照体/曲线美扫描", "u08_position_t": "Position-T 持仓做T",
    "u09_candidate_t": "Candidate-T 非持仓做T", "u10_announcement": "公告/公司事件/政策情报",
    "u11_theme_sentiment": "题材/产业链/社会舆情情报", "u12_risk_profile": "公司历史与风险背景档案",
    "u13_fund_flow": "资金行为与市场资金数据", "u14_market_feed": "公共行情采集与快照",
    "u15_global_review": "盘前外部市场回顾", "u16_prewarm": "交易日预热",
    "u17_auction": "集合竞价观察", "u18_intraday_scan": "盘中动态扫描",
    "u19_double_check": "二次扫描与复核", "u20_afternoon_watch": "午后动态观察",
    "u21_tail_watch": "尾盘观察", "u22_close_archive": "收盘归档与当日复盘",
    "u23_daily_review": "每日策略复盘", "u24_weekly_review": "每周策略效果评估",
    "u25_monthly_review": "每月复盘与升级研究", "u26_learning": "A股系统自我学习与案例知识",
    "u27_display": "推荐展示与用户通知", "u28_pre_layout": "低位反复异动与资金预布局观察",
    "u29_early_risk": "上市公司异常经营与重大风险早期观察",
}
