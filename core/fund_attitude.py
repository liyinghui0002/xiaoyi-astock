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


# ---------------------------------------------------------------------------
# 只读标注（供 U01–U05 策略单元复用；参照 core.risk_annotation 模式）
# ---------------------------------------------------------------------------
FUND_ATTITUDE_FIELD = "fund_attitude"
FUND_FLOW_FACT_SOURCE = "fact:fund_flow_daily"


def build_symbol_attitudes(flow_fact: Any,
                           as_of: str,
                           symbols: list[str] | tuple[str, ...] | None = None,
                           ) -> dict[str, dict[str, Any]]:
    """Build symbol -> attitude map from the fund_flow_daily shared fact.

    Read-only helper for strategy units that annotate their own outputs with
    the fund attitude. Mirrors ``risk_annotation.build_u29_flags`` semantics:

    - any failure (missing/invalid fact, invalid records, calendar issues)
      degrades to ``{}`` and never blocks the calling unit;
    - when ``symbols`` is given, only those symbols are classified (payload
      symbols outside the list are ignored);
    - trading-calendar semantics are the single shared source
      (``core.calendar.expected_completed_trading_days``); when the calendar
      is unavailable every symbol degrades to insufficient_data, which is
      the honest annotation rather than a guess.
    """
    try:
        if not isinstance(flow_fact, dict):
            return {}
        payload = flow_fact.get("payload")
        if not isinstance(payload, list):
            return {}
        wanted = {str(s) for s in symbols} if symbols else None
        flow_by_symbol: dict[str, list[dict[str, Any]]] = {}
        for record in payload:
            symbol = str((record or {}).get("symbol") or "").strip()
            if not symbol or (wanted is not None and symbol not in wanted):
                continue
            flow_by_symbol.setdefault(symbol, []).append(record)
        if not flow_by_symbol:
            return {}
        from core import calendar
        expected_trading_days = calendar.expected_completed_trading_days(as_of)
        if not expected_trading_days:
            return {symbol: classify_fund_attitude({}) for symbol in flow_by_symbol}
        from units.u13_fund_flow_windows import (
            aggregate_fund_flow_windows,
            invalid_fund_flow_windows,
        )
        result: dict[str, dict[str, Any]] = {}
        for symbol, records in flow_by_symbol.items():
            try:
                windows = aggregate_fund_flow_windows(records, as_of,
                                                      expected_trading_days=expected_trading_days)
            except ValueError:
                windows = invalid_fund_flow_windows(as_of, "ValueError")
            result[symbol] = classify_fund_attitude(windows)
        return result
    except Exception:
        return {}


def annotate_fund_attitude(boxes: dict[str, Any],
                           attitudes: dict[str, dict[str, Any]],
                           ) -> int:
    """Attach evidence['fund_attitude'] in place across boxes (read-only).

    Same in-place contract as ``risk_annotation.annotate_u29_risk``: only
    touches existing evidence dicts and source_ids; never changes score,
    box assignment, risks or invalid_conditions. Returns the number of
    distinct evidence objects annotated.
    """
    if not attitudes or not isinstance(boxes, dict):
        return 0
    seen_evidence: set[int] = set()
    matched = 0
    for items in boxes.values():
        if not isinstance(items, list):
            continue
        for item in items:
            if not isinstance(item, dict):
                continue
            symbol = str(item.get("symbol") or "").strip()
            attitude = attitudes.get(symbol)
            if attitude is None:
                continue
            evidence = item.get("evidence")
            if not isinstance(evidence, dict):
                continue
            evidence[FUND_ATTITUDE_FIELD] = attitude
            source_ids = item.get("source_ids")
            source_ids = list(source_ids) if isinstance(source_ids, list) else []
            if FUND_FLOW_FACT_SOURCE not in source_ids:
                source_ids.append(FUND_FLOW_FACT_SOURCE)
                item["source_ids"] = source_ids
            if id(evidence) not in seen_evidence:
                seen_evidence.add(id(evidence))
                matched += 1
    return matched


def annotate_boxes_with_fund_attitude(boxes: dict[str, Any],
                                      mode: str,
                                      as_of: str,
                                      symbols: list[str] | tuple[str, ...] | None = None,
                                      ) -> int:
    """One-shot helper: read the shared fund_flow_daily fact and annotate boxes.

    For strategy units that only need the annotation (no scoring impact):
    ``fa_annotated = fund_attitude.annotate_boxes_with_fund_attitude(
        boxes, self.mode, as_of)``. Missing fact / any failure → 0 annotations,
    never blocks the calling unit.
    """
    from core import facts
    return annotate_fund_attitude(
        boxes,
        build_symbol_attitudes(facts.read_fact("fund_flow_daily", mode=mode),
                               as_of, symbols))
