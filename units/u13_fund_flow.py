"""U13 资金行为单元（代理量价 + 3/5/10/20日点时资金账本）。"""
from __future__ import annotations

from typing import Any

from core import facts, sources
from core.clock import now_sh, today_str, trading_phase
from core.unit import UnitBase
from core.fund_flow_windows import aggregate_fund_flow_windows


class U13FundFlow(UnitBase):
    unit_id = "u13_fund_flow"
    name = "资金行为与市场资金数据单元"
    cycle = "intraday"
    expected_phases = None
    rule_version = "v2.1.0"
    description = "资金/量能代理与可选3/5/10/20交易日净流账本；不把代理指标冒充真实主力资金"
    default_params = {"top_n": 25, "minute_sample": 10, "watch_symbols": []}
    uses_facts = ("market_all",)

    def _own_active_symbols(self, limit: int) -> list[str]:
        try:
            rows = self.store.query(
                "SELECT DISTINCT symbol FROM events WHERE unit_id=? "
                "AND box NOT IN ('runlog','rulever') ORDER BY id DESC LIMIT ?",
                (self.unit_id, max(limit * 4, limit)),
            )
        except Exception as exc:  # noqa: BLE001 — keep the main scan running but expose missing local state
            self._record_coverage_warning("own_active_symbols", exc, sampled_count=0)
            return []
        symbols = []
        for row in rows:
            symbol = row["symbol"]
            current = self.store.current_event(symbol, self.unit_id)
            if current and current["box"] in ("watch", "candidate", "recommend", "track"):
                if symbol not in symbols:
                    symbols.append(symbol)
            if len(symbols) >= limit:
                break
        return symbols

    def analyze(self, ctx: dict[str, Any]) -> dict[str, Any]:
        p = ctx["params"]
        replay = ctx.get("replay")
        market = facts.read_fact("market_all", mode=self.mode) or {}
        target_date = replay.as_of[:10] if replay is not None else today_str()
        fact_date = str(market.get("data_date") or "")[:10]
        market_current = bool(market and fact_date == target_date)
        rows = (market.get("payload") or []) if market_current else []
        rows_by_symbol = {row["symbol"]: row for row in rows if row.get("symbol")}

        now = now_sh()
        phase = trading_phase(now)
        if replay is not None:
            run_mode = "historical_replay"
            as_of = replay.as_of
            cutoff_time = replay.as_of[11:16] if len(replay.as_of) >= 16 else None
        elif phase in ("auction", "intraday", "noon", "afternoon", "close"):
            run_mode = "live_intraday" if market_current else "live_intraday_no_baseline"
            as_of = now.isoformat()
            cutoff_time = now.strftime("%H:%M")
        elif phase == "afterhours" and market_current:
            run_mode = "same_day_afterhours_replay"
            as_of = f"{target_date}T15:00:00+08:00"
            cutoff_time = "15:00"
        else:
            run_mode = "stale_or_nontrading"
            as_of = now.isoformat()
            cutoff_time = None

        tracked = []
        for symbol in list(p.get("watch_symbols") or []) + self._own_active_symbols(p["top_n"]):
            if symbol and symbol not in tracked:
                tracked.append(symbol)
        automatic = sorted(rows, key=lambda row: row.get("amount", 0), reverse=True)[:p["top_n"]]
        selected = {row["symbol"]: row for row in automatic if row.get("symbol")}
        for symbol in tracked:
            if symbol in rows_by_symbol:
                selected.setdefault(symbol, rows_by_symbol[symbol])
            elif symbol not in selected:
                selected[symbol] = None
        if not selected:
            return {"status": "insufficient_data" if not market_current else "skipped",
                    "boxes": {}, "coverage": {"market_fact_date": fact_date,
                                               "target_date": target_date, "symbols": 0},
                    "notes": {"reason": "无当日行情事实和本单元独立观察对象"}}

        flow_fact = facts.read_fact("fund_flow_daily", mode=self.mode)
        flow_records = (flow_fact or {}).get("payload") or []
        flow_fact_available = bool(flow_fact and flow_records)
        raw, watch = [], []
        minute_ok = minute_fail = minute_missing = 0
        complete_windows = {"3": 0, "5": 0, "10": 0, "20": 0}
        for index, (symbol, row) in enumerate(selected.items()):
            row = row or {}
            minute_status = "not_requested"
            bias = None
            last_minute_time = None
            if index < p["minute_sample"] and run_mode != "stale_or_nontrading":
                try:
                    minute_data = sources.tencent_minute(symbol)
                    ticks = sorted(minute_data.get("ticks") or [], key=lambda item: str(item.get("time") or ""))
                    if cutoff_time:
                        ticks = [tick for tick in ticks if str(tick.get("time") or "")[:5] <= cutoff_time]
                    last = ticks[-1] if ticks else None
                    last_minute_time = str(last.get("time"))[:5] if last else None
                    if last and last.get("cum_amount") and last.get("cum_volume"):
                        vwap = last["cum_amount"] / (last["cum_volume"] * 100)
                        price_now = last.get("price") or (row.get("price") if market_current else None)
                        if price_now and vwap > 0:
                            bias = round((price_now / vwap - 1) * 100, 2)
                            minute_status = "ok"
                            minute_ok += 1
                        else:
                            minute_status = "missing_price_or_vwap"
                            minute_missing += 1
                    else:
                        minute_status = "incomplete_ticks"
                        minute_missing += 1
                except sources.FetchError:
                    minute_fail += 1
                    minute_status = "source_failed"

            symbol_flow = [record for record in flow_records if record.get("symbol") == symbol]
            flow_windows = aggregate_fund_flow_windows(symbol_flow, as_of)
            for horizon in complete_windows:
                if flow_windows["windows"][horizon]["status"] == "complete":
                    complete_windows[horizon] += 1

            amount = row.get("amount")
            turnover = row.get("turnover")
            change = row.get("change_pct")
            item = {
                "symbol": symbol, "name": row.get("name", symbol), "score": None,
                "reason": (f"成交额{round(amount / 1e8, 2)}亿" if amount is not None else "成交额UNKNOWN")
                           + (f"，换手{turnover}%" if turnover is not None else "，换手UNKNOWN")
                           + (f"，涨幅{change}%" if change is not None else "，涨幅UNKNOWN")
                           + (f"，价格相对分时均价{bias:+.2f}%" if bias is not None else "")
                           + "；3/5/10/20日资金窗口见证据",
                "evidence": {
                    "amount": amount, "turnover": turnover, "change_pct": change,
                    "volume": row.get("volume"), "price_vs_vwap_pct": bias,
                    "minute_status": minute_status, "minute_last_time": last_minute_time,
                    "run_mode": run_mode, "phase": phase, "target_date": target_date,
                    "fact_date": fact_date, "market_fact_current": market_current,
                    "fund_flow_fact_available": flow_fact_available,
                    "fund_flow_windows": flow_windows,
                    "fact_ref": {"kind": "market_all", "data_date": fact_date,
                                 "collected_at": market.get("collected_at")} if market else None,
                    "flow_fact_ref": {"kind": "fund_flow_daily",
                                      "data_date": flow_fact.get("data_date")} if flow_fact else None,
                    "data_limitation": "成交额/换手/VWAP为量价代理；3/5/10/20日资金窗只有fund_flow_daily完整事实存在时才有效",
                },
                "source_ids": ["fact:market_all", "fact:fund_flow_daily", "tencent_minute"],
                "source_timestamp": str(row.get("ticktime") or last_minute_time or "missing"),
                "risks": ["供应商主力净流入是分类估算，不代表真实主力账户身份",
                          "成交额/换手/VWAP不能替代净流入账本"],
                "invalid_conditions": ["资金窗口缺日、时间戳不完整或未来事实不得填0/纳入历史as_of"],
            }
            raw.append({**item, "box": "raw"})
            watch.append(item)

        coverage = {
            "target_date": target_date, "market_fact_date": fact_date,
            "market_fact_current": market_current, "symbols": len(watch),
            "tracked_symbols": len(tracked), "minute_ok": minute_ok,
            "minute_fail": minute_fail, "minute_missing": minute_missing,
            "fund_flow_fact_available": flow_fact_available,
            "fund_flow_records": len(flow_records),
            "complete_3d_symbols": complete_windows["3"],
            "complete_5d_symbols": complete_windows["5"],
            "complete_10d_symbols": complete_windows["10"],
            "complete_20d_symbols": complete_windows["20"],
            "run_mode": run_mode, "as_of": as_of,
            "limitation": "未接入fund_flow_daily生产者时，3/5/10/20日窗口明确insufficient_data，不用代理数填充",
        }
        status = "success" if market_current and flow_fact_available and all(v == len(watch) for v in complete_windows.values())             and not minute_fail and not minute_missing else "partial"
        return {
            "status": status, "boxes": {"raw": raw, "watch": watch}, "coverage": coverage,
            "publish": {
                "kind": "fund_flow", "target_date": target_date, "run_mode": run_mode,
                "active": [{
                    "symbol": item["symbol"], "name": item["name"],
                    "amount_yi": round(item["evidence"]["amount"] / 1e8, 2)
                    if item["evidence"]["amount"] is not None else None,
                    "price_vs_vwap_pct": item["evidence"]["price_vs_vwap_pct"],
                    "flow_windows": item["evidence"]["fund_flow_windows"]["windows"],
                } for item in watch[:10]],
            },
            "notes": {"note": "代理口径和真实资金窗口分开；缺少fund_flow_daily时只保留量价代理并明确partial"},
        }
