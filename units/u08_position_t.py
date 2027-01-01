"""U08 Position-T 持仓做T单元（v2 重建版）。

- 持仓信息为本单元私有数据（data/units/u08_position_t/positions.json，不入仓库、不发布到池）；
- 只读共享池公共事实 + 公共行情源；只输出做T参考，不自动下单、不修改持仓。
"""
from __future__ import annotations

import json
import math
from typing import Any

from core import facts, sources
from core.unit import UnitBase


def _validate_positions(data: Any) -> list[dict[str, Any]]:
    """Validate private Position-T input without silently converting bad files to empty holdings."""
    if not isinstance(data, list):
        raise ValueError("positions.json 顶层必须是数组")
    seen: set[str] = set()
    validated: list[dict[str, Any]] = []
    for index, item in enumerate(data):
        prefix = f"positions.json 第 {index + 1} 项"
        if not isinstance(item, dict):
            raise ValueError(f"{prefix}必须是对象")
        symbol = str(item.get("symbol") or "").strip().lower()
        if not symbol:
            raise ValueError(f"{prefix}缺少 symbol")
        if symbol in seen:
            raise ValueError(f"{prefix}股票代码重复：{symbol}")
        seen.add(symbol)
        for field in ("cost", "qty"):
            if field not in item or isinstance(item[field], bool):
                raise ValueError(f"{prefix}缺少有效的 {field}")
            try:
                number = float(item[field])
            except (TypeError, ValueError):
                raise ValueError(f"{prefix}的 {field} 必须是数字") from None
            if not math.isfinite(number) or number < 0:
                raise ValueError(f"{prefix}的 {field} 必须是有限非负数")
        qty = float(item["qty"])
        available_value = item.get("available", qty)
        if isinstance(available_value, bool):
            raise ValueError(f"{prefix}的 available 必须是数字")
        try:
            available = float(available_value)
        except (TypeError, ValueError):
            raise ValueError(f"{prefix}的 available 必须是数字") from None
        if not math.isfinite(available) or available < 0 or available > qty:
            raise ValueError(f"{prefix}的 available 必须在 0 到 qty 之间")
        row = dict(item)
        row["symbol"] = symbol
        row["cost"] = float(item["cost"])
        row["qty"] = qty
        row["available"] = available
        validated.append(row)
    return validated


def _load_positions(unit_dir) -> list[dict[str, Any]]:
    f = unit_dir / "positions.json"
    if not f.exists():
        return []
    try:
        data = json.loads(f.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"无法读取私有持仓文件 {f.name}：{exc}") from exc
    return _validate_positions(data)




def _intraday(sym: str) -> dict[str, Any] | None:
    try:
        m = sources.tencent_minute(sym)
    except sources.FetchError:
        return None
    ticks = m.get("ticks") or []
    if not ticks:
        return None
    prices = [t["price"] for t in ticks]
    last = ticks[-1]
    avg = None
    if last.get("cum_amount") and last.get("cum_volume"):
        avg = round(last["cum_amount"] / (last["cum_volume"] * 100), 3)
    prev = m.get("prev_close") or 0
    return {"last_time": last["time"], "day_high": max(prices), "day_low": min(prices),
            "vwap": avg, "prev_close": prev, "ticks": len(ticks)}


