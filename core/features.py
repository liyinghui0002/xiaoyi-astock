"""量价技术特征（纯计算、无策略语义）。"""
from __future__ import annotations

from typing import Any


def _ma(v: list[float], n: int) -> float | None:
    return sum(v[-n:]) / n if len(v) >= n else None


def limit_pct(code: str, name: str = "") -> float:
    if (name or "").startswith(("ST", "*ST")):
        return 5.0
    if (code or "").startswith(("30", "68")):
        return 20.0
    if (code or "").startswith(("4", "8", "92")):
        return 30.0
    return 10.0


def kline_features(rows: list[dict[str, Any]], code: str = "", name: str = "") -> dict[str, Any]:
    """输入按时间升序日线，输出结构特征。数据不足时 missing=True。"""
    if not rows or len(rows) < 21:
        return {"missing": True}
    closes = [r["close"] for r in rows]
    highs = [r["high"] for r in rows]
    lows = [r["low"] for r in rows]
    vols = [r["volume"] for r in rows]
    last = closes[-1]
    lim = limit_pct(code, name)

    def ret(n):
        return round((last / closes[-1 - n] - 1) * 100, 2) if len(closes) > n and closes[-1 - n] else 0.0

    pct = [(closes[i] / closes[i - 1] - 1) * 100 if closes[i - 1] else 0.0 for i in range(1, len(closes))]
    zt = [p >= lim - 1.0 for p in pct]
    consec = 0
    for f in reversed(zt):
        if f:
            consec += 1
        else:
            break

    ma5, ma10, ma20, ma60 = _ma(closes, 5), _ma(closes, 10), _ma(closes, 20), _ma(closes, 60)
    v5, v20 = _ma(vols, 5) or 0, _ma(vols, 20) or 0
    hi20, lo20 = max(highs[-20:]), min(lows[-20:])
    hi60 = max(highs[-60:]) if len(highs) >= 60 else max(highs)
    lo60 = min(lows[-60:]) if len(lows) >= 60 else min(lows)
    recent = pct[-20:]
    mean = sum(recent) / len(recent)
    vol20 = (sum((x - mean) ** 2 for x in recent) / len(recent)) ** 0.5
    devs = []
    for i in range(len(closes) - 20, len(closes)):
        m = sum(closes[i - 19 : i + 1]) / 20
        if m:
            devs.append(closes[i] / m - 1)
    dm = sum(devs) / len(devs)
    smooth = (sum((d - dm) ** 2 for d in devs) / len(devs)) ** 0.5 * 100

    return {
        "missing": False, "close": last,
        "ma5": round(ma5, 3) if ma5 else None, "ma10": round(ma10, 3) if ma10 else None,
        "ma20": round(ma20, 3) if ma20 else None, "ma60": round(ma60, 3) if ma60 else None,
        "ret5": ret(5), "ret10": ret(10), "ret20": ret(20), "ret60": ret(60),
        "vol_ratio5_20": round(v5 / v20, 2) if v20 else 0.0,
        "from_high60_pct": round((last / hi60 - 1) * 100, 2) if hi60 else 0.0,
        "from_low60_pct": round((last / lo60 - 1) * 100, 2) if lo60 else 0.0,
        "range20_pct": round((hi20 / lo20 - 1) * 100, 2) if lo20 else 0.0,
        "volatility20": round(vol20, 2), "smoothness": round(smooth, 2),
        "up_days_20": round(sum(1 for c in closes[-20:] if c >= 0) / 20, 2),
        "zt_count_10": sum(1 for f in zt[-10:] if f), "consec_limit_up": consec,
        "above_ma20": bool(ma20 and last >= ma20), "above_ma60": bool(ma60 and last >= ma60),
        "ma5_gt_ma10": bool(ma5 and ma10 and ma5 > ma10),
        "breakout20": bool(last >= hi20 * 0.999), "limit_pct": lim, "bars": len(rows),
    }
