"""U21 尾盘观察单元（目标日尾盘窗口与独立观察名单版）。"""
from __future__ import annotations

from typing import Any

from core import facts, pool, sources
from core.clock import now_sh, today_str, trading_phase
from core.unit import UnitBase


class U21TailWatch(UnitBase):
    unit_id = "u21_tail_watch"
    name = "尾盘观察单元"
    cycle = "close"
    expected_phases = None
    rule_version = "v2.1.0"
    description = "按目标日14:30后分钟窗口观察尾盘价格变化和成交量增速"
    default_params = {
        "from_units": ["u01_leader", "u02_second_leader", "u06_demon_radar", "u09_candidate_t"],
        "watch_symbols": [], "max_symbols": 10, "tail_up": 1.0, "tail_down": -1.0,
        "tail_vol_window": 8,
    }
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
        replay_context = ctx.get("replay")
        fact = facts.read_fact("market_all", mode=self.mode) or {}
        target_date = replay_context.as_of[:10] if replay_context is not None else today_str()
        fact_date = str(fact.get("data_date") or "")[:10]
        now = now_sh()
        phase = trading_phase(now)

        if replay_context is not None:
            run_mode = "historical_replay"
            cutoff_time = replay_context.as_of[11:16] if len(replay_context.as_of) >= 16 else None
        elif phase == "close":
            run_mode = "live_tail" if fact_date == target_date else "live_tail_no_baseline"
            cutoff_time = now.strftime("%H:%M")
        elif phase == "afterhours" and fact_date == target_date:
            run_mode = "same_day_afterhours_replay"
            cutoff_time = "15:00"
        else:
            run_mode = "stale_or_nontrading"
            cutoff_time = None

        rows = {item["symbol"]: item for item in (fact.get("payload") or []) if item.get("symbol")}
        symbols = []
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
                        "symbols": 0, "run_mode": run_mode, "fact_date": fact_date},
                    "notes": {"reason": "无用户配置、单元自身历史或同日上游候选"}}

        raw, watch = [], []
        minute_fail = minute_missing = base_missing = 0
        for symbol in symbols:
            base = rows.get(symbol)
            minute_status = "not_requested_stale_or_nontrading"
            ticks = []
            if run_mode != "stale_or_nontrading":
                try:
                    minute_data = sources.tencent_minute(symbol)
                    ticks = sorted(minute_data.get("ticks") or [], key=lambda x: str(x.get("time") or ""))
                    if cutoff_time:
                        ticks = [tick for tick in ticks if str(tick.get("time") or "")[:5] <= cutoff_time]
                    minute_status = "ok" if ticks else "empty_or_after_cutoff"
                except sources.FetchError:
                    minute_fail += 1
                    minute_status = "source_failed"
            if not base:
                base_missing += 1

            before_tail = [tick for tick in ticks if "09:30" <= str(tick.get("time") or "")[:5] < "14:30"]
            tail_all = [tick for tick in ticks if "14:30" <= str(tick.get("time") or "")[:5] <= "15:00"]
            tail = tail_all[-p["tail_vol_window"]:]
            if minute_status == "ok" and (not before_tail or len(tail) < 2):
                minute_status = "incomplete_tail_window"
            if minute_status not in ("ok", "not_requested_stale_or_nontrading"):
                minute_missing += 1

            tail_change = tail_vol_spike = None
            if len(tail) >= 2:
                start_price, end_price = tail[0].get("price"), tail[-1].get("price")
                if start_price and end_price:
                    tail_change = (end_price / start_price - 1) * 100
                if before_tail:
                    base_volume = max(float(before_tail[-1].get("cum_volume") or 0)
                                      - float(before_tail[0].get("cum_volume") or 0), 0)
                    tail_volume = max(float(tail[-1].get("cum_volume") or 0)
                                      - float(before_tail[-1].get("cum_volume") or 0), 0)
                    base_per_tick = base_volume / max(len(before_tail) - 1, 1)
                    tail_per_tick = tail_volume / max(len(tail), 1)
                    if base_per_tick > 0:
                        tail_vol_spike = round(tail_per_tick / base_per_tick, 2)

            pattern = None
            if tail_change is not None and tail_change >= p["tail_up"]:
                pattern = "尾盘拉升"
            elif tail_change is not None and tail_change <= p["tail_down"]:
                pattern = "尾盘跳水"
            elif tail_change is not None:
                pattern = "正常"

            day_change = (base or {}).get("change_pct") if fact_date == target_date else None
            close_price = (tail[-1].get("price") if tail else None) or (base or {}).get("price")
            name = (base or {}).get("name") or symbol
            item = {
                "symbol": symbol, "name": name, "score": None,
                "reason": (f"运行模式{run_mode}；全天涨幅{day_change if day_change is not None else 'UNKNOWN'}%；"
                           + (f"14:30后变化{tail_change:+.2f}%，尾盘量能{tail_vol_spike}倍，形态{pattern}"
                              if tail_change is not None else "尾盘分钟窗口不完整")
                           + (f"；收盘参考价{close_price}" if close_price is not None else "")),
                "evidence": {
                    "run_mode": run_mode, "phase": phase, "target_date": target_date,
                    "fact_date": fact_date, "fact_is_target_date": fact_date == target_date,
                    "cutoff_time": cutoff_time, "minute_status": minute_status,
                    "pre_tail_ticks": len(before_tail), "tail_ticks": len(tail),
                    "tail_change_pct": round(tail_change, 2) if tail_change is not None else None,
                    "tail_vol_spike": tail_vol_spike, "pattern": pattern,
                    "close_price": close_price,
                    "minute_last_time": str(ticks[-1].get("time"))[:5] if ticks else None,
                    "minute_time_precision": "time_only; date anchored by target-date fact/fixture",
                    "fact_ref": {"kind": "market_all", "data_date": fact_date,
                                 "collected_at": fact.get("collected_at")},
                },
                "source_ids": ["fact:market_all", "tencent_minute"],
                "source_timestamp": str(ticks[-1].get("time") if ticks else "missing"),
                "risks": ["尾盘拉升可能次日兑现，尾盘跳水需次日开盘确认",
                          "分钟源只含时分，日期由目标日事实/历史fixture锚定"],
                "invalid_conditions": ["分钟数据晚于as_of必须排除", "尾盘窗口不足时不得判断拉升/跳水"],
            }
            raw.append({**item, "box": "raw"})
            watch.append(item)

        coverage = {
            "run_mode": run_mode, "phase": phase, "target_date": target_date, "fact_date": fact_date,
            "fact_is_target_date": fact_date == target_date, "symbols_requested": len(symbols),
            "symbols_scanned": len(watch), "base_missing": base_missing,
            "minute_fail": minute_fail, "minute_missing": minute_missing,
            "minute_ok": sum(x["evidence"]["minute_status"] == "ok" for x in watch),
            "patterns": {pattern: sum(1 for item in watch if item["evidence"]["pattern"] == pattern)
                         for pattern in ("尾盘拉升", "尾盘跳水", "正常")},
        }
        status = "success" if watch and not (base_missing or minute_fail or minute_missing
                                               or run_mode == "live_tail_no_baseline"
                                               or run_mode == "stale_or_nontrading") else "partial"
        signals = [{"symbol": item["symbol"], "name": item["name"],
                    "pattern": item["evidence"]["pattern"]}
                   for item in watch if item["evidence"]["pattern"] in ("尾盘拉升", "尾盘跳水")]
        return {
            "status": status, "boxes": {"raw": raw, "watch": watch}, "coverage": coverage,
            "publish": {"kind": "tail_watch", "run_mode": run_mode, "phase": phase,
                        "target_date": target_date, "signals": signals[:10]},
            "notes": {"run_mode": run_mode,
                      "note": "尾盘只按目标日期14:30后分钟窗口计算；非交易日不读取当前分钟源"},
        }
