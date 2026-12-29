"""个股资金态度统一判定（单一语义，规则 FUND_ATTITUDE_001）。

落地蓝图 2.1（资金认可第一，资金行为优先）与 16.4（资金行为证据分层）的
最小可复用判定层，供 U19 二次复核单元（以及后续策略单元）共享：

- 输入：U13 `fund_flow_daily` 经 `aggregate_fund_flow_windows` 聚合出的
  3/5 交易日净流入窗口（供应商估算层，Evidence tier = provider_estimate）。
- 输出：五态资金态度 + 连续性标注 + 证据等级 + 局限声明。

边界（不可违背）：
1. 供应商主力净流入是分类估算，不是交易所逐笔真实资金；
   态度输出永远携带 evidence_tier 与 limitation，不得冒充真实资金结论。
2. 窗口不完整（缺交易日/时间戳无效/混合供应商口径）一律 insufficient_data，
   不得用成交额、换手或量价代理补零、补齐或替代净额窗口。
3. 本模块只提供判定，不做任何推荐、不否决原单元结论、不写存储。
"""
from __future__ import annotations

from typing import Any

ATTITUDE_FUNDED = "fund_backed"          # 3日与5日净流入同为正（资金持续认可方向）
ATTITUDE_WITHDRAWING = "fund_withdrawing"  # 3日与5日净流入同为负（资金撤退方向）
ATTITUDE_DIVERGENT = "fund_divergent"    # 3日与5日方向相反（短线与中线分歧）
ATTITUDE_BALANCED = "fund_balanced"      # 净额近零（5日窗口平衡）
ATTITUDE_INSUFFICIENT = "insufficient_data"  # 窗口不完整，无法判定

_ALL_ATTITUDES = (
    ATTITUDE_FUNDED, ATTITUDE_WITHDRAWING, ATTITUDE_DIVERGENT,
    ATTITUDE_BALANCED, ATTITUDE_INSUFFICIENT,
)

# 5 日窗口中净流入天数占比达到该值视为“持续”，低于则视为单日脉冲。
SUSTAINED_POSITIVE_DAY_RATIO = 0.6

_LIMITATION = (
    "供应商主力净流入为分类估算口径（Evidence tier: provider_estimate），"
    "不代表交易所逐笔真实资金；窗口缺日不补零，量价代理不替代净额窗口"
)


def classify_fund_attitude(windows: dict[str, Any]) -> dict[str, Any]:
    """Classify per-symbol fund attitude from aggregated 3/5-day net-flow windows.

    ``windows`` is the output of ``units.u13_fund_flow_windows
    .aggregate_fund_flow_windows`` (or ``invalid_fund_flow_windows``).
    """
    window_map = (windows or {}).get("windows") or {}
    w3 = window_map.get("3") or {}
    w5 = window_map.get("5") or {}
    status3 = str(w3.get("status") or "")
    status5 = str(w5.get("status") or "")
    base: dict[str, Any] = {
        "rule": "FUND_ATTITUDE_001",
        "evidence_tier": "provider_estimate_net_flow",
        "limitation": _LIMITATION,
        "window_status": {"3": status3, "5": status5},
    }
    if status3 != "complete" or status5 != "complete":
        return {
            **base,
            "attitude": ATTITUDE_INSUFFICIENT,
            "sustained": None,
            "net_3d": None, "net_5d": None,
            "net_pct_of_turnover_5d": None,
            "positive_day_ratio_5d": None,
            "trailing_positive_streak_5d": None,
            "trailing_negative_streak_5d": None,
            "direction_5d": None,
            "provider_contract": None,
        }
    net3 = w3.get("net_amount")
    net5 = w5.get("net_amount")
    if not isinstance(net3, (int, float)) or not isinstance(net5, (int, float)):
        return {**base, "attitude": ATTITUDE_INSUFFICIENT, "sustained": None,
                "net_3d": None, "net_5d": None,
                "net_pct_of_turnover_5d": None,
                "positive_day_ratio_5d": None,
                "trailing_positive_streak_5d": None,
                "trailing_negative_streak_5d": None,
                "direction_5d": None, "provider_contract": None}
    continuity = w5.get("continuity") or {}
    positive_ratio = continuity.get("positive_day_ratio")
    sustained = (isinstance(positive_ratio, (int, float))
                 and positive_ratio >= SUSTAINED_POSITIVE_DAY_RATIO)
    if net3 > 0 and net5 > 0:
        attitude = ATTITUDE_FUNDED
    elif net3 < 0 and net5 < 0:
        attitude = ATTITUDE_WITHDRAWING
    elif net3 == 0 or net5 == 0:
        attitude = ATTITUDE_BALANCED
    else:
        attitude = ATTITUDE_DIVERGENT
    return {
        **base,
        "attitude": attitude,
        "sustained": sustained,
        "net_3d": net3, "net_5d": net5,
        "net_pct_of_turnover_5d": w5.get("net_pct_of_turnover"),
        "positive_day_ratio_5d": positive_ratio,
        "trailing_positive_streak_5d": continuity.get("trailing_positive_streak"),
        "trailing_negative_streak_5d": continuity.get("trailing_negative_streak"),
        "direction_5d": w5.get("direction"),
        "provider_contract": w5.get("provider_contract"),
    }


def attitude_score_delta(attitude_result: dict[str, Any]) -> float:
    """U19 复核用的最小资金态度加分/减分建议（只作复核证据维度，不否决）。

    - 持续认可（5日过六成天数净流入且 3/5 日净额同向为正）: +12
    - 脉冲流入（净额同向为正但持续性不足）: +6
    - 撤退（3/5 日净额同向为负）: -12
    - 分歧（3日与5日方向相反）: -5
    - 均衡/证据不足: 0
    """
    attitude = str((attitude_result or {}).get("attitude") or ATTITUDE_INSUFFICIENT)
    if attitude == ATTITUDE_FUNDED:
        return 12.0 if attitude_result.get("sustained") else 6.0
    if attitude == ATTITUDE_WITHDRAWING:
        return -12.0
    if attitude == ATTITUDE_DIVERGENT:
        return -5.0
    return 0.0


def attitude_reason_phrase(attitude_result: dict[str, Any]) -> str:
    """Human-readable short phrase for U19 reason strings."""
    attitude = str((attitude_result or {}).get("attitude") or ATTITUDE_INSUFFICIENT)
    net5 = attitude_result.get("net_5d")
    net3 = attitude_result.get("net_3d")

    def yi(value: Any) -> str:
        return f"{value / 1e8:.2f}亿" if isinstance(value, (int, float)) else "UNKNOWN"

    if attitude == ATTITUDE_FUNDED:
        prefix = "持续认可" if attitude_result.get("sustained") else "脉冲流入"
        return f"资金态度：{prefix}(5日净流入{yi(net5)})"
    if attitude == ATTITUDE_WITHDRAWING:
        return f"资金态度：撤退(5日净流出{yi(abs(net5)) if isinstance(net5, (int, float)) else 'UNKNOWN'})"
    if attitude == ATTITUDE_DIVERGENT:
        return f"资金态度：分歧(3日{yi(net3)}/5日{yi(net5)})"
    if attitude == ATTITUDE_BALANCED:
        return "资金态度：均衡(净额近零)"
    return "资金态度：证据不足(净额窗口未覆盖)"
