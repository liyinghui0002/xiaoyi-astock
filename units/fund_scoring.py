"""各策略独立使用的资金行为参考分；不把供应商估算净流入冒充真实主力资金。"""
from __future__ import annotations


def _clamp(value: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, value))


def capital_behavior_reference_score(snapshot: dict, observation: dict | None = None) -> dict:
    """0–50 分参考维度：成交额活跃度25、换手活跃度10、价格相对分时均价15。

    U13缺失或分时均价缺失时仅缺少对应证据分，不阻断策略运行。
    龙虎榜/供应商净流入作为证据展示，不进入本评分，避免弱口径误导。
    """
    observation = observation or {}
    amount = float(snapshot.get("amount") or 0)
    turnover = float(snapshot.get("turnover") or 0)
    amount_score = round(_clamp(amount / 3e9) * 25, 2)
    turnover_score = round(_clamp(turnover / 20.0) * 10, 2)
    bias = observation.get("price_vs_vwap_pct")
    vwap_score = round(_clamp((float(bias) + 1.0) / 3.0) * 15, 2) if bias is not None else 0.0
    return {
        "score": round(amount_score + turnover_score + vwap_score, 2),
        "max_score": 50,
        "components": {"amount_activity": amount_score, "turnover_activity": turnover_score,
                       "price_vs_vwap": vwap_score},
        "price_vs_vwap_pct": bias,
        "observation_available": bool(observation),
        "vendor_net_flow_used_for_score": False,
    }