class U08PositionT(UnitBase):
    u31_eligibility_class = "private"
    unit_id = "u08_position_t"
    name = "Position-T 持仓做T单元"
    cycle = "intraday"
    expected_phases = None
    rule_version = "v2.0.0"
    description = "只服务用户当前真实持仓：日内区间、支撑压力、触发条件与风险提示（不自动下单）"
    default_params = {"low_buy_pct": 1.0, "high_sell_pct": 1.5, "stop_loss_pct": 3.0}
    uses_facts = ("market_all",)

    def analyze(self, ctx: dict[str, Any]) -> dict[str, Any]:
        p = ctx["params"]
        positions = _load_positions(self.dir)
        if not positions:
            return {"status": "skipped", "boxes": {},
                    "coverage": {"positions": 0},
                    "notes": {"reason": "未提供持仓数据",
                              "how_to": "在 data/units/u08_position_t/positions.json 写入持仓，"
                                        "例如 [{\"symbol\":\"sh600000\",\"cost\":10.0,\"qty\":1000,\"available\":1000}]"}}
        fact = facts.read_fact("market_all", mode=self.mode) or {}
        fact_ref = {"kind": fact.get("kind", "market_all"), "data_date": fact.get("data_date"),
                    "collected_at": fact.get("collected_at")}
        rows = {s["symbol"]: s for s in (fact.get("payload") or [])}

        watch, cand, track, minute_fail = [], [], [], 0
        for pos in positions:
            sym = str(pos.get("symbol", "")).lower()
            s = rows.get(sym)
            if not s:
                watch.append({"symbol": sym, "name": pos.get("name", ""), "score": None,
                              "reason": "全市场快照中未找到该持仓（可能停牌），跳过分析",
                              "evidence": {"position": "private"},
                              "source_ids": ["fact:market_all"], "source_timestamp": "missing",
                              "risks": ["无法核验"], "invalid_conditions": []})
                continue
            prof = _intraday(sym)
            if not prof:
                minute_fail += 1
            price = s["price"]
            avg = prof.get("vwap") if prof else None
            day_low = (prof or {}).get("day_low") or s["low"]
            day_high = (prof or {}).get("day_high") or s["high"]
            low_ref = round(max(day_low, (avg or price) * (1 - p["low_buy_pct"] / 100)), 3)
            high_ref = round(max(day_high, (avg or price) * (1 + p["high_sell_pct"] / 100)), 3)
            stop_ref = round(s["prev_close"] * (1 - p["stop_loss_pct"] / 100), 3)
            cost = float(pos.get("cost") or 0)
            qty = float(pos.get("qty") or 0)
            avail = float(pos.get("available") if pos.get("available") is not None else qty)
            pnl = round((price / cost - 1) * 100, 2) if cost else None
            amp = (day_high - day_low) / s["prev_close"] * 100 if s["prev_close"] else 0
            risks = []
            if price <= stop_ref:
                risks.append(f"跌破日内止损参考{stop_ref}（较昨收-{p['stop_loss_pct']}%），注意破位")
            if amp < 1.5:
                risks.append("日内振幅不足1.5%，做T价差空间有限")
            if avail <= 0:
                risks.append("可卖数量为0，当日无法卖出做T（T+1）")
            score = round(min(100, 40 + amp * 8), 1)
            item = {
                "symbol": sym, "name": s["name"], "score": score,
                "reason": (f"成本{cost}，现价{price}（{pnl}%）；日内区间{day_low}~{day_high}，"
                           f"分时均价{avg}；低吸参考≤{low_ref}，高抛参考≥{high_ref}，止损参考{stop_ref}"),
                "evidence": {"cost": cost, "qty": qty, "available": avail, "pnl_pct": pnl,
                             "intraday": prof, "low_buy_ref": low_ref, "high_sell_ref": high_ref,
                             "stop_ref": stop_ref, "amplitude_pct": round(amp, 2),
                             "position_source": "u08_private_positions.json", "fact_ref": fact_ref},
                "source_ids": ["fact:market_all", "tencent_minute", "user_positions"],
                "source_timestamp": str(s.get("ticktime") or "missing"),
                "risks": risks or ["做T为参考区间，实际成交与滑点以盘口为准"],
                "invalid_conditions": ["跌破日内低点/止损参考", "分时均价失守且量能放大"],
            }
            watch.append(item)
            track.append({**item})
            if amp >= 2.0:
                cand.append({**item})

        coverage = {"positions": len(positions), "analyzed": len(watch), "minute_fail": minute_fail,
                    "fact_date": fact.get("data_date"),
                    "privacy": "持仓明细未发布到共享池（仅发布脱敏观察结论）"}
        publish = None
        if watch:
            # 发布到池的内容只含做T观察结论，不含成本/数量等私有明细
            publish = {"kind": "position_t",
                       "observations": [{"symbol": i["symbol"], "name": i["name"],
                                         "t_watch": True, "score": i["score"]} for i in watch],
                       "note": "持仓明细为私有数据，不入池"}
        return {"status": "success" if watch else "partial", "boxes": {"watch": watch, "candidate": cand,
                                                                      "track": track},
                "coverage": coverage, "publish": publish,
                "notes": {"positions": len(positions), "note": "不自动下单，不修改真实持仓"}}
