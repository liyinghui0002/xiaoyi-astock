"""U18 盘中动态扫描单元（运行时段与点时分钟数据隔离版）。"""
from __future__ import annotations

from typing import Any

from core import facts, pool, sources
from core.clock import now_sh, today_str, trading_phase
from core.unit import UnitBase


class U18IntradayScan(UnitBase):
    unit_id = "u18_intraday_scan"
    name = "盘中动态扫描单元"
    cycle = "intraday"
    expected_phases = None
    rule_version = "v2.1.0"
    description = "盘中候选异动/VWAP扫描；区分实时、同日盘后复盘和历史as-of回放"
    default_params = {
        "from_units": ["u01_leader", "u02_second_leader", "u03_old_leader",
                       "u04_ambush", "u06_demon_radar", "u09_candidate_t"],
        "watch_symbols": [], "max_symbols": 12, "chg_alert": 5.0, "vwap_break": -1.0,
    }
    uses_facts = ("market_all",)

    def _own_active_symbols(self, limit: int) -> list[str]:
        """Retain this unit's own active watchlist when optional upstream outputs disappear."""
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
        replay_context = ctx.get("replay")
        fact = facts.read_fact("market_all", mode=self.mode) or {}
        target_date = replay_context.as_of[:10] if replay_context is not None else today_str()
        fact_date = str(fact.get("data_date") or "")[:10]
        now = now_sh()
        phase = trading_phase(now)
        live_phase = phase in ("auction", "intraday", "noon", "afternoon", "close")
        if replay_context is not None:
            run_mode = "historical_replay"
            cutoff_time = replay_context.as_of[11:16] if len(replay_context.as_of) >= 16 else None
        elif live_phase:
            run_mode = ("live_intraday" if fact_date == target_date else
                        "live_intraday_no_baseline" if not fact_date else "live_intraday_stale_baseline")
            cutoff_time = now.strftime("%H:%M")
        elif phase == "afterhours" and fact_date == target_date:
            run_mode = "same_day_afterhours_replay"
            cutoff_time = "15:00"
        else:
            run_mode = "stale_or_nontrading"
            cutoff_time = None

        rows = {s["symbol"]: s for s in (fact.get("payload") or []) if s.get("symbol")}
        symbols: list[str] = []
        for symbol in p.get("watch_symbols") or []:
            if symbol and symbol not in symbols:
                symbols.append(symbol)
        for symbol in self._own_active_symbols(p["max_symbols"]):
            if symbol not in symbols:
                symbols.append(symbol)
        for uid in p["from_units"]:
            record = pool.read_output(uid, mode=self.mode) or {}
            if str(record.get("data_date") or "")[:10] != target_date:
                continue
            payload = record.get("payload") or {}
            for box in ("recommend", "candidate"):
                for item in payload.get(box) or []:
                    symbol = item.get("symbol")
                    if symbol and symbol not in symbols:
                        symbols.append(symbol)
        symbols = symbols[:p["max_symbols"]]
        if not symbols:
            return {"status": "skipped", "boxes": {}, "coverage": {
                        "symbols": 0, "run_mode": run_mode, "fact_date": fact_date,
                        "upstream_units": len(p["from_units"])},
                    "notes": {"reason": "无配置观察对象、单元自身活跃对象或同日上游候选"}}

        live_quotes = {}
        quote_fail = 0
        if run_mode.startswith("live_intraday") and replay_context is None:
            try:
                live_quotes = sources.sina_quotes(symbols)
            except sources.FetchError:
                quote_fail = len(symbols)

        raw, watch = [], []
        minute_fail = minute_missing = base_missing = 0
        for symbol in symbols:
            base = rows.get(symbol)
            quote = live_quotes.get(symbol) or {}
            current = quote or base or {}
            if not current:
                base_missing += 1
                current = {}

            profile = None
            minute_status = "not_requested_stale_or_nontrading"
            last_minute_time = None
            if run_mode != "stale_or_nontrading":
                try:
                    minute_data = sources.tencent_minute(symbol)
                    ticks = sorted(minute_data.get("ticks") or [], key=lambda x: str(x.get("time") or ""))
                    if cutoff_time:
                        ticks = [tick for tick in ticks if str(tick.get("time") or "")[:5] <= cutoff_time]
                    last = ticks[-1] if ticks else None
                    last_minute_time = str(last.get("time"))[:5] if last else None
                    if last and last.get("cum_amount") and last.get("cum_volume"):
                        vwap = last["cum_amount"] / (last["cum_volume"] * 100)
                        prices = [float(tick["price"]) for tick in ticks if tick.get("price") is not None]
                        if prices and vwap > 0:
                            profile = {
                                "vwap": round(vwap, 3), "day_high": max(prices), "day_low": min(prices),
                                "last_time": last_minute_time, "ticks_used": len(ticks),
                            }
                            minute_status = "ok"
                        else:
                            minute_status = "incomplete_ticks"
                    else:
                        minute_status = "incomplete_ticks"
                    if profile is None:
                        minute_missing += 1
                except sources.FetchError:
                    minute_fail += 1
                    minute_status = "source_failed"

            change_fact = base.get("change_pct") if base else None
            change_now = current.get("change_pct")
            if change_now is None:
                previous_close = current.get("prev_close") or (base or {}).get("prev_close")
                price = current.get("price")
                if previous_close and price:
                    change_now = round((price / previous_close - 1) * 100, 2)
                elif change_fact is not None:
                    change_now = change_fact
            delta = round(change_now - change_fact, 2) if (
                change_now is not None and change_fact is not None
            ) else None
            vwap_bias = None
            if profile and current.get("price"):
                vwap_bias = round((current["price"] / profile["vwap"] - 1) * 100, 2)

            flags = []
            if change_now is not None and change_now >= p["chg_alert"]:
                flags.append(f"现涨幅达到{change_now:.2f}%")
            if delta is not None and delta >= 3:
                flags.append(f"较基准涨幅扩大{delta:+.2f}%")
            if vwap_bias is not None and vwap_bias <= p["vwap_break"]:
                flags.append(f"低于分时均价{vwap_bias:.2f}%")

            name = current.get("name") or (base or {}).get("name", "")
            item = {
                "symbol": symbol, "name": name, "score": None,
                "reason": (
                    f"运行模式{run_mode}；现涨幅{change_now if change_now is not None else 'UNKNOWN'}；"
                    f"相对基准变化{delta if delta is not None else 'UNKNOWN'}；"
                    + (f"VWAP {profile['vwap']}，偏离{vwap_bias:+.2f}%" if profile else "分钟结构不可用")
                    + (f"；异动：{'；'.join(flags)}" if flags else "；无已确认异动")
                ),
                "evidence": {
                    "run_mode": run_mode, "phase": phase, "target_date": target_date,
                    "fact_date": fact_date, "fact_is_target_date": fact_date == target_date,
                    "cutoff_time": cutoff_time, "minute_last_time": last_minute_time,
                    "minute_time_precision": "time_only; date anchored by target-date fact/fixture",
                    "minute_status": minute_status, "chg_now": change_now,
                    "chg_base": change_fact, "delta": delta, "vwap_bias": vwap_bias,
                    "intraday": profile,
                    "fact_ref": {"kind": "market_all", "data_date": fact_date,
                                 "collected_at": fact.get("collected_at")},
                },
                "source_ids": ["fact:market_all", "sina_quotes", "tencent_minute"],
                "source_timestamp": str(current.get("ticktime") or last_minute_time or "missing"),
                "risks": ["分钟源仅返回时分，日期由目标日事实/历史fixture锚定",
                          "量价代理不代表真实账户身份或真实主力吸筹"],
                "invalid_conditions": ["分钟数据晚于as_of必须排除", "基准事实日期过期时不得计算delta"],
            }
            raw.append({**item, "box": "raw"})
            watch.append(item)

        alerts = [item for item in watch if item["evidence"]["delta"] is not None
                  and item["evidence"]["delta"] >= 3
                  or item["evidence"]["vwap_bias"] is not None
                  and item["evidence"]["vwap_bias"] <= p["vwap_break"]]
        coverage = {
            "run_mode": run_mode, "phase": phase, "target_date": target_date, "fact_date": fact_date,
            "fact_is_target_date": fact_date == target_date, "symbols_requested": len(symbols),
            "symbols_scanned": len(watch), "base_missing": base_missing,
            "quote_fail": quote_fail, "minute_fail": minute_fail, "minute_missing": minute_missing,
            "minute_ok": sum(x["evidence"]["minute_status"] == "ok" for x in watch),
            "alerts": len(alerts), "upstream_units_configured": len(p["from_units"]),
            "own_watchlist_fallback": True,
        }
        status = "success" if watch and not (base_missing or quote_fail or minute_fail or minute_missing
                                               or run_mode in ("live_intraday_stale_baseline",
                                                               "live_intraday_no_baseline",
                                                               "stale_or_nontrading")) else "partial"
        return {
            "status": status, "boxes": {"raw": raw, "watch": watch}, "coverage": coverage,
            "publish": {"kind": "intraday_scan", "run_mode": run_mode, "phase": phase,
                        "target_date": target_date,
                        "alerts": [{"symbol": item["symbol"], "name": item["name"],
                                    "delta": item["evidence"]["delta"],
                                    "vwap_bias": item["evidence"]["vwap_bias"]}
                                   for item in alerts[:10]]},
            "notes": {"run_mode": run_mode, "alerts": len(alerts),
                      "note": "历史回放只使用ReplayContext精确fixture；同日盘后回放与历史as-of回放分开标注"},
        }
